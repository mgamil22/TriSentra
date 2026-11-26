import secrets

import psycopg
from flask import abort, current_app, redirect, render_template, request, session, url_for

from . import blueprint
from .repository import account_by_id, accounts, authenticate, connect, dashboard_data


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


def check_csrf():
    expected = session.get("_csrf", "")
    submitted = request.form.get("_csrf", "")
    if not expected or not secrets.compare_digest(expected.encode(), submitted.encode()):
        abort(400, "This form expired. Reload the page and try again.")


@blueprint.errorhandler(psycopg.Error)
def database_unavailable(_error):
    current_app.logger.warning("Login Monitor database request failed")
    return render_template("login_monitor/unavailable.html"), 503


@blueprint.route("/login", methods=["GET", "POST"])
def login():
    error = None
    selected = None
    with connect() as db:
        demo_accounts = accounts(db)
        if request.method == "POST":
            check_csrf()
            selected = request.form.get("account", type=int)
            passphrase = request.form.get("passphrase", "")
            if selected in {account["id"] for account in demo_accounts} and 0 < len(passphrase) <= 128:
                account_id = authenticate(db, selected, passphrase)
                if account_id is not None:
                    db.commit()
                    session.clear()
                    session["demo_account"] = account_id
                    session.permanent = True
                    return redirect(url_for(".dashboard"), code=303)
            error = "Demo sign-in failed. Check your demo details and try again."
    return render_template(
        "login_monitor/login.html", accounts=demo_accounts, selected=selected,
        error=error, csrf=csrf_token(),
    ), 401 if error else 200


@blueprint.post("/logout")
def logout():
    check_csrf()
    session.clear()
    return redirect(url_for(".login"), code=303)


@blueprint.get("/")
def dashboard():
    account_id = session.get("demo_account")
    if account_id is None:
        return redirect(url_for(".login"))
    period = request.args.get("period", "24h")
    if period not in ("24h", "7d"):
        period = "24h"
    outcome = request.args.get("outcome", "all")
    if outcome not in ("all", "successful", "failed"):
        outcome = "all"
    with connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        account = account_by_id(db, account_id)
        if account is None:
            session.clear()
            return redirect(url_for(".login"))
        if not account["can_monitor"]:
            return render_template("login_monitor/forbidden.html", csrf=csrf_token()), 403
        data = dashboard_data(db, period, outcome, request.args.get("page", 1, type=int))
    return render_template(
        "login_monitor/dashboard.html", account=account, csrf=csrf_token(),
        period=period, outcome=outcome, **data,
    )
