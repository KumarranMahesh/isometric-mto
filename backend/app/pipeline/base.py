"""Processor interface.

Every extraction strategy (mock, Gemini, a future OCR+CV hybrid) implements
the same call so the service layer does not care which one is wired in.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import MTOResult


class MTOProcessor(ABC):
    #: short label surfaced to the client (e.g. "mock", "gemini")
    name: str = "base"

    @abstractmethod
    def extract(self, image_bytes: bytes, mime_type: str, filename: str) -> MTOResult:
        """Turn one normalized drawing image into a validated MTOResult.

        Implementations should raise PipelineError on unrecoverable failure;
        the service layer maps that to an HTTP response.
        """
        raise NotImplementedError


class PipelineError(RuntimeError):
    """Raised when extraction fails in a way the caller should surface."""
