from math import cos, radians, tan

import pytest
from build123d import Box, Cylinder, Plane, Polygon, Pos, Rot, extrude

from geometry import TOL, overhangs, overlap, seats
from models import driver_block as d
from models.driver_block import COMB, DRIVER, Comb, Driver, make_block, make_comb, printed, printed_hex
from models.pegblock import RACK as R

Z0 = R.bottom
Y_BACK = R.rear + DRIVER.handle_d / 2 + 1.0
Y_FRONT = Y_BACK + DRIVER.pitch
Z_FRONT, Z_BACK = R.shelf, R.shelf + DRIVER.rise
XS = [(i - (DRIVER.holes - 1) / 2) * DRIVER.pitch for i in range(DRIVER.holes)]


@pytest.fixture(scope="module")
def block():
    return make_block()


@pytest.fixture(scope="module")
def comb():
    return make_comb()


def cyl(dia, x, y, z0, z1):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(dia / 2, z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def solid_in(part, b):
    return overlap(part, b) == pytest.approx(b.volume, abs=1e-6)


# --- the stadium block ------------------------------------------------------------------------


def test_block_is_one_valid_solid_with_the_expected_box(block):
    assert len(block.solids()) == 1 and block.is_valid
    b = block.bounding_box()
    # 4 holes' pads (3 x 25.4 + boss 14.0) are wider than the 5 holes' 80 mm, so the block is 90.2 wide
    assert (b.min.X, b.max.X) == pytest.approx((-45.1, 45.1), abs=0.01)
    assert (b.min.Y, b.max.Y) == pytest.approx((R.face, Y_FRONT + 8), abs=TOL)  # 15.7 to 52.2
    assert (b.min.Z, b.max.Z) == pytest.approx((Z0, Z_BACK), abs=TOL)  # -22 to 2
    assert 54 < block.volume / 1000 < 56  # about 55.1 cm3


def test_block_seats_on_its_four_posts(block):
    assert seats(block, DRIVER.pegs, R)
    assert printed(). bounding_box().min.Z == pytest.approx(0, abs=TOL)


def test_block_prints_over_no_air():
    assert overhangs(make_block(rounded=False), R) == []


@pytest.mark.parametrize("y,top", [(Y_BACK, Z_BACK), (Y_FRONT, Z_FRONT)])
def test_a_4_mm_shaft_passes_down_every_hole_and_out_of_the_bed(block, y, top):
    for x in XS:
        assert overlap(block, cyl(DRIVER.shaft_d, x, y, Z0 - 40, top + 40)) < TOL
        # and the hole is not just wide: it is the hole, 5 mm, with the wall beside it
        assert overlap(block, cyl(DRIVER.hole_d + 1.0, x, y, Z0 - 40, top + 40)) > 1.0


@pytest.mark.parametrize("y,top", [(Y_BACK, Z_BACK), (Y_FRONT, Z_FRONT)])
def test_a_13_mm_handle_is_stopped_by_the_funnel(block, y, top):
    for x in XS:
        assert overlap(block, cyl(DRIVER.handle_d, x, y, top, top + 60)) < TOL  # rests on the rim
        assert overlap(block, cyl(DRIVER.handle_d, x, y, top - 0.5, top + 60)) > 1.0  # 0.5 lower, it is in the solid


def test_the_funnel_is_a_60_degree_cone_that_takes_the_nose_of_a_shaft(block):
    """A cone of the funnel's own angle fits in it, and one steeper than it does not."""
    from build123d import Cone
    p, d_ = DRIVER, DRIVER.funnel_depth
    assert d_ == pytest.approx(2.5 / tan(radians(30)), abs=1e-9)  # 4.33 mm deep
    x = XS[2]
    fits = Pos(x, Y_FRONT, Z_FRONT - d_ + d_ / 2 + 0.05) * Cone(p.hole_d / 2 - 0.02, p.funnel_d / 2 - 0.02, d_ - 0.1)
    assert overlap(block, fits) < TOL
    wider = Pos(x, Y_FRONT, Z_FRONT - d_ + d_ / 2) * Cone(p.hole_d / 2, p.funnel_d / 2 + 0.5, d_)
    assert overlap(block, wider) > 0.5


def test_neighbouring_funnels_leave_solid_between_them(block):
    gap = DRIVER.pitch - DRIVER.funnel_d  # 6 mm
    for i in range(len(XS) - 1):
        xm = (XS[i] + XS[i + 1]) / 2
        for y, top in ((Y_BACK, Z_BACK), (Y_FRONT, Z_FRONT)):
            assert solid_in(block, box(xm - gap / 2 + 0.01, xm + gap / 2 - 0.01, y - 4, y + 4, top - 3, top - 0.01))
    # and between a back funnel and the front tier's: the step and the tier's top
    assert solid_in(block, box(XS[2] - 5, XS[2] + 5, Y_BACK + 5.2, Y_FRONT - 5.2, Z0 + 1, Z_FRONT - 0.01))


def test_the_back_tier_is_higher_than_the_front_tier(block):
    assert solid_in(block, box(-20, 20, Y_BACK - 8, Y_BACK - 5.5, Z_BACK - 0.5, Z_BACK - 0.01))  # solid at the back's top
    assert overlap(block, box(-20, 20, Y_BACK + 8.3, Y_FRONT - 6, Z_FRONT + 0.01, Z_BACK)) < TOL  # air over the front tier
    assert block.bounding_box().max.Z - Z_FRONT == pytest.approx(DRIVER.rise, abs=TOL)


def test_a_front_handle_clears_the_back_tiers_step(block):
    handle = cyl(DRIVER.handle_d, XS[2], Y_FRONT, Z_FRONT, Z_BACK + 30)
    assert overlap(block, handle) < TOL


def test_block_refuses_what_would_not_fit():
    with pytest.raises(ValueError):
        Driver(funnel_d=14.0)  # leaves 2 mm between holes
    with pytest.raises(ValueError):
        Driver(hole_d=4.0)  # no room round a 4 mm shaft
    with pytest.raises(ValueError):
        Driver(handle_d=17.0)


# --- the comb ---------------------------------------------------------------------------------

FRONT = COMB.front(R)
SLOTS = list(zip(COMB.sizes, COMB.widths(), COMB.centres()))


def hex_bar(s, x, y, z0, z1):
    """A hexagonal bar, s across the flats, the flats facing the slot's walls."""
    circ = s / cos(radians(30))
    hexa = Polygon(*[(circ / 2 * cos(radians(60 * k + 90)), circ / 2 * __import__("math").sin(radians(60 * k + 90)))
                     for k in range(6)], align=None)
    return Pos(x, y, z0) * extrude(Plane.XY * hexa, z1 - z0)


def test_comb_is_one_valid_solid_with_the_expected_box(comb):
    assert len(comb.solids()) == 1 and comb.is_valid
    b = comb.bounding_box()
    assert (b.min.X, b.max.X) == pytest.approx((-48.7, 48.7), abs=0.01)  # 9 slots, 47.4 wide, 10 lands of 5
    assert (b.min.Y, b.max.Y) == pytest.approx((R.face, FRONT), abs=TOL)  # 15.7 to 66.7
    assert (b.min.Z, b.max.Z) == pytest.approx((Z0, R.shelf), abs=TOL)  # -22 to -8
    assert 51 < comb.volume / 1000 < 53  # about 51.9 cm3


def test_comb_seats_on_its_four_posts_and_prints_over_no_air(comb):
    assert seats(comb, COMB.pegs, R)
    assert overhangs(make_comb(rounded=False), R) == []
    assert printed_hex().bounding_box().min.Z == pytest.approx(0, abs=TOL)


@pytest.mark.parametrize("size,w,x", SLOTS)
def test_a_bar_of_each_size_slides_the_slot_from_the_front_to_its_end(comb, size, w, x):
    end = FRONT - COMB.slot_len + w / 2  # centre of the round end
    ys = [FRONT + 3 - k * 0.5 for k in range(int((FRONT + 3 - end) / 0.5) + 1)] + [end]
    for y in ys:  # at constant height, from in front of the shelf to the slot's end
        assert overlap(comb, cyl(size, x, y, Z0 - 40, 10)) < TOL, (size, y)
        if y > end + 2.0:  # a hexagon's corners poke into the round end a little before its centre gets there
            assert overlap(comb, hex_bar(size, x, y, Z0 - 40, 10)) < TOL, (size, y)
    assert overlap(comb, cyl(size, x, end - 0.5, Z0 - 40, 10)) > 0  # and no further


@pytest.mark.parametrize("size,w,x", SLOTS)
def test_a_bar_1_mm_bigger_cannot_enter(comb, size, w, x):
    ys = [FRONT - COMB.mouth - 0.01 - k * 0.5 for k in range(int((COMB.slot_len - COMB.mouth) / 0.5))]
    assert any(overlap(comb, cyl(size + 1, x, y, Z0 - 40, 10)) > 0.01 for y in ys[:3])  # stopped at the flare's end
    assert overlap(comb, hex_bar(size + 1, x, FRONT - 6, Z0 - 40, 10)) > 0.01
    assert overlap(comb, cyl(size + 1, x, FRONT - COMB.slot_len + w / 2, Z0 - 40, 10)) > 0.01


@pytest.mark.parametrize("size,w,x", SLOTS)
def test_the_short_leg_lies_on_solid_behind_the_slots_end(comb, size, w, x):
    tip = FRONT - COMB.slot_len  # the end of the slot
    ym = tip - COMB.behind / 2 + 0.5  # a leg 35 long from the slot's end back toward the board, 0.5 off the wall
    # a box standing in for the short leg: size wide and thick, its underside on the sloped top and tilted with it
    leg = Pos(x, ym, COMB.top(ym, R)) * Rot(COMB.slope, 0, 0) * Pos(0, 0, size / 2) * Box(size, COMB.behind - 1.0, size)
    assert overlap(comb, leg) < TOL  # on the top, not in it
    assert overlap(comb, Pos(0, 0, -0.2) * leg) > 0.01 * size  # lowered a hair it is in the solid: it does not rest on air
    # the volume under it is solid: from the bed to a hair under the top, along the whole leg
    y0, y1 = tip - COMB.behind + 1.0, tip
    assert solid_in(comb, box(x - size / 2, x + size / 2, y0, y1, Z0 + 0.5, COMB.top(y0, R) - 0.01))
    thin = Pos(x, ym, COMB.top(ym, R) - 0.1) * Rot(COMB.slope, 0, 0) * Box(size, COMB.behind - 1.0, 0.1)  # a hair under the top
    assert solid_in(comb, thin)


def test_the_top_falls_toward_the_board_by_five_degrees(comb):
    t = tan(radians(5))
    assert COMB.top(FRONT, R) == pytest.approx(R.shelf, abs=1e-9)
    for y in (R.rear + 2, 40.0, FRONT - 12):
        for x in (COMB.centres()[0] - 2.5, COMB.centres()[4] + 6.0):  # on a land, clear of a slot
            thin = Pos(x, y, COMB.top(y, R) - 0.1) * Rot(5, 0, 0) * Box(1, 4, 0.1)  # a hair under the top
            assert solid_in(comb, thin)
            above = Pos(x, y, COMB.top(y, R) + 0.1) * Rot(5, 0, 0) * Box(1, 4, 0.1)
            assert overlap(comb, above) < TOL
    assert COMB.top(R.rear, R) == pytest.approx(R.shelf - (COMB.behind + COMB.slot_len) * t, abs=1e-9)


def test_the_slots_are_graded_in_x_and_leave_five_between_them(comb):
    xs = COMB.centres()
    assert list(xs) == sorted(xs)
    for (s1, w1, x1), (s2, w2, x2) in zip(SLOTS, SLOTS[1:]):
        land = (x2 - w2 / 2) - (x1 + w1 / 2)
        assert land == pytest.approx(COMB.land, abs=1e-9)
        y0, y1 = FRONT - COMB.slot_len + 3, FRONT - COMB.mouth - 0.01
        assert solid_in(comb, box(x1 + w1 / 2 + 0.01, x2 - w2 / 2 - 0.01, y0, y1, Z0 + 0.5, R.shelf - 4.5))


def test_the_slots_mouth_is_flared(comb):
    c, y = COMB.mouth, (FRONT - 0.06, FRONT - 0.05)  # at the front edge a slot is 2 * mouth wider, each side 1 mm at 45 degrees
    for size, w, x in SLOTS:
        assert overlap(comb, box(x - w / 2 - c + 0.1, x + w / 2 + c - 0.1, *y, Z0 + 1, R.shelf - 5)) < TOL
        assert solid_in(comb, box(x + w / 2 + c + 0.05, x + w / 2 + c + 0.5, *y, Z0 + 1, R.shelf - 5))
        assert solid_in(comb, box(x + w / 2 + 0.02, x + w / 2 + 0.5, FRONT - c - 0.3, FRONT - c - 0.2, Z0 + 1, R.shelf - 5))  # straight from here


def test_comb_refuses_what_would_not_fit():
    with pytest.raises(ValueError):
        Comb(sizes=(3, 2))  # not smallest first
    with pytest.raises(ValueError):
        Comb(land=2.0)
    with pytest.raises(ValueError):
        Comb(slot_len=4.0)  # shorter than the 10.6 mm round end of the biggest key's slot
