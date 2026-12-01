"""MongoDB access adapters shared by feature modules."""
from .mongo import (
    close_connection,
    diagnoses_collection,
    ensure_indexes,
    frames_collection,
    get_client,
    get_db,
    sessions_collection,
    validate_object_id,
    videos_collection,
)

__all__ = [
    "close_connection", "diagnoses_collection", "ensure_indexes", "frames_collection",
    "get_client", "get_db", "sessions_collection", "validate_object_id", "videos_collection",
]
