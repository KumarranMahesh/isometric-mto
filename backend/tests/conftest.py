import io
import sys
from pathlib import Path

import pytest
from PIL import Image

# Make the backend package importable when pytest runs from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture
def png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (400, 300), "white").save(buf, "PNG")
    return buf.getvalue()


@pytest.fixture
def client():
    """TestClient with the mock pipeline forced.

    The endpoint tests exercise the app plumbing, not the LLM, so they must be
    deterministic whether or not a GEMINI_API_KEY is present in the
    environment. We swap the module-global processor to the mock after import;
    the route handlers resolve it at call time, so this takes effect.
    """
    from fastapi.testclient import TestClient
    import app.services.pipeline_service as ps
    from app.pipeline.mock_processor import MockProcessor
    from app.main import app

    ps._processor = MockProcessor()
    return TestClient(app)
