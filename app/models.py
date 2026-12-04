import ipaddress
from datetime import datetime
from typing import Literal
from uuid import UUID

from app.device_ids import format_device_id
from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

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

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("name must not be blank")
        return value


class DeviceResponse(BaseModel):
    device_id: UUID
    name: str
    device_type: DeviceType
    ip_address: ipaddress.IPv4Address
    status: DeviceStatus = "online"

    @field_serializer("device_id", when_used="json")
    def serialize_device_id(self, device_id: UUID) -> str:
        return format_device_id(device_id)


class DeviceSummaryResponse(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[DeviceType]


class DeviceTypeStatusCount(BaseModel):
    device_type: DeviceType
    status: DeviceStatus
    count: int


class DeviceAlertCount(BaseModel):
    device_id: UUID
    device_name: str
    device_type: DeviceType
    status: DeviceStatus
    alert_count: int

    @field_serializer("device_id", when_used="json")
    def serialize_device_id(self, device_id: UUID) -> str:
        return format_device_id(device_id)


class LatestDeviceAlert(BaseModel):
    device_id: UUID
    device_name: str
    message: str
    timestamp: datetime

    @field_serializer("device_id", when_used="json")
    def serialize_device_id(self, device_id: UUID) -> str:
        return format_device_id(device_id)


class DeviceAnalyticsResponse(BaseModel):
    total_devices: int
    online_devices: int
    offline_devices: int
    counts_by_type_and_status: list[DeviceTypeStatusCount]
    total_alerts: int
    alert_counts_per_device: list[DeviceAlertCount]
    repeated_alert_devices: list[DeviceAlertCount]
    latest_alerts: list[LatestDeviceAlert]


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

    @field_serializer("device_id", when_used="json")
    def serialize_device_id(self, device_id: UUID) -> str:
        return format_device_id(device_id)


class HealthResponse(BaseModel):
    status: Literal["ok"]


class ErrorResponse(BaseModel):
    detail: str
