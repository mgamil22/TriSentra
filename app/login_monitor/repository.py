from datetime import datetime, timedelta, timezone
from math import ceil

import psycopg
from flask import current_app
from psycopg.rows import dict_row
from werkzeug.security import check_password_hash

from .alerts import evaluate_failure

PAGE_SIZE = 20


def connect():
    return psycopg.connect(
        current_app.config["DATABASE_URL"], row_factory=dict_row, connect_timeout=5
    )


def accounts(db):
    return db.execute("SELECT id, alias FROM demo_accounts ORDER BY alias").fetchall()


def account_by_id(db, account_id):
    return db.execute(
        "SELECT id, alias, can_monitor FROM demo_accounts WHERE id = %s", (account_id,)
    ).fetchone()


def authenticate(db, account_id, passphrase):
    account = db.execute(
        "SELECT * FROM demo_accounts WHERE id = %s FOR UPDATE", (account_id,)
    ).fetchone()
    if account is None:
        return None
    successful = check_password_hash(account["passphrase_hash"], passphrase)
    event = record_event(db, account_id, successful)
    if not successful:
        evaluate_failure(db, account_id, event)
        return None
    return account["id"]


def record_event(db, account_id, successful, occurred_at=None):
    return db.execute(
        """
        INSERT INTO login_events (account_id, successful, occurred_at)
        VALUES (%s, %s, COALESCE(%s::timestamptz, clock_timestamp()))
        RETURNING id, occurred_at
        """,
        (account_id, successful, occurred_at),
    ).fetchone()


def dashboard_data(db, period, outcome, requested_page):
    end = datetime.now(timezone.utc)
    is_week = period == "7d"
    start = end - timedelta(days=7 if is_week else 1)
    step = timedelta(days=1) if is_week else timedelta(hours=1)
    bucket_size = 7 if is_week else 24
    bounds = (start, end)
    rows = db.execute(
        """
        SELECT date_bin(%s, occurred_at, %s) AS bucket, successful, count(*) AS total
        FROM login_events WHERE occurred_at >= %s AND occurred_at < %s
        GROUP BY bucket, successful
        """,
        (step, start, *bounds),
    ).fetchall()
    counts = {(row["bucket"], row["successful"]): row["total"] for row in rows}
    chart = []
    for index in range(bucket_size):
        bucket = start + index * step
        chart.append({
            "time": bucket,
            "successful": counts.get((bucket, True), 0),
            "failed": counts.get((bucket, False), 0),
        })
    successful = sum(row["successful"] for row in chart)
    failed = sum(row["failed"] for row in chart)
    history_count = {"successful": successful, "failed": failed}.get(outcome, successful + failed)
    pages = max(1, ceil(history_count / PAGE_SIZE))
    page = min(max(1, requested_page), pages)
    selected_outcome = {"successful": True, "failed": False}.get(outcome)
    history = db.execute(
        """
        SELECT e.occurred_at, e.successful, d.alias FROM login_events e
        JOIN demo_accounts d ON e.account_id = d.id
        WHERE e.occurred_at >= %s AND e.occurred_at < %s
        AND (%s::boolean IS NULL OR e.successful = %s)
        ORDER BY e.occurred_at DESC, e.id DESC LIMIT %s OFFSET %s
        """,
        (*bounds, selected_outcome, selected_outcome, PAGE_SIZE, (page - 1) * PAGE_SIZE),
    ).fetchall()
    alerts = db.execute(
        """
        SELECT d.alias, e.occurred_at, a.failure_count FROM login_alerts a
        JOIN login_events e ON a.event_id = e.id JOIN demo_accounts d ON e.account_id = d.id
        WHERE e.occurred_at >= %s AND e.occurred_at < %s
        ORDER BY e.occurred_at DESC, e.id DESC LIMIT 5
        """,
        bounds,
    ).fetchall()
    return dict(
        successful=successful, failed=failed, chart=chart, history=history,
        history_count=history_count, page=page, pages=pages, alerts=alerts, updated=end,
    )
