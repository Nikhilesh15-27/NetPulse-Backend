from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.models import (
    DeviceCreate,
    ProbeResponse,
    DeviceResponse,
    DeviceSummaryResponse,
    ErrorResponse,
    StatusUpdate,
)
from app.services.device_service import (
    DeviceService,
    get_device_service,
)
from app.services.probe import simulate_device_probe

router = APIRouter(prefix="/devices", tags=["devices"])
ServiceDependency = Annotated[DeviceService, Depends(get_device_service)]


@router.post(
    "",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_409_CONFLICT: {
            "model": ErrorResponse,
            "description": "A device with this ID already exists.",
        }
    },
)
def create_device(payload: DeviceCreate, service: ServiceDependency) -> DeviceResponse:
    return service.create_device(payload)


@router.get("", response_model=list[DeviceResponse])
def list_devices(service: ServiceDependency) -> list[DeviceResponse]:
    return service.list()


@router.get("/summary", response_model=DeviceSummaryResponse)
def get_device_summary(service: ServiceDependency) -> DeviceSummaryResponse:
    return service.get_device_summary()


@router.get("/{device_id}/probe", response_model=ProbeResponse)
async def probe_device(device_id: UUID, service: ServiceDependency) -> dict[str, str | bool]:
    service.get_device(device_id)
    return await simulate_device_probe(str(device_id))


@router.get(
    "/{device_id}",
    response_model=DeviceResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {
            "model": ErrorResponse,
            "description": "Device not found.",
        }
    },
)
def get_device(device_id: UUID, service: ServiceDependency) -> DeviceResponse:
    return service.get(device_id)


@router.patch(
    "/{device_id}/status",
    response_model=DeviceResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {
            "model": ErrorResponse,
            "description": "Device not found.",
        }
    },
)
def update_device_status(
    device_id: UUID, payload: StatusUpdate, service: ServiceDependency
) -> DeviceResponse:
    return service.update_status(device_id, payload.status)