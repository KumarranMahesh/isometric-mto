"""Gemini vision extractor.

Sends the normalized PNG plus the system prompt to gemini-2.5-flash with a
strict response schema, then parses the JSON into raw MTO items. Consumables
and totals are left to reconciliation. The SDK is imported lazily so the mock
path never needs the dependency installed.
"""

from __future__ import annotations

import json
from typing import List

from ..models import Category, DrawingMeta, EndType, MTOItem, MTOResult, Summary, Unit
from .base import PipelineError
from .prompts import SYSTEM_PROMPT
from .schema import MTO_RESPONSE_SCHEMA


def _coerce_end_type(value) -> EndType | None:
    if not value:
        return None
    try:
        return EndType(str(value).upper())
    except ValueError:
        return None


def _coerce_unit(category: Category, value) -> Unit:
    try:
        return Unit(str(value).upper())
    except (ValueError, AttributeError):
        return Unit.M if category == Category.PIPE else Unit.EA


def _build_item(idx: int, raw: dict) -> MTOItem | None:
    try:
        category = Category(str(raw["category"]).upper())
    except (ValueError, KeyError):
        return None  # unknown category -> skip rather than crash the batch
    unit = _coerce_unit(category, raw.get("unit"))
    length = raw.get("length_m")
    if category == Category.PIPE and length is None:
        length = float(raw.get("quantity") or 0.0)
    return MTOItem(
        item_no=idx,
        category=category,
        description=str(raw.get("description") or category.value),
        size_nps=str(raw.get("size_nps") or ""),
        schedule_rating=raw.get("schedule_rating"),
        material_spec=raw.get("material_spec"),
        end_type=_coerce_end_type(raw.get("end_type")),
        quantity=float(raw.get("quantity") or 1),
        unit=unit,
        length_m=length,
        confidence=raw.get("confidence"),
        remarks=str(raw.get("remarks") or ""),
    )


class GeminiProcessor:
    name = "gemini"

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash"):
        try:
            import google.generativeai as genai
        except ImportError as exc:
            raise PipelineError(
                "google-generativeai is not installed; cannot use the Gemini path"
            ) from exc
        genai.configure(api_key=api_key)
        self._genai = genai
        self._model = genai.GenerativeModel(
            model_name=model,
            system_instruction=SYSTEM_PROMPT,
        )

    def extract(self, image_bytes: bytes, mime_type: str, filename: str) -> MTOResult:
        try:
            response = self._model.generate_content(
                [
                    "Extract the MTO from this isometric drawing.",
                    {"mime_type": mime_type, "data": image_bytes},
                ],
                generation_config={
                    "response_mime_type": "application/json",
                    "response_schema": MTO_RESPONSE_SCHEMA,
                    "temperature": 0.1,
                },
                request_options={"timeout": 90},
            )
        except Exception as exc:
            raise PipelineError(f"Gemini request failed: {exc}") from exc

        try:
            payload = json.loads(response.text)
        except (ValueError, AttributeError) as exc:
            raise PipelineError(f"Gemini returned non-JSON output: {exc}") from exc

        meta_raw = payload.get("drawing_meta") or {}
        meta = DrawingMeta(**{k: v for k, v in meta_raw.items() if k in DrawingMeta.model_fields})

        items: List[MTOItem] = []
        for idx, raw in enumerate(payload.get("items") or [], start=1):
            item = _build_item(idx, raw)
            if item is not None:
                items.append(item)

        if not items:
            raise PipelineError("Gemini returned no usable items")

        field_welds = int(payload.get("field_welds") or 0)
        return MTOResult(
            drawing_meta=meta,
            items=items,
            summary=Summary(field_welds=field_welds),
            source="gemini",
            warnings=[],
        )
