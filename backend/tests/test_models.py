import pytest
from pydantic import ValidationError

from app.models import Category, MTOItem, Unit


def test_pipe_requires_length():
    with pytest.raises(ValidationError):
        MTOItem(item_no=1, category=Category.PIPE, description="Pipe",
                size_nps='6"', quantity=1, unit=Unit.M)  # no length_m


def test_pipe_must_be_metres():
    with pytest.raises(ValidationError):
        MTOItem(item_no=1, category=Category.PIPE, description="Pipe",
                size_nps='6"', quantity=1, unit=Unit.EA, length_m=5.0)


def test_fitting_ok():
    item = MTOItem(item_no=2, category=Category.FITTING, description="Elbow",
                   size_nps=' 6" ', quantity=4, unit=Unit.EA)
    assert item.size_nps == '6"'          # stripped
    assert item.confidence is None


def test_confidence_bounds():
    with pytest.raises(ValidationError):
        MTOItem(item_no=1, category=Category.VALVE, description="Gate",
                size_nps='6"', quantity=1, unit=Unit.EA, confidence=1.5)
