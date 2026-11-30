import ipaddress
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "edge-router-01",
                    "device_type": "router",
                    "ip_address": "192.0.2.10",
                    "status": "online",
                }
            ]
        }
    )

    name: str = Field(min_length=1, max_length=100)
    device_type: DeviceType
    ip_address: ipaddress.IPv4Address
    status: DeviceStatus = "online"


class DeviceResponse(BaseModel):
    device_id: UUID
    name: str
    device_type: DeviceType
    ip_address: ipaddress.IPv4Address
    status: DeviceStatus = "online"


class DeviceSummaryResponse(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[DeviceType]


class ProbeResponse(BaseModel):
    device_id: str
    reachable: bool
    simulated: bool


class StatusUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"status": "offline"}]})

    status: DeviceStatus


class AlertResponse(BaseModel):
    device_id: UUID
    message: str
    timestamp: datetime


class HealthResponse(BaseModel):
    status: Literal["ok"]


class ErrorResponse(BaseModel):
    detail: str