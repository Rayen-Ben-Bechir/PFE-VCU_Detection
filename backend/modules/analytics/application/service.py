"""Authorization-aware analytics query use cases."""
from __future__ import annotations

from typing import Any

from backend.models import AuthenticatedUser
from backend.modules.analytics.domain.contracts import AnalyticsReadModel
from backend.shared.domain.errors import AccessDeniedError, NotFoundError


class AnalyticsQueryService:
    def __init__(self, read_model: AnalyticsReadModel) -> None:
        self.read_model = read_model

    @staticmethod
    def scope(user: AuthenticatedUser, requested_user_id: str | None) -> dict[str, Any]:
        if user.is_admin:
            return {"user_id": requested_user_id} if requested_user_id else {}
        if requested_user_id and requested_user_id != user.user_id:
            raise AccessDeniedError("Admin access required")
        return {"user_id": user.user_id}

    def dashboard(self, user: AuthenticatedUser, user_id: str | None) -> dict[str, Any]:
        return self.read_model.dashboard(self.scope(user, user_id))

    def detections_over_time(self, user: AuthenticatedUser, user_id: str | None, days: int) -> dict[str, Any]:
        return self.read_model.detections_over_time(self.scope(user, user_id), days=days)

    def by_class(self, user: AuthenticatedUser, user_id: str | None) -> dict[str, Any]:
        return self.read_model.by_class(self.scope(user, user_id))

    def daily(self, user: AuthenticatedUser, user_id: str | None, days: int) -> dict[str, Any]:
        return self.read_model.daily(self.scope(user, user_id), days=days)

    def sessions(self, user: AuthenticatedUser, user_id: str | None) -> dict[str, Any]:
        return self.read_model.sessions(self.scope(user, user_id))

    def users(self, user: AuthenticatedUser) -> list[dict[str, Any]]:
        if not user.is_admin:
            raise AccessDeniedError("Admin access required")
        return self.read_model.user_summaries()

    def user_summary(self, user: AuthenticatedUser, user_id: str) -> dict[str, Any]:
        if not user.is_admin and user_id != user.user_id:
            raise AccessDeniedError("Admin access required")
        for summary in self.read_model.user_summaries():
            if summary["user_id"] == user_id:
                return summary
        if user.user_id == user_id:
            return {"user_id": user_id, "name": user.name, "email": user.email, "role": user.role}
        raise NotFoundError("User not found")

    def activity(self, user: AuthenticatedUser, user_id: str, limit: int) -> dict[str, Any]:
        summary = self.user_summary(user, user_id)
        return {"user": summary, **self.read_model.activity(user_id, limit=limit)}
