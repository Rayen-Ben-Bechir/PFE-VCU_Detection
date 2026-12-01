"""Regression tests for the shared JWT authorization boundary."""
import unittest

from fastapi import HTTPException

from backend.models import AuthenticatedUser
from backend.modules.identity.infrastructure.jwt import require_admin


class RequireAdminTests(unittest.TestCase):
    def test_rejects_user_without_role_or_admin_claim(self):
        with self.assertRaises(HTTPException) as raised:
            require_admin(AuthenticatedUser(user_id="ordinary-user"))
        self.assertEqual(raised.exception.status_code, 403)

    def test_accepts_configured_admin_role(self):
        user = AuthenticatedUser(user_id="admin-user", role="admin")
        self.assertIs(require_admin(user), user)

    def test_accepts_trusted_admin_claim(self):
        user = AuthenticatedUser(user_id="claim-admin", claims={"admin": True})
        self.assertIs(require_admin(user), user)
