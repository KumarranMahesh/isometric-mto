"""Flatten an MTOResult into CSV bytes for download."""

from __future__ import annotations

import csv
import io

from ..models import MTOResult

COLUMNS = [
    "item_no", "category", "description", "size_nps", "schedule_rating",
    "material_spec", "end_type", "quantity", "unit", "length_m",
    "confidence", "remarks",
]


def mto_to_csv(result: MTOResult) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(COLUMNS)
    for item in result.items:
        writer.writerow([
            item.item_no,
            item.category.value,
            item.description,
            item.size_nps,
            item.schedule_rating or "",
            item.material_spec or "",
            item.end_type.value if item.end_type else "",
            _num(item.quantity),
            item.unit.value,
            _num(item.length_m) if item.length_m is not None else "",
            item.confidence if item.confidence is not None else "",
            item.remarks,
        ])
    return buf.getvalue().encode("utf-8")


def _num(value: float) -> str:
    """Print whole numbers without a trailing .0."""
    if value == int(value):
        return str(int(value))
    return str(value)
