# TriSentra local validation and handoff

## Portable local quickstart

Run from the integrated source root. The app requires Python 3.11+, the Python packages in [requirements.txt](../../requirements.txt), and PostgreSQL 14+. Use `psql` or equivalent PostgreSQL administration tooling to provision the database. Docker is optional for local PostgreSQL. Choose a new disposable database name and separate setup and runtime roles for your machine.

1. Create a fresh environment with `python -m venv .venv`. Activate it with `. .venv/bin/activate` on Bash or `.\.venv\Scripts\Activate.ps1` on PowerShell. Run `python -m pip install -r requirements.txt`. You can also call the environment's Python executable directly.
2. Copy [`.env.example`](../../.env.example) to `.env`. Replace every placeholder with local values. Use a newly generated signing key of at least 32 characters and a synthetic demo passphrase of 12–128 characters. Use URL-encoded credentials in the PostgreSQL URI if they contain reserved characters. Generate the signing key privately and keep the resulting values out of source and screenshots. Set `TRISENTRA_SECURE_COOKIES=0` only for an HTTP loopback preview. Keep it enabled for HTTPS deployment.
3. Export the variables to the process environment. The app reads environment variables and does not require a dotenv loader. The examples below handle a trusted local file with unquoted `KEY=value` entries. Use the secret manager provided by the deployment for hosted environments.

```powershell
# PowerShell
Get-Content -LiteralPath .env | ForEach-Object {
    if ($_ -match '^([A-Z_][A-Z0-9_]*)=(.*)$') {
        [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process')
    }
}
```

```bash
# Bash
while IFS= read -r entry || [ -n "$entry" ]; do
  entry=${entry%$'\r'}
  if [[ $entry =~ ^[A-Z_][A-Z0-9_]*= ]]; then export "$entry"; fi
done < .env
```

### Database setup order and permissions

Use the same database and target schema for both modules. Confirm the setup and runtime role search paths resolve the same trusted schema. Substitute your own host, port, database, and role names below.

1. Have the PostgreSQL administrator create the disposable database and roles. The setup role needs schema usage and create permissions. If Quiz setup uses a different owner, grant it `REFERENCES (id)` on `demo_accounts`. Authenticate setup and runtime roles separately.
2. Set `DATABASE_URL` to the setup role's DSN for the initialization command and ensure `SECRET_KEY` and the synthetic `TRISENTRA_DEMO_PASSPHRASE` are exported. Run `python -m flask --app app init-login-monitor`. Add `--sample-events` only if the demonstration needs synthetic event history. The command applies [the Monitor schema](../../database/login_monitor.sql) and creates `demo-analyst` and `demo-learner`. Re-running it updates those synthetic accounts' password hashes.
3. With the setup role, apply [the Quiz schema](../../database/awareness_quiz.sql) and then [the fixed Quiz seed](../../database/awareness_quiz_seed.sql). For example, run the command below with your chosen database identifiers. `-W` prompts for the role password. The seed can be rerun to fill missing rows without replacing existing rows.

```text
psql -h YOUR_HOST -p YOUR_PORT -U YOUR_SETUP_ROLE -d YOUR_DATABASE -W -v ON_ERROR_STOP=1 -f database/awareness_quiz.sql -f database/awareness_quiz_seed.sql
```

4. Grant the runtime role database `CONNECT` and target-schema `USAGE`. As the relevant table/sequence owner, apply these grants after replacing `YOUR_RUNTIME_ROLE` with the selected role and resolving the identifiers in the application schema. The Monitor uses `SELECT FOR UPDATE` during sign-in, so it needs `UPDATE` on one account column. The example grants that permission on `alias`. Quiz writes are limited to the listed columns. Review inherited/default grants so the runtime role has no schema creation, table ownership, Quiz seed writes, or Quiz update/delete permissions.

```sql
GRANT SELECT ON demo_accounts, login_events, login_alerts TO YOUR_RUNTIME_ROLE;
GRANT INSERT ON login_events, login_alerts TO YOUR_RUNTIME_ROLE;
GRANT UPDATE (alias) ON demo_accounts TO YOUR_RUNTIME_ROLE;
GRANT SELECT ON quiz_questions, quiz_choices, quiz_attempts, quiz_attempt_answers TO YOUR_RUNTIME_ROLE;
GRANT INSERT (account_id, score, total) ON quiz_attempts TO YOUR_RUNTIME_ROLE;
GRANT INSERT (attempt_id, question_id, choice_id) ON quiz_attempt_answers TO YOUR_RUNTIME_ROLE;
GRANT USAGE ON SEQUENCE login_events_id_seq, quiz_attempts_id_seq TO YOUR_RUNTIME_ROLE;
```

5. Restore `DATABASE_URL` to the restricted runtime DSN before serving. Remove `TRISENTRA_DEMO_PASSPHRASE` from the server shell after setup. Supply it separately to the browser-test shell when needed. Run `python -m flask --app app run --host 127.0.0.1 --port 5057` (or choose another free port). Both seeded accounts can open Awareness Quiz through the sidebar. Quiz history belongs to the demo alias, so users sharing an alias share its attempts.

### Test requirements and commands

- The Login Monitor regression suite uses Python's `unittest` and a separate disposable PostgreSQL connection in `TRISENTRA_TEST_DATABASE_URL`. Its test role needs permission to create and drop its own temporary schemas. Run `python -B -m unittest discover -s tests/login_monitor -v`. Keep this role separate from the app runtime role.
- The browser test needs Node.js, the `playwright` Node package, and Google Chrome installed. These are test-only requirements. Use a Node version supported by the installed Playwright package. Install Playwright into an isolated Node workspace or test prefix and point `NODE_PATH` to that workspace's `node_modules` if the test script cannot resolve it. In the test shell, set `TRISENTRA_DEMO_PASSPHRASE` to the synthetic value used to seed the disposable preview and optionally set `TRISENTRA_TEST_BASE_URL` to its loopback URL. Run `node tests/phase_d_browser.cjs`. Screenshots are disabled by default. Set `TRISENTRA_BROWSER_ARTIFACT_DIR` to an untracked scratch directory such as `.artifacts/browser` to capture them.
- `tests/phase_d_local.py` is the historical Phase D integration harness. It targets the disposable database and roles named in that file and reads generated credentials from the local virtual environment. The portable quickstart and Browser/Monitor commands above do not require it. Run its Quiz suite only with its dedicated database and matching configuration. Never run it against a shared or production database.

## Local results

The table records historical Phase D results. The Phase F browser harness and portable quickstart still need a clean-install verification run.

| Check | Result |
| --- | --- |
| Malak's existing Login Monitor suite | Passed 7 of 7 with temporary schemas inside the dedicated test database. |
| Quiz database integration | Passed 4 of 4. Covered both roles, stale session, shared Sign out, invalid forms and CSRF, scoring, explanations, history, owner isolation, 303, refresh and repeat attempts, rollback, and runtime privilege denials. |
| Schema and seed | Passed. Repeated Quiz seed preserved five questions and twenty options. |
| Chrome Checker | Passed. Covered sidebar entry, empty/Weak/Fair/Strong, common and predictable values, keyboard Clear, back navigation, 360 px width, light/dark modes, and synthetic values absent from captured requests, cookies, and web storage. |
| Checker server-side privacy | Passed. All five synthetic Checker values were absent from the local server logs and all seven application tables. |
| Chrome Quiz | Passed. Captured Dashboard, Quiz, result and history after a real localhost submission. |
| Additional browser engines and screen-reader software | Not tested. |
| VM, application Docker image, Kubernetes, Hybrid | Not tested. Local Docker hosted PostgreSQL only. |

## Deployment handoff

Package `app/`, `database/`, and `requirements.txt` at the same directory level. Use the existing Flask factory and the deployment's WSGI server. Provision the Login Monitor schema/accounts once, then run the Quiz schema and seed as a setup role. Give the runtime role only the existing Monitor grants and the Quiz grants described in `database/awareness_quiz.sql`. Use a stable secret shared by replicas, HTTPS with secure cookies enabled, and a private PostgreSQL connection with authenticated encryption for Hybrid traffic. Run the same smoke checks for navigation, persistence, and role separation in each deployment before recording results.

VM, Docker application packaging, Kubernetes, and Hybrid integration belong to the team handoff. Those environments have no verification results in this contribution.

## Omnia contribution allowlist

Stage only the exact paths below after reviewing the teammate baseline and receiving authorization. The existing shared templates, theme, dependency file, Monitor code, schema, and regression tests come from the team baseline. Keep them available in the integrated checkout. Include only the approved Blueprint registration changes in the factory.

```text
.env.example
app/__init__.py
app/awareness_quiz/__init__.py
app/awareness_quiz/repository.py
app/awareness_quiz/routes.py
app/awareness_quiz/templates/awareness_quiz/history.html
app/awareness_quiz/templates/awareness_quiz/index.html
app/awareness_quiz/templates/awareness_quiz/result.html
app/password_checker/__init__.py
app/password_checker/routes.py
app/password_checker/static/checker.js
app/password_checker/templates/password_checker/index.html
app/static/omnia/learning.css
app/static/omnia/quiz-progress.js
database/awareness_quiz.sql
database/awareness_quiz_seed.sql
docs/omnia/README.md
tests/phase_d_browser.cjs
tests/phase_d_local.py
docs/evidence/omnia/phase-e/checker-final/strong-light.png
docs/evidence/omnia/phase-e/checker-final/strong-dark.png
docs/evidence/omnia/phase-e/quiz-light.png
docs/evidence/omnia/phase-e/results-dark.png
docs/evidence/omnia/phase-e/history-light.png
```

The five screenshots above show the Checker with masked synthetic input, the Quiz, a synthetic result, and synthetic attempt history. Keep the other local screenshots outside the submission unless individually approved. The root README and `.gitignore` are separate shared-file approval items.

### Exclusions

- Generated environments and dependencies, including `.venv/`, `venv/`, and `node_modules/`.
- Real `.env` and `.env.*` files other than the placeholder `.env.example`. Exclude signing keys, connection credentials, demo passphrases, cookies, and browser storage exports.
- All server logs, temporary files, test caches and bytecode, coverage output, `instance/`, `.artifacts/`, Playwright reports, traces and HAR files, and generated screenshots outside the allowlist.
- Database dumps, PostgreSQL data directories and Docker volumes, backups and the original ZIP, temporary design references, and the external EGM working directory.

### Clean-install verification pending approval

In a clean copy of the allowlisted contribution on top of the team baseline, follow this quickstart with a new environment, a unique disposable PostgreSQL database, fresh synthetic credentials, and a restricted runtime role. Verify that the Quiz seed is repeatable. Launch the integrated app, confirm navigation and both demo roles, then run the Monitor regression and browser harness. Run the Quiz integration suite in its dedicated test setup and verify the grant denials and rollback. Review the actual staged paths and check for secrets, local artifacts, and unrelated changes before any upload.
