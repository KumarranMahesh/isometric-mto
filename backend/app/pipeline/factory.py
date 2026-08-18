"""Pick the extractor based on configuration.

Present key -> Gemini. Absent key -> mock. If the Gemini path fails to
construct (missing SDK, bad key), we log the reason and fall back to the mock
rather than letting the whole app fail to start.
"""

from __future__ import annotations

import logging

from ..config import get_settings
from .base import MTOProcessor
from .mock_processor import MockProcessor

log = logging.getLogger("mto.pipeline")


def get_processor() -> MTOProcessor:
    settings = get_settings()
    if not settings.gemini_enabled:
        return MockProcessor()
    try:
        from .gemini_processor import GeminiProcessor

        return GeminiProcessor(settings.gemini_api_key, settings.gemini_model)
    except Exception as exc:
        log.warning("Gemini processor unavailable (%s); using mock", exc)
        return MockProcessor()
