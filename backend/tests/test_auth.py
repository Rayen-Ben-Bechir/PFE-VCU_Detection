import jwt

from backend.services.auth import user_from_token


def test_nest_style_token_claims():
    token = jwt.encode({"sub": "nest-user", "name": "Rayen", "role": "admin"}, "SECRET", algorithm="HS256")
    user = user_from_token(token)
    assert user.user_id == "nest-user"
    assert user.name == "Rayen"
    assert user.role == "admin"
