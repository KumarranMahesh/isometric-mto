"""Input normalization.

Everything downstream expects a single reasonably-sized PNG. PDFs get their
first page rendered at 200 DPI; images get converted to RGB PNG and capped at
2000 px on the long edge so a 12 MP phone photo does not blow the token
budget. Multi-page PDFs are out of scope (one iso per upload) so we render
page 0 and warn.
"""

from __future__ import annotations

import io
from typing import List, Tuple

import fitz  # PyMuPDF
from PIL import Image

MAX_EDGE = 2000
PDF_RENDER_DPI = 200


def _cap_size(img: Image.Image) -> Image.Image:
    w, h = img.size
    longest = max(w, h)
    if longest <= MAX_EDGE:
        return img
    scale = MAX_EDGE / longest
    return img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)


def _pdf_to_png(data: bytes) -> Tuple[bytes, List[str]]:
    warnings: List[str] = []
    with fitz.open(stream=data, filetype="pdf") as doc:
        if doc.page_count == 0:
            raise ValueError("PDF has no pages")
        if doc.page_count > 1:
            warnings.append(
                f"PDF has {doc.page_count} pages; only page 1 was processed."
            )
        page = doc.load_page(0)
        matrix = fitz.Matrix(PDF_RENDER_DPI / 72, PDF_RENDER_DPI / 72)
        pix = page.get_pixmap(matrix=matrix)
        png = pix.tobytes("png")
    img = Image.open(io.BytesIO(png)).convert("RGB")
    img = _cap_size(img)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue(), warnings


def _image_to_png(data: bytes) -> bytes:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img = _cap_size(img)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def normalize(data: bytes, mime_type: str) -> Tuple[bytes, str, List[str]]:
    """Return (png_bytes, "image/png", warnings). Raises ValueError on junk."""
    if mime_type == "application/pdf" or data[:5] == b"%PDF-":
        png, warnings = _pdf_to_png(data)
        return png, "image/png", warnings
    try:
        return _image_to_png(data), "image/png", []
    except Exception as exc:  # PIL raises a grab-bag of errors on bad input
        raise ValueError(f"Could not decode image: {exc}") from exc
