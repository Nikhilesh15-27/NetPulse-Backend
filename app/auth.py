from typing import Annotated

import jwt
from app.db.database import SessionDependency
from app.db.models import UserRow
from app.security import decode_access_token
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

_bearer_scheme = HTTPBearer(auto_error=False)
BearerCredentials = Annotated[
    HTTPAuthorizationCredentials | None,
    Depends(_bearer_scheme),
]


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: BearerCredentials,
    session: SessionDependency,
) -> UserRow:
    if credentials is None or credentials.scheme.casefold() != "bearer":
        raise _unauthorized()

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError, OverflowError):
        raise _unauthorized() from None

    user = session.scalar(select(UserRow).where(UserRow.id == user_id))
    if user is None or not user.is_active:
        raise _unauthorized()
    return user


CurrentUserDependency = Annotated[UserRow, Depends(get_current_user)]


def require_admin(current_user: CurrentUserDependency) -> UserRow:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator role required",
        )
    return current_user


AdminDependency = Annotated[UserRow, Depends(require_admin)]
