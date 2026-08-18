from app.models import Category, DrawingMeta, MTOItem, MTOResult, Summary, Unit
from app.pipeline.reconciliation import reconcile


def _result(items, field_welds=0):
    return MTOResult(drawing_meta=DrawingMeta(), items=items,
                     summary=Summary(field_welds=field_welds), source="test")


def test_derives_one_gasket_and_bolt_set_per_flange():
    items = [
        MTOItem(item_no=1, category=Category.FLANGE, description="WN",
                size_nps='6"', schedule_rating="CL150", quantity=2, unit=Unit.EA),
    ]
    out = reconcile(_result(items))
    gaskets = [i for i in out.items if i.category == Category.GASKET]
    bolts = [i for i in out.items if i.category == Category.BOLT]
    assert sum(i.quantity for i in gaskets) == 2
    assert sum(i.quantity for i in bolts) == 2
    assert out.summary.gaskets == 2
    assert out.summary.bolt_sets == 2
    assert all(i.derived for i in gaskets + bolts)


def test_no_flanges_no_consumables():
    items = [
        MTOItem(item_no=1, category=Category.PIPE, description="Pipe",
                size_nps='6"', quantity=1, unit=Unit.M, length_m=10.0),
    ]
    out = reconcile(_result(items))
    assert out.summary.gaskets == 0
    assert out.summary.bolt_sets == 0
    assert out.summary.total_pipe_length_m == 10.0


def test_strips_model_supplied_consumables():
    items = [
        MTOItem(item_no=1, category=Category.FLANGE, description="WN",
                size_nps='6"', schedule_rating="CL150", quantity=1, unit=Unit.EA),
        MTOItem(item_no=2, category=Category.GASKET, description="bogus",
                size_nps='6"', quantity=99, unit=Unit.SET),
    ]
    out = reconcile(_result(items))
    # the bogus 99 gasket is dropped and replaced with the derived count of 1
    assert out.summary.gaskets == 1


def test_items_renumbered_sequentially():
    items = [
        MTOItem(item_no=50, category=Category.FLANGE, description="WN",
                size_nps='6"', schedule_rating="CL150", quantity=1, unit=Unit.EA),
    ]
    out = reconcile(_result(items))
    assert [i.item_no for i in out.items] == list(range(1, len(out.items) + 1))


def test_grouping_by_size_and_class():
    items = [
        MTOItem(item_no=1, category=Category.FLANGE, description="WN",
                size_nps='6"', schedule_rating="CL150", quantity=1, unit=Unit.EA),
        MTOItem(item_no=2, category=Category.FLANGE, description="WN",
                size_nps='4"', schedule_rating="CL300", quantity=1, unit=Unit.EA),
    ]
    out = reconcile(_result(items))
    gaskets = [i for i in out.items if i.category == Category.GASKET]
    # two distinct joint keys -> two gasket rows
    assert len(gaskets) == 2
