from math import pi

import pytest
from build123d import Axis, Box, Circle, Plane, Pos, revolve

from geometry import TOL, overlap
from models.bend import BendParams, concave_corner, convex_corner, turn
from models.clip import ClipParams

P = BendParams()

# name -> (maker, bend axis position, radial offset at which the cable can be lowered in)
GUIDES = {
    "turn": (turn, (0, 0), 1.5),
    "concave": (concave_corner, (P.concave_centre, P.concave_centre), (P.tip_r + P.trough_r) / 2 - P.centre_r),
    "convex": (convex_corner, (-P.convex_leg, -P.convex_leg), 1.5),
}


def cable(axis, dr=0.0, dh=0.0):
    """The cable as a full ring around the bend axis, moved out by dr and up by dh from its seat."""
    section = Pos(P.centre_r + dr, P.centre_h + dh) * Circle(P.cable_d / 2)
    return Pos(*axis, 0) * revolve(Plane.XZ * section, Axis.Z, 360)


@pytest.mark.parametrize("name", GUIDES)
def test_one_valid_solid(name):
    part = GUIDES[name][0]()
    assert len(part.solids()) == 1
    assert part.is_valid


@pytest.mark.parametrize("name", GUIDES)
def test_seated_cable_is_clear_and_the_lip_is_over_it(name):
    make, axis, _ = GUIDES[name]
    part = make()
    assert overlap(part, cable(axis)) == pytest.approx(0, abs=TOL)
    assert overlap(part, cable(axis, dh=1.5)) > 0.5, "lifting the seated cable has to hit the lip"


@pytest.mark.parametrize("name", GUIDES)
def test_cable_can_be_lowered_in_beside_the_lip(name):
    make, axis, dr = GUIDES[name]
    part = make()
    for dh in (8.0, 3.0, 0.0):
        assert overlap(part, cable(axis, dr, dh)) == pytest.approx(0, abs=TOL), f"blocked at {dh}"


def test_rejects_a_bend_too_tight_for_cat6():
    with pytest.raises(ValueError):
        BendParams(bend_r=20.0)


def test_rejects_a_lip_that_needs_supports():
    with pytest.raises(ValueError):
        BendParams(lip_wrap=60.0)


def test_cable_meets_the_straight_clips_at_the_same_height_off_the_wall():
    clip_axis = ClipParams().centre_y
    assert P.centre_h == pytest.approx(clip_axis)
    assert P.standoff == pytest.approx(clip_axis)


def test_turn_has_a_flat_back_as_wide_as_the_cable_hides():
    part = turn()
    box = part.bounding_box()
    r_out = P.centre_r + P.bore_r
    assert box.min.Z == pytest.approx(0, abs=TOL)
    assert box.size.Z == pytest.approx(P.top_h, abs=TOL)
    assert box.size.X == pytest.approx(r_out, abs=TOL)
    back = sum(f.area for f in part.faces() if abs(f.center().Z) < TOL)
    assert back == pytest.approx(pi / 4 * (r_out**2 - P.fence_r**2), abs=0.01)


def test_concave_corner_has_a_flat_on_each_wall():
    part = concave_corner()
    box = part.bounding_box()
    assert (box.min.X, box.min.Y, box.min.Z) == pytest.approx((0, 0, 0), abs=TOL)
    assert (box.size.X, box.size.Y) == pytest.approx((P.concave_leg, P.concave_leg), abs=TOL)
    flat = (P.concave_leg - P.apex_relief) * P.top_h
    assert sum(f.area for f in part.faces() if abs(f.center().X) < TOL) == pytest.approx(flat, abs=0.01)
    assert sum(f.area for f in part.faces() if abs(f.center().Y) < TOL) == pytest.approx(flat, abs=0.01)


def test_convex_corner_wraps_the_wall_without_entering_it():
    part = convex_corner()
    wall = Pos(-50, -50, 0) * Box(100, 100, 100)
    assert overlap(part, wall) == pytest.approx(0, abs=TOL)
    flat = (P.convex_leg - P.apex_relief) * P.top_h
    on_y = sum(f.area for f in part.faces() if abs(f.center().Y) < TOL and f.center().X < 0)
    on_x = sum(f.area for f in part.faces() if abs(f.center().X) < TOL and f.center().Y < 0)
    assert on_y == pytest.approx(flat, abs=0.01)
    assert on_x == pytest.approx(flat, abs=0.01)
