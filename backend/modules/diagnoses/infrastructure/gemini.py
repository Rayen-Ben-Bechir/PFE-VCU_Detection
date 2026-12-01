"""Gemini provider adapter.

The existing Gemini implementation remains the single SDK owner while this
adapter supplies the application-layer port.
"""
from __future__ import annotations

from typing import Any

from google.genai import errors as genai_errors

from backend.services.diagnosis import diagnose_frame
from backend.shared.domain.errors import ExternalServiceUnavailableError


class GeminiDiagnosisProvider:
    async def diagnose(self, frame: dict[str, Any], *, force_refresh: bool, currency: str, region_hint: str | None) -> dict[str, Any]:
        try:
            return await diagnose_frame(
                frame,
                force_refresh=force_refresh,
                currency=currency,
                region_hint=region_hint,
            )
        except genai_errors.ServerError as exc:
            # Gemini returns this for transient capacity failures (HTTP 503).
            # Preserve the retryable nature without leaking an SDK traceback.
            raise ExternalServiceUnavailableError(
                "The diagnosis provider is temporarily unavailable. Please try again shortly."
            ) from exc
