import argparse
from datetime import UTC, datetime

from app.db.database import Base, SessionLocal, engine
from app.db.models import AlertRow, DeviceRow
from app.device_ids import parse_device_id
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

DEMO_ALERTS = (
    (
        "RTR-202",
        "[DEMO][HANDS-ON 7] RTR-202 repeated alert 1 of 2: connectivity check",
    ),
    (
        "RTR-202",
        "[DEMO][HANDS-ON 7] RTR-202 repeated alert 2 of 2: packet loss check",
    ),
    (
        "RTR-203",
        "[DEMO][HANDS-ON 7] RTR-203 alert: latency check",
    ),
)


def seed_demo_alerts(session: Session) -> tuple[list[int], list[int]]:
    target_ids = {parse_device_id(device_id) for device_id, _ in DEMO_ALERTS}
    existing_devices = set(
        session.scalars(
            select(DeviceRow.device_id).where(DeviceRow.device_id.in_(target_ids))
        ).all()
    )
    missing_ids = target_ids - existing_devices
    if missing_ids:
        missing_labels = sorted(
            device_id
            for device_id, _ in DEMO_ALERTS
            if parse_device_id(device_id) in missing_ids
        )
        raise ValueError(
            "Demo alerts require existing devices: " + ", ".join(missing_labels)
        )

    messages = [message for _, message in DEMO_ALERTS]
    existing_rows = session.scalars(
        select(AlertRow).where(AlertRow.message.in_(messages))
    ).all()
    existing_by_message = {row.message: row for row in existing_rows}

    inserted_ids: list[int] = []
    skipped_ids: list[int] = []
    for device_label, message in DEMO_ALERTS:
        device_id = parse_device_id(device_label)
        existing = existing_by_message.get(message)
        if existing is not None:
            if existing.device_id != device_id:
                raise ValueError(
                    f"Demo alert marker is attached to the wrong device: {message}"
                )
            skipped_ids.append(existing.id)
            continue

        alert = AlertRow(
            device_id=device_id,
            message=message,
            timestamp=datetime.now(UTC),
        )
        session.add(alert)
        session.flush()
        inserted_ids.append(alert.id)

    return inserted_ids, skipped_ids


def cleanup_demo_alerts(session: Session) -> int:
    messages = [message for _, message in DEMO_ALERTS]
    result = session.execute(delete(AlertRow).where(AlertRow.message.in_(messages)))
    return result.rowcount or 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Seed or remove Hands-on 7 demo alerts."
    )
    parser.add_argument("action", choices=("seed", "cleanup"))
    action = parser.parse_args().action

    Base.metadata.create_all(bind=engine)
    with SessionLocal.begin() as session:
        if action == "seed":
            inserted_ids, skipped_ids = seed_demo_alerts(session)
            print(
                "Demo alert seed complete: "
                f"inserted={len(inserted_ids)}, skipped={len(skipped_ids)}, "
                f"inserted_ids={inserted_ids}, skipped_ids={skipped_ids}"
            )
        else:
            removed = cleanup_demo_alerts(session)
            print(f"Demo alert cleanup complete: removed={removed}")


if __name__ == "__main__":
    main()
