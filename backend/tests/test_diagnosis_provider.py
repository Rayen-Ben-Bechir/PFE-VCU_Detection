"""Tests for provider-error translation at the diagnosis boundary."""
import unittest
from unittest.mock import AsyncMock, patch

from google.genai import errors as genai_errors

from backend.modules.diagnoses.infrastructure.gemini import GeminiDiagnosisProvider
from backend.shared.domain.errors import ExternalServiceUnavailableError


class GeminiDiagnosisProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_maps_gemini_server_error_to_retryable_domain_error(self):
        provider = GeminiDiagnosisProvider()
        with patch(
            "backend.modules.diagnoses.infrastructure.gemini.diagnose_frame",
            new=AsyncMock(side_effect=genai_errors.ServerError(503, {"error": {"message": "busy"}}, None)),
        ):
            with self.assertRaises(ExternalServiceUnavailableError):
                await provider.diagnose({}, force_refresh=False, currency="TND", region_hint=None)
