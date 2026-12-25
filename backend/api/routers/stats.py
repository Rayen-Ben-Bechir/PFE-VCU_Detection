from fastapi import APIRouter, Depends, HTTPException

from ...models import DashboardStats
from ...store import store
from ...services.auth import User, current_user, is_admin

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/dashboard", response_model=DashboardStats)
def dashboard(user: User = Depends(current_user)) -> DashboardStats:
    return DashboardStats(**store.stats(None if is_admin(user) else user.user_id))


@router.get("/by-class")
def by_class(user: User = Depends(current_user)) -> dict[str, int]:
    return store.stats(None if is_admin(user) else user.user_id)["classes"]


@router.get("/detections-over-time")
def detections_over_time(user: User = Depends(current_user)) -> list[dict]:
    return store.detection_timeline(None if is_admin(user) else user.user_id)


@router.get("/daily")
def daily(user: User = Depends(current_user)) -> list[dict]:
    return store.daily_stats(None if is_admin(user) else user.user_id)


@router.get("/sessions")
def sessions(user: User = Depends(current_user)) -> list[dict]:
    sessions = store.list_sessions()
    return sessions if is_admin(user) else [session for session in sessions if session.get("user_id") == user.user_id]


@router.get("/users")
def users(user: User = Depends(current_user)) -> list[dict]:
    if not is_admin(user):
        raise HTTPException(status_code=403, detail="Admin access required")
    return store.users_stats()


@router.get("/users/{user_id}")
def user_summary(user_id: str, user: User = Depends(current_user)) -> dict:
    if not is_admin(user) and user.user_id != user_id:
        raise HTTPException(status_code=403, detail="Admin access required")
    return {"user_id": user_id, **store.stats(user_id)}


@router.get("/users/{user_id}/activity")
def user_activity(user_id: str, user: User = Depends(current_user)) -> list[dict]:
    if not is_admin(user) and user.user_id != user_id:
        raise HTTPException(status_code=403, detail="Admin access required")
    return store.user_activity(user_id)
