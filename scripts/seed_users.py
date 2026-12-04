import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import ENV_FILE
from app.db.database import Base, SessionLocal, engine
from app.db.models import UserRow
from app.security import hash_password
from dotenv import dotenv_values
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

DEMO_ACCOUNTS = (
    ("admin", "admin", "DEMO_ADMIN_PASSWORD"),
    ("viewer", "viewer", "DEMO_VIEWER_PASSWORD"),
)
PLACEHOLDER_PREFIX = "replace-with-"


def read_demo_passwords(env_file: Path = ENV_FILE) -> dict[str, str]:
    values = dotenv_values(env_file, interpolate=False)
    passwords: dict[str, str] = {}
    for username, _role, variable in DEMO_ACCOUNTS:
        password = values.get(variable)
        if (
            password is None
            or not 12 <= len(password) <= 1024
            or password.isspace()
            or password.startswith(PLACEHOLDER_PREFIX)
        ):
            raise ValueError(
                f"Set {variable} locally in the ignored .env file to a non-placeholder "
                "password of 12 to 1024 characters. Do not share it in chat."
            )
        passwords[username] = password
    if passwords["admin"] == passwords["viewer"]:
        raise ValueError("Set different demo account passwords locally in .env.")
    return passwords


def seed_demo_users(session: Session, env_file: Path = ENV_FILE) -> tuple[int, int]:
    passwords = read_demo_passwords(env_file)
    inserted = skipped = 0
    for username, role, _variable in DEMO_ACCOUNTS:
        existing = session.scalar(select(UserRow).where(UserRow.username == username))
        if existing is not None:
            skipped += 1
            continue
        session.add(
            UserRow(
                username=username,
                hashed_password=hash_password(passwords[username]),
                role=role,
                is_active=True,
            )
        )
        inserted += 1
    session.flush()
    return inserted, skipped


def main() -> int:
    try:
        # Validate before creating tables or writing any records.
        read_demo_passwords()
        Base.metadata.create_all(bind=engine)
        with SessionLocal.begin() as session:
            inserted, skipped = seed_demo_users(session)
    except ValueError as error:
        print(f"Seed not run: {error}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        # SQLAlchemy errors can contain bound parameters, including password hashes.
        print(
            "Seed failed: database operation could not complete; transaction rolled back.",
            file=sys.stderr,
        )
        return 1
    print(f"User seed complete: inserted={inserted}, skipped={skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
