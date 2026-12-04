from pathlib import Path

import pytest
from app.db.models import UserRow
from app.security import verify_password
from scripts.seed_users import main, read_demo_passwords, seed_demo_users
from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session


@pytest.fixture
def demo_env(tmp_path: Path) -> Path:
    path = tmp_path / ".env"
    path.write_text(
        "DEMO_ADMIN_PASSWORD=isolated-admin-password\n"
        "DEMO_VIEWER_PASSWORD=isolated-viewer-password\n",
        encoding="utf-8",
    )
    return path


def test_seed_creates_active_roles_and_argon2_hashes(
    database_engine: Engine, demo_env: Path,
) -> None:
    with Session(database_engine) as session, session.begin():
        assert seed_demo_users(session, demo_env) == (2, 0)
        users = session.scalars(select(UserRow).order_by(UserRow.username)).all()
        assert [(user.username, user.role, user.is_active) for user in users] == [
            ("admin", "admin", True),
            ("viewer", "viewer", True),
        ]
        for user in users:
            assert user.hashed_password.startswith("$argon2")
            assert verify_password(
                f"isolated-{user.username}-password", user.hashed_password,
            )
            assert user.created_at.utcoffset().total_seconds() == 0


def test_seed_twice_preserves_existing_account_state(
    database_engine: Engine, demo_env: Path,
) -> None:
    with Session(database_engine) as session, session.begin():
        assert seed_demo_users(session, demo_env) == (2, 0)
    with Session(database_engine) as session, session.begin():
        admin = session.scalar(select(UserRow).where(UserRow.username == "admin"))
        assert admin is not None
        admin.role = "viewer"
        admin.is_active = False
        before = (admin.id, admin.hashed_password, admin.created_at)
    demo_env.write_text(
        "DEMO_ADMIN_PASSWORD=different-admin-password\n"
        "DEMO_VIEWER_PASSWORD=different-viewer-password\n",
        encoding="utf-8",
    )
    with Session(database_engine) as session, session.begin():
        assert seed_demo_users(session, demo_env) == (0, 2)
        admin = session.scalar(select(UserRow).where(UserRow.username == "admin"))
        assert admin is not None
        assert (admin.id, admin.hashed_password, admin.created_at) == before
        assert (admin.role, admin.is_active) == ("viewer", False)
        assert len(session.scalars(select(UserRow)).all()) == 2


def test_partial_seed_preserves_unrelated_users(
    database_engine: Engine, demo_env: Path,
) -> None:
    with Session(database_engine) as session, session.begin():
        session.add(UserRow(username="learner", hashed_password="untouched", role="admin"))
        session.add(UserRow(username="admin", hashed_password="existing", role="admin"))
    with Session(database_engine) as session, session.begin():
        assert seed_demo_users(session, demo_env) == (1, 1)
        learner = session.scalar(select(UserRow).where(UserRow.username == "learner"))
        assert learner is not None
        assert learner.hashed_password == "untouched"
        assert len(session.scalars(select(UserRow)).all()) == 3


@pytest.mark.parametrize(
    "password",
    [None, "", "short", " " * 12, "x" * 1025, "replace-with-your-local-admin-password"],
)
def test_bad_password_settings_fail_before_any_insert(
    database_engine: Engine, tmp_path: Path, password: str | None,
) -> None:
    path = tmp_path / ".env"
    contents = "DEMO_VIEWER_PASSWORD=isolated-viewer-password\n"
    if password is not None:
        contents += f'DEMO_ADMIN_PASSWORD="{password}"\n'
    path.write_text(contents, encoding="utf-8")
    with Session(database_engine) as session:
        with pytest.raises(ValueError, match="DEMO_ADMIN_PASSWORD"):
            seed_demo_users(session, path)
        assert session.scalars(select(UserRow)).all() == []


def test_passwords_must_differ_and_are_read_literally(tmp_path: Path) -> None:
    path = tmp_path / ".env"
    path.write_text(
        "DEMO_ADMIN_PASSWORD=same-isolated-password\n"
        "DEMO_VIEWER_PASSWORD=same-isolated-password\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="different"):
        read_demo_passwords(path)
    path.write_text(
        "DEMO_ADMIN_PASSWORD='literal-${NOT_EXPANDED}-admin'\n"
        "DEMO_VIEWER_PASSWORD=isolated-viewer-password\n",
        encoding="utf-8",
    )
    assert read_demo_passwords(path)["admin"] == "literal-${NOT_EXPANDED}-admin"


def test_cli_output_never_contains_passwords_or_hashes(
    database_engine: Engine, demo_env: Path,
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    from scripts import seed_users
    from sqlalchemy.orm import sessionmaker

    original_read = seed_users.read_demo_passwords
    monkeypatch.setattr(seed_users, "engine", database_engine)
    monkeypatch.setattr(seed_users, "SessionLocal", sessionmaker(bind=database_engine))
    monkeypatch.setattr(
        seed_users, "read_demo_passwords", lambda *_args: original_read(demo_env),
    )
    assert main() == 0
    assert main() == 0
    output = capsys.readouterr()
    assert output.out.splitlines() == [
        "User seed complete: inserted=2, skipped=0",
        "User seed complete: inserted=0, skipped=2",
    ]
    assert "password" not in output.out
    assert "$argon2" not in output.out
    assert output.err == ""


def test_cli_rejects_missing_settings_without_database_changes(
    database_engine: Engine, tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    from scripts import seed_users

    original_read = seed_users.read_demo_passwords
    monkeypatch.setattr(
        seed_users, "read_demo_passwords",
        lambda: original_read(tmp_path / "missing.env"),
    )
    assert main() == 1
    output = capsys.readouterr()
    assert "Set DEMO_ADMIN_PASSWORD locally" in output.err
    assert output.out == ""
    with Session(database_engine) as session:
        assert session.scalars(select(UserRow)).all() == []


def test_seeded_accounts_login_and_enforce_roles_without_changing_original_data(
    database_engine: Engine, demo_env: Path,
) -> None:
    from datetime import UTC, datetime

    from app.db.models import AlertRow, DeviceRow
    from app.device_ids import parse_device_id
    from app.main import app
    from fastapi.testclient import TestClient

    original_id = parse_device_id("RTR-201")
    with Session(database_engine) as session, session.begin():
        session.add(DeviceRow(
            device_id=original_id, name="existing-learner-router",
            device_type="router", ip_address="10.0.0.19", status="online",
        ))
        session.add(AlertRow(
            device_id=original_id, message="original learner alert",
            timestamp=datetime.now(UTC),
        ))
        assert seed_demo_users(session, demo_env) == (2, 0)
    with Session(database_engine) as session, session.begin():
        assert seed_demo_users(session, demo_env) == (0, 2)

    with TestClient(app) as client:
        headers = {}
        for username, role in (("admin", "admin"), ("viewer", "viewer")):
            login = client.post("/auth/login", json={
                "username": username, "password": f"isolated-{username}-password",
            })
            assert login.status_code == 200
            headers[role] = {"Authorization": f"Bearer {login.json()['access_token']}"}
            profile = client.get("/auth/me", headers=headers[role])
            assert profile.status_code == 200
            assert profile.json()["username"] == username
            assert profile.json()["role"] == role
            assert set(profile.json()) == {
                "id", "username", "role", "is_active", "created_at",
            }
        payload = {
            "name": "isolated-seed-test", "device_type": "switch",
            "ip_address": "10.0.0.20",
        }
        assert client.post("/devices", json=payload, headers=headers["viewer"]).status_code == 403
        created = client.post("/devices", json=payload, headers=headers["admin"])
        assert created.status_code == 201
        path = f"/devices/{created.json()['device_id']}/status"
        assert client.patch(path, json={"status": "offline"}, headers=headers["viewer"]).status_code == 403
        updated = client.patch(path, json={"status": "offline"}, headers=headers["admin"])
        assert updated.status_code == 200
        assert updated.json()["status"] == "offline"
    with Session(database_engine) as session:
        original = session.get(DeviceRow, original_id)
        assert original is not None
        assert original.name == "existing-learner-router"
        assert original.status == "online"
        messages = session.scalars(select(AlertRow.message)).all()
        assert messages.count("original learner alert") == 1
        assert len(messages) == 2


def test_cli_rolls_back_and_redacts_database_errors(
    database_engine: Engine,
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    from scripts import seed_users
    from sqlalchemy.exc import IntegrityError
    from sqlalchemy.orm import sessionmaker

    def failing_seed(session: Session) -> tuple[int, int]:
        session.add(UserRow(
            username="rolled-back", hashed_password="sensitive-hash-marker", role="admin",
        ))
        session.flush()
        raise IntegrityError(
            "sensitive-statement-marker", {}, ValueError("sensitive-password-marker"),
        )

    monkeypatch.setattr(seed_users, "engine", database_engine)
    monkeypatch.setattr(seed_users, "SessionLocal", sessionmaker(bind=database_engine))
    monkeypatch.setattr(seed_users, "read_demo_passwords", lambda: {})
    monkeypatch.setattr(seed_users, "seed_demo_users", failing_seed)
    assert main() == 1
    output = capsys.readouterr()
    assert "transaction rolled back" in output.err
    assert "sensitive-" not in output.out + output.err
    with Session(database_engine) as session:
        assert session.scalars(select(UserRow)).all() == []
