from datetime import timezone
from uuid import UUID, uuid4

import pytest

from app.models import DeviceResponse
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def repository() -> InMemoryDeviceRepository:
    return InMemoryDeviceRepository()


@pytest.fixture
def service(repository: InMemoryDeviceRepository) -> DeviceService:
    return DeviceService(repository)


def make_device(status: str = "online") -> DeviceResponse:
    return DeviceResponse(
        device_id=uuid4(),
        name="edge-router",
        device_type="router",
        ip_address="192.0.2.10",
        status=status,
    )


def test_register_stores_device(
    service: DeviceService, repository: InMemoryDeviceRepository
) -> None:
    device = make_device()

    registered = service.register(device)

    assert registered == device
    assert repository.get_device(device.device_id) == device


def test_register_raises_for_duplicate_id(service: DeviceService) -> None:
    device = make_device()
    service.register(device)

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(device)


def test_get_and_update_status_raise_for_missing_device(service: DeviceService) -> None:
    missing_id = uuid4()

    with pytest.raises(DeviceNotFoundError):
        service.get(missing_id)
    with pytest.raises(DeviceNotFoundError):
        service.update_status(missing_id, "offline")


def test_initial_offline_registration_does_not_create_alert(
    service: DeviceService, repository: InMemoryDeviceRepository
) -> None:
    device = make_device(status="offline")

    service.register(device)

    assert repository.list_alerts() == []


def test_online_to_offline_transition_creates_one_alert(
    service: DeviceService, repository: InMemoryDeviceRepository
) -> None:
    device = make_device()
    service.register(device)

    service.update_status(device.device_id, "offline")

    alerts = repository.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == device.device_id
    assert alerts[0].message == f"Device {device.device_id} went offline."
    assert alerts[0].timestamp.tzinfo == timezone.utc


def test_repeated_offline_update_does_not_create_another_alert(
    service: DeviceService, repository: InMemoryDeviceRepository
) -> None:
    device = make_device()
    service.register(device)

    service.update_status(device.device_id, "offline")
    service.update_status(device.device_id, "offline")

    assert len(repository.list_alerts()) == 1