from __future__ import annotations

from fastapi import APIRouter

from ...config import settings
from ...models import HealthOut


router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthOut)
def health() -> HealthOut:
    return HealthOut(status="ok", storage=str(settings.detect_model), mongo=settings.mongo_uri)

