from math import cos, pi, radians, sin

import pytest
from build123d import Axis, Box, Circle, Plane, Pos, Vector, revolve

from geometry import TOL, overlap, socket_is_sound
from models import inchworm, snail
from models.bend import BendParams, concave_corner, concave_sockets, turn
from models.mount import MOUNT, keyed

P = BendParams()

# name -> (maker, bend axis position, height of the seated cable's axis, which way along z the
# cable goes in and out (+1 up, -1 down), radial offset at which it can pass the lip)
GUIDES = {
    "turn": (turn, (0, 0), P.centre_h, +1, 1.5),
    "concave": (
        concave_corner,
        (P.concave_centre, P.concave_centre),
        P.top_h - P.centre_h,
        -1,
        (P.tip_r + P.trough_r) / 2 - P.centre_r,
    ),
}


def cable(name, dr=0.0, out=0.0):
    """The cable as a full ring around the bend axis, moved by dr radially and by `out` toward the open side."""
    _, axis, seat, way, _ = GUIDES[name]
    section = Pos(P.centre_r + dr, seat + way * out) * Circle(P.cable_d / 2)
    return Pos(*axis, 0) * revolve(Plane.XZ * section, Axis.Z, 360)


def on_arc(deg, r, h):
    return Vector(r * cos(radians(deg)), r * sin(radians(deg)), h)


@pytest.mark.parametrize("name", GUIDES)
def test_one_valid_solid(name):
    part = GUIDES[name][0]()
    assert len(part.solids()) == 1
    assert part.is_valid


@pytest.mark.parametrize("name", GUIDES)
def test_seated_cable_is_clear_and_the_lip_is_in_its_way_out(name):
    part = GUIDES[name][0]()
    assert overlap(part, cable(name)) == pytest.approx(0, abs=TOL)
    assert overlap(part, cable(name, out=1.5)) > 0.5, "moving the seated cable toward the open side has to hit the lip"


@pytest.mark.parametrize("name", GUIDES)
def test_cable_can_pass_beside_the_lip(name):
    part = GUIDES[name][0]()
    dr = GUIDES[name][4]
    for out in (8.0, 3.0, 0.0):
        assert overlap(part, cable(name, dr, out)) == pytest.approx(0, abs=TOL), f"blocked at {out}"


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


def test_turn_has_a_rounded_shoulder():
    part = turn()
    assert not part.is_inside(on_arc(45, P.fence_r + 0.2, P.top_h - 0.2))  # the square corner is gone
    assert part.is_inside(on_arc(45, P.fence_r + 0.2, P.top_h - P.edge_r - 0.5))
    assert part.is_inside(on_arc(45, P.tip_r - 0.2, P.top_h - 0.1))  # the lip keeps its full height


def test_turn_ends_roll_down_to_the_plate():
    part = turn()
    r = P.fence_r + P.wall / 2
    for end in ((r, 0.5), (0.5, r)):
        assert part.is_inside(Vector(*end, P.base_t / 2)), "the plate runs to the end"
        assert part.is_inside(Vector(*end, 3.5))
        assert not part.is_inside(Vector(*end, 4.5)), "the fence is still standing 0.5 mm from the end"
    assert part.is_inside(on_arc(45, r, P.top_h - P.edge_r - 0.5))


def test_concave_corner_has_a_flat_on_each_wall():
    part = concave_corner()
    box = part.bounding_box()
    assert (box.min.X, box.min.Y, box.min.Z) == pytest.approx((0, 0, 0), abs=TOL)
    assert tuple(box.size) == pytest.approx((P.concave_leg, P.concave_leg, P.cap_h), abs=TOL)
    # The whole height, less the corner that the rounded end of the top takes off.
    flat = (P.concave_leg - P.apex_relief) * P.cap_h - (1 - pi / 4) * P.edge_r**2
    assert sum(f.area for f in part.faces() if abs(f.center().X) < TOL) == pytest.approx(flat, abs=0.01)
    assert sum(f.area for f in part.faces() if abs(f.center().Y) < TOL) == pytest.approx(flat, abs=0.01)


def test_concave_corner_covers_the_cable():
    part = concave_corner()
    c, seat = P.concave_centre, P.top_h - P.centre_h
    over = Vector(c, c, 0) + on_arc(225, P.centre_r, P.open_h + P.cap_t / 2)
    assert part.is_inside(over)
    assert not part.is_inside(Vector(over.X, over.Y, seat))
    # Where the cable leaves, the rounded edge leaves a roof over it.
    assert part.is_inside(Vector(P.concave_leg - 0.05, P.standoff, P.open_h + 0.2))
    assert part.is_inside(Vector(P.standoff, P.concave_leg - 0.05, P.open_h + 0.2))


def test_concave_corner_edges_that_show_are_rounded_and_those_on_the_walls_are_not():
    part = concave_corner()
    c = P.concave_centre
    room_side = lambda h: Vector(c, c, 0) + on_arc(225, P.fence_r + 0.3, h)
    assert not part.is_inside(room_side(P.cap_h - 0.3))
    assert part.is_inside(room_side(P.cap_h - P.edge_r - 0.5))
    assert not part.is_inside(Vector(P.concave_leg - 0.3, 5.0, P.cap_h - 0.3))  # the end of a leg
    assert part.is_inside(Vector(0.2, 5.0, P.cap_h - 0.2))  # against a wall
    assert part.is_inside(Vector(5.0, 0.2, P.cap_h - 0.2))


def test_rejects_a_cap_too_thin_for_its_rounded_edge():
    with pytest.raises(ValueError):
        BendParams(cap_t=2.0)


def test_rejects_rounding_that_takes_the_lip():
    with pytest.raises(ValueError):
        BendParams(edge_r=2.5, cap_t=4.0)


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
        assert placed.bounding_box().min.Z == pytest.approx(P.cap_h, abs=TOL)
        assert overlap(placed, guide) == pytest.approx(0, abs=TOL)
        fits.append(overlap(placed, walls) < TOL)
    assert sorted(fits) == [False, True]
