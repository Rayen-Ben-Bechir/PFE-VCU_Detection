"""
MongoDB connection and collection helpers.
"""
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.collection import Collection

from backend.config import MONGO_URI, MONGO_DB_NAME

_client: MongoClient | None = None


def get_client() -> MongoClient:
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI)
    return _client


def get_db():
    return get_client()[MONGO_DB_NAME]


def videos_collection() -> Collection:
    col = get_db()["videos"]
    col.create_index([("created_at", DESCENDING)])
    col.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    col.create_index([("status", ASCENDING)])
    return col


def frames_collection() -> Collection:
    col = get_db()["frames"]
    col.create_index([("video_id", ASCENDING), ("frame_number", ASCENDING)])
    col.create_index([("video_id", ASCENDING), ("created_at", DESCENDING)])
    col.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    col.create_index([("detections.class_id", ASCENDING)])
    col.create_index([("session_id", ASCENDING), ("frame_number", ASCENDING)])
    # GeoJSON Point data uses [longitude, latitude].  `sparse` preserves
    # compatibility with older frames that have no GPS data.
    col.create_index([("gps_location", "2dsphere")], sparse=True)
    col.create_index([("repair_status", ASCENDING), ("created_at", DESCENDING)])
    return col


def diagnoses_collection() -> Collection:
    col = get_db()["diagnoses"]
    col.create_index([("frame_id", ASCENDING)], unique=True)
    col.create_index([("user_id", ASCENDING), ("updated_at", DESCENDING)])
    col.create_index([("updated_at", DESCENDING)])
    col.create_index([("expires_at", ASCENDING)])
    return col


def sessions_collection() -> Collection:
    col = get_db()["live_sessions"]
    col.create_index([("started_at", DESCENDING)])
    col.create_index([("active", ASCENDING)])
    col.create_index([("user_id", ASCENDING), ("started_at", DESCENDING)])
    return col


def ensure_indexes() -> None:
    """Create MongoDB indexes once during application startup.

    Calling this from the lifespan avoids index-management work on ordinary
    request paths while keeping deployments idempotent.
    """
    videos_collection()
    frames_collection()
    diagnoses_collection()
    sessions_collection()


def close_connection():
    global _client
    if _client:
        _client.close()
        _client = None


def validate_object_id(id_str: str, field_name: str = "ID") -> ObjectId:
    """
    Validate that a string is a valid 24-character hex ObjectId.
    Raises HTTPException(400) if invalid.
    """
    try:
        return ObjectId(id_str)
    except (InvalidId, TypeError):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid {field_name}: '{id_str}' is not a valid ObjectId",
        )
