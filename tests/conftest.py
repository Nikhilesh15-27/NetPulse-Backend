from collections.abc import Iterator
from pathlib import Path

import app.main
import pytest
from app.db import database
from app.db.database import Base
from app.db.models import UserRow
from app.security import create_access_token
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker


def create_test_admin(engine: Engine) -> str:
    with Session(engine) as session:
        user = UserRow(
            username="existing-test-admin",
            hashed_password="unused-test-hash",
            role="admin",
            is_active=True,
        )
        session.add(user)
        session.commit()
        return create_access_token(user.id)


@pytest.fixture
def admin_token(database_engine: Engine) -> str:
    return create_test_admin(database_engine)


@pytest.fixture(autouse=True)
def database_engine(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Engine]:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}",
        connect_args={"check_same_thread": False},
    )
    try:
        Base.metadata.create_all(bind=engine)
        monkeypatch.setattr(database, "engine", engine)
        monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))
        monkeypatch.setattr(app.main, "engine", engine)
        yield engine
    finally:
        engine.dispose()
