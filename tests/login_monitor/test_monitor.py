import os
import re
import secrets
import unittest
from datetime import timedelta

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

from app import create_app
from app.login_monitor.repository import connect

DEMO_PASSPHRASE = secrets.token_urlsafe(24)


class MonitorTest(unittest.TestCase):
    def setUp(self):
        base_dsn = os.environ["TRISENTRA_TEST_DATABASE_URL"]
        import uuid

        schema = "monitor_test_" + uuid.uuid4().hex
        admin = psycopg.connect(base_dsn, autocommit=True)
        self.addCleanup(admin.close)
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        self.addCleanup(
            admin.execute, sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema))
        )
        dsn = make_conninfo(base_dsn, options=f"-c search_path={schema}")
        self.app = create_app({
            "TESTING": True,
            "DATABASE_URL": dsn,
            "SECRET_KEY": secrets.token_hex(32),
            "SESSION_COOKIE_SECURE": False,
        })
        result = self.app.test_cli_runner().invoke(
            args=["init-login-monitor"], env={"TRISENTRA_DEMO_PASSPHRASE": DEMO_PASSPHRASE}
        )
        self.assertEqual(result.exit_code, 0, result.exception or result.output)
        self.client = self.app.test_client()
        with self.app.app_context(), connect() as db:
            self.ids = {
                row["alias"]: row["id"]
                for row in db.execute("SELECT id, alias FROM demo_accounts")
            }

    def login(self, alias="demo-analyst", passphrase=DEMO_PASSPHRASE):
        page = self.client.get("/login-monitor/login")
        self.assertEqual(page.status_code, 200)
        token = re.search(rb'name="_csrf" value="([^"]+)"', page.data).group(1).decode()
        return self.client.post("/login-monitor/login", data={
            "_csrf": token, "account": self.ids[alias], "passphrase": passphrase,
        })

    def test_requires_authorized_session(self):
        self.assertEqual(self.client.get("/login-monitor/").status_code, 302)
        self.assertEqual(self.login("demo-learner").status_code, 303)
        self.assertEqual(self.client.get("/login-monitor/").status_code, 403)
        with self.client.session_transaction() as session:
            token = session["_csrf"]
        self.assertEqual(self.client.post("/login-monitor/logout", data={"_csrf": token}).status_code, 303)
        self.assertEqual(self.client.get("/login-monitor/").status_code, 302)

    def test_dashboard_counts_chart_and_filtered_history(self):
        self.assertEqual(self.login(passphrase="synthetic-incorrect").status_code, 401)
        self.assertEqual(self.login().status_code, 303)
        response = self.client.get("/login-monitor/?period=7d&outcome=failed")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"1 matching events", response.data)
        self.assertIn(b"Login activity", response.data)
        self.assertIn(b'class="badge failed"', response.data)
        self.assertNotIn(b'class="badge success"', response.data)
        self.assertNotIn(DEMO_PASSPHRASE.encode(), response.data)
        with self.app.app_context(), connect() as db:
            from app.login_monitor.repository import dashboard_data

            data = dashboard_data(db, "7d", "all", 1)
            self.assertEqual((data["successful"], data["failed"]), (1, 1))
            self.assertEqual(sum(row["failed"] for row in data["chart"]), 1)
            self.assertEqual(len(data["chart"]), 7)
            self.assertEqual([row["successful"] for row in data["history"]], [True, False])

    def test_csrf_rejection_creates_no_event(self):
        result = self.client.post("/login-monitor/login", data={
            "account": self.ids["demo-analyst"], "passphrase": DEMO_PASSPHRASE,
        })
        self.assertEqual(result.status_code, 400)
        with self.app.app_context(), connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM login_events").fetchone()["count"], 0)

    def test_alert_deduplication_and_success_rearms(self):
        for index in range(6):
            self.login("demo-learner", "synthetic-incorrect")
            with self.app.app_context(), connect() as db:
                count = db.execute("SELECT count(*) FROM login_alerts").fetchone()["count"]
                self.assertEqual(count, int(index >= 4))
        self.login("demo-learner")
        for _ in range(5):
            self.login("demo-learner", "synthetic-incorrect")
        self.login()
        page = self.client.get("/login-monitor/")
        self.assertEqual(page.data.count(b"5 failed attempts in 10 minutes"), 2)

    def test_sample_events_are_repeatable(self):
        runner = self.app.test_cli_runner()
        for _ in range(2):
            result = runner.invoke(
                args=["init-login-monitor", "--sample-events"],
                env={"TRISENTRA_DEMO_PASSPHRASE": DEMO_PASSPHRASE},
            )
            self.assertEqual(result.exit_code, 0, result.exception or result.output)
        with self.app.app_context(), connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM login_alerts").fetchone()["count"], 1)
            self.assertGreater(db.execute("SELECT count(*) FROM login_events").fetchone()["count"], 20)

    def test_dashboard_matches_postgresql_fixtures_periods_and_pages(self):
        from collections import Counter
        from datetime import datetime, timezone

        from flask import template_rendered

        from app.login_monitor.repository import record_event

        now = datetime.now(timezone.utc)
        with self.app.app_context(), connect() as db:
            for offset in range(23):
                record_event(db, self.ids["demo-learner"], False,
                             now - timedelta(hours=2, minutes=offset))
            record_event(db, self.ids["demo-analyst"], True, now - timedelta(hours=6))
            record_event(db, self.ids["demo-analyst"], True, now - timedelta(days=3))
            record_event(db, self.ids["demo-analyst"], False, now - timedelta(days=8))
        self.assertEqual(self.login().status_code, 303)

        captured = []

        def capture(_sender, template, context, **kwargs):
            if template.name.endswith("/dashboard.html"):
                captured.append(context)

        with template_rendered.connected_to(capture, self.app):
            for period, hours, expected_cards in (("24h", 1, (2, 23)), ("7d", 24, (3, 23))):
                with self.subTest(period=period):
                    self.assertEqual(self.client.get(f"/login-monitor/?period={period}").status_code, 200)
                    context = captured[-1]
                    start = context["chart"][0]["time"]
                    end = context["updated"]
                    with self.app.app_context(), connect() as db:
                        stored = db.execute(
                            "SELECT occurred_at, successful FROM login_events "
                            "WHERE occurred_at >= %s AND occurred_at < %s",
                            (start, end),
                        ).fetchall()
                    step = timedelta(hours=hours)
                    expected = Counter(
                        ((row["occurred_at"] - start) // step, row["successful"])
                        for row in stored
                    )
                    self.assertEqual(len(context["chart"]), 24 if hours == 1 else 7)
                    for index, row in enumerate(context["chart"]):
                        self.assertEqual(row["time"], start + index * step)
                        self.assertEqual(
                            (row["successful"], row["failed"]),
                            (expected[index, True], expected[index, False]),
                        )
                    self.assertEqual((context["successful"], context["failed"]), expected_cards)
                    self.assertEqual(len(stored), sum(expected_cards))

            batches = []
            for page in (1, 2):
                self.assertEqual(
                    self.client.get(f"/login-monitor/?period=7d&outcome=failed&page={page}").status_code,
                    200,
                )
                context = captured[-1]
                self.assertEqual((context["page"], context["pages"], context["history_count"]),
                                 (page, 2, 23))
                batches.append(context["history"])
            self.assertEqual([len(batch) for batch in batches], [20, 3])
            with self.app.app_context(), connect() as db:
                expected_history = db.execute(
                    "SELECT occurred_at FROM login_events "
                    "WHERE account_id = %s AND NOT successful ORDER BY occurred_at DESC",
                    (self.ids["demo-learner"],),
                ).fetchall()
            self.assertEqual(
                [row["occurred_at"] for batch in batches for row in batch],
                [row["occurred_at"] for row in expected_history],
            )
            self.client.get("/login-monitor/?period=7d&outcome=successful")
            self.assertEqual(len(captured[-1]["history"]), 3)
            self.assertTrue(all(row["successful"] for row in captured[-1]["history"]))

    def test_sign_in_event_metadata_contains_no_passphrases(self):
        wrong = "synthetic-wrong-qa-7a459"
        self.assertEqual(self.login(passphrase=wrong).status_code, 401)
        self.assertEqual(self.login().status_code, 303)
        with self.app.app_context(), connect() as db:
            events = db.execute("SELECT * FROM login_events ORDER BY id").fetchall()
            self.assertEqual([row["successful"] for row in events], [False, True])
            self.assertEqual(
                set(events[0]), {"id", "account_id", "occurred_at", "successful"}
            )
            self.assertTrue(all(row["account_id"] == self.ids["demo-analyst"] for row in events))
            account = db.execute(
                "SELECT passphrase_hash FROM demo_accounts WHERE id = %s",
                (self.ids["demo-analyst"],),
            ).fetchone()
            self.assertTrue(account["passphrase_hash"].startswith("scrypt:"))
            for value in (DEMO_PASSPHRASE, wrong):
                self.assertNotIn(value, repr(events))
                self.assertNotIn(value, account["passphrase_hash"])
