"""
Aggregated statistics and dashboard data routes.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.config import CLASS_NAMES
from backend.database import diagnoses_collection, frames_collection, sessions_collection, videos_collection
from backend.models import DashboardStats, DiagnosisOut, FrameListItem, LiveSessionOut, UserActivityOut, UserSummary, VideoListItem
from backend.services.auth import AuthenticatedUser, get_current_user, require_admin

router = APIRouter(prefix="/api/stats", tags=["Stats"])


def _resolve_scope_query(current_user: AuthenticatedUser, user_id: str | None = None) -> dict[str, Any]:
    if current_user.is_admin:
        return {"user_id": user_id} if user_id else {}
    if user_id and user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Admin access required")
    return {"user_id": current_user.user_id}


def _merge_user_summary(rows: list[dict[str, Any]]) -> list[UserSummary]:
    users: dict[str, dict[str, Any]] = {}

    for row in rows:
        user_id = row.get("_id")
        if not user_id:
            continue

        item = users.setdefault(
            user_id,
            {
                "user_id": user_id,
                "name": None,
                "email": None,
                "role": None,
                "videos": 0,
                "frames": 0,
                "live_sessions": 0,
                "active_sessions": 0,
                "diagnoses": 0,
            },
        )

        for key in ("name", "email", "role"):
            value = row.get(key)
            if value and not item[key]:
                item[key] = value

        for key in ("videos", "frames", "live_sessions", "active_sessions", "diagnoses"):
            item[key] += int(row.get(key, 0) or 0)

    return [UserSummary(**value) for value in users.values()]


def _collect_user_summaries() -> list[UserSummary]:
    rows: list[dict[str, Any]] = []

    rows.extend(
        list(
            videos_collection().aggregate(
                [
                    {"$match": {"user_id": {"$ne": None}}},
                    {
                        "$group": {
                            "_id": "$user_id",
                            "name": {"$first": "$user_name"},
                            "email": {"$first": "$user_email"},
                            "role": {"$first": "$user_role"},
                            "videos": {"$sum": 1},
                        }
                    },
                ]
            )
        )
    )
    rows.extend(
        list(
            frames_collection().aggregate(
                [
                    {"$match": {"user_id": {"$ne": None}}},
                    {
                        "$group": {
                            "_id": "$user_id",
                            "name": {"$first": "$user_name"},
                            "email": {"$first": "$user_email"},
                            "role": {"$first": "$user_role"},
                            "frames": {"$sum": 1},
                        }
                    },
                ]
            )
        )
    )
    rows.extend(
        list(
            sessions_collection().aggregate(
                [
                    {"$match": {"user_id": {"$ne": None}}},
                    {
                        "$group": {
                            "_id": "$user_id",
                            "name": {"$first": "$user_name"},
                            "email": {"$first": "$user_email"},
                            "role": {"$first": "$user_role"},
                            "live_sessions": {"$sum": 1},
                            "active_sessions": {
                                "$sum": {"$cond": [{"$eq": ["$active", True]}, 1, 0]}
                            },
                        }
                    },
                ]
            )
        )
    )
    rows.extend(
        list(
            diagnoses_collection().aggregate(
                [
                    {"$match": {"user_id": {"$ne": None}}},
                    {
                        "$group": {
                            "_id": "$user_id",
                            "name": {"$first": "$user_name"},
                            "email": {"$first": "$user_email"},
                            "role": {"$first": "$user_role"},
                            "diagnoses": {"$sum": 1},
                        }
                    },
                ]
            )
        )
    )

    summaries = _merge_user_summary(rows)
    summaries.sort(key=lambda item: (item.videos + item.frames + item.live_sessions + item.diagnoses), reverse=True)
    return summaries


def _build_user_summary(
    user_id: str,
    fallback_user: AuthenticatedUser | None = None,
) -> UserSummary:
    summaries = {item.user_id: item for item in _collect_user_summaries()}
    item = summaries.get(user_id)
    if item:
        return item

    if fallback_user and fallback_user.user_id == user_id:
        return UserSummary(
            user_id=user_id,
            name=fallback_user.name,
            email=fallback_user.email,
            role=fallback_user.role,
        )

    raise HTTPException(status_code=404, detail="User not found")


def _recent_items(collection, query: dict[str, Any], limit: int, model, sort_field: str = "created_at"):
    docs = collection.find(query).sort(sort_field, -1).limit(limit)
    return [model(**doc) for doc in docs]


@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard_stats(
    user_id: str | None = Query(None, description="Admin-only user scope"),
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """Aggregated dashboard statistics for the current user or a specific admin-scoped user."""
    scope_query = _resolve_scope_query(current_user, user_id)

    total_videos = videos_collection().count_documents(scope_query)
    total_frames = frames_collection().count_documents(scope_query)

    class_pipeline = [
        {"$match": scope_query},
        {"$unwind": "$detections"},
        {"$group": {"_id": "$detections.class_name", "count": {"$sum": 1}}},
    ]
    class_results = list(frames_collection().aggregate(class_pipeline))
    total_detections = sum(r["count"] for r in class_results)
    detections_by_class: dict[str, int] = {r["_id"]: r["count"] for r in class_results if r.get("_id")}

    for cid in sorted(CLASS_NAMES):
        name = CLASS_NAMES[cid]
        detections_by_class.setdefault(name, 0)

    recent_videos = [
        VideoListItem(**doc)
        for doc in videos_collection().find(scope_query).sort("created_at", -1).limit(5)
    ]

    return DashboardStats(
        total_videos=total_videos,
        total_frames=total_frames,
        total_detections=total_detections,
        detections_by_class=detections_by_class,
        recent_videos=recent_videos,
    )


@router.get("/detections-over-time")
async def get_detections_over_time(
    days: int = Query(30, ge=1, le=365, description="Number of days to look back"),
    user_id: str | None = Query(None, description="Admin-only user scope"),
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """Detection counts grouped by day for trend charts."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    scope_query = _resolve_scope_query(current_user, user_id)

    pipeline = [
        {"$match": {**scope_query, "created_at": {"$gte": since}}},
        {"$unwind": "$detections"},
        {
            "$group": {
                "_id": {
                    "date": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                    "class_name": "$detections.class_name",
                },
                "count": {"$sum": 1},
            }
        },
        {"$sort": {"_id.date": 1}},
    ]

    results = list(frames_collection().aggregate(pipeline))
    trend: dict[str, dict[str, int]] = {}
    for row in results:
        date = row["_id"]["date"]
        cls = row["_id"]["class_name"]
        trend.setdefault(date, {})
        trend[date][cls] = row["count"]

    class_names = [CLASS_NAMES[cid] for cid in sorted(CLASS_NAMES)]
    for date in trend:
        for cls in class_names:
            trend[date].setdefault(cls, 0)

    return {"days": days, "trend": trend}


@router.get("/by-class")
async def get_stats_by_class(
    user_id: str | None = Query(None, description="Admin-only user scope"),
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """Total detection counts grouped by damage class."""
    scope_query = _resolve_scope_query(current_user, user_id)

    pipeline = [
        {"$match": scope_query},
        {"$unwind": "$detections"},
        {
            "$group": {
                "_id": {"class_id": "$detections.class_id", "class_name": "$detections.class_name"},
                "count": {"$sum": 1},
                "avg_confidence": {"$avg": "$detections.confidence"},
                "max_confidence": {"$max": "$detections.confidence"},
            }
        },
        {"$sort": {"count": -1}},
    ]

    results = list(frames_collection().aggregate(pipeline))
    classes = []
    for row in results:
        classes.append(
            {
                "class_id": row["_id"]["class_id"],
                "class_name": row["_id"]["class_name"],
                "count": row["count"],
                "avg_confidence": round(row["avg_confidence"], 4),
                "max_confidence": round(row["max_confidence"], 4),
            }
        )

    found_ids = {item["class_id"] for item in classes}
    for cid in sorted(CLASS_NAMES):
        if cid not in found_ids:
            classes.append(
                {
                    "class_id": cid,
                    "class_name": CLASS_NAMES[cid],
                    "count": 0,
                    "avg_confidence": 0.0,
                    "max_confidence": 0.0,
                }
            )

    return {"classes": classes}


@router.get("/daily")
async def get_daily_stats(
    days: int = Query(7, ge=1, le=90, description="Number of days to look back"),
    user_id: str | None = Query(None, description="Admin-only user scope"),
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """Per-day summary: frames captured, detections found, unique classes seen."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    scope_query = _resolve_scope_query(current_user, user_id)

    pipeline = [
        {"$match": {**scope_query, "created_at": {"$gte": since}}},
        {
            "$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                "frames": {"$sum": 1},
                "detections": {"$sum": {"$size": {"$ifNull": ["$detections", []]}}},
                "unique_classes": {"$addToSet": "$detections.class_name"},
            }
        },
        {"$sort": {"_id": 1}},
    ]

    results = list(frames_collection().aggregate(pipeline))
    daily = []
    for row in results:
        all_classes = set()
        for cls_list in row["unique_classes"]:
            if isinstance(cls_list, list):
                all_classes.update(cls_list)
            elif cls_list:
                all_classes.add(cls_list)
        daily.append(
            {
                "date": row["_id"],
                "frames": row["frames"],
                "detections": row["detections"],
                "unique_classes": sorted(all_classes),
            }
        )

    return {"daily": daily}


@router.get("/sessions")
async def get_sessions_summary(
    user_id: str | None = Query(None, description="Admin-only user scope"),
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """Summary of all live camera sessions."""
    scope_query = _resolve_scope_query(current_user, user_id)
    sessions_col = sessions_collection()
    total_sessions = sessions_col.count_documents(scope_query)
    active_sessions = sessions_col.count_documents({**scope_query, "active": True})

    pipeline = [
        {"$match": scope_query},
        {
            "$group": {
                "_id": None,
                "total_frames": {"$sum": "$total_frames_captured"},
                "total_detections": {"$sum": "$total_detections"},
                "avg_frames_per_session": {"$avg": "$total_frames_captured"},
            }
        },
    ]
    agg = list(sessions_col.aggregate(pipeline))
    summary = agg[0] if agg else {}

    return {
        "total_sessions": total_sessions,
        "active_sessions": active_sessions,
        "total_frames_captured": summary.get("total_frames", 0),
        "total_detections": summary.get("total_detections", 0),
        "avg_frames_per_session": round(summary.get("avg_frames_per_session", 0), 1),
    }


@router.get("/users", response_model=list[UserSummary])
async def list_users_summary(current_user: AuthenticatedUser = Depends(require_admin)):
    """List every known user derived from the stored content."""
    return _collect_user_summaries()


@router.get("/users/{user_id}", response_model=UserSummary)
async def get_user_summary(
    user_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """Get a single user summary for the current user or any user as admin."""
    if not current_user.is_admin and user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Admin access required")
    return _build_user_summary(user_id, fallback_user=current_user)


@router.get("/users/{user_id}/activity", response_model=UserActivityOut)
async def get_user_activity(
    user_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    limit: int = Query(5, ge=1, le=50, description="Number of recent items to include"),
):
    """Get recent videos, frames, live sessions, and diagnoses for a single user."""
    if not current_user.is_admin and user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Admin access required")

    summary = _build_user_summary(user_id, fallback_user=current_user)
    query = {"user_id": user_id}

    return UserActivityOut(
        user=summary,
        recent_videos=_recent_items(videos_collection(), query, limit, VideoListItem),
        recent_frames=_recent_items(frames_collection(), query, limit, FrameListItem),
        recent_sessions=_recent_items(sessions_collection(), query, limit, LiveSessionOut, sort_field="started_at"),
        recent_diagnoses=_recent_items(diagnoses_collection(), query, limit, DiagnosisOut),
    )
