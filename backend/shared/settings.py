"""Compatibility settings export.

New code imports settings from this module; legacy modules may continue to use
``backend.config`` until their migration is complete.
"""
from backend.config import *  # noqa: F403
