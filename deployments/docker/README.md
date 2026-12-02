# Stage 2 Docker Deployment

The TriSentra image runs Gunicorn and Flask. Compose starts the app and PostgreSQL on a shared network, and the named `pgdata` volume retains database records. This local demo exposes the app on Ubuntu loopback port `8081`. PostgreSQL has no published host port.

See the [Stage 2 report and screenshots](../../docs/evidence/docker/) for the VMware test environment, five measurements, and image archive checksum.

## Set up a fresh lab copy

Run these commands from the repository root in Bash on Ubuntu with Docker and Compose installed. The Bash function uses the same project name as the observed VM deployment.

```bash
stage2() {
  sudo docker compose --env-file .env.stage2 \
    -f deployments/docker/compose.yaml -p trisentra-stage2 "$@"
}
```

Generate the local settings once. Preserve the file when restarting existing containers.

```bash
(
  umask 077
  set -o noclobber
  printf 'POSTGRES_PASSWORD=%s\nTRISENTRA_RUNTIME_PASSWORD=%s\nSECRET_KEY=%s\nTRISENTRA_DEMO_PASSPHRASE=%s\n' \
    "$(openssl rand -hex 24)" "$(openssl rand -hex 24)" \
    "$(openssl rand -hex 32)" "$(openssl rand -hex 12)" > .env.stage2
)
```

Build the app image and start the database. Wait for the database to report healthy before initializing it.

```bash
sudo docker build -f deployments/docker/Dockerfile -t trisentra-app:stage2 .
stage2 up -d --wait db
```

Initialize the Login Monitor and seed the quiz.

```bash
sudo docker run --rm --network trisentra-stage2_default \
  --env-file .env.stage2 trisentra-app:stage2 sh -ec '
    export DATABASE_URL="postgresql://postgres:${POSTGRES_PASSWORD}@db:5432/trisentra"
    python -m flask --app app init-login-monitor
  ' &&
cat database/awareness_quiz.sql database/awareness_quiz_seed.sql |
  stage2 exec -T db psql -U postgres -d trisentra -v ON_ERROR_STOP=1
```

Set up the restricted runtime role before starting the app.

```bash
sudo docker run --rm -i --network trisentra-stage2_default \
  --env-file .env.stage2 trisentra-app:stage2 python - <<'PY'
import os

import psycopg
from psycopg import sql

with psycopg.connect(
    host="db", dbname="trisentra", user="postgres",
    password=os.environ["POSTGRES_PASSWORD"],
) as db:
    if not db.execute(
        "SELECT 1 FROM pg_roles WHERE rolname = 'trisentra_runtime'"
    ).fetchone():
        db.execute("CREATE ROLE trisentra_runtime LOGIN")

    db.execute(
        sql.SQL("ALTER ROLE trisentra_runtime PASSWORD {}").format(
            sql.Literal(os.environ["TRISENTRA_RUNTIME_PASSWORD"])
        )
    )
    db.execute("""
        GRANT CONNECT ON DATABASE trisentra TO trisentra_runtime;
        GRANT USAGE ON SCHEMA public TO trisentra_runtime;
        GRANT SELECT ON demo_accounts, login_events, login_alerts TO trisentra_runtime;
        GRANT INSERT ON login_events, login_alerts TO trisentra_runtime;
        GRANT UPDATE (alias) ON demo_accounts TO trisentra_runtime;
        GRANT SELECT ON quiz_questions, quiz_choices, quiz_attempts, quiz_attempt_answers TO trisentra_runtime;
        GRANT INSERT (account_id, score, total) ON quiz_attempts TO trisentra_runtime;
        GRANT INSERT (attempt_id, question_id, choice_id) ON quiz_attempt_answers TO trisentra_runtime;
        GRANT USAGE ON SEQUENCE login_events_id_seq, quiz_attempts_id_seq TO trisentra_runtime;
    """)

with psycopg.connect(
    host="db", dbname="trisentra", user="trisentra_runtime",
    password=os.environ["TRISENTRA_RUNTIME_PASSWORD"],
) as db:
    role, count = db.execute(
        "SELECT current_user, count(*) FROM quiz_questions"
    ).fetchone()
    print(f"{role} can read {count} quiz questions.")
PY

stage2 up -d
stage2 ps
```

Open [TriSentra on Ubuntu port 8081](http://127.0.0.1:8081/login-monitor/login). Choose `demo-analyst` and use the generated demo passphrase from `.env.stage2`. Keep the file and its values private.

## Verify persistence

Record a synthetic login event and a quiz attempt. Recreate the containers with `stage2 down` followed by `stage2 up -d --wait`, then confirm both records remain visible. Omit the volume removal flag to preserve the database.

For the Stage 3 handoff, share the application image archive through the team's agreed file channel using the checksum in the report. The archive and local environment file are kept outside the repository.
