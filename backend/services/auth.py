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
    roles = payload.get("roles") or []
    role = payload.get("role") or (roles[0] if roles else "user")
    return User(
        user_id=str(payload.get("user_id") or payload.get("userId") or payload.get("sub") or payload.get("id") or payload.get("_id")),
        name=payload.get("name") or payload.get("fullName") or payload.get("username"),
        email=payload.get("email"),
        role=role,
    )


def is_admin(user: User) -> bool:
    return user.role in settings.auth_admin_roles
