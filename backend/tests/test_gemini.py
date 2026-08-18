"""Gemini path tests that do not touch the network.

We monkeypatch the SDK's generate_content so the real parser, Pydantic
validation and reconciliation run against a canned model response. This proves
everything except the HTTPS call itself.
"""

import json

import pytest

from app.pipeline.gemini_processor import GeminiProcessor
from app.pipeline.reconciliation import reconcile


def _processor():
    # construction does genai.configure + model build; no network call
    return GeminiProcessor(api_key="test-key", model="gemini-2.5-flash")


def _patch(gp, payload):
    class Resp:
        text = json.dumps(payload)
    gp._model.generate_content = lambda *a, **k: Resp()


def test_gemini_parse_and_reconcile():
    gp = _processor()
    _patch(gp, {
        "drawing_meta": {"line_number": "6\"-P-1501-A1A"},
        "items": [
            {"category": "PIPE", "description": "Pipe", "size_nps": "6\"",
             "quantity": 1, "unit": "M", "length_m": 10.0},
            {"category": "FLANGE", "description": "WN", "size_nps": "6\"",
             "schedule_rating": "CL150", "quantity": 2, "unit": "EA"},
        ],
        "field_welds": 4,
    })
    res = reconcile(gp.extract(b"img", "image/png", "d.png"))
    assert res.source == "gemini"
    assert res.summary.gaskets == 2 and res.summary.bolt_sets == 2
    assert res.summary.field_welds == 4


def test_gemini_skips_unknown_category():
    gp = _processor()
    _patch(gp, {"drawing_meta": {}, "items": [
        {"category": "WIDGET", "description": "?", "size_nps": "6\"", "quantity": 1, "unit": "EA"},
        {"category": "VALVE", "description": "Gate", "size_nps": "6\"", "quantity": 1, "unit": "EA"},
    ]})
    res = gp.extract(b"img", "image/png", "d.png")
    assert [i.category.value for i in res.items] == ["VALVE"]


def test_gemini_non_json_raises():
    from app.pipeline.base import PipelineError
    gp = _processor()
    class Resp: text = "sorry, I cannot read this drawing"
    gp._model.generate_content = lambda *a, **k: Resp()
    with pytest.raises(PipelineError):
        gp.extract(b"img", "image/png", "d.png")


def test_gemini_empty_items_raises():
    from app.pipeline.base import PipelineError
    gp = _processor()
    _patch(gp, {"drawing_meta": {}, "items": []})
    with pytest.raises(PipelineError):
        gp.extract(b"img", "image/png", "d.png")
