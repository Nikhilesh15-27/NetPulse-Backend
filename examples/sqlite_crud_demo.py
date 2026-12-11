from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from app.db.database import Base
from app.db.models import DeviceRow
from app.models import DeviceResponse
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session


def main() -> None:
    with TemporaryDirectory(prefix="netpulse-crud-") as temporary_directory:
        database_path = Path(temporary_directory) / "crud-demo.sqlite3"
        engine = create_engine(f"sqlite:///{database_path}")
        Base.metadata.create_all(bind=engine)
        device = DeviceResponse(
            device_id=uuid4(),
            name="CRUD Demo Router",
            device_type="router",
            ip_address="192.0.2.80",
            status="online",
        )

        with Session(engine) as session:
            SQLAlchemyDeviceRepository(session).add_device(device)
            session.commit()
            print(f"Create: {device.name}")

        with Session(engine) as session:
            stored_device = SQLAlchemyDeviceRepository(session).get_device(
                device.device_id
            )
            print(f"Read: {stored_device.name}, status={stored_device.status}")

        with Session(engine) as session:
            updated_device = SQLAlchemyDeviceRepository(session).update_status(
                device.device_id, "offline"
            )
            session.commit()
            print(f"Update: status={updated_device.status}")

        with Session(engine) as session:
            row = session.scalar(
                select(DeviceRow).where(DeviceRow.device_id == device.device_id)
            )
            session.delete(row)
            session.commit()
            remaining_devices = session.scalar(
                select(func.count()).select_from(DeviceRow)
            )
            print(f"Delete: remaining devices={remaining_devices}")

        engine.dispose()


if __name__ == "__main__":
    main()