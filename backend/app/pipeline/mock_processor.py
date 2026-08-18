"""Deterministic mock extractor.

Runs when no GEMINI_API_KEY is set so the whole app works with zero
credentials. Output is a realistic 6"-P-1501 process line, seeded off the
file bytes so different uploads give stable-but-different results instead of
one canned answer. Consumables are left to reconciliation, same as the real
path, so the mock exercises the identical downstream code.
"""

from __future__ import annotations

import hashlib

from ..models import Category, DrawingMeta, EndType, MTOItem, MTOResult, Summary, Unit


def _seed(image_bytes: bytes) -> int:
    return int(hashlib.sha256(image_bytes).hexdigest(), 16)


class MockProcessor:
    name = "mock"

    def extract(self, image_bytes: bytes, mime_type: str, filename: str) -> MTOResult:
        seed = _seed(image_bytes)
        # Small, bounded variation so the numbers look drawing-specific.
        elbows = 3 + seed % 3          # 3..5
        pipe_len = round(9.5 + (seed % 700) / 100.0, 2)  # 9.5..16.5 m
        gate_valves = 1 + (seed >> 8) % 2               # 1..2
        field_welds = 1 + (seed >> 16) % 3              # 1..3

        meta = DrawingMeta(
            drawing_no="ISO-1501-01",
            revision="2",
            line_number='6"-P-1501-A1A-IH',
            nps='6"',
            material_class="A1A",
            service="Process",
            sheet="1 of 1",
            project="MOCK / sample line",
        )

        items = [
            MTOItem(
                item_no=1, category=Category.PIPE,
                description="Pipe, Seamless, BE, ASME B36.10M",
                size_nps='6"', schedule_rating="SCH 40", material_spec="ASTM A106 Gr.B",
                end_type=EndType.BE, quantity=1, unit=Unit.M, length_m=pipe_len,
                confidence=0.9,
            ),
            MTOItem(
                item_no=2, category=Category.FITTING,
                description="Elbow 90 Deg LR, BW, ASME B16.9",
                size_nps='6"', schedule_rating="SCH 40", material_spec="ASTM A234 WPB",
                end_type=EndType.BW, quantity=elbows, unit=Unit.EA, confidence=0.86,
            ),
            MTOItem(
                item_no=3, category=Category.FITTING,
                description="Tee, Equal, BW, ASME B16.9",
                size_nps='6"', schedule_rating="SCH 40", material_spec="ASTM A234 WPB",
                end_type=EndType.BW, quantity=1, unit=Unit.EA, confidence=0.8,
            ),
            MTOItem(
                item_no=4, category=Category.FITTING,
                description="Reducer, Concentric, BW, ASME B16.9",
                size_nps='6"x4"', schedule_rating="SCH 40", material_spec="ASTM A234 WPB",
                end_type=EndType.BW, quantity=1, unit=Unit.EA, confidence=0.78,
            ),
            MTOItem(
                item_no=5, category=Category.FLANGE,
                description="Flange, Weld Neck, RF, ASME B16.5",
                size_nps='6"', schedule_rating="CL150", material_spec="ASTM A105",
                end_type=EndType.BW, quantity=2, unit=Unit.EA, confidence=0.88,
            ),
            MTOItem(
                item_no=6, category=Category.VALVE,
                description="Gate Valve, Flanged, RF, ASME B16.10",
                size_nps='6"', schedule_rating="CL150", material_spec="A216 WCB body",
                end_type=EndType.FLGD, quantity=gate_valves, unit=Unit.EA, confidence=0.83,
            ),
        ]

        return MTOResult(
            drawing_meta=meta,
            items=items,
            summary=Summary(field_welds=field_welds),
            source="mock",
            warnings=[
                "Mock pipeline: no GEMINI_API_KEY set. Figures are a realistic "
                "sample, not read from the uploaded drawing."
            ],
        )
