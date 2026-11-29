import pytest
from math import atan, degrees
from build123d import Box, Pos

from geometry import TOL, overhangs, overlap, seats
from models.pegblock import RACK, holes
from models.plate_rack import DEFAULT, PEGS, PlateRack, make, printed

R = RACK
FLOOR = R.bottom + DEFAULT.floor_t
TOP = FLOOR + DEFAULT.fin_h


@pytest.fixture(scope="module")
def rack():
    return make()


def sheet(i, t=2.0, shift=0.0, centred=True):
    """A box standing in a sheet, in slot i on the floor: wider than the rack, tall."""
    y0, y1 = DEFAULT.slot_y(i, R)
    return Pos(shift, (y0 + y1) / 2, FLOOR + 60) * Box(100, t, 120)


def test_one_valid_solid_and_its_box(rack):
    assert len(rack.solids()) == 1 and rack.is_valid
    b = rack.bounding_box()
    half = (holes(PEGS, R)[1] - holes(PEGS, R)[0]) / 2 + R.boss / 2
    assert (b.min.X, b.max.X) == pytest.approx((-half, half), abs=TOL)  # 39.4 wide: two pads' width
    assert (b.min.Y, b.max.Y) == pytest.approx((R.face, R.face + R.stand + DEFAULT.depth), abs=TOL)  # 15.7 to 38.4
    assert (b.min.Z, b.max.Z) == pytest.approx((R.bottom, TOP), abs=TOL)  # -22 to 11
    assert printed().bounding_box().min.Z == pytest.approx(0, abs=TOL)


def test_it_seats_on_the_posts(rack):
    assert seats(rack, PEGS, R)


def test_it_prints_without_supports():
    assert overhangs(make(rounded=False), R) == []


@pytest.mark.parametrize("i", range(DEFAULT.slots))
def test_a_2_mm_sheet_stands_in_each_slot_on_the_floor(rack, i):
    assert overlap(rack, sheet(i)) < TOL
    # and the slot is that sheet's: a 3.5 mm box fits, a 4 mm one does not
    assert overlap(rack, sheet(i, DEFAULT.slot_w - 0.01)) < TOL
    assert overlap(rack, sheet(i, 4.0)) > 1.0


@pytest.mark.parametrize("i", range(DEFAULT.slots))
def test_each_slot_is_open_at_both_ends_in_x(rack, i):
    for shift in range(-150, 151, 15):  # slid in from either side, all the way through
        assert overlap(rack, sheet(i, shift=shift)) < TOL
    narrow = Pos(0, sheet(i).center().Y, FLOOR + 60) * Box(100, 2, 120)
    assert narrow.bounding_box().size.X > rack.bounding_box().size.X  # the stand-in is wider than the rack


@pytest.mark.parametrize("i", range(DEFAULT.slots))
def test_the_floor_is_solid_under_every_slot(rack, i):
    y0, y1 = DEFAULT.slot_y(i, R)
    b = rack.bounding_box()
    under = Pos(0, (y0 + y1) / 2, (R.bottom + 0.6 + FLOOR) / 2) * Box(b.size.X - 4, y1 - y0, FLOOR - R.bottom - 0.6)  # clear of the bed chamfer
    assert overlap(rack, under) == pytest.approx(under.volume, abs=TOL)


def test_the_slot_mouth_is_a_funnel(rack):
    y0, y1 = DEFAULT.slot_y(1, R)
    m, w = DEFAULT.mouth, DEFAULT.slot_w
    clear = Pos(0, (y0 + y1) / 2, TOP - 0.05) * Box(100, w + 2 * (m - 0.1) - 0.02, 0.1)  # the 45 degree cut, 0.1 down
    assert overlap(rack, clear) < TOL
    wider = Pos(0, (y0 + y1) / 2, TOP - 0.05) * Box(100, w + 2 * m + 0.3, 0.1)
    assert overlap(rack, wider) > 0.01


def test_the_lean_is_the_play_over_the_depth():
    assert DEFAULT.lean_deg == pytest.approx(degrees(atan((3.5 - 2.0) / 30.0)))
    assert 2.8 < DEFAULT.lean_deg < 2.9  # about 3 degrees


@pytest.mark.parametrize("bad", [dict(slots=0), dict(slot_w=2.0), dict(fin_t=1.0), dict(mouth=1.3), dict(fin_h=5.0)])
def test_nonsense_is_refused(bad):
    with pytest.raises(ValueError):
        PlateRack(**bad)
