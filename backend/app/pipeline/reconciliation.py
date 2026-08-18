"""Domain reconciliation.

The LLM (or any extractor) reports what it can see on the drawing: pipe,
fittings, flanges, valves. It does not reliably report the consumables that
every flanged joint needs, because they are almost never drawn as symbols.
This module fills that gap deterministically:

  * one gasket per flanged joint
  * one stud-bolt set per flanged joint

and treats "flanged joint" as "one per flange item" - the convention the
standard convention uses (2 flanges -> 2 gaskets -> 2 bolt sets).
Flanged valves are assumed to bolt onto flanges that are already counted, so
they do not add extra joints. A drawing with a valve bolted directly to
equipment would under-count by one joint; that is a documented limitation.

It also normalizes sizes and units, strips any gasket/bolt rows the extractor
volunteered (we own those), renumbers, and recomputes the summary so the
totals always match the item list.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Optional, Tuple

from ..models import Category, MTOItem, MTOResult, Summary, Unit
from ..utils.units import normalize_size

GASKET_DESC = "Gasket, Spiral Wound, SS316 w/ Graphite Filler, ASME B16.20"
BOLT_DESC = "Stud Bolts c/w 2 Heavy Hex Nuts, ASTM A193 B7 / A194 2H"


def _joint_key(item: MTOItem) -> Tuple[str, str]:
    """Group flanged joints by size and pressure class."""
    return (item.size_nps, item.schedule_rating or "CL150")


def _derive_consumables(flanges: List[MTOItem], start_no: int) -> List[MTOItem]:
    """Build gasket and bolt-set items from the flange list."""
    by_key: Dict[Tuple[str, str], int] = defaultdict(int)
    for f in flanges:
        by_key[_joint_key(f)] += int(f.quantity)

    items: List[MTOItem] = []
    no = start_no
    for (size, rating), count in sorted(by_key.items()):
        items.append(MTOItem(
            item_no=no, category=Category.GASKET, description=GASKET_DESC,
            size_nps=size, schedule_rating=rating, material_spec="SS316 / Graphite",
            end_type=None, quantity=count, unit=Unit.SET,
            remarks="derived: 1 per flanged joint", derived=True,
        ))
        no += 1
    for (size, rating), count in sorted(by_key.items()):
        items.append(MTOItem(
            item_no=no, category=Category.BOLT, description=BOLT_DESC,
            size_nps=size, schedule_rating=rating, material_spec="A193 B7 / A194 2H",
            end_type=None, quantity=count, unit=Unit.SET,
            remarks="derived: 1 per flanged joint", derived=True,
        ))
        no += 1
    return items


def _fix_unit(item: MTOItem) -> None:
    """Force the length/count convention on a single item in place."""
    if item.category == Category.PIPE:
        item.unit = Unit.M
        if item.length_m is None and item.quantity:
            item.length_m = item.quantity
    elif item.unit == Unit.M:
        item.unit = Unit.EA


def reconcile(result: MTOResult, field_welds: Optional[int] = None) -> MTOResult:
    """Normalize, derive consumables, renumber and recompute totals.

    field_welds falls back to whatever the extractor recorded on the incoming
    summary, so callers can just hand over the raw result.
    """
    if field_welds is None:
        field_welds = result.summary.field_welds
    kept = [i for i in result.items if i.category not in (Category.GASKET, Category.BOLT)]

    for item in kept:
        item.size_nps = normalize_size(item.size_nps)
        _fix_unit(item)

    flanges = [i for i in kept if i.category == Category.FLANGE]
    consumables = _derive_consumables(flanges, start_no=len(kept) + 1)

    all_items = kept + consumables
    for idx, item in enumerate(all_items, start=1):
        item.item_no = idx

    result.items = all_items
    result.summary = _summarize(all_items, field_welds)
    return result


def _summarize(items: List[MTOItem], field_welds: int) -> Summary:
    def count(cat: Category) -> int:
        return int(sum(i.quantity for i in items if i.category == cat))

    pipe_len = sum((i.length_m or 0.0) for i in items if i.category == Category.PIPE)
    return Summary(
        total_pipe_length_m=round(pipe_len, 2),
        fittings=count(Category.FITTING),
        flanges=count(Category.FLANGE),
        valves=count(Category.VALVE),
        gaskets=count(Category.GASKET),
        bolt_sets=count(Category.BOLT),
        field_welds=field_welds,
        supports=count(Category.SUPPORT),
    )
