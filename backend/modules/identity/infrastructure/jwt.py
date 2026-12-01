"""
JWT authentication helpers for the road damage backend.
"""
from __future__ import annotations

from typing import Any, Optional

import jwt
from fastapi import Depends, HTTPException, WebSocket, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError

from backend.config import (
    AUTH_ADMIN_ROLES,
    AUTH_JWT_ALGORITHM,
    AUTH_JWT_AUDIENCE,
    AUTH_JWT_ISSUER,
    AUTH_JWT_PUBLIC_KEY,
    AUTH_JWT_SECRET,
)
from backend.models import AuthenticatedUser

bearer_scheme = HTTPBearer(auto_error=False)


def _auth_key() -> str:
    algorithm = AUTH_JWT_ALGORITHM.upper()
    if algorithm.startswith(("RS", "ES", "PS")):
        key = AUTH_JWT_PUBLIC_KEY.strip()
    else:
        key = AUTH_JWT_SECRET.strip()

    if not key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="JWT auth is not configured. Set the shared secret or public key.",
        )
    return key


def _coerce_str(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        stripped = value.strip()
        return stripped or None
    return str(value)


def _first_claim(payload: dict[str, Any], *keys: str) -> Optional[str]:
    for key in keys:
        value = payload.get(key)
        if value is None:
            continue
        if isinstance(value, list):
            if not value:
                continue
            value = value[0]
        coerced = _coerce_str(value)
        if coerced:
            return coerced
    return None


def decode_jwt(token: str) -> dict[str, Any]:
    algorithm = AUTH_JWT_ALGORITHM.upper()
    options: dict[str, Any] = {}
    audience = AUTH_JWT_AUDIENCE
    issuer = AUTH_JWT_ISSUER
    if audience is None:
        options["verify_aud"] = False
    if issuer is None:
        options["verify_iss"] = False

    try:
        return jwt.decode(
            token,
            _auth_key(),
            algorithms=[algorithm],
            audience=audience,
            issuer=issuer,
            options=options,
        )
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def user_from_claims(payload: dict[str, Any]) -> AuthenticatedUser:
    user_id = _first_claim(payload, "user_id", "userId", "sub", "id", "_id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is missing a user identifier",
            headers={"WWW-Authenticate": "Bearer"},
        )

    role = _first_claim(payload, "role", "userRole")
    if role is None and isinstance(payload.get("roles"), list):
        role = _coerce_str(payload["roles"][0]) if payload["roles"] else None

    name = _first_claim(payload, "name", "fullName", "username")
    email = _first_claim(payload, "email")

    return AuthenticatedUser(
        user_id=user_id,
        name=name,
        email=email,
        role=role,
        claims=payload,
    )


def get_user_from_token(token: str) -> AuthenticatedUser:
    payload = decode_jwt(token)
    return user_from_claims(payload)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthenticatedUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return get_user_from_token(credentials.credentials)


def require_admin(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
    # Absence of a role is never an authorization grant.  Keep the configured
    # role aliases as part of the shared NestJS/FastAPI contract.
    role = (user.role or "").strip().lower()
    if not user.is_admin and role not in AUTH_ADMIN_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return user


def owner_fields(user: AuthenticatedUser) -> dict[str, Any]:
    return {
        "user_id": user.user_id,
        "user_name": user.name,
        "user_email": user.email,
        "user_role": user.role,
    }


def is_doc_owned_by_user(doc: dict[str, Any], user: AuthenticatedUser) -> bool:
    owner_id = _coerce_str(doc.get("user_id"))
    if owner_id is None:
        return user.is_admin
    return owner_id == user.user_id or user.is_admin


def apply_owner_filter(query: dict[str, Any], user: AuthenticatedUser) -> dict[str, Any]:
    if user.is_admin:
        return query
    scoped = dict(query)
    scoped["user_id"] = user.user_id
    return scoped


def token_from_websocket(websocket: WebSocket) -> Optional[str]:
    auth_header = websocket.headers.get("authorization")
    if auth_header and auth_header.lower().startswith("bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        if token:
            return token

    # Browsers cannot set arbitrary WebSocket headers.  The client therefore
    # sends ``Sec-WebSocket-Protocol: jwt, <access-token>`` and the server
    # accepts the harmless ``jwt`` subprotocol. Unlike a query parameter this
    # keeps credentials out of URLs, browser history, and ordinary access logs.
    requested_protocols = [item.strip() for item in websocket.headers.get("sec-websocket-protocol", "").split(",")]
    if len(requested_protocols) >= 2 and requested_protocols[0].lower() == "jwt" and requested_protocols[1]:
        return requested_protocols[1]

    return None


def get_websocket_user(websocket: WebSocket) -> AuthenticatedUser:
    token = token_from_websocket(websocket)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return get_user_from_token(token)
