from dataclasses import replace
from math import cos, hypot, radians, sin

import pytest
from build123d import Axis, Box, Circle, Cylinder, Plane, Pos, Rot, revolve

from geometry import TOL, overlap, socket_is_sound
from models import inchworm, snail
from models.bend import BendParams
from models.mount import MOUNT, keyed
from models.outside_corner import DIAGONAL, WALL_CORNER, OutsideCornerParams, make, sockets, wall_corner

DOOR = OutsideCornerParams()
B = DOOR.bend
both = pytest.mark.parametrize("p", [DOOR, WALL_CORNER], ids=["door", "wall"])


def arc(axis, dr, dh, span):
    """A length of cable about axis, moved out from it by dr and off the printed face by dh. span is (start, sweep)."""
    section = Pos(B.centre_r + dr, B.centre_h + dh) * Circle(B.cable_d / 2)
    return Pos(*axis, 0) * Rot(0, 0, span[0]) * revolve(Plane.XZ * section, Axis.Z, span[1])


def main(p, dr=0.0, dh=0.0, span=None):
    """The cable on the main arc, or on the part of it given by span."""
    return arc((p.inset, -p.inset), dr, dh, span or (90 - p.ramp_arc, 90 + 2 * p.ramp_arc))


def ramp(p, dr=0.0, dh=0.0, span=None):
    """The cable on the left ramp. About its axis the block is outward, so dr > 0 is toward the block."""
    return arc(p.ramp_centre, dr, dh, span or (0, p.ramp_arc))


def clasp(p):
    return (0, p.clasp_arc)


def fill(p):
    return (p.clasp_arc, p.ramp_arc - p.clasp_arc)


def block(grow=0.0):
    """What the cable goes round, which fills x > 0, y < 0, grown by grow on its two faces."""
    return Pos(50 - grow, -50 + grow, 0) * Box(100, 100, 100)


@both
def test_one_valid_solid(p):
    part = make(p)
    assert len(part.solids()) == 1
    assert part.is_valid


@both
def test_bounding_box(p):
    box = make(p).bounding_box()
    assert box.min.X == pytest.approx(-p.bulge, abs=TOL)
    assert box.max.X == pytest.approx(p.tail, abs=TOL)
    assert box.min.Y == pytest.approx(-p.tail, abs=TOL)
    assert box.max.Y == pytest.approx(p.bulge, abs=TOL)
    assert box.min.Z == pytest.approx(0, abs=TOL)
    assert box.max.Z == pytest.approx(B.top_h, abs=TOL)
    assert 58 < box.size.X < 62 and 7 < box.size.Z < 8


@both
def test_printed_face_is_flat_and_broad(p):
    flat = [f for f in make(p).faces() if abs(f.center().Z) < TOL]
    assert sum(f.area for f in flat) > 1000


@both
def test_stays_clear_of_the_block(p):
    part = make(p)
    assert overlap(part, block(grow=p.gap - 0.01)) == pytest.approx(0, abs=TOL)
    # ...and reaches it: growing the block past the gap bites into the part along both faces.
    assert overlap(part, block(grow=p.gap + 0.5)) > 100


@both
def test_part_is_its_own_mirror_image(p):
    """So a door's print, turned a quarter turn, fits the other upper corner."""
    part = make(p)
    assert overlap(part, part.mirror(DIAGONAL)) == pytest.approx(part.volume, rel=1e-4)


def test_door_cable_enters_and_leaves_against_the_block():
    assert ramp(DOOR).bounding_box().max.X == pytest.approx(-DOOR.run_gap, abs=TOL)
    assert DOOR.run_gap < 1.5


def test_wall_cable_enters_and_leaves_as_far_off_the_wall_as_the_baseline_clips_hold_it():
    assert WALL_CORNER.run_x == pytest.approx(B.standoff)
    assert ramp(WALL_CORNER).bounding_box().max.X == pytest.approx(-(B.standoff - B.cable_d / 2), abs=TOL)


def test_cable_swings_out_no_further_than_it_has_to():
    """The floor is set by the bend radius: the swing with nothing at all at the block's corner."""
    floor = B.bend_r + B.cable_d - B.bend_r * 2**-0.5
    assert floor == pytest.approx(13.32, abs=0.01)
    assert main(DOOR).bounding_box().min.X == pytest.approx(-(DOOR.bulge - B.clearance), abs=TOL)
    assert DOOR.bulge - floor < 2
    assert WALL_CORNER.bulge - floor < 2.5  # more, for the material that lets the corner bead be cut round


@both
def test_path_is_three_arcs_that_meet_tangent(p):
    """Tangent arcs that curve opposite ways have axes two radii apart, in line with where they meet."""
    dx, dy = p.inset - p.ramp_centre[0], -p.inset - p.ramp_centre[1]
    assert hypot(dx, dy) == pytest.approx(2 * B.centre_r)
    meet = radians(p.ramp_arc)
    assert (dx, dy) == pytest.approx((2 * B.centre_r * cos(meet), 2 * B.centre_r * sin(meet)))
    # Where the ramp starts, the cable runs parallel to the block's face.
    assert p.ramp_centre[0] + B.centre_r == pytest.approx(-p.run_x)
    whole = main(p) + ramp(p) + ramp(p).mirror(DIAGONAL)
    assert len(whole.solids()) == 1


@both
def test_bend_is_never_tighter_than_the_cable_allows(p):
    assert B.bend_r >= 4 * B.cable_d
    corner_to_axis = (p.inset + p.gap) * 2**0.5
    assert corner_to_axis == pytest.approx(B.bend_r - p.apex_t)


@both
def test_cable_seats_without_interference(p):
    part = make(p)
    for piece in (main(p), ramp(p), ramp(p).mirror(DIAGONAL)):
        assert overlap(part, piece) == pytest.approx(0, abs=TOL)


@both
def test_lip_covers_the_cable_through_the_main_arc(p):
    part = make(p)
    for start in (65, 100, 130, 165, 200):
        assert overlap(part, main(p, dh=1.0, span=(start, 8))) > 0.5


@both
def test_clasps_cover_the_cable_at_both_ends(p):
    part = make(p)
    lifted = ramp(p, dh=1.0, span=clasp(p))
    assert overlap(part, lifted) > 0.5
    assert overlap(part, lifted.mirror(DIAGONAL)) > 0.5


@both
def test_cable_can_be_put_into_a_clasp_from_the_block_side(p):
    """Moved toward the block until it is clear of the lip, the cable goes straight in and misses the block."""
    part = make(p)
    shift = p.lip_cover + 0.1
    assert shift < p.run_gap
    for lift in (0.0, 2.0, 4.0, 8.0):
        entering = ramp(p, dr=shift, dh=lift, span=clasp(p))
        assert overlap(part, entering) == pytest.approx(0, abs=TOL)
        assert overlap(block(), entering) == pytest.approx(0, abs=TOL)


@both
def test_ramp_fill_holds_nothing(p):
    """Between clasp and lobe the cable lifts straight out; the fill only closes the gap to the block."""
    part = make(p)
    for lift in (1.0, 4.0, 8.0):
        assert overlap(part, ramp(p, dh=lift, span=fill(p))) == pytest.approx(0, abs=TOL)
    # ...and it does close it: the cable cannot move toward the block there.
    assert overlap(part, ramp(p, dr=0.5, span=fill(p))) > 0.5


def test_sized_from_the_baseline_clip():
    assert B == BendParams()
    assert 2 * B.bore_r == pytest.approx(6.05)
    assert B.centre_h == pytest.approx(4.525)


def test_door_rings_are_grooves_not_cuts():
    plain = make(replace(DOOR, rings=0))
    removed = plain.volume - make().volume
    assert 40 < removed < 0.05 * plain.volume
    flat = lambda part: sum(f.area for f in part.faces() if abs(f.center().Z) < TOL)
    assert flat(make()) == pytest.approx(flat(plain), rel=1e-6)


def test_wall_corner_has_a_flat_to_tape_on_each_wall():
    part = wall_corner()
    on_x = sum(f.area for f in part.faces() if abs(f.center().X) < TOL and f.center().Y < 0)
    on_y = sum(f.area for f in part.faces() if abs(f.center().Y) < TOL and f.center().X > 0)
    assert on_x == pytest.approx(on_y, rel=1e-4)
    assert on_x > 250


def test_wall_corner_is_cut_back_round_the_corner_bead():
    bead = Cylinder(WALL_CORNER.relief - 0.01, 50)
    assert overlap(wall_corner(), bead) == pytest.approx(0, abs=TOL)
    assert overlap(make(), bead) > 1  # the door corner is not: a casing's block has a clean corner


@both
def test_sockets_are_sound_and_mirror_each_other(p):
    part = make(p)
    left, upper = sockets(p)
    for at in (left, upper):
        assert socket_is_sound(part, at, MOUNT.guide_depth, MOUNT.min_wall)
    assert (left.position.X, left.position.Y) == pytest.approx((-upper.position.Y, -upper.position.X))
    assert -left.position.X - p.gap == pytest.approx(MOUNT.edge_offset)


@both
@pytest.mark.parametrize("figure", [snail, inchworm], ids=["snail", "inchworm"])
def test_an_adornment_keyed_to_either_socket_sits_on_top_and_beside_the_block(p, figure):
    guide = make(p)
    for at in sockets(p):
        placed = keyed(figure.make(), figure.SOCKET, at)
        assert placed.bounding_box().min.Z == pytest.approx(B.top_h, abs=TOL)
        assert overlap(placed, guide) == pytest.approx(0, abs=TOL)
        assert overlap(placed, block()) == pytest.approx(0, abs=TOL)


@pytest.mark.parametrize(
    "bad",
    [
        {"apex_t": 30.0},  # main arc's axis outside the block
        {"apex_t": 1.0},  # too thin at the block's corner
        {"relief": 1.0},  # the same, after the cut-back
        {"run_gap": 0.9},  # cable cannot pass the clasp's lip
        {"run_gap": 13.0},  # cable already outside the main arc: no ramp
        {"clasp_len": 20.0},  # longer than the ramp
        {"ring_pitch": 1.5},  # groove into the lip
        {"rings": 2},  # second groove where the socket is
    ],
)
def test_rejects_parameters_that_cannot_work(bad):
    with pytest.raises(ValueError):
        replace(DOOR, **bad)
