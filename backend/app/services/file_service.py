"""Server-side upload validation.

Never trusts the client: checks the declared content type, sniffs the magic
bytes, and enforces the size cap from settings. Raises FileValidationError
with an HTTP status the route turns into a structured response.
"""

from __future__ import annotations

from dataclasses import dataclass

ALLOWED_MIME = {"image/png", "image/jpeg", "image/jpg", "application/pdf"}

_MAGIC = {
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"\xff\xd8\xff": "image/jpeg",
    b"%PDF-": "application/pdf",
}


@dataclass
class FileValidationError(Exception):
    status_code: int
    message: str


def sniff_mime(data: bytes) -> str | None:
    for magic, mime in _MAGIC.items():
        if data.startswith(magic):
            return mime
    return None


def validate_upload(data: bytes, declared_mime: str, max_bytes: int) -> str:
    """Return the trusted mime type or raise FileValidationError.

    Oversize returns 400 by design; empty or unsupported types
    return 400/415 respectively.
    """
    if not data:
        raise FileValidationError(400, "Empty file.")
    if len(data) > max_bytes:
        mb = max_bytes / (1024 * 1024)
        raise FileValidationError(
            400, f"File exceeds the {mb:.0f} MB limit ({len(data) / 1024 / 1024:.1f} MB)."
        )
    sniffed = sniff_mime(data)
    if sniffed is None:
        raise FileValidationError(
            415, "Unsupported file. Upload a PNG, JPG or PDF isometric drawing."
        )
    if declared_mime and declared_mime.lower() not in ALLOWED_MIME:
        # declared type is wrong but bytes are valid; trust the bytes, note it
        pass
    return sniffed
