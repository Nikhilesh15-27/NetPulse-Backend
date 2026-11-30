from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.models import DeviceCreate, DeviceResponse, ErrorResponse, StatusUpdate
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
    get_device_service,
)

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
    try:
        return service.create_device(payload)
    except DeviceAlreadyExistsError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Device already exists") from error


@router.get("", response_model=list[DeviceResponse])
def list_devices(service: ServiceDependency) -> list[DeviceResponse]:
    return service.list()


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
    try:
        return service.get(device_id)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found") from error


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
    try:
        return service.update_status(device_id, payload.status)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found") from error