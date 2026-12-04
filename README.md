# NetPulse

## Independent Django capstone

The root-level Django project is a standalone device inventory/admin implementation. It does not integrate with the FastAPI application described below and uses its own `db.sqlite3`.

### Setup

Use Python 3.12 or newer. Check the interpreter, create `.venv` only if it does not already exist, then activate it and install the single root requirements file:

```powershell
py --version
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Skip `py -m venv .venv` when the environment already exists.

In Windows PowerShell, if script activation is blocked for the current terminal, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and activate again. On macOS/Linux, activate with `source .venv/bin/activate`.

Check the installed Django version and project configuration:

```powershell
python --version
python -m django --version
python manage.py check
```

### Django ORM

Use the ORM through Django's shell; for example:

```powershell
python manage.py shell
```

```python
from devices.models import Device

Device.objects.create(
    device_id="RTR-001",
    device_name="Core Router",
    device_type=Device.DeviceType.ROUTER,
    ip_address="192.0.2.10",
    location="Data Center",
)
Device.objects.filter(status=Device.Status.ONLINE)
Device.objects.get(device_id="RTR-001")
```

The ORM maps Python query expressions to SQL: `Device.objects.all()` builds a `SELECT` for device rows, `.count()` uses a database count, and `.filter(...)` adds `WHERE` conditions. For example, `device_name__icontains` becomes a case-insensitive substring match (implemented by the active database backend). Django executes the generated SQL against the configured SQLite database and converts returned rows to `Device` instances.

Examples to run in `python manage.py shell`:

```python
Device.objects.all()
Device.objects.count()
Device.objects.filter(status="Online")
Device.objects.filter(device_type="Router")
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="server")
```

### Migrations

Create migrations after model changes, apply them to the independent default SQLite database, and check migration state:

```powershell
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
```

The generated database is `db.sqlite3` at the workspace root and is excluded from Git.

### Django Admin

Create an administrator interactively—Django prompts for the username, email, and password. Credentials are not stored in source code:

```powershell
python manage.py createsuperuser
```

Start the development server on the verified port and sign in at `http://127.0.0.1:8085/admin/`:

```powershell
python manage.py runserver
```

The Devices admin supports Django's built-in create, edit, view, and delete workflows, with search, filters, and device-ID ordering. The server-rendered inventory also links directly to the Admin add-device form.

### Django frontend

Run the standalone Django app on port 8085:

```powershell
python manage.py runserver 8085
```

Routes:

| Path | Page |
| --- | --- |
| `/` | ORM-powered overview dashboard |
| `/devices/` | Searchable, filterable device inventory |
| `/admin/` | Django Admin |

The inventory uses GET parameters for search, device type, and status. Applying or clearing filters only changes the query string; it does not modify device records.

The request follows Django's MTV flow: **browser → URL configuration → view → model/ORM → SQLite → template → browser**. The URL maps the request to a view, which queries `Device` through the ORM; Django renders the result in a template and returns the HTML response to the browser.

### Seed devices

Run the idempotent seed command from the project root:

```powershell
python manage.py seed_devices
```

The command defines 15 network devices—5 routers, 5 switches, and 5 servers—with private IP addresses across Chennai, Bengaluru, Hyderabad, Coimbatore, and Mumbai. On a fresh database it creates 15 devices: 11 Online, 4 Offline, and 5 distinct locations. If records already exist, the dashboard and inventory show actual database totals. Records with a seed ID are reported as existing and are never overwritten; unrelated learner records are left in place. The command prints created, existing, and current total counts.

### Screenshot checklist

- [ ] Dashboard shows data-driven device, Online, Offline, and distinct-location totals.
- [ ] Inventory displays all device columns and the Add device link.
- [ ] Search works for device name, ID, IP address, and location.
- [ ] Type and status filters can be applied together and cleared.
- [ ] Django Admin device list supports ID/name/IP search and type/status filters.
- [ ] Admin Add Device link opens the Django Admin creation page.

Run the app tests with:

```powershell
python manage.py test devices
```

---

NetPulse is a modular FastAPI application for registering devices, tracking their online status, and listing offline alerts. It uses a SQLite repository that implements the `DeviceRepository` protocol.

## Run

Install the requirements and start the development server from the project root:

```bash
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

The API is served at `http://127.0.0.1:8000`. Interactive Swagger documentation is available at `/docs`, with the generated OpenAPI document at `/openapi.json`.

To run the dashboard, leave the API running and start the frontend in another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open the URL printed by Vite. Its development proxy forwards `/api/devices` to the FastAPI `/devices` endpoint. Run `npm run build` in `frontend` to type-check and build the dashboard.

Uvicorn is the ASGI server and FastAPI is the ASGI application. ASGI supports async endpoints such as the simulated probe, unlike the older synchronous WSGI interface. In this small lab, the async probe performs a synchronous SQLAlchemy lookup, which can block the event loop; production code should offload the lookup or use an async database driver.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/devices` | Register a device. Device types are `router`, `switch`, or `server`; `ip_address` must be IPv4; status defaults to `online`. |
| `GET` | `/devices` | List registered devices. |
| `GET` | `/devices/{device_id}` | Retrieve a device. |
| `PATCH` | `/devices/{device_id}/status` | Set status to `online` or `offline`. |
| `GET` | `/devices/summary` | Return device totals, status counts, and sorted unique device types. |
| `GET` | `/devices/{device_id}/probe` | Run a deterministic simulated probe; it does not contact a real device or change saved status. |
| `GET` | `/alerts` | List saved alerts. |
| `GET` | `/health` | Return `{"status":"ok"}`. |

An offline alert is created only when an existing device changes from `online` to `offline`. Registering a device as offline or setting an already-offline device offline again does not create another alert.

New device IDs are assigned sequentially starting at `RTR-201`. Existing UUID device IDs are migrated to this format on startup. Device and alert data are stored in `netpulse.db` and persist across application restarts. The database is created on startup.

Structured logs apply a last-resort redaction to exact top-level fields named `password`, `token`, `api_key`, `authorization`, or `secret`, regardless of case. Developers must still avoid logging complete request bodies, personal data, or nested sensitive structures; the redactor does not recursively inspect nested values.

## Logging and Request IDs

Application events are emitted as one JSON object per line. For example, an online-to-offline transition can produce:

```json
{"event":"device_status_changed","level":"info","request_id":"lab-trace-401","device_id":"RTR-204","previous_status":"online","new_status":"offline","timestamp":"2026-12-01T04:54:05.064954Z"}
{"event":"offline_alert_created","level":"info","request_id":"lab-trace-401","device_id":"RTR-204","timestamp":"2026-12-01T04:54:05.064556Z"}
{"event":"request_completed","level":"info","request_id":"lab-trace-401","method":"PATCH","path":"/devices/{device_id}/status","status_code":200,"duration_ms":18.06,"timestamp":"2026-12-01T04:54:05.079096Z"}
```

`request_id` correlates log events for one HTTP request. A valid `X-Request-ID` is echoed in the response; a missing or invalid value is replaced with a generated ID. `device_id` identifies a stored device and remains the same across requests. One request may refer to a device, while a device may appear in many requests.

`INFO` records normal workflow events and request completion. `WARNING` records handled domain errors such as a missing or duplicate device. `ERROR` records unexpected request failures with a sanitized stack trace before the exception is re-raised. Do not log full request bodies, personal data, credentials, tokens, connection URLs, or nested sensitive structures. Redaction is a last-resort mask for exact top-level sensitive field names, not permission to log unsafe data.

The API uses FastAPI on ASGI, but its SQLAlchemy session and repository operations are synchronous. A synchronous database lookup can block the event loop while it runs; for this lab that keeps persistence simple, while higher-throughput async applications should offload blocking work or use an async database driver.

## Development

Run the test suite from the project root:

```bash
pytest -q
```

Run the sequential-versus-concurrent async probe demo:

```bash
python -m examples.async_probe_demo
```