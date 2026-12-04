from datetime import UTC, datetime

from app.db.models import AlertRow, DeviceRow
from app.device_ids import parse_device_id
from scripts.demo_alerts import cleanup_demo_alerts, seed_demo_alerts
from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session


def test_demo_alerts_are_idempotent_and_cleanup_preserves_existing_alerts(
    database_engine: Engine,
) -> None:
    device_rows = [
        DeviceRow(
            device_id=parse_device_id("RTR-202"),
            name="existing-switch",
            device_type="switch",
            ip_address="192.0.2.202",
            status="online",
        ),
        DeviceRow(
            device_id=parse_device_id("RTR-203"),
            name="existing-router",
            device_type="router",
            ip_address="192.0.2.203",
            status="offline",
        ),
    ]
    existing_alert = AlertRow(
        device_id=parse_device_id("RTR-202"),
        message="Existing non-demo alert",
        timestamp=datetime(2026, 1, 1, tzinfo=UTC),
    )
    with Session(database_engine) as session:
        session.add_all([*device_rows, existing_alert])
        session.commit()
        device_snapshot = [
            (row.device_id, row.name, row.device_type, row.ip_address, row.status)
            for row in session.scalars(select(DeviceRow).order_by(DeviceRow.device_id))
        ]
        existing_alert_id = existing_alert.id

        inserted_ids, skipped_ids = seed_demo_alerts(session)
        session.commit()
        assert len(inserted_ids) == 3
        assert skipped_ids == []

        repeated_inserted_ids, repeated_skipped_ids = seed_demo_alerts(session)
        session.commit()
        assert repeated_inserted_ids == []
        assert repeated_skipped_ids == inserted_ids

        alerts = session.scalars(select(AlertRow).order_by(AlertRow.id)).all()
        assert len(alerts) == 4
        assert alerts[0].id == existing_alert_id
        assert sum("[DEMO][HANDS-ON 7]" in alert.message for alert in alerts) == 3
        assert (
            sum(alert.device_id == parse_device_id("RTR-202") for alert in alerts) == 3
        )

        removed = cleanup_demo_alerts(session)
        session.commit()
        assert removed == 3
        remaining_alerts = session.scalars(select(AlertRow)).all()
        assert len(remaining_alerts) == 1
        assert remaining_alerts[0].id == existing_alert_id
        assert remaining_alerts[0].message == "Existing non-demo alert"
        assert [
            (row.device_id, row.name, row.device_type, row.ip_address, row.status)
            for row in session.scalars(select(DeviceRow).order_by(DeviceRow.device_id))
        ] == device_snapshot


def test_demo_alert_seed_requires_existing_devices(database_engine: Engine) -> None:
    with Session(database_engine) as session:
        try:
            seed_demo_alerts(session)
        except ValueError as error:
            assert "RTR-202" in str(error)
            assert "RTR-203" in str(error)
        else:
            raise AssertionError(
                "Expected the seed operation to reject missing devices"
            )

        assert session.scalars(select(AlertRow)).all() == []
