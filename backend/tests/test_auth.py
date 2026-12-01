import jwt

import pytest

from backend.config import settings
from backend.services.auth import is_admin, user_from_token


def test_nest_style_token_claims():
    token = jwt.encode({"sub": "nest-user", "name": "Rayen", "role": "admin"}, settings.auth_jwt_secret, algorithm="HS256")
    user = user_from_token(token)
    assert user.user_id == "nest-user"
    assert user.name == "Rayen"
    assert user.role == "admin"


@pytest.mark.parametrize(
    "claims",
    [
        {"role": "administrator"},
        {"userRole": "superadmin"},
        {"roles": ["user", "super_admin"]},
        {"roles": ["USER", "ADMIN"]},
    ],
)
def test_admin_roles_from_related_auth_services(claims):
    token = jwt.encode({"sub": "admin-user", **claims}, settings.auth_jwt_secret, algorithm="HS256")

    user = user_from_token(token)

    assert is_admin(user)
