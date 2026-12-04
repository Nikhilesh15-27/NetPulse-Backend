# NetPulse Django

An independent Django network-device inventory capstone. It provides a server-rendered overview and inventory, persistent SQLite storage, an idempotent seed command, and Django Admin CRUD. It does not integrate with the separate FastAPI/React application that also exists in this workspace.

## Project structure

```text
manage.py
netpulse_django/
  settings.py
  urls.py
devices/
  models.py
  views.py
  urls.py
  admin.py
  tests.py
  migrations/
  management/commands/seed_devices.py
  templates/devices/
    base.html
    dashboard.html
    device_list.html
  static/devices/styles.css
db.sqlite3
requirements.txt
Evidence/Iteration - 8/
```

`db.sqlite3` is the Django app's independent database and is ignored by Git. The existing FastAPI sources use a separate `netpulse.db`; the Django project does not read or modify it. Install dependencies into the single root `.venv` from the single root `requirements.txt`.

## Setup

Python 3.12 or newer is recommended. From the repository root, check Python and create `.venv` only if it does not already exist:

```powershell
py --version
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Skip `py -m venv .venv` if the environment already exists. If PowerShell blocks activation, allow it for the current terminal and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

On macOS/Linux, activate with `source .venv/bin/activate`. Confirm the environment and Django installation:

```shell
python --version
python -m django --version
python manage.py check
```

Apply the project migrations before starting the app:

```shell
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py showmigrations devices
```

## Run the application

Run the development server on port 8085:

```shell
python manage.py runserver 8085
```

| URL | Page |
| --- | --- |
| `http://127.0.0.1:8085/` | Overview dashboard |
| `http://127.0.0.1:8085/devices/` | Device inventory |
| `http://127.0.0.1:8085/admin/` | Django Admin |

The dashboard derives total devices, Online devices, Offline devices, and distinct locations from the database. The inventory shows device ID, name, type, IP address, status, location, and creation date. Search supports name, ID, IP address, and location; type and status filters can be combined or cleared. These are GET requests and do not change saved records.

The inventory's **Add device** button links to the Django Admin device-creation form. Admin also supports editing and deleting devices, search by ID/name/IP, and filters by type/status. To create an administrator, run this command and follow its interactive prompts; do not put credentials in source files:

```shell
python manage.py createsuperuser
```

## Device model

The `Device` model is defined in `devices/models.py` and has:

| Field | Type / behavior |
| --- | --- |
| `device_id` | Unique `CharField`, maximum 20 characters |
| `device_name` | `CharField`, maximum 100 characters |
| `device_type` | `Router`, `Switch`, or `Server` |
| `ip_address` | `GenericIPAddressField` |
| `status` | `Online` or `Offline`; defaults to `Online` |
| `location` | `CharField`, maximum 100 characters |
| `created_at` | Automatically set when created |

The initial migration is `devices/migrations/0001_initial.py`. After changing a model, generate and apply a migration, then verify no migration is pending:

```shell
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run
```

## Seed data

Run the management command from the repository root:

```shell
python manage.py seed_devices
```

It defines 15 named devices with private IP addresses: five routers, five switches, and five servers across Chennai, Bengaluru, Hyderabad, Coimbatore, and Mumbai. On a fresh database the command creates 15 devices: 11 Online and 4 Offline, across 5 locations. It prints created, existing, and current total counts.

The command uses `get_or_create` with `device_id` as the lookup key. It is safe to rerun: matching seed records are reported as existing, their values are not overwritten, and unrelated learner records are not deleted. Consequently, a database with additional records can have totals above 15; the dashboard always shows current database counts. The current workspace database has 15 devices (11 Online, 4 Offline, 5 locations).

## Django ORM and MTV request flow

Start an interactive ORM shell with `python manage.py shell`:

```python
from devices.models import Device

Device.objects.all()
Device.objects.count()
Device.objects.filter(status="Online")
Device.objects.filter(device_type="Router")
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="server")
```

Django's ORM translates querysets into SQL: `all()` selects rows, `count()` issues a count query, and `filter()` adds conditions. For example, `filter(status="Online")` becomes a SQL `WHERE` condition; `device_name__icontains` expresses a case-insensitive substring match. Django runs the SQL against SQLite and returns model instances.

The page request follows Django's MTV flow: **browser → URL configuration → view → model/ORM → SQLite → template → browser**. The project URL configuration routes the request to a `devices` view; the view queries the ORM and passes data into a Django template, which renders the HTML response.

## Tests and checks

Run the complete Django test suite:

```shell
python manage.py check
python manage.py test
```

The device tests cover model defaults and uniqueness, Admin registration and filtering, dashboard counts, inventory and filters, and seed-command counts, idempotency, and preservation of existing records. Django runs tests against an isolated test database; the real SQLite database and learner records are not reset by the test suite.

## Iteration 8 screenshots

Evidence is saved in `Evidence/Iteration - 8/`:

- [Django Admin device list and CRUD controls](Evidence/Iteration%20-%208/django-admin-device-crud.png)
- [Django Admin Add Device form](Evidence/Iteration%20-%208/django-admin-add-device-form.png)
- [Dashboard showing 15 / 11 / 4 / 5 totals](Evidence/Iteration%20-%208/django-dashboard-15-11-4-5.png)
- [Inventory search result](Evidence/Iteration%20-%208/django-inventory-search-monitoring.png)
- [Offline status filter](Evidence/Iteration%20-%208/django-inventory-filter-offline.png)
- [Router type filter](Evidence/Iteration%20-%208/django-inventory-filter-router.png)
- [First seed run output](Evidence/Iteration%20-%208/django-seed-first-run.png)
- [Second seed run output](Evidence/Iteration%20-%208/django-seed-second-run.png)
- [Passing Django test results](Evidence/Iteration%20-%208/django-test-results.png)

The seed-output screenshots were captured using a temporary isolated SQLite database. The first run created 15 records; the second created 0 and found 15 existing. The Add Device evidence confirms the Admin creation form opens; no device was submitted through that form.

## Separate existing FastAPI application

This repository also contains a pre-existing FastAPI application in `app/`, a frontend in `frontend/`, and its separate SQLite file `netpulse.db`. Those components are independent of this Django capstone; use their existing instructions only when working on that separate application.
