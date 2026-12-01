"""Frame persistence and image storage adapters."""
from backend.modules.frames.infrastructure.mongo import MongoFrameRepository
from backend.modules.frames.infrastructure.storage import LocalFrameImageStore

__all__ = ["MongoFrameRepository", "LocalFrameImageStore"]
