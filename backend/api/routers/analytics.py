"""HTTP transport adapter for analytics queries."""
from fastapi import APIRouter, Depends, HTTPException, Query

from backend.models import AuthenticatedUser, DashboardStats, DiagnosisOut, FrameListItem, LiveSessionOut, UserActivityOut, UserSummary, VideoListItem
from backend.modules.analytics.application.service import AnalyticsQueryService
from backend.modules.analytics.infrastructure.mongo import MongoAnalyticsReadModel
from backend.modules.identity.infrastructure.jwt import get_current_user, require_admin
from backend.shared.domain.errors import AccessDeniedError, NotFoundError

router = APIRouter(prefix="/api/stats", tags=["Stats"])


def get_analytics_service() -> AnalyticsQueryService:
    return AnalyticsQueryService(MongoAnalyticsReadModel())


def _http(call):
    try:
        return call()
    except AccessDeniedError as exc:
        raise HTTPException(403, str(exc)) from exc
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/dashboard", response_model=DashboardStats)
async def dashboard(user_id: str | None = Query(None), current_user: AuthenticatedUser = Depends(get_current_user), service: AnalyticsQueryService = Depends(get_analytics_service)):
    return DashboardStats(**_http(lambda: service.dashboard(current_user, user_id)))


@router.get("/detections-over-time")
async def detections_over_time(days: int = Query(30, ge=1, le=365), user_id: str | None = Query(None), current_user: AuthenticatedUser = Depends(get_current_user), service: AnalyticsQueryService = Depends(get_analytics_service)):
    return _http(lambda: service.detections_over_time(current_user, user_id, days))


@router.get("/by-class")
async def by_class(user_id: str | None = Query(None), current_user: AuthenticatedUser = Depends(get_current_user), service: AnalyticsQueryService = Depends(get_analytics_service)):
    return _http(lambda: service.by_class(current_user, user_id))


@router.get("/daily")
async def daily(days: int = Query(7, ge=1, le=90), user_id: str | None = Query(None), current_user: AuthenticatedUser = Depends(get_current_user), service: AnalyticsQueryService = Depends(get_analytics_service)):
    return _http(lambda: service.daily(current_user, user_id, days))


@router.get("/sessions")
async def sessions(user_id: str | None = Query(None), current_user: AuthenticatedUser = Depends(get_current_user), service: AnalyticsQueryService = Depends(get_analytics_service)):
    return _http(lambda: service.sessions(current_user, user_id))


@router.get("/users", response_model=list[UserSummary])
async def users(current_user: AuthenticatedUser = Depends(require_admin), service: AnalyticsQueryService = Depends(get_analytics_service)):
    return [UserSummary(**item) for item in _http(lambda: service.users(current_user))]


@router.get("/users/{user_id}", response_model=UserSummary)
async def user_summary(user_id: str, current_user: AuthenticatedUser = Depends(get_current_user), service: AnalyticsQueryService = Depends(get_analytics_service)):
    return UserSummary(**_http(lambda: service.user_summary(current_user, user_id)))


@router.get("/users/{user_id}/activity", response_model=UserActivityOut)
async def activity(user_id: str, limit: int = Query(5, ge=1, le=50), current_user: AuthenticatedUser = Depends(get_current_user), service: AnalyticsQueryService = Depends(get_analytics_service)):
    value = _http(lambda: service.activity(current_user, user_id, limit))
    return UserActivityOut(user=UserSummary(**value["user"]), recent_videos=[VideoListItem(**item) for item in value["recent_videos"]], recent_frames=[FrameListItem(**item) for item in value["recent_frames"]], recent_sessions=[LiveSessionOut(**item) for item in value["recent_sessions"]], recent_diagnoses=[DiagnosisOut(**item) for item in value["recent_diagnoses"]])
