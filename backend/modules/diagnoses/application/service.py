"""Diagnosis use cases and cache retrieval policy."""
from __future__ import annotations

from typing import Any

from backend.modules.diagnoses.domain.contracts import DiagnosisProvider, DiagnosisRepository, FrameDiagnosisRepository
from backend.shared.domain.errors import NotFoundError


class DiagnosisService:
    def __init__(self, frames: FrameDiagnosisRepository, diagnoses: DiagnosisRepository, provider: DiagnosisProvider) -> None:
        self.frames, self.diagnoses, self.provider = frames, diagnoses, provider

    def frame(self, frame_id: str) -> dict[str, Any]:
        frame = self.frames.get_frame(frame_id)
        if frame is None:
            raise NotFoundError("Frame not found")
        return frame

    def cached(self, frame_id: str) -> dict[str, Any]:
        diagnosis = self.diagnoses.find_for_frame(frame_id)
        if diagnosis is None:
            raise NotFoundError("Diagnosis not found for this frame")
        return diagnosis

    async def create(self, frame: dict[str, Any], *, force_refresh: bool, currency: str, region_hint: str | None) -> dict[str, Any]:
        return await self.provider.diagnose(frame, force_refresh=force_refresh, currency=currency, region_hint=region_hint)
