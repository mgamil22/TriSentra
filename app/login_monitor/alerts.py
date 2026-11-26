from datetime import timedelta

FAILURE_THRESHOLD = 5
FAILURE_WINDOW = timedelta(minutes=10)


def evaluate_failure(db, account_id, event):
    # The sign-in transaction already holds the account row lock.
    prior = db.execute(
        """
        SELECT occurred_at, successful FROM login_events
        WHERE account_id = %s AND id <> %s
        ORDER BY occurred_at DESC, id DESC
        """,
        (account_id, event["id"]),
    )
    recent = 1
    newer = event["occurred_at"]
    for row in prior:
        timestamp = row["occurred_at"]
        if row["successful"] or newer - timestamp >= FAILURE_WINDOW:
            break
        if event["occurred_at"] - timestamp < FAILURE_WINDOW:
            recent += 1
        newer = timestamp
    if recent < FAILURE_THRESHOLD:
        return
    existing = db.execute(
        """
        SELECT 1 FROM login_alerts a JOIN login_events e ON a.event_id = e.id
        WHERE e.account_id = %s AND e.occurred_at >= %s
        LIMIT 1
        """,
        (account_id, newer),
    ).fetchone()
    if existing is None:
        db.execute(
            "INSERT INTO login_alerts (event_id, failure_count) VALUES (%s, %s)",
            (event["id"], recent),
        )
