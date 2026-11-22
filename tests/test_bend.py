from math import pi

import pytest
from build123d import Axis, Box, Circle, Plane, Pos, revolve

from geometry import TOL, overlap, socket_is_sound
from models import inchworm, snail
from models.bend import BendParams, concave_corner, concave_sockets, turn
from models.mount import MOUNT, keyed

P = BendParams()

# name -> (maker, bend axis position, radial offset at which the cable can be lowered in)
GUIDES = {
    "turn": (turn, (0, 0), 1.5),
    "concave": (concave_corner, (P.concave_centre, P.concave_centre), (P.tip_r + P.trough_r) / 2 - P.centre_r),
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


def test_cable_meets_the_baseline_clips_at_the_same_height_off_the_wall():
    """The baseline clip has a 6.05 mm bore with its axis 4.525 mm off the wall."""
    assert 2 * P.bore_r == pytest.approx(6.05)
    assert P.centre_h == pytest.approx(4.525)  # the turn, whose back is on the wall
    assert P.standoff == pytest.approx(4.525)  # the concave corner
    assert P.concave_centre - P.centre_r == pytest.approx(P.standoff)  # its arc is tangent to both runs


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


def test_concave_corner_has_a_flat_back_for_the_door_foot():
    """At a door's foot it lies on its back, and the back is what is stuck to the wall."""
    part = concave_corner()
    back = sum(f.area for f in part.faces() if abs(f.center().Z) < TOL)
    assert back > 300
    assert back > 2 * (P.concave_leg - P.apex_relief) * P.top_h  # more to tape than both wall flats together


def test_concave_corner_is_no_longer_than_a_palm():
    assert 20 < P.concave_leg < 25


def test_concave_corner_sockets_are_sound_and_mirror_each_other():
    part = concave_corner()
    on_y_wall, on_x_wall = concave_sockets()
    for at in (on_y_wall, on_x_wall):
        assert socket_is_sound(part, at, MOUNT.guide_depth, MOUNT.min_wall)
    assert (on_y_wall.position.X, on_y_wall.position.Y) == pytest.approx((on_x_wall.position.Y, on_x_wall.position.X))
    assert on_y_wall.position.Y == pytest.approx(MOUNT.edge_offset)


@pytest.mark.parametrize("figure", [snail, inchworm], ids=["snail", "inchworm"])
def test_one_of_the_two_sockets_takes_each_adornment_clear_of_both_walls(figure):
    """An adornment lies along one wall, so its long end has to point away from the other."""
    walls = Pos(-50, 150, 0) * Box(100, 400, 100) + Pos(150, -50, 0) * Box(400, 100, 100)
    guide = concave_corner()
    fits = []
    for at in concave_sockets():
        placed = keyed(figure.make(), figure.SOCKET, at)
        assert placed.bounding_box().min.Z == pytest.approx(P.top_h, abs=TOL)
        assert overlap(placed, guide) == pytest.approx(0, abs=TOL)
        fits.append(overlap(placed, walls) < TOL)
    assert sorted(fits) == [False, True]
