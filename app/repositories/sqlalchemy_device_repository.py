from uuid import UUID

from app.db.models import AlertRow, DeviceRow
from app.device_ids import parse_device_id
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
from sqlalchemy import String, and_, cast, func, or_, select
from sqlalchemy.orm import Session


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    @staticmethod
    def _device_response(row: DeviceRow) -> DeviceResponse:
        return DeviceResponse(
            device_id=row.device_id,
            name=row.name,
            device_type=row.device_type,
            ip_address=row.ip_address,
            status=row.status,
        )

    def _get_device_row(self, device_id: UUID) -> DeviceRow | None:
        return self._session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )

    def add_device(self, device: DeviceResponse) -> None:
        self._session.add(
            DeviceRow(
                device_id=device.device_id,
                name=device.name,
                device_type=device.device_type,
                ip_address=str(device.ip_address),
                status=device.status,
            )
        )

    def list_devices(
        self,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[DeviceResponse]:
        statement = select(DeviceRow)
        if status is not None:
            statement = statement.where(DeviceRow.status == status)
        if device_type is not None:
            statement = statement.where(DeviceRow.device_type == device_type)
        if search and search.strip():
            term = search.strip()
            pattern = f"%{term}%"
            search_conditions = [
                DeviceRow.name.ilike(pattern),
                DeviceRow.device_type.ilike(pattern),
                DeviceRow.ip_address.ilike(pattern),
                cast(DeviceRow.device_id, String).ilike(pattern),
            ]
            if term.upper().startswith("RTR-") and term[4:].isdecimal():
                search_conditions.append(
                    DeviceRow.device_id == parse_device_id(term.upper())
                )
            statement = statement.where(or_(*search_conditions))
        statement = statement.order_by(DeviceRow.device_id)
        if limit is not None:
            statement = statement.limit(limit)
        if offset is not None:
            statement = statement.offset(offset)
        rows = self._session.scalars(statement).all()
        return [self._device_response(row) for row in rows]

    def get_device(self, device_id: UUID) -> DeviceResponse | None:
        row = self._get_device_row(device_id)
        return self._device_response(row) if row is not None else None

    def update_status(
        self, device_id: UUID, status: DeviceStatus
    ) -> DeviceResponse | None:
        row = self._get_device_row(device_id)
        if row is None:
            return None
        row.status = StatusUpdate(status=status).status
        return self._device_response(row)

    def save_alert(self, alert: AlertResponse) -> None:
        self._session.add(
            AlertRow(
                device_id=alert.device_id,
                message=alert.message,
                timestamp=alert.timestamp,
            )
        )

    def list_alerts(self) -> list[AlertResponse]:
        rows = self._session.scalars(select(AlertRow).order_by(AlertRow.id)).all()
        return [
            AlertResponse(
                device_id=row.device_id,
                message=row.message,
                timestamp=row.timestamp,
            )
            for row in rows
        ]

    def get_device_analytics(self) -> DeviceAnalyticsResponse:
        total_devices = (
            self._session.scalar(select(func.count()).select_from(DeviceRow)) or 0
        )
        status_rows = self._session.execute(
            select(DeviceRow.status, func.count().label("device_count"))
            .where(
                or_(
                    DeviceRow.status == "online",
                    DeviceRow.status == "offline",
                )
            )
            .group_by(DeviceRow.status)
        ).all()
        status_counts = {row.status: row.device_count for row in status_rows}

        type_status_rows = self._session.execute(
            select(
                DeviceRow.device_type,
                DeviceRow.status,
                func.count().label("device_count"),
            )
            .where(
                and_(
                    DeviceRow.device_type.in_(("router", "switch", "server")),
                    or_(
                        DeviceRow.status == "online",
                        DeviceRow.status == "offline",
                    ),
                )
            )
            .group_by(DeviceRow.device_type, DeviceRow.status)
            .order_by(DeviceRow.device_type, DeviceRow.status)
        ).all()
        counts_by_type_and_status = [
            DeviceTypeStatusCount(
                device_type=row.device_type,
                status=row.status,
                count=row.device_count,
            )
            for row in type_status_rows
        ]

        alert_count_rows = self._session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                DeviceRow.device_type,
                DeviceRow.status,
                func.count(AlertRow.id).label("alert_count"),
            )
            .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(
                DeviceRow.device_id,
                DeviceRow.name,
                DeviceRow.device_type,
                DeviceRow.status,
            )
            .order_by(DeviceRow.device_id)
        ).all()
        alert_counts_per_device = [
            DeviceAlertCount(
                device_id=row.device_id,
                device_name=row.name,
                device_type=row.device_type,
                status=row.status,
                alert_count=row.alert_count,
            )
            for row in alert_count_rows
        ]

        repeated_alert_rows = self._session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                DeviceRow.device_type,
                DeviceRow.status,
                func.count(AlertRow.id).label("alert_count"),
            )
            .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(
                DeviceRow.device_id,
                DeviceRow.name,
                DeviceRow.device_type,
                DeviceRow.status,
            )
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
        ).all()
        repeated_alert_devices = [
            DeviceAlertCount(
                device_id=row.device_id,
                device_name=row.name,
                device_type=row.device_type,
                status=row.status,
                alert_count=row.alert_count,
            )
            for row in repeated_alert_rows
        ]

        latest_alert_id = (
            select(AlertRow.id)
            .where(AlertRow.device_id == DeviceRow.device_id)
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
            .limit(1)
            .correlate(DeviceRow)
            .scalar_subquery()
        )
        latest_alert_rows = self._session.execute(
            select(
                AlertRow.device_id,
                DeviceRow.name,
                AlertRow.message,
                AlertRow.timestamp,
            )
            .join(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .where(AlertRow.id == latest_alert_id)
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
        ).all()
        latest_alerts = [
            LatestDeviceAlert(
                device_id=row.device_id,
                device_name=row.name,
                message=row.message,
                timestamp=row.timestamp,
            )
            for row in latest_alert_rows
        ]

        total_alerts = (
            self._session.scalar(select(func.count()).select_from(AlertRow)) or 0
        )

        return DeviceAnalyticsResponse(
            total_devices=total_devices,
            online_devices=status_counts.get("online", 0),
            offline_devices=status_counts.get("offline", 0),
            counts_by_type_and_status=counts_by_type_and_status,
            total_alerts=total_alerts,
            alert_counts_per_device=alert_counts_per_device,
            repeated_alert_devices=repeated_alert_devices,
            latest_alerts=latest_alerts,
        )

    def delete_device(self, device_id: UUID) -> bool:
        row = self._get_device_row(device_id)
        if row is None:
            return False
        self._session.delete(row)
        return True
