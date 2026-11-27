import psycopg
from flask import abort, current_app, redirect, render_template, request, session, url_for

from ..login_monitor.repository import account_by_id, connect
from ..login_monitor.routes import check_csrf, csrf_token
from . import blueprint
from .repository import (
    attempt_result,
    questions_for_quiz,
    recent_attempts,
    save_attempt,
    score_submission,
)


def session_account_id():
    account_id = session.get("demo_account")
    if type(account_id) is int and 0 < account_id <= 2**63 - 1:
        return account_id
    if "demo_account" in session:
        session.clear()
    return None


def verified_account_id(db, account_id):
    account = account_by_id(db, account_id)
    if account is None:
        session.clear()
        return None
    return account["id"]


def signed_out():
    if request.method == "POST":
        abort(403, "Sign in with a demo account before submitting the quiz.")
    return render_template("awareness_quiz/index.html", signed_in=False)


@blueprint.errorhandler(psycopg.Error)
def database_unavailable(_error):
    current_app.logger.warning("Awareness Quiz database request failed")
    return "The quiz is temporarily unavailable. Please try again later.", 503


@blueprint.route("/", methods=["GET", "POST"])
def index():
    account_id = session_account_id()
    if account_id is None:
        return signed_out()

    selected = {}
    error = None
    attempt_id = None
    with connect() as db:
        account_id = verified_account_id(db, account_id)
        if account_id is None:
            return signed_out()

        if request.method == "POST":
            check_csrf()
            if request.files:
                abort(400, "Submit quiz choices without attachments.")

        questions = questions_for_quiz(db)
        if len(questions) != 5 or any(len(question["choices"]) != 4 for question in questions):
            abort(503, "The quiz is temporarily unavailable.")

        if request.method == "POST":
            scored = score_submission(db, request.form)
            if scored is None:
                error = "Choose one valid answer per question and submit again."
                selected = {
                    question["id"]: request.form.get(f"answer_{question['id']}")
                    for question in questions
                }
            else:
                score, answers = scored
                attempt_id = save_attempt(db, account_id, score, answers)

    # The connection context commits before a successful redirect is sent.
    if attempt_id is not None:
        return redirect(url_for(".result", attempt_id=attempt_id), code=303)

    return render_template(
        "awareness_quiz/index.html", signed_in=True, questions=questions,
        selected=selected, error=error, csrf=csrf_token(),
    ), 400 if error else 200


@blueprint.get("/history")
def history():
    account_id = session_account_id()
    if account_id is None:
        return redirect(url_for(".index"))

    with connect() as db:
        account_id = verified_account_id(db, account_id)
        if account_id is None:
            return redirect(url_for(".index"))
        attempts = recent_attempts(db, account_id)

    return render_template(
        "awareness_quiz/history.html", attempts=attempts, csrf=csrf_token(),
    )


@blueprint.get("/results/<int:attempt_id>")
def result(attempt_id):
    account_id = session_account_id()
    if account_id is None:
        return redirect(url_for(".index"))
    if not 0 < attempt_id <= 2**63 - 1:
        abort(404)

    with connect() as db:
        account_id = verified_account_id(db, account_id)
        if account_id is None:
            return redirect(url_for(".index"))
        data = attempt_result(db, account_id, attempt_id)

    if data is None:
        abort(404)
    return render_template(
        "awareness_quiz/result.html", csrf=csrf_token(), **data,
    )
