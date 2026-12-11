from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from app.db.models import AlertRow
from app.device_ids import parse_device_id
from app.main import app
from conftest import create_test_admin
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session


@pytest.fixture
def client(database_engine: Engine) -> Iterator[TestClient]:
    token = create_test_admin(database_engine)
    with TestClient(
        app,
        headers={"Authorization": f"Bearer {token}"},
    ) as test_client:
        yield test_client


def test_device_analytics_groups_joins_and_finds_latest_alerts(
    client: TestClient, database_engine: Engine
) -> None:
    payloads = [
        {
            "name": "router-online",
            "device_type": "router",
            "ip_address": "192.0.2.61",
        },
        {
            "name": "router-offline",
            "device_type": "router",
            "ip_address": "192.0.2.62",
            "status": "offline",
        },
        {
            "name": "server-online",
            "device_type": "server",
            "ip_address": "192.0.2.63",
        },
        {
            "name": "switch-offline",
            "device_type": "switch",
            "ip_address": "192.0.2.64",
            "status": "offline",
        },
    ]
    devices = [client.post("/devices", json=payload).json() for payload in payloads]
    first_id = parse_device_id(devices[0]["device_id"])
    second_id = parse_device_id(devices[1]["device_id"])

    with Session(database_engine) as session:
        session.add_all(
            [
                AlertRow(
                    device_id=first_id,
                    message="first router alert",
                    timestamp=datetime(2026, 1, 1, tzinfo=UTC),
                ),
                AlertRow(
                    device_id=first_id,
                    message="latest router alert",
                    timestamp=datetime(2026, 1, 4, tzinfo=UTC),
                ),
                AlertRow(
                    device_id=second_id,
                    message="offline router alert",
                    timestamp=datetime(2026, 1, 3, tzinfo=UTC),
                ),
            ]
        )
        session.commit()

    response = client.get(
        "/analytics/devices", headers={"X-Request-ID": "analytics-check-01"}
    )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "analytics-check-01"
    analytics = response.json()
    assert analytics["total_devices"] == 4
    assert analytics["online_devices"] == 2
    assert analytics["offline_devices"] == 2
    assert {
        (row["device_type"], row["status"]): row["count"]
        for row in analytics["counts_by_type_and_status"]
    } == {
        ("router", "online"): 1,
        ("router", "offline"): 1,
        ("server", "online"): 1,
        ("switch", "offline"): 1,
    }
    assert analytics["total_alerts"] == 3
    assert [row["alert_count"] for row in analytics["alert_counts_per_device"]] == [
        2,
        1,
        0,
        0,
    ]
    assert analytics["alert_counts_per_device"][2]["device_name"] == "server-online"
    assert analytics["repeated_alert_devices"] == [
        {
            "device_id": "RTR-201",
            "device_name": "router-online",
            "device_type": "router",
            "status": "online",
            "alert_count": 2,
        }
    ]
    assert [alert["message"] for alert in analytics["latest_alerts"]] == [
        "latest router alert",
        "offline router alert",
    ]
    assert [alert["device_id"] for alert in analytics["latest_alerts"]] == [
        "RTR-201",
        "RTR-202",
    ]
    assert len(client.get("/devices").json()) == 4
    assert len(client.get("/alerts").json()) == 3


def test_device_analytics_returns_zero_counts_for_empty_database(
    client: TestClient,
) -> None:
    response = client.get("/analytics/devices")

    assert response.status_code == 200
    assert response.json() == {
        "total_devices": 0,
        "online_devices": 0,
        "offline_devices": 0,
        "counts_by_type_and_status": [],
        "total_alerts": 0,
        "alert_counts_per_device": [],
        "repeated_alert_devices": [],
        "latest_alerts": [],
    }


def test_sqlite_latest_alert_query_uses_covering_index(
    database_engine: Engine,
) -> None:
    statement = text(
        "EXPLAIN QUERY PLAN "
        "SELECT id FROM alerts "
        "WHERE device_id = :device_id "
        "ORDER BY timestamp DESC, id DESC LIMIT 1"
    )
    with database_engine.connect() as connection:
        plan_rows = connection.execute(statement, {"device_id": "sample"}).all()

    plan_details = " ".join(row[-1] for row in plan_rows)
    assert "COVERING INDEX ix_alerts_device_latest" in plan_details
