from uuid import UUID

from app.device_ids import format_device_id
from app.models import (
    AlertResponse,
    DeviceAlertCount,
    DeviceAnalyticsResponse,
    DeviceResponse,
    DeviceStatus,
    DeviceType,
    DeviceTypeStatusCount,
    LatestDeviceAlert,
    StatusUpdate,
)


class InMemoryDeviceRepository:
    def __init__(self) -> None:
        self._devices: dict[UUID, DeviceResponse] = {}
        self._alerts: list[AlertResponse] = []

    def add_device(self, device: DeviceResponse) -> None:
        self._devices[device.device_id] = device.model_copy(deep=True)

    def list_devices(
        self,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[DeviceResponse]:
        devices = sorted(self._devices.values(), key=lambda device: device.device_id)
        if status is not None:
            devices = [device for device in devices if device.status == status]
        if device_type is not None:
            devices = [
                device for device in devices if device.device_type == device_type
            ]
        if search and search.strip():
            query = search.strip().casefold()
            devices = [
                device
                for device in devices
                if query
                in " ".join(
                    (
                        format_device_id(device.device_id),
                        device.name,
                        device.device_type,
                        str(device.ip_address),
                    )
                ).casefold()
            ]
        start = offset or 0
        if limit is not None:
            devices = devices[start : start + limit]
        elif offset is not None:
            devices = devices[start:]
        return [device.model_copy(deep=True) for device in devices]

    def get_device(self, device_id: UUID) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        return device.model_copy(deep=True) if device is not None else None

    def update_status(
        self, device_id: UUID, status: DeviceStatus
    ) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        if device is None:
            return None
        device.status = StatusUpdate(status=status).status
        return device.model_copy(deep=True)

    def save_alert(self, alert: AlertResponse) -> None:
        self._alerts.append(alert.model_copy(deep=True))

    def list_alerts(self) -> list[AlertResponse]:
        return [alert.model_copy(deep=True) for alert in self._alerts]

    def get_device_analytics(self) -> DeviceAnalyticsResponse:
        devices = sorted(self._devices.values(), key=lambda device: device.device_id)
        alert_counts = {device.device_id: 0 for device in devices}
        latest_alerts_by_device: dict[UUID, tuple[int, AlertResponse]] = {}
        for alert_position, alert in enumerate(self._alerts):
            if alert.device_id not in alert_counts:
                continue
            alert_counts[alert.device_id] += 1
            current = latest_alerts_by_device.get(alert.device_id)
            if current is None or (alert.timestamp, alert_position) > (
                current[1].timestamp,
                current[0],
            ):
                latest_alerts_by_device[alert.device_id] = (alert_position, alert)

        type_status_counts: dict[tuple[str, str], int] = {}
        for device in devices:
            key = (device.device_type, device.status)
            type_status_counts[key] = type_status_counts.get(key, 0) + 1

        alert_counts_per_device = [
            DeviceAlertCount(
                device_id=device.device_id,
                device_name=device.name,
                device_type=device.device_type,
                status=device.status,
                alert_count=alert_counts[device.device_id],
            )
            for device in devices
        ]
        latest_alerts = [
            LatestDeviceAlert(
                device_id=alert.device_id,
                device_name=self._devices[device_id].name,
                message=alert.message,
                timestamp=alert.timestamp,
            )
            for device_id, (_, alert) in sorted(
                latest_alerts_by_device.items(),
                key=lambda item: (item[1][1].timestamp, item[1][0]),
                reverse=True,
            )
        ]

        return DeviceAnalyticsResponse(
            total_devices=len(devices),
            online_devices=sum(device.status == "online" for device in devices),
            offline_devices=sum(device.status == "offline" for device in devices),
            counts_by_type_and_status=[
                DeviceTypeStatusCount(
                    device_type=device_type,
                    status=status,
                    count=count,
                )
                for (device_type, status), count in sorted(type_status_counts.items())
            ],
            total_alerts=len(self._alerts),
            alert_counts_per_device=alert_counts_per_device,
            repeated_alert_devices=[
                device for device in alert_counts_per_device if device.alert_count > 1
            ],
            latest_alerts=latest_alerts,
        )

    def delete_device(self, device_id: UUID) -> bool:
        return self._devices.pop(device_id, None) is not None
