"""Ports for diagnosis cache and external analysis."""
from __future__ import annotations

from typing import Any, Protocol


class DiagnosisRepository(Protocol):
    def find_for_frame(self, frame_id: str) -> dict[str, Any] | None: ...


class FrameDiagnosisRepository(Protocol):
    def get_frame(self, frame_id: str) -> dict[str, Any] | None: ...


class DiagnosisProvider(Protocol):
    async def diagnose(self, frame: dict[str, Any], *, force_refresh: bool, currency: str, region_hint: str | None) -> dict[str, Any]: ...
