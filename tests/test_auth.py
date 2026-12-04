from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
import jwt
import pytest
from app.config import JWT_SECRET_KEY
from app.db.models import AlertRow, DeviceRow, UserRow
from app.main import app
from app.security import create_access_token, hash_password
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session


@pytest.fixture
def anonymous_client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def create_user(
    engine: Engine,
    username: str,
    password: str = "correct horse battery staple",
    role: str = "viewer",
    is_active: bool = True,
    hashed_password: str | None = None,
) -> UserRow:
    with Session(engine) as session:
        user = UserRow(
            username=username,
            hashed_password=hashed_password or hash_password(password),
            role=role,
            is_active=is_active,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        session.expunge(user)
        return user


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_login_returns_bearer_token_and_me_returns_safe_profile(
    anonymous_client: TestClient,
    database_engine: Engine,
) -> None:
    user = create_user(database_engine, "profile-admin", role="admin")

    response = anonymous_client.post(
        "/auth/login",
        json={"username": user.username, "password": "correct horse battery staple"},
    )

    assert response.status_code == 200
    token_response = response.json()
    assert token_response["token_type"] == "bearer"
    assert token_response["access_token"]
    assert "correct horse battery staple" not in response.text

    profile = anonymous_client.get(
        "/auth/me",
        headers=auth_header(token_response["access_token"]),
    )
    assert profile.status_code == 200
    profile_data = profile.json()
    assert profile_data == {
        "id": user.id,
        "username": "profile-admin",
        "role": "admin",
        "is_active": True,
        "created_at": user.created_at.isoformat().replace("+00:00", "Z"),
    }
    assert "hashed_password" not in profile.json()
    assert "correct horse battery staple" not in profile.text


def test_invalid_credentials_are_generic_and_malformed_hash_is_safe(
    anonymous_client: TestClient,
    database_engine: Engine,
) -> None:
    create_user(database_engine, "known-user")
    create_user(
        database_engine,
        "malformed-hash-user",
        hashed_password="not-a-valid-argon2-hash",
    )
    cases = (
        ("known-user", "wrong password"),
        ("unknown-user", "wrong password"),
        ("malformed-hash-user", "correct horse battery staple"),
    )

    responses = [
        anonymous_client.post(
            "/auth/login",
            json={"username": username, "password": password},
        )
        for username, password in cases
    ]

    assert [response.status_code for response in responses] == [401, 401, 401]
    assert [response.json() for response in responses] == [
        {"detail": "Could not validate credentials"}
    ] * len(responses)
    assert all(
        response.headers["WWW-Authenticate"] == "Bearer" for response in responses
    )
    assert all("wrong password" not in response.text for response in responses)


def test_inactive_user_cannot_login(
    anonymous_client: TestClient,
    database_engine: Engine,
) -> None:
    user = create_user(database_engine, "inactive-user", is_active=False)

    response = anonymous_client.post(
        "/auth/login",
        json={"username": user.username, "password": "correct horse battery staple"},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Could not validate credentials"}
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_login_and_documentation_routes_are_public(
    anonymous_client: TestClient,
    database_engine: Engine,
) -> None:
    user = create_user(database_engine, "public-login")

    assert anonymous_client.get("/health").status_code == 200
    assert anonymous_client.get("/docs").status_code == 200
    assert anonymous_client.get("/openapi.json").status_code == 200
    assert (
        anonymous_client.post(
            "/auth/login",
            json={"username": user.username, "password": "correct horse battery staple"},
        ).status_code
        == 200
    )


def test_missing_and_malformed_tokens_get_generic_bearer_401(
    anonymous_client: TestClient,
) -> None:
    protected_paths = (
        "/auth/me",
        "/devices",
        "/devices/summary",
        "/devices/RTR-201",
        "/devices/RTR-201/probe",
        "/alerts",
        "/analytics/devices",
    )
    for path in protected_paths:
        response = anonymous_client.get(path)
        assert response.status_code == 401, path
        assert response.json() == {"detail": "Could not validate credentials"}
        assert response.headers["WWW-Authenticate"] == "Bearer"

    malformed = anonymous_client.get(
        "/devices",
        headers={"Authorization": "Bearer not-a-jwt"},
    )
    assert malformed.status_code == 401
    assert malformed.headers["WWW-Authenticate"] == "Bearer"


def test_expired_tampered_missing_claim_and_wrong_algorithm_tokens_are_rejected(
    anonymous_client: TestClient,
    database_engine: Engine,
) -> None:
    user = create_user(database_engine, "token-subject")
    now = datetime.now(UTC)
    expired = jwt.encode(
        {
            "sub": str(user.id),
            "iat": now - timedelta(hours=1),
            "exp": now - timedelta(minutes=1),
        },
        JWT_SECRET_KEY,
        algorithm="HS256",
    )
    missing_exp = jwt.encode(
        {"sub": str(user.id), "iat": now},
        JWT_SECRET_KEY,
        algorithm="HS256",
    )
    missing_iat = jwt.encode(
        {
            "sub": str(user.id),
            "exp": now + timedelta(minutes=5),
        },
        JWT_SECRET_KEY,
        algorithm="HS256",
    )
    missing_sub = jwt.encode(
        {
            "iat": now,
            "exp": now + timedelta(minutes=5),
        },
        JWT_SECRET_KEY,
        algorithm="HS256",
    )
    wrong_algorithm = jwt.encode(
        {
            "sub": str(user.id),
            "iat": now,
            "exp": now + timedelta(minutes=5),
        },
        JWT_SECRET_KEY,
        algorithm="HS512",
    )
    valid = create_access_token(user.id)
    payload, signature = valid.rsplit(".", 1)
    tampered = f"{payload}.{'A' if signature[0] != 'A' else 'B'}{signature[1:]}"

    for token in (
        expired,
        missing_exp,
        missing_iat,
        missing_sub,
        wrong_algorithm,
        tampered,
    ):
        response = anonymous_client.get("/auth/me", headers=auth_header(token))
        assert response.status_code == 401
        assert response.json() == {"detail": "Could not validate credentials"}
        assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize("operation", ["deactivate", "delete"])
def test_tokens_for_inactive_or_deleted_users_are_rejected(
    anonymous_client: TestClient,
    database_engine: Engine,
    operation: str,
) -> None:
    user = create_user(database_engine, f"user-{operation}", role="admin")
    token = create_access_token(user.id)
    with Session(database_engine) as session:
        stored_user = session.get(UserRow, user.id)
        assert stored_user is not None
        if operation == "deactivate":
            stored_user.is_active = False
        else:
            session.delete(stored_user)
        session.commit()

    response = anonymous_client.get("/auth/me", headers=auth_header(token))
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_admin_can_write_and_viewer_can_read_but_not_write(
    anonymous_client: TestClient,
    database_engine: Engine,
) -> None:
    admin = create_user(database_engine, "write-admin", role="admin")
    viewer = create_user(database_engine, "read-viewer")
    admin_headers = auth_header(create_access_token(admin.id))
    viewer_headers = auth_header(create_access_token(viewer.id))
    payload = {
        "name": "auth-test-router",
        "device_type": "router",
        "ip_address": "192.0.2.181",
    }

    created = anonymous_client.post(
        "/devices",
        json=payload,
        headers=admin_headers,
    )
    assert created.status_code == 201
    device_id = created.json()["device_id"]

    read_paths = (
        "/auth/me",
        "/devices",
        "/devices/summary",
        f"/devices/{device_id}",
        f"/devices/{device_id}/probe",
        "/alerts",
        "/analytics/devices",
    )
    for path in read_paths:
        response = anonymous_client.get(path, headers=viewer_headers)
        assert response.status_code == 200, path

    viewer_create = anonymous_client.post(
        "/devices",
        json={**payload, "name": "viewer-attempt"},
        headers=viewer_headers,
    )
    viewer_patch = anonymous_client.patch(
        f"/devices/{device_id}/status",
        json={"status": "offline"},
        headers=viewer_headers,
    )
    assert viewer_create.status_code == 403
    assert viewer_patch.status_code == 403
    assert anonymous_client.get("/devices", headers=admin_headers).json() == [
        created.json()
    ]

    admin_patch = anonymous_client.patch(
        f"/devices/{device_id}/status",
        json={"status": "offline"},
        headers=admin_headers,
    )
    assert admin_patch.status_code == 200
    assert admin_patch.json()["status"] == "offline"


def test_authorization_uses_current_database_role(
    anonymous_client: TestClient,
    database_engine: Engine,
) -> None:
    user = create_user(database_engine, "role-changed", role="admin")
    token = create_access_token(user.id)
    with Session(database_engine) as session:
        stored_user = session.get(UserRow, user.id)
        assert stored_user is not None
        stored_user.role = "viewer"
        session.commit()

    response = anonymous_client.post(
        "/devices",
        json={
            "name": "role-change-router",
            "device_type": "router",
            "ip_address": "192.0.2.182",
        },
        headers=auth_header(token),
    )
    assert response.status_code == 403


def test_probe_is_simulated_and_does_not_change_database_records(
    anonymous_client: TestClient,
    database_engine: Engine,
) -> None:
    admin = create_user(database_engine, "probe-admin", role="admin")
    headers = auth_header(create_access_token(admin.id))
    created = anonymous_client.post(
        "/devices",
        json={
            "name": "probe-side-effect-router",
            "device_type": "router",
            "ip_address": "192.0.2.183",
        },
        headers=headers,
    )
    assert created.status_code == 201
    device_id = created.json()["device_id"]

    with Session(database_engine) as session:
        before = (
            session.scalar(select(func.count()).select_from(DeviceRow)),
            session.scalar(select(func.count()).select_from(AlertRow)),
        )

    probe = anonymous_client.get(
        f"/devices/{device_id}/probe",
        headers=headers,
    )
    assert probe.status_code == 200
    assert probe.json()["simulated"] is True

    with Session(database_engine) as session:
        after = (
            session.scalar(select(func.count()).select_from(DeviceRow)),
            session.scalar(select(func.count()).select_from(AlertRow)),
        )
    assert after == before


def test_overlong_search_and_invalid_login_input_do_not_echo_password(
    anonymous_client: TestClient,
    database_engine: Engine,
) -> None:
    long_search = "search-marker-" * 20
    user = create_user(database_engine, "search-validation-user")
    search_response = anonymous_client.get(
        "/devices",
        params={"search": long_search},
        headers=auth_header(create_access_token(user.id)),
    )
    assert search_response.status_code == 422
    assert long_search not in search_response.text

    login_response = anonymous_client.post(
        "/auth/login",
        json={
            "username": "do-not-return-this-password",
            "password": {"untrusted": "do-not-return-this-password"},
        },
    )
    assert login_response.status_code == 422
    assert "do-not-return-this-password" not in login_response.text


@pytest.mark.parametrize("origin", ["http://localhost:5173", "http://127.0.0.1:5173"])
def test_cors_is_limited_to_configured_frontend_origins(
    anonymous_client: TestClient,
    origin: str,
) -> None:
    allowed = anonymous_client.options(
        "/devices",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization,content-type,x-request-id",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers["Access-Control-Allow-Origin"] == origin
    assert "GET" in allowed.headers["Access-Control-Allow-Methods"]
    allowed_headers = allowed.headers["Access-Control-Allow-Headers"].casefold()
    assert "authorization" in allowed_headers
    assert "content-type" in allowed_headers
    assert "x-request-id" in allowed_headers
    assert allowed.headers.get("Access-Control-Allow-Credentials") is None

    rejected = anonymous_client.options(
        "/devices",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "Access-Control-Allow-Origin" not in rejected.headers


def test_security_headers_are_present_on_public_and_preflight_responses(
    anonymous_client: TestClient,
) -> None:
    for response in (
        anonymous_client.get("/health"),
        anonymous_client.options(
            "/devices",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            },
        ),
    ):
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["X-Frame-Options"] == "DENY"
        assert (
            response.headers["Referrer-Policy"]
            == "strict-origin-when-cross-origin"
        )


def test_password_verification_handles_malformed_hash_and_dummy_hash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app import security

    calls: list[str] = []
    original_verify = security._password_hash.verify

    def tracking_verify(password: str, stored_hash: str) -> bool:
        calls.append(stored_hash)
        return original_verify(password, stored_hash)

    monkeypatch.setattr(security._password_hash, "verify", tracking_verify)

    assert security.verify_password("any-password", "not-an-argon2-hash") is False
    assert calls[-1] == security.DUMMY_PASSWORD_HASH
    assert security.verify_password("unknown-user-password", security.DUMMY_PASSWORD_HASH) is False
    assert calls[-1] == security.DUMMY_PASSWORD_HASH


def test_login_query_uses_bound_parameters_and_never_authenticates_sql_text(
    anonymous_client: TestClient, database_engine: Engine,
) -> None:
    from sqlalchemy import event

    statements: list[str] = []

    def record_statement(_connection, _cursor, statement, _parameters, _context, _many):
        statements.append(statement)

    event.listen(database_engine, "before_cursor_execute", record_statement)
    try:
        response = anonymous_client.post("/auth/login", json={
            "username": "' OR 1=1 --", "password": "isolated-query-password",
        })
    finally:
        event.remove(database_engine, "before_cursor_execute", record_statement)
    assert response.status_code == 401
    user_queries = [statement for statement in statements if "users.username" in statement]
    assert user_queries
    assert all("' OR 1=1 --" not in statement for statement in user_queries)
    assert any("?" in statement for statement in user_queries)


def test_login_logs_and_validation_do_not_disclose_credentials(
    anonymous_client: TestClient, database_engine: Engine,
) -> None:
    import io
    import logging

    from app.logging_config import configure_logging

    password = "isolated-log-redaction-password"
    user = create_user(database_engine, "log-check-user", password=password)
    configure_logging()
    handler = next(
        handler for handler in logging.getLogger("app").handlers
        if getattr(handler, "_netpulse_json_handler", False)
    )
    output = io.StringIO()
    previous_stream = handler.setStream(output)
    try:
        response = anonymous_client.post("/auth/login", json={
            "username": user.username, "password": password,
        })
        assert response.status_code == 200
        invalid = anonymous_client.post("/auth/login", json={
            "username": user.username, "password": {"secret": password},
        })
        assert invalid.status_code == 422
    finally:
        handler.setStream(previous_stream)
    logs = output.getvalue()
    assert "user_login_succeeded" in logs
    assert password not in logs + invalid.text
    assert user.hashed_password not in logs
    assert response.json()["access_token"] not in logs
