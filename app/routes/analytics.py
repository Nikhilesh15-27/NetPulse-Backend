from typing import Annotated

from app.auth import CurrentUserDependency
from app.models import DeviceAnalyticsResponse
from app.services.device_service import DeviceService, get_device_service
from fastapi import APIRouter, Depends

router = APIRouter(prefix="/analytics", tags=["analytics"])
ServiceDependency = Annotated[DeviceService, Depends(get_device_service)]


@router.get("/devices", response_model=DeviceAnalyticsResponse)
def get_device_analytics(
    service: ServiceDependency,
    _current_user: CurrentUserDependency,
) -> DeviceAnalyticsResponse:
    return service.get_device_analytics()
