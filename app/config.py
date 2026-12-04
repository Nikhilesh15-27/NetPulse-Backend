import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"
load_dotenv(ENV_FILE)


def _get_or_create_jwt_secret() -> str:
    secret = os.environ.get("JWT_SECRET_KEY")
    if secret is None:
        secret = secrets.token_urlsafe(48)
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
        descriptor = os.open(ENV_FILE, flags, 0o600)
        with os.fdopen(descriptor, "a", encoding="utf-8") as env_file:
            if ENV_FILE.stat().st_size:
                env_file.write("\n")
            env_file.write(f"JWT_SECRET_KEY={secret}\n")
        os.chmod(ENV_FILE, 0o600)
        os.environ["JWT_SECRET_KEY"] = secret

    if len(secret) < 32:
        raise RuntimeError("JWT_SECRET_KEY must contain at least 32 characters.")
    return secret


def _get_cors_origins() -> tuple[str, ...]:
    configured = os.environ.get(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    origins = tuple(origin.strip().rstrip("/") for origin in configured.split(","))
    if not origins or any(
        not origin.startswith(("http://", "https://")) for origin in origins
    ):
        raise RuntimeError(
            "CORS_ORIGINS must be a comma-separated list of HTTP(S) origins."
        )
    return origins


JWT_SECRET_KEY = _get_or_create_jwt_secret()
JWT_ALGORITHM = "HS256"
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.environ.get("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)
if JWT_ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
    raise RuntimeError("JWT_ACCESS_TOKEN_EXPIRE_MINUTES must be positive.")

CORS_ORIGINS = _get_cors_origins()
