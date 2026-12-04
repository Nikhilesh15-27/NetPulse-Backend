from datetime import UTC, datetime
from uuid import uuid4

import pytest
from app.db.database import Base
from app.db.models import AlertRow, DeviceRow, UserRow
from app.schemas import LoginRequest, TokenResponse, UserResponse
from pydantic import ValidationError
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.engine import Engine


def test_create_all_adds_users_without_replacing_existing_data(tmp_path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'existing.db'}")
    Base.metadata.create_all(
        bind=engine,
        tables=[DeviceRow.__table__, AlertRow.__table__],
    )
    with Session(engine) as session:
        device_id = uuid4()
        session.add(
            DeviceRow(
                device_id=device_id,
                name="existing-router",
                device_type="router",
                ip_address="192.0.2.1",
                status="online",
            )
        )
        session.add(
            AlertRow(
                device_id=device_id,
                message="existing alert",
                timestamp=datetime.now(UTC),
            )
        )
        session.commit()

    Base.metadata.create_all(bind=engine)
    with Session(engine) as session:
        assert session.query(DeviceRow).count() == 1
        assert session.query(AlertRow).count() == 1
        assert session.query(AlertRow).one().message == "existing alert"
    assert "users" in inspect(engine).get_table_names()
    engine.dispose()


def test_user_table_and_unique_username_index_preserve_existing_tables(
    database_engine: Engine,
) -> None:
    inspector = inspect(database_engine)

    assert set(inspector.get_table_names()) == {"devices", "alerts", "users"}
    username_indexes = inspector.get_indexes("users")
    assert any(
        index["column_names"] == ["username"] and index["unique"]
        for index in username_indexes
    )
    assert "hashed_password" in {
        column["name"] for column in inspector.get_columns("users")
    }


def test_username_must_be_unique(database_engine: Engine) -> None:
    with Session(database_engine) as session:
        session.add(UserRow(username="netpulse-admin", hashed_password="hash-one"))
        session.commit()
        session.add(UserRow(username="netpulse-admin", hashed_password="hash-two"))

        with pytest.raises(IntegrityError):
            session.commit()


def test_user_role_constraint_and_utc_creation_time(database_engine: Engine) -> None:
    with Session(database_engine) as session:
        user = UserRow(username="viewer-one", hashed_password="hash")
        session.add(user)
        session.commit()
        session.refresh(user)

        assert user.role == "viewer"
        assert user.is_active is True
        assert user.created_at.tzinfo is UTC
        user.role = "owner"
        with pytest.raises(IntegrityError):
            session.commit()


def test_user_and_token_schemas_never_expose_password_hashes(
    database_engine: Engine,
) -> None:
    user = UserRow(
        id=1,
        username="netpulse-admin",
        hashed_password="stored-password-hash",
        role="admin",
        is_active=True,
        created_at=datetime.now(UTC),
    )
    response = UserResponse.model_validate(user)
    response_data = response.model_dump()

    assert response_data == {
        "id": 1,
        "username": "netpulse-admin",
        "role": "admin",
        "is_active": True,
        "created_at": user.created_at,
    }
    assert "hashed_password" not in UserResponse.model_fields
    assert "hashed_password" not in TokenResponse.model_fields
    assert "stored-password-hash" not in repr(response)
    assert "stored-password-hash" not in repr(TokenResponse(access_token="opaque"))

    login = LoginRequest(username="netpulse-admin", password="plaintext-input")
    assert login.password.get_secret_value() == "plaintext-input"
    assert "plaintext-input" not in repr(login)

    with pytest.raises(ValidationError):
        UserResponse(
            id=1,
            username="netpulse-admin",
            role="owner",
            is_active=True,
            created_at=user.created_at,
        )
    with pytest.raises(ValidationError):
        UserResponse.model_validate({**response_data, "hashed_password": "forbidden"})
