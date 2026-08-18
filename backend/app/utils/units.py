"""NPS <-> metric helpers.

NPS (Nominal Pipe Size) is a dimensionless designator, not a literal
diameter: NPS 1/2 through NPS 12 differ from the real OD, NPS 14 and up
equal the OD in inches. The DN column is the ISO metric equivalent.
We keep a lookup table for the common sizes rather than a formula because
there is no clean formula across the whole range.
"""

from __future__ import annotations

import re
from typing import Optional, Tuple

# NPS (inches) -> DN (mm). Covers the sizes that show up on process isos.
NPS_TO_DN = {
    "1/8": 6, "1/4": 8, "3/8": 10, "1/2": 15, "3/4": 20,
    "1": 25, "1-1/4": 32, "1-1/2": 40, "2": 50, "2-1/2": 65,
    "3": 80, "4": 100, "5": 125, "6": 150, "8": 200,
    "10": 250, "12": 300, "14": 350, "16": 400, "18": 450,
    "20": 500, "24": 600, "30": 750, "36": 900,
}

_FRACTION_INCHES = {
    "1/8": 0.125, "1/4": 0.25, "3/8": 0.375, "1/2": 0.5, "3/4": 0.75,
    "1-1/4": 1.25, "1-1/2": 1.5, "2-1/2": 2.5,
}


def _clean(token: str) -> str:
    """Strip quotes and whitespace from a single size token."""
    return token.replace('"', "").replace("in", "").strip()


def nps_to_inches(nps: str) -> Optional[float]:
    """Return the decimal-inch value of a single NPS token, or None.

    Handles whole numbers, simple fractions (1/2) and mixed (1-1/2).
    Reducing sizes ("6x4") are not handled here; split them first with
    split_reducing().
    """
    token = _clean(nps)
    if not token:
        return None
    if token in _FRACTION_INCHES:
        return _FRACTION_INCHES[token]
    try:
        return float(token)
    except ValueError:
        return None


def nps_to_dn(nps: str) -> Optional[int]:
    """Return the DN (mm) equivalent for a single NPS token, or None."""
    return NPS_TO_DN.get(_clean(nps))


def split_reducing(size: str) -> Tuple[str, Optional[str]]:
    """Split a reducing designation like '6"x4"' into ('6', '4').

    Returns (large, small). For a non-reducing size the second element is
    None. Accepts x or X as the separator.
    """
    parts = re.split(r"[xX]", size)
    large = _clean(parts[0])
    small = _clean(parts[1]) if len(parts) > 1 else None
    return large, small


def normalize_size(size: str) -> str:
    """Normalize a size string to a consistent inch-mark form.

    '6' -> '6"', '6 x 4' -> '6"x4"'. Leaves already-marked sizes alone.
    """
    large, small = split_reducing(size)
    if not large:
        return size.strip()
    out = f'{large}"'
    if small:
        out += f'x{small}"'
    return out
