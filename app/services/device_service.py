import builtins
from uuid import UUID, uuid4

from app import events
from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceStatus
from app.repositories.device_repository import InMemoryDeviceRepository


class DeviceAlreadyExistsError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceService:
    def __init__(self, repository: InMemoryDeviceRepository) -> None:
        self._repository = repository

    def register(self, device: DeviceResponse) -> DeviceResponse:
        if self._repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(f"Device {device.device_id} already exists")
        self._repository.add_device(device)
        return device.model_copy(deep=True)

    def list(self) -> list[DeviceResponse]:
        return self._repository.list_devices()

    def list_alerts(self) -> builtins.list[AlertResponse]:
        return self._repository.list_alerts()

    def get(self, device_id: UUID) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: UUID, status: DeviceStatus) -> DeviceResponse:
        device = self.get(device_id)
        updated_device = self._repository.update_status(device_id, status)
        if updated_device is None:
            raise DeviceNotFoundError(device_id)
        if device.status == "online" and updated_device.status == "offline":
            events.create_offline_alert(self._repository, device_id)
        return updated_device

    def create_device(self, payload: DeviceCreate) -> DeviceResponse:
        device = DeviceResponse(
            device_id=uuid4(),
            name=payload.name,
            device_type=payload.device_type,
            ip_address=payload.ip_address,
            status=payload.status,
        )
        return self.register(device)

    def get_device(self, device_id: UUID) -> DeviceResponse:
        return self.get(device_id)

    def delete_device(self, device_id: UUID) -> None:
        if not self._repository.delete_device(device_id):
            raise DeviceNotFoundError(device_id)


_device_service = DeviceService(InMemoryDeviceRepository())


def get_device_service() -> DeviceService:
    return _device_service