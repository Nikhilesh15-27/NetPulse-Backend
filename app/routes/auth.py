import structlog
from app.auth import CurrentUserDependency
from app.db.database import SessionDependency
from app.db.models import UserRow
from app.schemas import LoginRequest, TokenResponse, UserResponse
from app.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    verify_password,
)
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

router = APIRouter(prefix="/auth", tags=["authentication"])
logger = structlog.get_logger(__name__)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, session: SessionDependency) -> TokenResponse:
    user = session.scalar(
        select(UserRow).where(UserRow.username == payload.username)
    )
    password = payload.password.get_secret_value()

    if user is None:
        verify_password(password, DUMMY_PASSWORD_HASH)
        raise _invalid_credentials()

    password_is_valid = verify_password(password, user.hashed_password)
    if not password_is_valid or not user.is_active:
        raise _invalid_credentials()

    logger.info("user_login_succeeded", user_id=user.id)
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: CurrentUserDependency,
) -> UserResponse:
    return UserResponse.model_validate(current_user)


def _invalid_credentials() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
