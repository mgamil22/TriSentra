import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import click
from werkzeug.security import generate_password_hash

from .alerts import evaluate_failure
from .repository import connect, record_event


def register_commands(app):
    @app.cli.command("init-login-monitor")
    @click.option("--sample-events", is_flag=True, help="Add controlled synthetic activity to an empty event table.")
    def init_login_monitor(sample_events):
        """Initialize the module schema and synthetic accounts."""
        passphrase = os.getenv("TRISENTRA_DEMO_PASSPHRASE", "")
        if not 12 <= len(passphrase) <= 128:
            raise click.ClickException("Set a synthetic TRISENTRA_DEMO_PASSPHRASE of 12 to 128 characters.")
        schema = Path(app.root_path).parent / "database" / "login_monitor.sql"
        with connect() as db:
            db.execute(schema.read_text(encoding="utf-8"))
            db.execute("LOCK TABLE demo_accounts IN SHARE ROW EXCLUSIVE MODE")
            for alias, can_monitor in (("demo-analyst", True), ("demo-learner", False)):
                db.execute(
                    """
                    INSERT INTO demo_accounts (alias, passphrase_hash, can_monitor)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (alias) DO UPDATE SET passphrase_hash = EXCLUDED.passphrase_hash
                    """,
                    (alias, generate_password_hash(passphrase), can_monitor),
                )
            has_events = db.execute("SELECT 1 FROM login_events LIMIT 1").fetchone()
            if sample_events and not has_events:
                seed_events(db)
        click.echo("Login Monitor database initialized.")


def seed_events(db):
    results = db.execute("SELECT id FROM demo_accounts ORDER BY alias").fetchall()
    analyst, learner = (row["id"] for row in results)
    now = datetime.now(timezone.utc)
    for hour in range(23, 0, -1):
        for index in range((hour * 7) % 6 + 1):
            record_event(db, analyst, True, now - timedelta(hours=hour, minutes=index))
        for index in range((hour * 3) % 4):
            record_event(db, learner, False, now - timedelta(hours=hour, minutes=index))
    for minute in range(22, 17, -1):
        event = record_event(db, learner, False, now - timedelta(minutes=minute))
        evaluate_failure(db, learner, event)
    record_event(db, analyst, True, now - timedelta(minutes=8))
