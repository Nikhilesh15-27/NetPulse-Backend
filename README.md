# NetPulse FastAPI + React

NetPulse is a network-device monitoring capstone with a FastAPI backend, an authenticated React/Vite dashboard, and SQLite persistence. Login uses bearer JWT authentication and database-backed `admin`/`viewer` authorization. This is the Hands-on 7 FastAPI + React workspace; the Django capstone files and `db.sqlite3` are separate and are not used by this API.

## Project structure

```text
app/
  main.py                 FastAPI app, lifecycle, middleware, error handlers
  auth.py                 Current-user and administrator dependencies
  config.py               Environment settings and local JWT key creation
  security.py             Argon2 password and JWT helpers
  routes/                 Auth, device, alert, analytics, and health endpoints
  services/               Device workflows and simulated probe
  repositories/           Repository protocol and implementations
  db/
    database.py           SQLAlchemy Base, SQLite engine, session dependency
    models.py             DeviceRow, AlertRow, and UserRow
    migrations.py         Legacy device-ID migration
  models.py               Device/alert API models
  schemas.py              LoginRequest, UserResponse, TokenResponse
frontend/
  src/
    App.tsx               Protected inventory, alerts, analytics and admin controls
    api/client.ts         Centralized session-scoped API client
    auth/                 AuthProvider, LoginPage, auth types and login styling
    main.jsx              React entry point with AuthProvider
  tests/                  API client regression tests (Node built-in test runner)
  vite.config.js          Development /api proxy to port 8001
scripts/seed_users.py     Add missing local demo admin/viewer accounts safely
tests/                    Isolated backend pytest suite
netpulse.db               FastAPI SQLite database (created at runtime)
```

## Architecture responsibilities

NetPulse is deployed as one modular monolith. Device routers translate HTTP requests and responses; `DeviceService` owns business rules such as unique registration and the online-to-offline alert transition; repositories isolate storage behind `DeviceRepository`; and `app/events.py` records the alert through that repository. FastAPI wiring supplies one request-scoped SQLAlchemy repository, while `InMemoryDeviceRepository` remains available for isolated service tests. The Django application is an independent capstone workspace within this repository, not a second backend for the React dashboard.

## Setup

Use the existing root virtual environment and single root `requirements.txt`; do not create a second environment or requirements file.

Windows PowerShell:

```powershell
py --version
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If `.venv` is not present, create it once with `py -m venv .venv` before activation. macOS/Linux activation is `source .venv/bin/activate`.

Install frontend dependencies once:

```powershell
cd frontend
npm ci
```

Use Node.js 22.18+ or 24 for the frontend tests, which use Node's native TypeScript support without an additional test dependency.

## Configuration and local run

The backend reads root `.env` via `python-dotenv`. `.env` is ignored by Git. A cryptographically random local `JWT_SECRET_KEY` is created and persisted with owner-only permissions on first configuration import if no secret is configured. There is no hardcoded signing-key fallback. `.env.example` contains placeholders, not credentials. Keep production secrets in the deployment secret manager; do not commit `.env`.

Settings:

| Variable | Default | Description |
| --- | --- | --- |
| `JWT_SECRET_KEY` | Generated locally if absent | Signing key; at least 32 characters |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Positive access-token lifetime |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated explicit browser origins |

Run the API from the repository root:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

The API listens at `http://127.0.0.1:8001`; local OpenAPI docs are at `http://127.0.0.1:8001/docs`. In another terminal, run `cd frontend` and `npm run dev -- --host 127.0.0.1 --port 5173 --strictPort`, then open `http://127.0.0.1:5173`. Vite proxies `/api/...` to FastAPI on port 8001 and strips the `/api` prefix: browser login uses `/api/auth/login` and profile retrieval uses `/api/auth/me`. The central client only accepts paths under this same-origin backend prefix; redirects and cookie credentials are disabled. A production web server must provide the equivalent `/api` reverse proxy; the development proxy is not bundled into the production build.

## Local demo accounts and safe seeding

The local database now contains two active demo accounts: **admin** (role `admin`) and **viewer** (role `viewer`). Because the learner delegated setup, two different strong random passwords were generated directly into the ignored root `.env`; they were never displayed in chat, logs, or screenshots. To log in, open `.env` locally in VS Code and use the corresponding value. Do not paste it into chat or commit it.

For a new local database, set `DEMO_ADMIN_PASSWORD` and `DEMO_VIEWER_PASSWORD` locally in `.env`, using the variable names in `.env.example`. The seed script reads that file literally (without variable interpolation), requires different non-placeholder passwords of 12 to 1024 characters, and stores only Argon2 hashes in the database. Example-file placeholders are rejected. Do not use shared demo accounts in production.

Run from the repository root using the existing virtual environment:

```powershell
python -m scripts.seed_users
python -m scripts.seed_users
```

Direct invocation (`python scripts/seed_users.py`) is also supported. Actual first and second run output on the existing database:

```text
User seed complete: inserted=2, skipped=0
User seed complete: inserted=0, skipped=2
```

Seeding adds missing usernames only. It never resets an existing account's hash, role, active state or creation time, never removes unrelated users, and never changes devices or alerts. Editing a password in `.env` and rerunning the seed **does not reset** an existing user's password. Use a trusted administrative process for password changes; no password-reset or user-management endpoint is implemented. Validation failures produce a safe error before inserts, and database failures roll back without printing bound parameters or hashes.

## Authentication and route access

Login with `POST /auth/login` and JSON containing `username` and `password`. A successful response contains a short-lived bearer `access_token`. The client sets the `Authorization` header to the `Bearer` scheme followed by the access token for protected requests. `GET /auth/me` returns the current active account's ID, username, role, active state, and creation time; password hashes are never part of API responses.

| Method | Path | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/health` | Public | Health check |
| `GET` | `/docs`, `/openapi.json` | Public (local docs) | Interactive API documentation |
| `POST` | `/auth/login` | Public | Authenticate and issue a JWT |
| `GET` | `/auth/me` | Authenticated | Read safe current-user profile |
| `GET` | `/devices` | Admin or viewer | List devices; supports `status`, `device_type`, `search` (up to 100 chars), `limit`, `offset` |
| `GET` | `/devices/summary` | Admin or viewer | Device totals and status/type counts |
| `GET` | `/devices/{device_id}` | Admin or viewer | Retrieve a device |
| `GET` | `/devices/{device_id}/probe` | Admin or viewer | Deterministic simulated probe; no real network connection or database write |
| `POST` | `/devices` | Admin only | Register a device |
| `PATCH` | `/devices/{device_id}/status` | Admin only | Update status; an Online-to-Offline transition creates an alert |
| `GET` | `/alerts` | Admin or viewer | List saved alerts |
| `GET` | `/analytics/devices` | Admin or viewer | Device and alert analytics |

Invalid/missing bearer credentials receive a generic `401` with `WWW-Authenticate: Bearer`; insufficient role receives `403`. User activity and role are checked against the database on each request, so deactivation, deletion, or role changes take effect for existing tokens. Device types are `router`, `switch`, or `server`; status is `online` or `offline`. New device IDs are assigned sequentially starting at `RTR-201`.

The API configures CORS for the two local Vite origins by default, allows only required methods/headers, and does not allow credentials. Set `CORS_ORIGINS` to the exact browser origins used by a deployment; CORS is not an authorization control. Responses include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin`.

## Frontend authentication workflow

1. Opening the frontend shows the responsive navy/blue/cyan login page with accessible labels, password show/hide, a disabled/loading submit state, and generic sign-in errors.
2. `AuthProvider` posts login credentials, then fetches the profile using the returned token. The dashboard mounts and starts protected inventory/analytics requests only after both requests succeed.
3. The JWT and profile live in memory only. Neither credentials nor tokens are written to local storage, session storage, cookies, or frontend environment variables. The password field is cleared after each attempt. Reloading or closing the page ends the local session.
4. The dashboard displays username, role, and logout. Both roles retain inventory, alerts/analytics, search and status/type filters. Admins see Add Device and per-device status-change controls; viewers do not. Status changes refresh inventory and analytics, including alerts. UI visibility is not authorization: FastAPI checks the current database role on every request.
5. Logout aborts the session's in-flight requests and unmounts the dashboard, clearing its inventory, alerts, filters, form state and profile. Late responses are ignored. A protected-route `401` does the same and returns to login with a session-ended notice; a `403` shows a permission error without logging out. Validation (`422`) and network failures show safe messages instead of raw backend details.

The existing probe remains a read-only simulated `GET`: it does not change device status, create alerts, or contact real devices. No probe write action or new network capability was added to the frontend.

Both local demo accounts have been verified through actual API login/profile requests and browser login. Unauthenticated, expired and tampered credentials are rejected. Viewer write requests are rejected even when sent directly to the backend rather than through visible controls.

## SQLite persistence

The FastAPI application uses `sqlite:///./netpulse.db`. At startup, `Base.metadata.create_all()` adds missing mapped tables and the existing legacy device-ID migration runs. It does not replace existing `devices` or `alerts` tables. `UserRow` adds unique indexed usernames, Argon2 hash storage, a database-constrained `admin`/`viewer` role, an active flag, and UTC creation time. Only the two requested demo users were added. Before/after fingerprints of every original device and alert row match: **19 devices**, **5 alerts**, **2 users**.

The latest-alert lookup is backed by `ix_alerts_device_latest` on `(device_id, timestamp DESC, id DESC)`. The isolated analytics test runs SQLite `EXPLAIN QUERY PLAN` for that lookup and verifies SQLite uses the index as a covering index (`SEARCH alerts USING COVERING INDEX ix_alerts_device_latest (device_id=?)`), so no additional index is justified. Run that check with `python -m pytest tests/test_analytics.py::test_sqlite_latest_alert_query_uses_covering_index -q`.

To demonstrate database CRUD without touching `netpulse.db`, run `python -m examples.sqlite_crud_demo` from the project root. The script creates a temporary SQLite database, creates and reads a sample device, updates its status, then calls `Session.delete()` and confirms zero devices remain. The temporary database is removed when the script exits.

## Tests and frontend build

Run backend tests from the repository root:

```powershell
python -m pytest -q
```

Run the frontend API-client tests, type-check/build and configured linter from `frontend/`:

```powershell
npm test
npm run build
npm run lint
```

The backend suite uses isolated temporary SQLite databases, including admin registration and status-update tests. The current backend suite is **108 passed**. Added tests cover seed roles/Argon2, first/second run counts, existing-account preservation, missing/short/placeholder settings, safe CLI output, atomic status-and-alert rollback, bound SQL parameters, and login log/validation redaction. Existing tests cover expired/tampered tokens, inactive/deleted users, viewer restrictions, headers and both CORS origins.

Frontend API-client tests are **8 passed**, covering token scoping, safe errors, `401` versus `403`/`422`, and session/caller cancellation including late responses. The TypeScript check, production build and configured ESLint check pass. Browser automation used Playwright with the installed Chrome in the existing virtual environment; it is verification tooling, not an application runtime dependency.

Actual browser verification covered admin/viewer login and profiles, inventory/analytics rendering, admin-only controls and blank registration dialog, viewer control exclusion, search/status/type filters, data refresh, logout, reload ending the memory session, desktop and 390px layouts, no initial protected requests, and no auth browser storage. A request using a genuinely expired signed token returned `401` and cleared the dashboard. A delayed response arriving after logout did not restore dashboard data. Injected `403`, `422` and network failures verified safe UI messages; `403` preserved the session. Real viewer POST/PATCH requests independently returned `403`. Live preflights allowed both configured local origins.

Eleven actual, credential-free screenshots are in [Evidence/Iteration - 8/security](./Evidence/Iteration%20-%208/security/): login, admin dashboard/registration dialog/offline filter, logout, viewer dashboard/server filter/mobile, reload, permission error, and expired session. No screenshots were taken with passwords filled or token/hash output visible.

Pending checks: live admin write submissions were intentionally not performed against learner records; they passed through the real routes in isolated databases instead. Full assistive-technology and cross-browser testing is still pending.

## Local-development limitations

This is a local HTTP demonstration, not production authentication infrastructure. It has no MFA, refresh-token flow, per-token revocation/denylist, password-reset flow, or production login rate limiting. Logout clears local memory but does not revoke a copied JWT; active-account checks and token expiry still apply. Reload intentionally signs out. Production requires HTTPS, appropriate secret management/rotation, rate limiting, and deployment-specific hardening. See [SECURITY_ASSESSMENT.md](./SECURITY_ASSESSMENT.md) for evidence and remaining scope.

## Hands-on 7 submission evidence

The current secured FastAPI/React implementation is used for these captures (not the separate Django project). Screenshots are in [Evidence/Iteration - 7](./Evidence/Iteration%20-%207/):

| Screenshot | Actual evidence |
| --- | --- |
| `01-HandsOn07-Swagger-Analytics-200-Response.png` | Swagger Execute returned HTTP 200 from `GET /analytics/devices`; the complete JSON response and headers are visible. Token-bearing curl output is deliberately outside the capture. |
| `02-HandsOn07-Dashboard-Distribution-Repeated-Latest-Alerts.png` | Device distribution, repeated-alert device `RTR-202`, and latest alerts from the real dashboard. |
| `03-HandsOn07-Pytest-108-Passed.png` | Recorded complete pytest output: 108 passed. |
| `04-HandsOn07-Npm-Production-Build-Passed.png` | Actual successful TypeScript/Vite production build output. |
| `05-HandsOn07-Alert-Seed-Idempotency.png` | Both alert-seed reruns skipped all 3 existing demo alerts; total alerts stayed at 5 and all original rows were unchanged. |
| `08-sqlite-query-plan-covering-index.png` | Recorded in-memory SQLite query plan confirms the existing latest-alert index is used. |

Command-output screenshots are browser-rendered records of observed command output and are labeled as such, rather than screenshots of a terminal. The dashboard and Swagger screenshots are captures of the working pages. Exact duplicate Iteration 3 screenshots and the invalid chat-panel capture were removed; unique milestone evidence remains.

### Backup and restore

A fresh consistent SQLite backup was created at `backups/netpulse-hands-on07-before-evidence.sqlite3`. Integrity check returned `ok`; it contains 19 devices, 5 alerts and 2 users. The backup directory is ignored and excluded from the source ZIP. **Backups contain password hashes and must remain private**; the older historical database under the evidence folder is also excluded from packaging.

Before any destructive cleanup, take another uniquely named backup using Python's SQLite backup API. From the repository root, with the existing virtual environment active:

```powershell
python -c "import sqlite3; from pathlib import Path; p=Path('backups'); p.mkdir(exist_ok=True); dst=p/'netpulse-before-cleanup.sqlite3'; assert not dst.exists(), 'Choose a new backup name'; src=sqlite3.connect('file:netpulse.db?mode=ro', uri=True); out=sqlite3.connect(dst); src.backup(out); print(out.execute('PRAGMA integrity_check').fetchone()[0]); out.close(); src.close()"
```

The SQLite backup API makes a consistent snapshot even when the local backend is running; do not copy an actively written database file directly. Restrict local access to backups.

For restore, stop every backend/process using `netpulse.db`, preserve the current database in a separate backup, and use the backup API to restore the chosen snapshot into `netpulse.db`. This replaces its contents, including users, with that snapshot. Never restore over a running application. Restart the backend and verify counts/login afterward.

### Demo-alert seeding and optional cleanup

```powershell
python -m scripts.demo_alerts seed
python -m scripts.demo_alerts seed
```

Actual result on the current database for **both** runs:

```text
Demo alert seed complete: inserted=0, skipped=3, inserted_ids=[], skipped_ids=[3, 4, 5]
```

The three marked Hands-on 7 alerts already existed; no fresh insertion is claimed. Before/after snapshots of all device, alert and user rows matched exactly. An isolated test additionally verifies a fresh insert of 3 demo alerts, rerun with no duplicates, and cleanup preserving non-demo alerts.

Cleanup is optional and **has not been run on learner data**. After taking a backup, the following removes only the three exact messages defined by `DEMO_ALERTS` in `scripts/demo_alerts.py`:

```powershell
python -m scripts.demo_alerts cleanup
```

It does not delete devices, users, or other alert messages. On the currently verified dataset, cleanup would remove 3 demo alerts, leaving the 2 original non-demo alerts. Use the seed command to recreate the demo evidence later; IDs/timestamps may differ. Do not delete the whole database or run broad SQL deletes for cleanup.

### Commit, tag and source ZIP

The submission tag is `netpulse-handson07-verified`. Create it from the reviewed Hands-on 7 release commit, then inspect it with:

```powershell
git log -1 --oneline netpulse-handson07-verified
git show --no-patch netpulse-handson07-verified
```

Generate the root `NetPulse_HandsOn07_Source.zip` from that committed revision, not arbitrary working-tree files. The packager verifies the archive and refuses to overwrite an existing ZIP:

```powershell
python -m scripts.package_source --ref netpulse-handson07-verified
```

The packager refuses to overwrite an existing ZIP. It includes committed FastAPI source, examples, React source/manifests, tests, scripts, setup/security documentation and Hands-on 7 PNG evidence. `ARCHIVE_INFO.txt` records the exact source commit. It excludes `.env`, databases/backups, `.git`, `.venv`, bytecode, `node_modules`, build output, other iterations and the independent Django application. Install dependencies and provision local demo credentials after extraction; no passwords or live learner records are distributed in the ZIP. Existing legacy tracked environment/cache files are not included in the submission commit or ZIP.

## Iteration 8 and 9 evidence

- [Iteration 8](./Evidence/Iteration%20-%208/) contains the Django admin and dashboard, search and filter, Add Device form, seed command, and test-result screenshots. The separate `security/` folder contains earlier authentication workflow captures.
- [Iteration 9](./Evidence/Iteration%20-%209/) contains the login screen, admin and read-only viewer dashboards, 401 and 403 responses, user seed idempotency and roles, passing pytest, and frontend build screenshots. The authorization and seed checks used an isolated temporary database; the pytest and build captures were reused from Iteration 7. No passwords, tokens, or hashes are shown.
