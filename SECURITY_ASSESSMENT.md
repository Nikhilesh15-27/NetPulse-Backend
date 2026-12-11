# NetPulse FastAPI + React Security Assessment

## Scope and method

This source-based assessment covers the FastAPI application under `app/`, React client under `frontend/src/`, SQLite/SQLAlchemy persistence, and automated tests. It is not a penetration test or deployment audit. The frontend now integrates the existing login/profile routes; production reverse-proxy, TLS, infrastructure, and secret-manager settings remain deployment responsibilities.

Classifications:

- **Confirmed issue**: directly observed security gap that remains to be addressed.
- **Already protected**: the reviewed path has a concrete control in current code.
- **Requires review**: evidence is insufficient to claim a vulnerability or deployment context determines the policy.

## Findings

| Area | Classification | Evidence and scope |
| --- | --- | --- |
| Authentication | **Already protected** | `POST /auth/login` verifies Argon2 hashes and issues 30-minute HS256 JWTs. Protected routes require a bearer token with signature and `sub`, `iat`, and `exp` claims. Invalid credentials/tokens use a generic `401` and `WWW-Authenticate: Bearer`. Two active local demo accounts were seeded and both real login/profile flows passed. |
| Authorization | **Already protected** | Device/alert/analytics reads and probe require an active database user. Only `admin` can create devices or change status; viewers receive `403`. The active flag and current role are fetched from the database for every request. There is no self-service registration or user-management endpoint. |
| Validation | **Already protected** | Pydantic validates request bodies and enum values; device search is capped at 100 characters; device identifiers and pagination have bounds. Validation errors omit submitted input values, including passwords. Additional application-specific limits should be selected if deployment requires stricter body/query limits. |
| SQL queries | **Already protected** | Repository operations, auth lookup and seed lookup use SQLAlchemy expressions and bound parameters rather than interpolated user SQL. A focused test observes placeholders in the login SQL and verifies SQL-like username text is not interpolated and cannot authenticate. Repository search patterns are bound values, not SQL fragments. Continue to review future raw SQL and query complexity. |
| XSS | **Already protected** | The React UI renders usernames, device values, alerts and safe errors through JSX text interpolation. No unsafe raw HTML sink is used. The client does not display raw backend error payloads. |
| Error handling | **Already protected** | Authentication failures return generic details; validation errors strip input values; device conflicts/missing records use generic `409`/`404` responses. Unexpected errors are logged with a sanitized stack-frame list rather than exception messages. |
| Secrets | **Already protected** | The JWT signing key is loaded from the environment or generated randomly locally. After the learner delegated setup, distinct strong random demo passwords were written only to ignored `.env`, mode `0600`; `.env.example` contains placeholders. Actual local key/password/hash values were checked against Git-visible files with no matches; `.env` is ignored and not tracked. Production secret storage/rotation/backups require deployment review. |
| Logging | **Already protected** | Structured logging recursively redacts `password`, token, authorization, secret, and password-hash fields. Request completion logs use route templates and omit query strings. Login logs user ID and outcome only, not submitted credentials. |
| CORS | **Already protected** | CORS is limited by default to `http://localhost:5173` and `http://127.0.0.1:5173`, with only required methods and headers and no credentialed cross-origin requests. Deployments must configure their exact trusted browser origins. CORS is not an authorization control. |
| Frontend authentication integration | **Already protected** | AuthProvider posts login, then retrieves the profile through the actual `/api` proxy prefix before mounting the dashboard. The session-scoped client attaches tokens only to that configured backend prefix, rejects external/traversal targets, does not send cookies, and rejects redirects. |
| Browser session storage and cleanup | **Already protected** | Token and profile exist in memory only; no application auth data is persisted to browser storage. Passwords are cleared from the form after an attempt. Logout and protected-route `401` abort all session requests and unmount dashboard state; aborted/late responses are ignored. A `403` displays a permission error without ending the session. |
| Role-specific UI | **Already protected** | Username, role and logout are visible. Only an admin profile renders registration/status-change controls. FastAPI remains the security boundary and checks current active state and role even if UI state becomes stale. |
| Authenticated browser verification | **Already protected (tested scope)** | Actual admin/viewer browser logins, safe profiles, role controls, inventory/analytics, search/filter, refresh, logout, reload, mobile layout and delayed-response cleanup passed. A real expired-token `401` returned to login. Browser-injected `403`/`422`/network failures exercised safe error rendering; real viewer POST/PATCH also returned `403`. Live admin writes were not submitted against learner records; isolated route tests cover them. |
| Demo seeding | **Already protected** | The script reads local `.env` without interpolation, rejects missing/placeholder/short/identical passwords, hashes with the existing Argon2 helper and commits missing accounts transactionally. Reruns skip all existing account fields. Tests cover idempotency, unrelated users and data, validation-before-insert, and rollback without printing hashes/bound parameters. |
| User lifecycle | **Requires review** | No public registration, password-reset, user-management, per-token revocation, or refresh-token flow is implemented. Current user active/role changes take effect on the next request; inactive/deleted-account rejection is tested in isolated databases. Logout is local cleanup, not server-side JWT revocation. A copied token remains valid until expiry unless its user is deactivated/deleted. |
| Probe behavior | **Already protected** | The probe endpoint first reads the requested device and then returns deterministic simulated output; it performs no real network connection and no database mutation. |
| HTTP security headers | **Already protected** | Responses include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin`. TLS and any additional production headers remain deployment concerns. |

## Data preservation

Startup continues to use `Base.metadata.create_all()` followed by the existing legacy device-ID migration. The seed script adds only missing user accounts. Actual first run: **inserted=2, skipped=0**; second run: **inserted=0, skipped=2**. The resulting users are active `admin`/`admin` and `viewer`/`viewer`. Before/after fingerprints of every original device and alert row match, not only their counts: **19 devices**, **5 alerts**, **2 users**. Admin write tests use isolated databases. The FastAPI database is `netpulse.db`; the separate Django project and `db.sqlite3` are out of scope.

## Verification

- Backend baseline before authentication changes: **70 passed**.
- Authentication-specific cases are included in the full suite and use isolated temporary SQLite fixtures.
- Full backend test suite: **108 passed** (`python -m pytest -q`).
- Frontend API-client tests: **8 passed** (`cd frontend && npm test`, Node 24). Includes backend-only token attachment, no cookies/redirects, safe network/status errors, `401` callback versus `403`/`422`, and aborted/late-response handling.
- Frontend TypeScript check and production build: **passed** (`cd frontend && npm run build`).
- Configured frontend ESLint check: **passed** (`cd frontend && npm run lint`); the existing ESLint configuration covers JS/JSX, while TypeScript is checked by the build.
- Actual browser verified both seeded accounts, correct role controls, logout, reload, search/status/type filters, data refresh, desktop/390px layout, expiry and late-response cleanup. Initial resource inspection found no protected API requests/dashboard before login and confirmed login -> profile -> dashboard ordering. Browser storage contained no application tokens/profiles. Earlier login-label/show-hide/generic-invalid-login checks also passed.
- Real API checks: safe profiles for both roles; missing/invalid/expired/tampered tokens return `401`; viewer POST/PATCH returns `403`; simulated probe does not mutate data.
- Eleven screenshots are stored in [Evidence/Iteration/Iteration - 8/security](./Evidence/Iteration/Iteration%20-%208/security/). Password fields were empty or absent during captures; token/hash output was never displayed.
- Live preflight requests for `http://localhost:5173` and `http://127.0.0.1:5173` both returned `200` with the exact allowed origin and required headers.
- A read-only final check found **19 devices**, **5 alerts**, and **2 users**; original device/alert fingerprints are unchanged.

## Limitations and pending checks

- Local development uses HTTP on loopback, not HTTPS. Ports are backend **8001** and frontend **5173**; Vite's `/api` proxy targets port 8001.
- No MFA, refresh-token flow, per-token revocation/denylist, password reset or production login rate limiting is implemented. These are explicit deployment limitations, not claims that the scoped controls provide production-grade protection.
- Live admin creation/status-change submissions were intentionally not performed against persistent learner records. They passed in isolated databases; the live registration dialog and write-control visibility were verified without submission.
- Full cross-browser, assistive-technology, deployment TLS, infrastructure and production secret-lifecycle testing remains pending. Automated browser checks used local headless Chrome and read credentials inside the local process only; no trace/HAR or credential-bearing screenshots were saved.

## Hands-on 7 evidence and release packaging

- A fresh private SQLite backup was created using SQLite's backup API and passed integrity checking. It includes user hashes and is kept under ignored `backups/`, not in the source ZIP.
- Both actual demo-alert seed reruns returned `inserted=0, skipped=3`; all device/alert/user row snapshots remained identical. Cleanup was documented but not executed against learner data.
- Swagger was authenticated inside a local browser process. The screenshot captures the real HTTP 200 analytics response only, excluding the token-bearing generated curl command. Dashboard captures show distribution, the repeated-alert device and latest alerts without credentials.
- New Hands-on 7 screenshots include the latest complete pytest result (108 passed), production build, seed verification, and the isolated SQLite query plan. Command-output captures are explicitly identified as browser-rendered recorded output, not terminal screenshots.
- The source packager reads a specific committed revision and excludes local credentials, all database files (including the old tracked evidence backup), environments, caches, installed dependencies and build output. The archive records its source commit. The historical repository contains tracked environment/cache files; this submission does not remove that history, include those files in the ZIP or claim the entire Git history has been audited.
