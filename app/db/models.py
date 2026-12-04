from datetime import UTC, datetime
from uuid import UUID

from app.db.database import Base
from sqlalchemy import Boolean, CheckConstraint, Index, String, Uuid
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import TypeDecorator


class SQLiteDateTime(TypeDecorator[datetime]):
    impl = String
    cache_ok = True

    def process_bind_param(
        self, value: datetime | None, dialect: Dialect
    ) -> str | None:
        return value.isoformat() if value is not None else None

    def process_result_value(
        self, value: str | None, dialect: Dialect
    ) -> datetime | None:
        return datetime.fromisoformat(value) if value is not None else None


class DeviceRow(Base):
    __tablename__ = "devices"

    device_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    device_type: Mapped[str] = mapped_column(String)
    ip_address: Mapped[str] = mapped_column(String(15))
    status: Mapped[str] = mapped_column(String)


class AlertRow(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[UUID] = mapped_column(Uuid)
    message: Mapped[str] = mapped_column(String)
    timestamp: Mapped[datetime] = mapped_column(SQLiteDateTime())


class UserRow(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'viewer')", name="ck_users_role"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
        index=True,
    )
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="viewer")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        SQLiteDateTime(),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )


ALERT_DEVICE_LATEST_INDEX = Index(
    "ix_alerts_device_latest",
    AlertRow.device_id,
    AlertRow.timestamp.desc(),
    AlertRow.id.desc(),
)
