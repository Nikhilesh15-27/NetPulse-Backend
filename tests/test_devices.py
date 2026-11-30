from datetime import timezone
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models import AlertResponse, DeviceResponse
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
    get_device_service,
)


@pytest.fixture
def client() -> TestClient:
    service = DeviceService(InMemoryDeviceRepository())
    app.dependency_overrides[get_device_service] = lambda: service
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_device_lifecycle(client: TestClient) -> None:
    created = client.post(
        "/devices",
        json={"name": "router", "device_type": "router", "ip_address": "192.0.2.1"},
    )

    assert created.status_code == 201
    device = created.json()
    assert set(device) == {"device_id", "name", "device_type", "ip_address", "status"}
    assert device["name"] == "router"
    assert device["status"] == "online"
    assert client.get("/devices").json() == [device]
    assert client.get(f"/devices/{device['device_id']}").json() == device
    updated = client.patch(
        f"/devices/{device['device_id']}/status", json={"status": "offline"}
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "offline"
    first_alerts = client.get("/alerts").json()
    assert len(first_alerts) == 1
    assert first_alerts[0]["device_id"] == device["device_id"]
    assert "went offline" in first_alerts[0]["message"]

    repeated_update = client.patch(
        f"/devices/{device['device_id']}/status", json={"status": "offline"}
    )
    assert repeated_update.status_code == 200
    assert len(client.get("/alerts").json()) == 1


def test_health_endpoint(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}


def test_openapi_documents_examples_errors_and_success_codes() -> None:
    schema = app.openapi()
    paths = schema["paths"]
    create_device = paths["/devices"]["post"]
    get_device = paths["/devices/{device_id}"]["get"]
    update_status = paths["/devices/{device_id}/status"]["patch"]
    model_schemas = schema["components"]["schemas"]

    assert create_device["responses"]["201"]
    assert create_device["responses"]["409"]["content"]["application/json"]
    assert get_device["responses"]["404"]["content"]["application/json"]
    assert update_status["responses"]["404"]["content"]["application/json"]
    assert update_status["responses"]["200"]
    assert model_schemas["DeviceCreate"]["examples"][0]["ip_address"] == "192.0.2.10"
    assert model_schemas["StatusUpdate"]["examples"][0]["status"] == "offline"


def test_device_rejects_non_ipv4_address(client: TestClient) -> None:
    response = client.post(
        "/devices",
        json={"name": "router", "device_type": "router", "ip_address": "2001:db8::1"},
    )

    assert response.status_code == 422


def test_in_memory_repository_isolates_instances_and_returns_copies() -> None:
    repository = InMemoryDeviceRepository()
    other_repository = InMemoryDeviceRepository()
    device = DeviceResponse(
        device_id="12345678-1234-5678-1234-567812345678",
        name="router",
        device_type="router",
        ip_address="192.0.2.1",
    )

    repository.add_device(device)
    device.name = "changed input"
    retrieved = repository.get_device(device.device_id)
    assert retrieved is not None
    retrieved.name = "changed result"
    assert repository.list_devices()[0].name == "router"
    assert other_repository.list_devices() == []

    updated = repository.update_status(device.device_id, "offline")
    assert updated is not None
    updated.status = "online"
    assert repository.get_device(device.device_id).status == "offline"

    alert = AlertResponse(
        device_id=device.device_id,
        message="Device disconnected",
        timestamp="2026-11-30T12:00:00Z",
    )
    repository.save_alert(alert)
    alert.message = "changed input"
    listed_alerts = repository.list_alerts()
    listed_alerts[0].message = "changed result"
    assert repository.list_alerts()[0].message == "Device disconnected"
    assert other_repository.list_alerts() == []


def test_service_rejects_duplicate_and_missing_devices() -> None:
    service = DeviceService(InMemoryDeviceRepository())
    device = DeviceResponse(
        device_id="12345678-1234-5678-1234-567812345678",
        name="router",
        device_type="router",
        ip_address="192.0.2.1",
    )

    service.register(device)
    with pytest.raises(DeviceAlreadyExistsError):
        service.register(device)
    with pytest.raises(DeviceNotFoundError):
        service.get(UUID("87654321-4321-8765-4321-876543218765"))
    with pytest.raises(DeviceNotFoundError):
        service.update_status(UUID("87654321-4321-8765-4321-876543218765"), "offline")


def test_offline_alert_only_on_online_to_offline_transition() -> None:
    repository = InMemoryDeviceRepository()
    service = DeviceService(repository)
    initial_offline = DeviceResponse(
        device_id="12345678-1234-5678-1234-567812345678",
        name="server",
        device_type="server",
        ip_address="192.0.2.2",
        status="offline",
    )
    online = DeviceResponse(
        device_id="87654321-4321-8765-4321-876543218765",
        name="switch",
        device_type="switch",
        ip_address="192.0.2.3",
    )

    service.register(initial_offline)
    service.update_status(initial_offline.device_id, "offline")
    assert repository.list_alerts() == []

    service.register(online)
    service.update_status(online.device_id, "offline")
    alerts = repository.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == online.device_id
    assert alerts[0].message == f"Device {online.device_id} went offline."
    assert alerts[0].timestamp.tzinfo == timezone.utc

    service.update_status(online.device_id, "offline")
    assert len(repository.list_alerts()) == 1