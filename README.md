# NetPulse

NetPulse is a modular FastAPI application for registering devices, tracking their online status, and listing offline alerts. It uses an in-memory repository that implements the `DeviceRepository` protocol.

## Run

Install the requirements and start the development server from the project root:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API is served at `http://127.0.0.1:8000`. Interactive Swagger documentation is available at `/docs`, with the generated OpenAPI document at `/openapi.json`.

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

Device and alert data are held in memory only. Restarting the application clears all registered devices and alerts.

## Development

Run the test suite from the project root:

```bash
pytest -q
```

Run the sequential-versus-concurrent async probe demo:

```bash
python -m examples.async_probe_demo
```