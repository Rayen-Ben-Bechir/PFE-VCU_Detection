from __future__ import annotations

from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..config import settings


@dataclass(frozen=True)
class User:
    user_id: str = "development-user"
    name: str | None = None
    email: str | None = None
    role: str = "user"
    roles: tuple[str, ...] = ("user",)


bearer = HTTPBearer(auto_error=False)


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> User:
    if credentials is None:
        if settings.auth_required:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
        return User()
    try:
        return user_from_token(credentials.credentials)
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc


def user_from_token(token: str) -> User:
    payload = jwt.decode(token, settings.auth_jwt_secret, algorithms=[settings.auth_jwt_algorithm])
    roles = _token_roles(payload)
    return User(
        user_id=str(payload.get("user_id") or payload.get("userId") or payload.get("sub") or payload.get("id") or payload.get("_id")),
        name=payload.get("name") or payload.get("fullName") or payload.get("username"),
        email=payload.get("email"),
        # Keep this field for callers that display a primary role.  Authorization
        # is deliberately based on all roles below.
        role=roles[0],
        roles=roles,
    )


def is_admin(user: User) -> bool:
    return bool(set(user.roles) & set(settings.auth_admin_roles))


def _token_roles(payload: dict) -> tuple[str, ...]:
    """Return normalized roles from JWT formats used by the related services."""
    raw_roles: list[object] = []
    for claim in ("role", "userRole", "roles"):
        value = payload.get(claim)
        if isinstance(value, (list, tuple, set)):
            raw_roles.extend(value)
        elif value is not None:
            raw_roles.append(value)

    roles = tuple(
        role.strip().lower()
        for role in raw_roles
        if isinstance(role, str) and role.strip()
    )
    return roles or ("user",)
