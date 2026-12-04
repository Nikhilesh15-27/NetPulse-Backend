from typing import Annotated

from app.auth import CurrentUserDependency
from app.models import AlertResponse
from app.services.device_service import DeviceService, get_device_service
from fastapi import APIRouter, Depends

router = APIRouter(tags=["alerts"])
ServiceDependency = Annotated[DeviceService, Depends(get_device_service)]


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(
    service: ServiceDependency,
    _current_user: CurrentUserDependency,
) -> list[AlertResponse]:
    return service.list_alerts()
