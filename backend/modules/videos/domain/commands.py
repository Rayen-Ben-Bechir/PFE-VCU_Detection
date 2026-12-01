"""Input values for video use cases."""
from __future__ import annotations

from dataclasses import dataclass

from backend.models import AuthenticatedUser


@dataclass(frozen=True)
class UploadVideoCommand:
    filename: str
    content: bytes
    user: AuthenticatedUser
    gpx_filename: str | None = None
    gpx_content: bytes | None = None
