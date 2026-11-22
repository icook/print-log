from math import cos, pi, radians, sin

import pytest
from build123d import Axis, Circle, Plane, Pos, Rot, Vector, extrude, revolve

from geometry import TOL, overlap
from models.bend import SWAP_XY, BendParams, turn, wall_corner

P = BendParams()
C = P.corner_axis

# name -> (maker, where the turn's own frame is in the part, radial offset at which the cable passes the lip)
GUIDES = {
    "turn": (turn, Pos(0, 0, 0), 1.5),
    "wall": (wall_corner, Pos(C, C, 0) * Rot(0, 0, 180), (P.tip_r + C) / 2 - P.centre_r),
}


def cable(name, dr=0.0, dh=0.0):
    """The cable through the quarter turn, moved out by dr and up by dh from its seat."""
    section = Pos(P.centre_r + dr, P.centre_h + dh) * Circle(P.cable_d / 2)
    return GUIDES[name][1] * revolve(Plane.XZ * section, Axis.Z, 90)


def runs(dh=0.0):
    """Wall corner: the cable's two straight runs along the walls, on from the ends of the turn."""
    disc, length = Circle(P.cable_d / 2), P.flat_len + 10
    along_x = extrude(Plane(origin=(C, P.standoff, P.centre_h + dh), z_dir=(1, 0, 0)) * disc, length)
    along_y = extrude(Plane(origin=(P.standoff, C, P.centre_h + dh), z_dir=(0, 1, 0)) * disc, length)
    return along_x + along_y


def on_arc(deg, r, h):
    return Vector(r * cos(radians(deg)), r * sin(radians(deg)), h)


@pytest.mark.parametrize("name", GUIDES)
def test_one_valid_solid(name):
    part = GUIDES[name][0]()
    assert len(part.solids()) == 1
    assert part.is_valid


@pytest.mark.parametrize("name", GUIDES)
def test_seated_cable_is_clear_and_the_lip_is_over_it(name):
    part = GUIDES[name][0]()
    assert overlap(part, cable(name)) == pytest.approx(0, abs=TOL)
    assert overlap(part, cable(name, dh=1.5)) > 0.5, "lifting the seated cable has to hit the lip"


@pytest.mark.parametrize("name", GUIDES)
def test_cable_can_be_lowered_in_beside_the_lip(name):
    make, _, dr = GUIDES[name]
    part = make()
    for dh in (8.0, 3.0, 0.0):
        assert overlap(part, cable(name, dr, dh)) == pytest.approx(0, abs=TOL), f"blocked at {dh}"


def test_rejects_a_bend_too_tight_for_cat6():
    with pytest.raises(ValueError):
        BendParams(bend_r=20.0)


def test_rejects_a_lip_that_needs_supports():
    with pytest.raises(ValueError):
        BendParams(lip_wrap=60.0)


def test_rejects_rounding_that_takes_the_lip():
    with pytest.raises(ValueError):
        BendParams(edge_r=2.5)


def test_rejects_a_flat_too_short_for_its_rolled_end():
    with pytest.raises(ValueError):
        BendParams(flat_len=8.0)


def test_rejects_a_standoff_that_leaves_no_flat_behind_the_cable():
    with pytest.raises(ValueError):
        BendParams(standoff=3.5)


def test_cable_meets_the_baseline_clips_at_the_same_height_off_the_wall():
    """The baseline clip has a 6.05 mm bore with its axis 4.525 mm off the wall, on a 1.5 mm plate."""
    assert 2 * P.bore_r == pytest.approx(6.05)
    assert P.centre_h == pytest.approx(4.525)  # the turn, whose back is on the wall
    assert P.standoff == pytest.approx(4.525)  # the wall corner
    assert P.back_t == pytest.approx(1.5)
    assert C - P.centre_r == pytest.approx(P.standoff)  # its arc is tangent to both runs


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


def test_wall_corner_has_a_flat_on_each_wall():
    part = wall_corner()
    box = part.bounding_box()
    assert tuple(box.min) == pytest.approx((0, 0, 0), abs=TOL)
    assert tuple(box.size) == pytest.approx((C + P.flat_len, C + P.flat_len, P.top_h), abs=TOL)
    # The whole height, less what the rolled far end and the rounded near corner take off.
    flat = P.flat_len * P.top_h - (1 - pi / 4) * (P.open_h**2 + P.edge_r**2)
    assert flat > 120
    assert sum(f.area for f in part.faces() if abs(f.center().X) < TOL) == pytest.approx(flat, abs=0.01)
    assert sum(f.area for f in part.faces() if abs(f.center().Y) < TOL) == pytest.approx(flat, abs=0.01)


def test_wall_corner_is_the_strip_and_two_rests_with_nothing_in_the_corner():
    part = wall_corner()
    r_out, inner = P.centre_r + P.bore_r, P.centre_r - P.bore_r
    strip = pi / 4 * (r_out**2 - P.fence_r**2)
    rests = 2 * P.flat_len * (C - inner)
    underside = sum(f.area for f in part.faces() if abs(f.center().Z) < TOL)
    assert underside == pytest.approx(strip + rests, abs=0.05)
    assert not part.is_inside(Vector(6, 6, P.base_t / 2))
    mirrored = part.mirror(SWAP_XY)
    assert (part - mirrored).volume == pytest.approx(0, abs=TOL)


def test_wall_corner_rests_hold_the_runs_off_the_wall_and_leave_them_free_to_lift():
    part = wall_corner()
    for dh in (0.0, 3.0, 8.0):
        assert overlap(part, runs(dh)) == pytest.approx(0, abs=TOL), f"blocked at {dh}"
    for x, y in ((C + 8, 1.0), (1.0, C + 8)):
        assert part.is_inside(Vector(x, y, P.centre_h)), "the flat is between the cable and the wall"
        assert part.is_inside(Vector(x, y, P.top_h - 0.2)), "and as tall as the cable"
    for x, y in ((C + 8, P.standoff), (P.standoff, C + 8)):
        assert part.is_inside(Vector(x, y, P.base_t / 2)), "the plate is under the cable"


def test_wall_corner_flats_have_no_square_end():
    part = wall_corner()
    assert not part.is_inside(Vector(C + P.flat_len - 0.5, 0.75, 4.5))  # the far end rolls down
    assert part.is_inside(Vector(C + P.flat_len - 0.5, 0.75, 3.5))
    assert not part.is_inside(Vector(C + 0.2, 0.75, P.top_h - 0.2))  # the near end's top corner is rounded
    assert part.is_inside(Vector(C + 0.2, 0.75, P.top_h - P.edge_r - 0.5))
