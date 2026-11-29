from dataclasses import replace
from math import cos, radians, tan
from types import SimpleNamespace

import pytest
from build123d import Align, Box, Cylinder, Location, Pos, Rot

from geometry import TOL, overhangs, overlap, seats
from models.pegblock import RACK, holes
from models.spool_peg import DEFAULT, SpoolPeg, axis, make, printed

R = RACK
PRINTING = SimpleNamespace(up=(0, 0, 1), overhang=45.0, bottom=0.0)
BORE, SPOOL = 16.0, 60.0


@pytest.fixture(scope="module")
def part():
    return make()


@pytest.fixture(scope="module")
def sharp():
    return make(rounded=False)


@pytest.fixture(scope="module")
def lying():
    return printed()


def spool(lift: float = 0.0, start: float = 4.0, slide: float = 0.0):
    """A tube standing in for a spool: bore 16, 60 long, along the peg's axis. At rest (lift 0) its bore's top
    touches the bar's top; `lift` raises it perpendicular to the axis, `slide` moves it toward the tip."""
    rest = DEFAULT.radius - BORE / 2
    tube = Cylinder(BORE / 2 + 3, SPOOL, align=(Align.CENTER, Align.CENTER, Align.MIN)) - Cylinder(BORE / 2, SPOOL + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return Location(axis(DEFAULT, R)) * (Pos(0, rest + lift, start + slide) * tube)


def test_one_valid_solid_with_its_bounding_box_as_hung(part):
    assert len(part.solids()) == 1 and part.is_valid
    box = part.bounding_box()
    xs = holes(2, R)
    # x: the pads' width from the first hole to the second; y: pads on the posts' faces to the nose; z: bed to the nose's top
    assert (box.min.X, box.max.X) == pytest.approx((xs[0] - R.boss / 2, xs[1] + R.boss / 2), abs=TOL)
    assert (box.min.Y, box.max.Y) == pytest.approx((R.face, 102.5), abs=0.05)
    assert (box.min.Z, box.max.Z) == pytest.approx((R.bottom, 7.19), abs=0.05)
    assert part.volume / 1000 == pytest.approx(9.39, abs=0.1)  # cm3


def test_it_seats_on_the_posts(part):
    assert seats(part, 2, R)


def test_nothing_hangs_below_the_bed_or_in_front_of_the_posts_but_the_pads(part):
    box = part.bounding_box()
    assert box.min.Z == pytest.approx(R.bottom, abs=TOL) and box.min.Y == pytest.approx(R.face, abs=TOL)
    in_front = Pos(0, (R.face + R.stand + R.face) / 2, 0) * Box(200, R.stand, 200)
    pads = overlap(part, in_front)
    assert pads < 2 * R.boss * R.stand * (R.shelf - R.bottom)  # at most the two pads, keyways cut out of them


def test_it_prints_over_no_air_except_the_keyways_flanks(sharp):
    laid = printed(rounded=False)
    found = overhangs(laid, PRINTING)
    assert found, "the keyways' upper flanks are the accepted overhang: the check must see them"
    for normal, low, high in found:
        in_keyway = low[1] >= R.face - 1e-3 and high[1] <= R.rear
        in_guide_hole = abs(low[1] - high[1]) < DEFAULT.hole_d and low[1] > R.rear + 60
        assert in_keyway or in_guide_hole, (tuple(normal), tuple(low), tuple(high))
    assert not [f for f in found if f[1][1] > R.rear]  # none beyond the pads: the peg, lip and hole print clean


def test_the_peg_rises_ten_degrees(sharp):
    def centre(y: float) -> float:
        cut = sharp & (Pos(0, y, 0) * Box(300, 0.2, 300))
        box = cut.bounding_box()
        return (box.min.Z + box.max.Z) / 2

    y0, y1 = 40.0, 80.0
    assert (centre(y1) - centre(y0)) / (y1 - y0) == pytest.approx(tan(radians(DEFAULT.rise)), abs=2e-3)
    box = sharp.bounding_box()
    root = DEFAULT.root_z
    assert box.max.Z - (root + DEFAULT.radius / cos(radians(DEFAULT.rise))) > 14  # the tip stands well above the root's top


def test_it_prints_lying_on_its_side_on_a_flat_face(lying):
    box = lying.bounding_box()
    xs = holes(2, R)
    assert box.min.Z == pytest.approx(0, abs=TOL)
    assert box.max.Z == pytest.approx(xs[1] - xs[0] + R.boss, abs=0.01)  # the width across the board is now the height
    flat = sum(f.area for f in lying.faces() if abs(f.center().Z) < TOL and f.normal_at().Z < -0.999)
    peg_flat = DEFAULT.length * 2 * (DEFAULT.radius**2 - (DEFAULT.flat / 2) ** 2) ** 0.5  # the peg's flat alone
    assert flat > peg_flat + 2 * R.boss * R.stand  # the peg's flat, the wall's edge and the pads, joined
    assert flat > 700  # mm2, to stick to a bed


def test_a_spool_sits_behind_the_lip_and_is_stopped_by_it(part):
    assert overlap(part, spool()) < TOL
    assert overlap(part, spool(slide=20.0)) > 10  # slid forward over the lip: the lip is in its bore


def test_a_spool_lifted_by_the_lips_height_clears_it_and_the_nose(part):
    lift = DEFAULT.lip_h + 0.05
    for slide in (20.0, 40.0):  # a spool whose rear end is on the gusset (the first 12 mm) lifts at its front, it does not rise level
        assert overlap(part, spool(lift, slide=slide)) < TOL, slide


def test_the_guide_hole_passes_a_2_5_mm_cylinder_along_x_and_not_a_3_5(part):
    s = DEFAULT.hole_s
    at = axis(DEFAULT, R)
    for d, free in ((2.5, True), (3.5, False)):
        rod = Location(at) * (Pos(0, 0, s) * Rot(0, 90, 0) * Cylinder(d / 2, 30))
        assert (overlap(part, rod) < TOL) == free
    # and it is inside the peg's outline: plastic above and below it
    above = Location(at) * (Pos(0, DEFAULT.hole_d, s) * Rot(0, 90, 0) * Cylinder(0.3, 6))
    assert overlap(part, above) > 0.5


@pytest.mark.parametrize("change", [{"flat": 12.0}, {"lip_l": 3.0}, {"nose": 4.0}, {"rise": 0.0}, {"bore": 12.0}])
def test_nonsense_parameters_are_refused(change):
    with pytest.raises(ValueError):
        SpoolPeg(**change)


def test_a_flat_wider_than_the_pad_is_refused():
    with pytest.raises(ValueError):
        make(replace(DEFAULT, height=20.0, flat=15.0, bore=26.0))
