# NetPulse Iteration Evidence Index

Command-output captures in this tree are browser-rendered records of the stated command output, not raw terminal screenshots. API and application screenshots are existing captures. No credentials or live database data should be added to screenshots.

## Iteration 1: Layered API

Status: Implemented and evidenced.

- Six original API routes: [01-six-swagger-device-endpoints.png](Iteration%20-%201/01-six-swagger-device-endpoints.png)
- Device registration: [02-device-registration-201.png](Iteration%20-%201/02-device-registration-201.png)
- Online-to-offline transition produces one alert after two updates: [03-two-offline-updates-one-alert.png](Iteration%20-%201/03-two-offline-updates-one-alert.png)
- Tests: [04-pytest-suite-passing.png](Iteration%20-%201/04-pytest-suite-passing.png)
- Layer responsibilities and modular-monolith explanation: [05-architecture-layer-responsibilities.png](Iteration%20-%201/05-architecture-layer-responsibilities.png), [README.md](../README.md#architecture-responsibilities)

## Iteration 2: Python Backend Fundamentals

Status: Implemented and evidenced.

- API endpoints and device creation: [01-docs-endpoints.png](Iteration%20-%202/01-docs-endpoints.png), [02-create-router.png](Iteration%20-%202/02-create-router.png)
- Sequential and concurrent probe demo: [03-sequential-vs-concurrent-probe-demo.png](Iteration%20-%202/03-sequential-vs-concurrent-probe-demo.png)
- Device list, alerts, simulated probe, and summary: [04-swagger-devices.png](Iteration%20-%202/04-swagger-devices.png), [05-swagger-alert.png](Iteration%20-%202/05-swagger-alert.png), [06-swagger-probe.png](Iteration%20-%202/06-swagger-probe.png), [08-swagger-device-summary.png](Iteration%20-%202/08-swagger-device-summary.png)
- Test suite: [07-pytest-suite-passed.png](Iteration%20-%202/07-pytest-suite-passed.png)

## Iteration 3: SQLite and Runtime

Status: Implemented and evidenced.

- Routes, persisted devices, summary, one alert, restart persistence: [01-docs-endpoints.png](Iteration%20-%203/01-docs-endpoints.png), [02-persisted-devices.png](Iteration%20-%203/02-persisted-devices.png), [03-device-summary.png](Iteration%20-%203/03-device-summary.png), [04-offline-alert.png](Iteration%20-%203/04-offline-alert.png), [05-devices-after-restart.png](Iteration%20-%203/05-devices-after-restart.png)
- Historical milestone test result and ASGI note: [06-pytest.png](Iteration%20-%203/06-pytest.png), [08-readme-asgi.png](Iteration%20-%203/08-readme-asgi.png)
- CRUD demonstration in a temporary SQLite database: [09-sqlite-crud-demo-create-read-update-delete.png](Iteration%20-%203/09-sqlite-crud-demo-create-read-update-delete.png)
- Atomic status-plus-alert rollback test: [10-atomic-status-alert-rollback-test.png](Iteration%20-%203/10-atomic-status-alert-rollback-test.png)

## Iteration 4: Structured Logging and Tracing

Status: Implemented and evidenced.

- Endpoints, request ID, correlated JSON events, alert idempotency, redaction, tests: [01-docs-endpoints.png](Iteration%20-%204/01-docs-endpoints.png), [02-request-id-response.png](Iteration%20-%204/02-request-id-response.png), [03-patch-json-events.png](Iteration%20-%204/03-patch-json-events.png), [04-offline-alert-no-duplicate.png](Iteration%20-%204/04-offline-alert-no-duplicate.png), [05-masked-fake-token-test.png](Iteration%20-%204/05-masked-fake-token-test.png), [06-pytest.png](Iteration%20-%204/06-pytest.png)

## Iteration 5: Seeded React Dashboard

Status: Implemented and evidenced.

- Tests, idempotent seed runs, list/filter API, populated dashboard, production build: [01-pytest-suite-passing.png](Iteration%20-%205/01-pytest-suite-passing.png), [02-seed-run-first-15-inserted.png](Iteration%20-%205/02-seed-run-first-15-inserted.png), [03-seed-run-second-15-skipped.png](Iteration%20-%205/03-seed-run-second-15-skipped.png), [04-swagger-get-devices.png](Iteration%20-%205/04-swagger-get-devices.png), [05-swagger-get-devices-filter-router.png](Iteration%20-%205/05-swagger-get-devices-filter-router.png), [06-react-dashboard-seeded.png](Iteration%20-%205/06-react-dashboard-seeded.png), [07-npm-build-success.png](Iteration%20-%205/07-npm-build-success.png)

## Iteration 6: Registration and Filters

Status: Implemented and evidenced.

- Backend tests, registration API/form/result, search by name and IP, status/type filters, clear filters, dashboard, production build: [01-backend-pytest-passing.png](Iteration%20-%206/01-backend-pytest-passing.png), [02-swagger-registration-201.png](Iteration%20-%206/02-swagger-registration-201.png), [03-react-add-device-form.png](Iteration%20-%206/03-react-add-device-form.png), [04-react-registration-inventory.png](Iteration%20-%206/04-react-registration-inventory.png), [05-search-name-cisco.png](Iteration%20-%206/05-search-name-cisco.png), [06-search-ip-address.png](Iteration%20-%206/06-search-ip-address.png), [07-filter-status-offline.png](Iteration%20-%206/07-filter-status-offline.png), [08-filter-type-server.png](Iteration%20-%206/08-filter-type-server.png), [09-clear-filters-restored.png](Iteration%20-%206/09-clear-filters-restored.png), [10-npm-build-success.png](Iteration%20-%206/10-npm-build-success.png), [11-final-dashboard-full-inventory.png](Iteration%20-%206/11-final-dashboard-full-inventory.png)

## Iteration 7: Advanced SQLite Analytics

Status: Analytics, visualizations, idempotent alert demonstration, and query-plan inspection are implemented and evidenced. Release artifacts are the `netpulse-handson07-verified` tag and the root `NetPulse_HandsOn07_Source.zip`, built from that tag.

- Analytics API, dashboard, tests, build, seed idempotency, and query plan: [01-HandsOn07-Swagger-Analytics-200-Response.png](Iteration%20-%207/01-HandsOn07-Swagger-Analytics-200-Response.png), [02-HandsOn07-Dashboard-Distribution-Repeated-Latest-Alerts.png](Iteration%20-%207/02-HandsOn07-Dashboard-Distribution-Repeated-Latest-Alerts.png), [03-HandsOn07-Pytest-108-Passed.png](Iteration%20-%207/03-HandsOn07-Pytest-108-Passed.png), [04-HandsOn07-Npm-Production-Build-Passed.png](Iteration%20-%207/04-HandsOn07-Npm-Production-Build-Passed.png), [05-HandsOn07-Alert-Seed-Idempotency.png](Iteration%20-%207/05-HandsOn07-Alert-Seed-Idempotency.png), [06-Dashboard-Device-Analytics.png](Iteration%20-%207/06-Dashboard-Device-Analytics.png), [07-Swagger-GET-analytics-devices.png](Iteration%20-%207/07-Swagger-GET-analytics-devices.png), [08-sqlite-query-plan-covering-index.png](Iteration%20-%207/08-sqlite-query-plan-covering-index.png)
- `netpulse-before-run.db` is a private database backup, not a screenshot; retain it unless the owner explicitly requests removal.
- Release archive: [NetPulse_HandsOn07_Source.zip](../NetPulse_HandsOn07_Source.zip). Its `ARCHIVE_INFO.txt` records the source commit; the archive excludes local databases, credentials, environments, and other iteration folders.

## Iteration 8: Independent Django App

Status: Implemented and evidenced. Django checks pass and `devices.0001_initial` is applied in the local database.

- Admin CRUD, dynamic dashboard, inventory/search/filter, Add Device, both seed runs, tests, applied migration: [01-django-admin-device-crud.png](Iteration%20-%208/01-django-admin-device-crud.png), [02-django-dashboard-15-11-4-5.png](Iteration%20-%208/02-django-dashboard-15-11-4-5.png), [03-django-inventory-search-monitoring.png](Iteration%20-%208/03-django-inventory-search-monitoring.png), [04-django-inventory-filter-offline.png](Iteration%20-%208/04-django-inventory-filter-offline.png), [05-django-inventory-filter-router.png](Iteration%20-%208/05-django-inventory-filter-router.png), [06-django-admin-add-device-form.png](Iteration%20-%208/06-django-admin-add-device-form.png), [07-django-seed-first-run.png](Iteration%20-%208/07-django-seed-first-run.png), [08-django-seed-second-run.png](Iteration%20-%208/08-django-seed-second-run.png), [09-django-test-results.png](Iteration%20-%208/09-django-test-results.png), [10-django-migrations-applied.png](Iteration%20-%208/10-django-migrations-applied.png)

## Iteration 9: Secure Coding

Status: Implemented and evidenced; current full backend test screenshot updated to 108 passed.

- Login/admin/viewer, 401/403, user seeding, tests, frontend build: [01-login-screen.png](Iteration%20-%209/01-login-screen.png), [02-admin-dashboard.png](Iteration%20-%209/02-admin-dashboard.png), [03-viewer-read-only-dashboard.png](Iteration%20-%209/03-viewer-read-only-dashboard.png), [04-unauthenticated-401-response.png](Iteration%20-%209/04-unauthenticated-401-response.png), [05-viewer-write-403-response.png](Iteration%20-%209/05-viewer-write-403-response.png), [06-user-seed-idempotency-and-roles.png](Iteration%20-%209/06-user-seed-idempotency-and-roles.png), [07-pytest-passed.png](Iteration%20-%209/07-pytest-passed.png), [08-frontend-build-passed.png](Iteration%20-%209/08-frontend-build-passed.png)

## Validation Summary

- Backend: 108 tests passed.
- Django: 13 tests passed; `manage.py check` and `makemigrations --check --dry-run` passed; `devices.0001_initial` is applied.
- Frontend: 8 API-client tests, production build, and lint passed.
- Query plan: SQLite uses `ix_alerts_device_latest` as a covering index; no extra index is warranted.
- Worktree release: tag and archive are generated from the reviewed release commit; do not include local database files or credentials.
