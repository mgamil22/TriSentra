# TriSentra Login Monitor

**Module owner:** TriSentra team lead
**Course:** CET322 Introduction to Cloud Computing
**Interface:** Midnight Gold

## Overview and objectives

The Login Monitor demonstrates how a web application can record sign-in outcomes, summarize activity, and flag repeated failures. It uses assigned synthetic accounts and controlled events inside TriSentra. Its PostgreSQL records also give the team persistent data to verify across the planned VM, Docker, Kubernetes, and hybrid deployments.

## Implemented features

- Demo sign-in and sign-out, with analyst and learner access levels. Only an authorized demo analyst can open the dashboard.
- Total, successful, and failed sign-in counts for the last 24 hours or seven days.
- Interactive activity chart with hourly or daily counts, zero-filled periods, and a data table. Use a pointer, touch, or the arrow keys to inspect values.
- Repeated-failure alerts with account alias, failure count, and timestamp. The dashboard shows the five most recent alerts in the selected range.
- Recent login history with outcome labels and icons, filtering, and 20 records per page. Refresh reloads the current range from the database.
- Responsive Midnight Gold layout, a collapsible navy sidebar, and light and dark themes. The browser remembers the theme using localStorage.

## Technologies

Python and Flask provide the application factory, blueprint, routes, CLI, and signed sessions. Jinja renders HTML templates. CSS custom properties define the shared theme, and JavaScript powers the Canvas chart, sidebar, and theme switcher. PostgreSQL stores the data, psycopg handles database connections, Werkzeug hashes demo passphrases with scrypt, and Python's zoneinfo formats timestamps. Tests use unittest and a disposable PostgreSQL schema. Browser checks were performed in Edge.

## Files and responsibilities

| Path from repository root | Responsibility |
|---|---|
| `app/__init__.py` | Shared Flask factory, configuration, navigation endpoint discovery, timestamp formatting, and response headers |
| `app/templates/base.html`, `app/templates/icons.html` | Shared page shell, navigation, theme controls, logo markup, and icon macro |
| `app/static/css/theme.css`, `app/static/js/theme.js` | Shared Midnight Gold theme and responsive sidebar, including theme persistence |
| `app/login_monitor/__init__.py`, `routes.py` in the same folder | Module registration, sign-in and sign-out, permission checks, and dashboard rendering |
| `app/login_monitor/repository.py`, `alerts.py` | Parameterized PostgreSQL queries, event recording, dashboard aggregation, and alert evaluation |
| `app/login_monitor/commands.py` | Database setup, synthetic account seeding, and optional sample activity |
| `app/login_monitor/templates/login_monitor/` | Dashboard, sign-in, access-denied, unavailable, and module layout templates |
| `app/login_monitor/static/` | Module CSS, chart drawing and interaction, and passphrase visibility control |
| `database/login_monitor.sql` | Module tables, keys, constraints, and indexes |
| `requirements.txt` | Python dependencies |
| `tests/login_monitor/test_monitor.py` | PostgreSQL-backed integration and regression tests |

## Database structure

| Table | Columns and constraints |
|---|---|
| `demo_accounts` | Identity primary key `id`, unique `alias`, `passphrase_hash`, and `can_monitor` (false by default) |
| `login_events` | Identity primary key `id`, required `account_id` referencing `demo_accounts.id`, `occurred_at` as `timestamptz`, and Boolean `successful` |
| `login_alerts` | `event_id` is both the primary key and a foreign key to `login_events.id`. `failure_count` must be at least five. |

A demo account can have many events. An event can trigger one alert. An alert gets the alias and timestamp by joining its trigger event to the account. Indexes support history ordering and per-account event lookup. Queries use UTC time ranges and display times in the configured zone.

## Local installation and startup

Use Python 3.11 or newer and PostgreSQL 14 or newer. The local verification used Python 3.13 and PostgreSQL 17 in Docker. Start from the repository root with a disposable PostgreSQL database. The setup role needs permission to create the module tables and indexes and seed the accounts.

### Host Python setup

Run these commands in PowerShell 7.2 or newer. Supply the disposable database connection string and a new synthetic passphrase when prompted. Enter only synthetic values in the preview.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:DATABASE_URL = Read-Host 'Disposable PostgreSQL connection string' -MaskInput
$env:SECRET_KEY = (.\.venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))")
$env:TRISENTRA_DEMO_PASSPHRASE = Read-Host 'New synthetic demo passphrase (12–128 characters)' -MaskInput
$env:TRISENTRA_SECURE_COOKIES = '0'
.\.venv\Scripts\python -m flask --app app init-login-monitor --sample-events
if ($LASTEXITCODE -ne 0) { throw 'Login Monitor setup failed.' }
Remove-Item Env:TRISENTRA_DEMO_PASSPHRASE
.\.venv\Scripts\python -m flask --app app run --host 127.0.0.1 --port 5057
```

Open [local sign-in](http://127.0.0.1:5057/login-monitor/login). Select `demo-analyst` for the dashboard or `demo-learner` to verify restricted access. Both seeded accounts use the synthetic passphrase supplied during initialization. The command updates those accounts' hashes on subsequent runs. The optional sample flag adds history and an alert only when the event table is empty. Omit it to start with empty history. `TRISENTRA_TIME_ZONE` is optional and defaults to `Africa/Cairo`.

### Docker fallback

If host Python cannot load the PostgreSQL driver, run Python inside a Linux container. Prepare the disposable PostgreSQL instance on a Docker network accessible to the app container. Set the same environment variables as above, using the PostgreSQL container hostname in `DATABASE_URL` in place of loopback. Keep `TRISENTRA_DEMO_PASSPHRASE` set until the container runs the initialization command. Set `$network` to the Docker network name.

```powershell
$repo = (Get-Location).Path
docker run --rm --network $network --mount "type=bind,source=$repo,target=/workspace,readonly" -w /workspace -p 127.0.0.1:5057:5057 -e DATABASE_URL -e SECRET_KEY -e TRISENTRA_DEMO_PASSPHRASE -e TRISENTRA_SECURE_COOKIES -e PYTHONDONTWRITEBYTECODE=1 python:3.13-slim sh -ec 'pip install -r requirements.txt && python -m flask --app app init-login-monitor --sample-events && unset TRISENTRA_DEMO_PASSPHRASE && exec python -m flask --app app run --host 0.0.0.0 --port 5057'
```

The preview serves HTTP on the host loopback interface. For an HTTPS deployment, leave secure cookies enabled. The Flask development server is for local preview. Use a production WSGI server for deployment.

## How the module works

1. **Sign-in.** Flask serves the demo aliases and a CSRF token. A valid submission checks the passphrase against its stored scrypt hash. A completed check writes the outcome and timestamp. Success clears the previous session and creates a signed session carrying the demo account ID.
2. **Authorization.** Every dashboard request looks up the session account in PostgreSQL and checks `can_monitor`. Signed-out visitors go to sign-in. Signed-in learners receive HTTP 403. Sign-out is a CSRF-protected POST that clears the session.
3. **Alert evaluation.** A failed check and its alert decision run in the same transaction under a per-account row lock. Five failed sign-ins for one account within ten minutes trigger an alert. The rule limits alerts to one per burst. A success or a gap of ten minutes rearms it.
4. **Dashboard.** A repeatable-read transaction supplies consistent counts, chart buckets, alerts, and history for one response. The time range applies across the dashboard. The outcome filter applies to history only. History sorts by timestamp and event ID, newest first. JavaScript draws the chart from the same data provided in the chart table.
5. **Theme.** The browser reads the selected theme from localStorage as the page loads and redraws the chart when the theme changes. The theme preference lives in the browser.

## Functional testing results

Seven automated integration tests and a live Edge check covered the ten verification items below. The reported counts are from the isolated test fixture. Counts in the screenshots come from the running local preview and vary with demo activity.

| Test ID | Feature | Expected result | Actual result | Pass/Fail |
|---|---|---|---|---|
| LM-01 | Demo sign-in recording | Correct and incorrect demo sign-ins record their respective outcomes. | Browser requests returned 303 after success and 401 after failure. The isolated database recorded one event for each outcome. | Pass |
| LM-02 | Dashboard statistics | Cards match PostgreSQL records for the selected period. | SQL checks matched 25 total, 2 successful, and 23 failed over 24 hours, and 26 total, 3 successful, and 23 failed over seven days. | Pass |
| LM-03 | Activity chart | Hourly and daily bucket counts match stored records, including zero counts. | All 24 hourly and seven daily buckets matched independent counts. An Edge chart tooltip matched its data row. | Pass |
| LM-04 | Repeated-failure alerts | The fifth failure alerts, the sixth creates no duplicate, and a success rearms the rule. | The first burst produced one alert. A second burst after a successful sign-in produced a second alert. Both appeared in the dashboard. | Pass |
| LM-05 | Time range | A three-day-old event appears only in the seven-day view. An eight-day-old event is outside both views. | Both fixture checks passed. Refresh in Edge applied the selected range. | Pass |
| LM-06 | History filters and pagination | Each outcome filter shows matching events in stable order across pages. | Failed history showed 20 and 3 records on consecutive pages, newest first, with no omissions or duplicates. Successful history showed all three successful records. | Pass |
| LM-07 | Theme persistence | Theme choice survives reload and authentication transitions. | Light persisted through reload and sign-in. Dark persisted through reload and sign-out. | Pass |
| LM-08 | PostgreSQL persistence | A separate database connection can read committed outcomes and alerts. | Fresh connections retrieved the stored account IDs, outcomes, timestamps, and alerts. | Pass |
| LM-09 | Passphrase handling | Event records and application access logs exclude submitted passphrases. | Event rows contained only ID, account ID, timestamp, and outcome. The log check found both requests and neither submitted passphrase. The account credential field contained a scrypt hash. | Pass |
| LM-10 | Dashboard access | Signed-out users redirect, learners are denied, and analysts can open the dashboard. | Signed-out requests redirected. Learner access returned 403 and analyst access returned 200. Sign-out restored the redirect. | Pass |

To rerun the automated suite, set `TRISENTRA_TEST_DATABASE_URL` to a disposable PostgreSQL database with schema creation permission. Each test creates and cleans up its own schema.

```powershell
$env:TRISENTRA_TEST_DATABASE_URL = Read-Host 'Disposable test database connection string' -MaskInput
.\.venv\Scripts\python -m unittest discover -s tests/login_monitor -v
```

## Screenshots

These captures are from the running Midnight Gold preview. The dashboard shows only synthetic account aliases and events. The sign-in screenshots show blank passphrase fields.

### Dark mode

![Midnight Gold dashboard in dark mode](screenshots/dashboard-dark.png)

[Dark sign-in screen](screenshots/sign-in-dark.png)

### Light mode

![Midnight Gold dashboard in light mode](screenshots/dashboard-light.png)

[Light sign-in screen](screenshots/sign-in-light.png)

## Security and privacy

- The form accepts assigned synthetic accounts only. Use the module exclusively with synthetic passphrases and events. Submitted passphrases are checked in memory. The database stores the hash on the account record and only event metadata in history.
- Event rows exclude passphrases, form bodies, IP addresses, browser identifiers, and real personal information. The normal application access logs were tested using two synthetic passphrase values.
- Sign-in and sign-out enforce CSRF checks. Session cookies use HttpOnly, SameSite=Lax, and Secure by default. The app configures a two-hour session lifetime and checks the analyst role on each dashboard request.
- Database parameters are bound through psycopg. Dashboard responses are marked no-store. The app sets a same-origin content policy, blocks framing, and disables referrer transmission.
- Supply connection credentials, the session signing key, and synthetic setup values through the environment or a deployment secret store. Keep those values out of documentation, screenshots, and version control.

## Integration handoff

| Owner | Integration requirement |
|---|---|
| Module lead and shared application owner | Use one Flask app factory and register separate blueprints. Keep the Login Monitor URL prefix `/login-monitor` and its `login_monitor.*` endpoints. Templates can extend `base.html` and use the shared stylesheet. The sidebar enables links when `password_checker.index` and `awareness_quiz.index` exist. If the shared application owner uses different endpoint names, coordinate the mapping in the shared template. |
| Module lead and shared application owner | Keep the three Login Monitor tables in the shared PostgreSQL database. Coordinate any schema changes and choose separate table names for quiz data. Confirm whether quiz results need a demo-account link before adding a foreign key. Keep password-checker input in the browser. |
| VM and Docker leads | Package `app/`, `database/`, and `requirements.txt`. Run `init-login-monitor` as a setup step with a schema-capable role. Use a dedicated restricted runtime database role, with SELECT access to accounts, events, and alerts, INSERT on events and alerts and access to the event identity sequence where required, plus UPDATE permission on at least one account column for the sign-in row lock. Verify those grants with the target runtime role. |
| Kubernetes and hybrid leads | Give all application replicas the same database endpoint and signing key for their environment. Deploy behind HTTPS with Secure cookies enabled. In hybrid, use the database VM address reachable from the Pods and verify data survives Pod replacement. |

## Known limitations and AI-use declaration

The module is an educational local demo. Its seeded roles share the configured synthetic passphrase. There is no account management UI, sign-in rate limiting, or external alert delivery. Alerts are computed during failed sign-in handling and displayed on refresh. The dashboard shows up to five alerts per selected range and has no alert archive or acknowledgement workflow. The seven-day chart uses rolling 24-hour buckets. The local Docker preview and isolated tests establish local functionality. VM, Kubernetes, and hybrid integration and replica-replacement checks remain team work.

The module lead approved the Login Monitor plan and selected the final Midnight Gold design. Codex assisted with planning, implementation, UI refinement, local testing, screenshots, and this documentation. The test results report the executed checks. Module lead and shared application owner should review the shared interfaces together before merging.
