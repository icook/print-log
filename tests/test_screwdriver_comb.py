import pytest
from build123d import Box, Cylinder, Pos

from geometry import TOL, overhangs, overlap, seats
from models.pegblock import RACK
from models.screwdriver_comb import PEGS, SIDE, Comb, _y_front, _y_hole, keyhole_xs, make, printed

P = Comb()
YH, YF = _y_hole(P, RACK), _y_front(P, RACK)
XS = keyhole_xs(P)
TALL = 60.0  # a stand-in tall enough to span the shelf from below the bed to above it


@pytest.fixture(scope="module")
def part():
    return make()


def vertical(d, x, y, z0=-40.0, z1=20.0):
    """A cylinder standing upright, from z0 to z1."""
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)


def test_one_valid_solid_with_the_expected_box(part):
    assert len(part.solids()) == 1 and part.is_valid
    b = part.bounding_box()
    half = P.width / 2 + SIDE  # 61 + 2: the wall is wider than the shelf
    assert (b.min.X, b.max.X) == pytest.approx((-half, half), abs=TOL)
    assert (b.min.Y, b.max.Y) == pytest.approx((RACK.face, YF), abs=TOL)  # 15.7 to 61.7
    assert (b.min.Z, b.max.Z) == pytest.approx((RACK.bottom, RACK.shelf), abs=TOL)  # -22 to -8
    assert 55e3 < part.volume < 65e3  # about 60 cm3 of plastic
    assert YH - RACK.rear == pytest.approx(22.0)
    assert YF - (YH + P.rim / 2) == pytest.approx(8.0)
    assert P.funnel_depth == pytest.approx(5.5)  # 22 down to 11 at 45 degrees


def test_seats_on_the_posts(part):
    assert seats(part, PEGS, RACK)
    assert printed().bounding_box().min.Z == pytest.approx(0, abs=TOL)
    from models.pegblock import holes
    assert holes(PEGS, RACK)[-1] + RACK.boss / 2 <= P.width / 2  # the wall covers every pad


def test_prints_over_no_air():
    assert overhangs(make(rounded=False), RACK) == []


def test_a_shaft_slides_in_along_the_channel_at_one_height_and_hangs_through_the_hole(part):
    for x in XS:
        path = Pos(x, (YH + YF + 10) / 2, -15) * Box(P.shaft, YF + 10 - YH, TALL)  # the sweep, from in front to the hole
        ends = vertical(P.shaft, x, YH) + vertical(P.shaft, x, YF + 10)
        assert overlap(part, path + ends) < TOL


def test_a_handle_cannot_go_down_through_the_hole_and_its_nose_settles_in_the_funnel(part):
    for x in XS:
        assert overlap(part, vertical(P.handle, x, YH, z0=RACK.shelf, z1=20)) < TOL  # rests on the shelf's top
        for z0 in (-9.0, -15.0, -30.0):  # lowered any further, it is in the plastic
            assert overlap(part, vertical(P.handle, x, YH, z0=z0, z1=20)) > 1.0
    x, nose = XS[0], 14.0
    seat = RACK.shelf - P.funnel_depth + (nose - P.hole) / 2  # where the cone is 14 across: -12
    assert overlap(part, vertical(nose, x, YH, z0=seat, z1=20)) < TOL
    assert overlap(part, vertical(nose, x, YH, z0=seat - 1, z1=20)) > 1.0


def test_a_channel_wider_by_2_mm_cannot_enter(part):
    d = P.channel + 2
    for x in XS:
        for y in (YH + 8, (YH + YF) / 2 + 2, YF - P.mouth):  # along the channel, to where its mouth begins
            assert overlap(part, vertical(d, x, y)) > 1.0


def test_neighbouring_funnels_leave_solid_between_them(part):
    gap = P.pitch - P.rim  # 8 mm at the rim
    for a, b in zip(XS, XS[1:]):
        between = Pos((a + b) / 2, (YH + YF - 1) / 2, -15) * Box(gap - 0.2, YF - 1 - YH, 12)  # hole's centre line to the front, clear of the eased edges
        assert overlap(part, between) == pytest.approx(between.volume, abs=TOL)
    assert gap == pytest.approx(8.0)


def test_the_mouth_is_wider_than_the_channel_at_the_front_edge(part):
    wide = Pos(XS[0], YF - 0.25, -15) * Box(P.channel + 2 * P.mouth - 1.0, 0.25, TALL)  # at the front edge
    assert overlap(part, wide) < TOL
    narrow = Pos(XS[0], YF - P.mouth - 1, -15) * Box(P.channel + 0.4, 0.5, TALL)  # past the chamfer
    assert overlap(part, narrow) > 1.0


@pytest.mark.parametrize("kw", [dict(shaft=10), dict(pitch=24), dict(rim=30), dict(funnel_angle=60),
                                dict(front_lip=4), dict(keyholes=0), dict(clear=20)])
def test_nonsense_is_refused(kw):
    with pytest.raises(ValueError):
        Comb(**kw)
