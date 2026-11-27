"""Operate only the dedicated localhost database created for this validation."""

import os
import re
import secrets
import sys
import unittest
from pathlib import Path

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import create_app


STATE = ROOT / ".venv"
BASE = "host=127.0.0.1 port=55439 dbname=trisentra_phase_d_7c91f"
ROLE = "trisentra_runtime_7c91f"


def demo_passphrase():
    return (STATE / "phase-d-demo-secret").read_text()


def admin_dsn():
    return f"{BASE} user=postgres password={(STATE / 'phase-d-db-secret').read_text()}"


def config():
    return {
        "DATABASE_URL": f"{BASE} user={ROLE} password={(STATE / 'phase-d-runtime-secret').read_text()}",
        "SECRET_KEY": (STATE / "phase-d-session-secret").read_text(),
        "SESSION_COOKIE_SECURE": False,
    }


def setup():
    os.environ["TRISENTRA_DEMO_PASSPHRASE"] = demo_passphrase()
    app = create_app({**config(), "DATABASE_URL": admin_dsn()})
    result = app.test_cli_runner().invoke(args=["init-login-monitor", "--sample-events"])
    if result.exit_code:
        raise RuntimeError("Monitor setup failed") from result.exception
    with psycopg.connect(admin_dsn(), autocommit=True) as db:
        for name in ("awareness_quiz.sql", "awareness_quiz_seed.sql", "awareness_quiz_seed.sql"):
            db.execute((ROOT / "database" / name).read_text(encoding="utf-8"))
        password = (STATE / "phase-d-runtime-secret").read_text()
        db.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
            sql.Identifier(ROLE), sql.Literal(password)
        ))
        for grant in (
            "SELECT ON demo_accounts, login_events, login_alerts, quiz_questions, quiz_choices, quiz_attempts, quiz_attempt_answers",
            "INSERT ON login_events, login_alerts",
            "UPDATE (alias) ON demo_accounts",
            "INSERT (account_id, score, total) ON quiz_attempts",
            "INSERT (attempt_id, question_id, choice_id) ON quiz_attempt_answers",
            "USAGE ON SEQUENCE login_events_id_seq, quiz_attempts_id_seq",
        ):
            db.execute(sql.SQL("GRANT " + grant + " TO {}").format(sql.Identifier(ROLE)))
        assert db.execute("SELECT count(*) FROM quiz_questions").fetchone()[0] == 5
        assert db.execute("SELECT count(*) FROM quiz_choices").fetchone()[0] == 20
    print("PASS: independent schema and seed; second seed preserved five questions and twenty choices.")


class QuizIntegration(unittest.TestCase):
    def setUp(self):
        self.app = create_app(config())
        self.client = self.app.test_client()
        with psycopg.connect(admin_dsn()) as db:
            self.accounts = dict(db.execute("SELECT alias, id FROM demo_accounts").fetchall())

    def count(self):
        with psycopg.connect(admin_dsn()) as db:
            return db.execute("SELECT count(*) FROM quiz_attempts").fetchone()[0]

    def token(self, page):
        return re.search(rb'name="_csrf" value="([^"]+)"', page.data)[1].decode()

    def login(self, alias, client=None):
        client = self.client if client is None else client
        page = client.get("/login-monitor/login")
        response = client.post("/login-monitor/login", data={
            "_csrf": self.token(page), "account": self.accounts[alias], "passphrase": demo_passphrase(),
        })
        self.assertEqual(response.status_code, 303)
        return client.get(response.location)

    def form(self):
        quiz = self.client.get("/awareness-quiz/")
        self.assertEqual(quiz.status_code, 200)
        return {"_csrf": self.token(quiz), **dict(zip(
            [f"answer_{i}" for i in range(1, 6)], ["2", "3", "1", "4", "2"]
        ))}

    def test_account_access_session_and_logout(self):
        self.assertIn(b"Sign in to take the quiz", self.client.get("/awareness-quiz/").data)
        self.assertEqual(self.client.post("/awareness-quiz/").status_code, 403)
        with self.client.session_transaction() as session:
            session["demo_account"] = 999999999
        self.assertIn(b"Sign in to take the quiz", self.client.get("/awareness-quiz/").data)
        for alias, expected in (("demo-learner", 403), ("demo-analyst", 200)):
            landing = self.login(alias)
            self.assertEqual(landing.status_code, expected)
            self.assertIn(b'href="/awareness-quiz/"', landing.data)
            page = self.client.get("/awareness-quiz/")
            self.assertIn(b"Choose one answer per question", page.data)
            self.assertEqual(self.client.post("/login-monitor/logout", data={
                "_csrf": self.token(page),
            }).status_code, 303)
            self.assertIn(b"Sign in to take the quiz", self.client.get("/awareness-quiz/").data)

    def test_scoring_history_refresh_repeat_and_ownership(self):
        self.login("demo-learner")
        page = self.client.get("/awareness-quiz/")
        self.assertEqual(page.data.count(b'type="radio"'), 20)
        before = self.count()
        result = self.client.post("/awareness-quiz/", data=self.form())
        self.assertEqual(result.status_code, 303)
        for _ in range(2):
            response = self.client.get(result.location)
            self.assertIn(b"5 out of 5", response.data)
            self.assertIn(b"Urgency is a common phishing tactic", response.data)
        self.assertEqual(self.count(), before + 1)
        self.assertIn(result.location.encode(), self.client.get("/awareness-quiz/history").data)
        partially_correct = {**self.form(), "answer_1": "1"}
        repeat = self.client.post("/awareness-quiz/", data=partially_correct)
        self.assertEqual(repeat.status_code, 303)
        self.assertIn(b"4 out of 5", self.client.get(repeat.location).data)
        self.assertEqual(self.count(), before + 2)
        other = self.app.test_client()
        self.login("demo-analyst", other)
        self.assertEqual(other.get(result.location).status_code, 404)
        self.assertEqual(other.get("/awareness-quiz/results/999999999").status_code, 404)
        self.assertNotIn(result.location.encode(), other.get("/awareness-quiz/history").data)

    def test_invalid_forms_and_csrf(self):
        from werkzeug.datastructures import MultiDict

        self.login("demo-learner")
        valid = self.form()
        incomplete = dict(valid)
        del incomplete["answer_2"]
        count = self.count()
        for form in (
            incomplete, {**valid, "_csrf": "invalid"}, {**valid, "answer_2": "99"},
            {**valid, "score": "5"}, MultiDict([*valid.items(), ("answer_1", "3")]),
            MultiDict([*valid.items(), ("_csrf", valid["_csrf"])]),
        ):
            self.assertEqual(self.client.post("/awareness-quiz/", data=form).status_code, 400)
        self.assertEqual(self.count(), count)

    def test_least_privilege_and_rollback(self):
        self.login("demo-analyst")
        with psycopg.connect(config()["DATABASE_URL"], autocommit=True) as db:
            for statement in (
                "UPDATE quiz_questions SET prompt = prompt",
                "DELETE FROM quiz_attempts WHERE false",
                "CREATE TABLE forbidden_phase_d_check (id integer)",
            ):
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    db.execute(statement)
        before = self.count()
        with psycopg.connect(admin_dsn(), autocommit=True) as db:
            columns = "(attempt_id, question_id, choice_id) ON quiz_attempt_answers"
            db.execute(sql.SQL(f"REVOKE INSERT {columns} FROM {{}}").format(sql.Identifier(ROLE)))
            try:
                self.assertEqual(self.client.post("/awareness-quiz/", data=self.form()).status_code, 503)
                self.assertEqual(self.count(), before)
            finally:
                db.execute(sql.SQL(f"GRANT INSERT {columns} TO {{}}").format(sql.Identifier(ROLE)))


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "setup":
        for name in ("phase-d-runtime-secret", "phase-d-session-secret", "phase-d-demo-secret"):
            with (STATE / name).open("x", encoding="utf-8") as handle:
                handle.write(secrets.token_hex(32))
        setup()
    elif mode == "serve":
        create_app(config()).run(host="127.0.0.1", port=5057, use_reloader=False)
    elif mode == "regression":
        os.environ["TRISENTRA_TEST_DATABASE_URL"] = admin_dsn()
        suite = unittest.defaultTestLoader.discover(str(ROOT / "tests/login_monitor"))
        sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    elif mode == "quiz":
        unittest.main(argv=[sys.argv[0]], verbosity=2)
