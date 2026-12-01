"""Composition root dependencies for migrated application modules."""
from backend.modules.videos.application.service import VideoApplicationService
from backend.modules.videos.infrastructure.adapters import (
    LocalVideoStorage,
    MongoFrameRepository,
    MongoVideoRepository,
    SystemLocationProvider,
)
from backend.modules.detection.infrastructure import YoloDetectionEngine


def get_video_application_service() -> VideoApplicationService:
    """Build the video use-case service with production adapters.

    Kept as a FastAPI dependency rather than a module singleton so tests can
    override it cleanly with in-memory adapters.
    """
    return VideoApplicationService(
        videos=MongoVideoRepository(),
        frames=MongoFrameRepository(),
        storage=LocalVideoStorage(),
        detector=YoloDetectionEngine(),
        location=SystemLocationProvider(),
    )
