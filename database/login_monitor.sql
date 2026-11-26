CREATE TABLE IF NOT EXISTS demo_accounts (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    alias text NOT NULL UNIQUE,
    passphrase_hash text NOT NULL,
    can_monitor boolean NOT NULL DEFAULT false
);

CREATE TABLE IF NOT EXISTS login_events (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    account_id bigint NOT NULL REFERENCES demo_accounts(id),
    occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    successful boolean NOT NULL
);
CREATE INDEX IF NOT EXISTS login_events_time ON login_events (occurred_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS login_events_account_time ON login_events (account_id, occurred_at DESC, id DESC);

CREATE TABLE IF NOT EXISTS login_alerts (
    event_id bigint PRIMARY KEY REFERENCES login_events(id),
    failure_count integer NOT NULL CHECK (failure_count >= 5)
);
