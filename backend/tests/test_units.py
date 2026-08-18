from app.utils import units


def test_inches():
    assert units.nps_to_inches('6"') == 6.0
    assert units.nps_to_inches("1-1/2") == 1.5
    assert units.nps_to_inches("1/2") == 0.5
    assert units.nps_to_inches("junk") is None


def test_dn():
    assert units.nps_to_dn("6") == 150
    assert units.nps_to_dn('2"') == 50
    assert units.nps_to_dn("999") is None


def test_reducing_split():
    assert units.split_reducing('6"x4"') == ("6", "4")
    assert units.split_reducing('8"') == ("8", None)


def test_normalize():
    assert units.normalize_size("6 x 4") == '6"x4"'
    assert units.normalize_size('6"') == '6"'
