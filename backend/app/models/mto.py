"""Domain models for the Material Take-Off.

The field set follows the standard piping MTO row convention:
pipe is quantified by length, everything else by count, and bolts/gaskets
come in sets (one per flanged joint).
"""

from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


class Category(str, Enum):
    PIPE = "PIPE"
    FITTING = "FITTING"
    FLANGE = "FLANGE"
    VALVE = "VALVE"
    GASKET = "GASKET"
    BOLT = "BOLT"
    SUPPORT = "SUPPORT"
    INSTRUMENT = "INSTRUMENT"


class EndType(str, Enum):
    BW = "BW"      # butt weld
    SW = "SW"      # socket weld
    THD = "THD"    # threaded
    FLGD = "FLGD"  # flanged
    PE = "PE"      # plain end
    BE = "BE"      # bevelled end


class Unit(str, Enum):
    M = "M"      # metres, pipe only
    EA = "EA"    # each, discrete items
    NO = "NO"    # number, synonym some specs use
    SET = "SET"  # bolt sets, gasket sets


# Categories that carry a physical length rather than a discrete count.
_LENGTH_CATEGORIES = {Category.PIPE}


class MTOItem(BaseModel):
    item_no: int = Field(..., ge=1)
    category: Category
    description: str = Field(..., min_length=1)
    size_nps: str = Field(..., description='Nominal size, e.g. 6" or 6"x4" for reducing items')
    schedule_rating: Optional[str] = Field(
        None, description="Wall schedule (SCH 40) or pressure class (CL150)"
    )
    material_spec: Optional[str] = Field(None, description="ASTM/ASME grade")
    end_type: Optional[EndType] = None
    quantity: float = Field(..., gt=0)
    unit: Unit
    length_m: Optional[float] = Field(None, ge=0)
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    remarks: str = ""
    # True when the item was added by domain reconciliation rather than read
    # off the drawing. Lets the UI flag derived rows.
    derived: bool = False

    @field_validator("size_nps")
    @classmethod
    def _strip_size(cls, v: str) -> str:
        return v.strip()

    @model_validator(mode="after")
    def _check_length_convention(self) -> "MTOItem":
        if self.category in _LENGTH_CATEGORIES:
            if self.unit != Unit.M:
                raise ValueError(f"{self.category.value} must be quantified in metres")
            if self.length_m is None:
                raise ValueError("PIPE items require length_m")
        return self


class DrawingMeta(BaseModel):
    drawing_no: Optional[str] = None
    revision: Optional[str] = None
    line_number: Optional[str] = None
    nps: Optional[str] = None
    material_class: Optional[str] = None
    service: Optional[str] = None
    sheet: Optional[str] = None
    project: Optional[str] = None


class Summary(BaseModel):
    total_pipe_length_m: float = 0.0
    fittings: int = 0
    flanges: int = 0
    valves: int = 0
    gaskets: int = 0
    bolt_sets: int = 0
    field_welds: int = 0
    supports: int = 0


class MTOResult(BaseModel):
    drawing_meta: DrawingMeta
    items: List[MTOItem]
    summary: Summary
    # "mock" or "gemini". The frontend shows a banner when this is "mock".
    source: str = "mock"
    warnings: List[str] = Field(default_factory=list)
