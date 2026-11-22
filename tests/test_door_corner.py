from dataclasses import replace
from math import cos, hypot, radians, sin

import pytest
from build123d import Axis, Box, Circle, Plane, Pos, Rot, revolve

from geometry import TOL, overlap
from models.door_corner import BASELINE, DIAGONAL, DoorCornerParams, make

P = DoorCornerParams()
B = P.bend
MAIN = (P.inset, -P.inset)  # axis of the main arc
MAIN_ARC = (90 - P.ramp_arc, 90 + 2 * P.ramp_arc)  # (start, sweep) of the main arc about its axis


def arc(axis, dr, dh, span):
    """A length of cable about axis, moved out from it by dr and off the wall by dh. span is (start, sweep)."""
    section = Pos(B.centre_r + dr, B.centre_h + dh) * Circle(B.cable_d / 2)
    return Pos(*axis, 0) * Rot(0, 0, span[0]) * revolve(Plane.XZ * section, Axis.Z, span[1])


def main(dr=0.0, dh=0.0, span=MAIN_ARC):
    return arc(MAIN, dr, dh, span)


def ramp(dr=0.0, dh=0.0, span=(0, P.ramp_arc)):
    """The left ramp. About its axis the block is outward, so dr > 0 moves the cable toward the block."""
    return arc(P.ramp_centre, dr, dh, span)


CLASP = (0, P.clasp_arc)
FILL = (P.clasp_arc, P.ramp_arc - P.clasp_arc)


def block(grow=0.0):
    """The casing's corner block, which fills x > 0, y < 0, grown by grow on its two faces."""
    return Pos(50 - grow, -50 + grow, 0) * Box(100, 100, 100)


def test_one_valid_solid():
    part = make()
    assert len(part.solids()) == 1
    assert part.is_valid


def test_bounding_box():
    box = make().bounding_box()
    assert box.min.X == pytest.approx(-P.bulge, abs=TOL)
    assert box.max.X == pytest.approx(P.tail, abs=TOL)
    assert box.min.Y == pytest.approx(-P.tail, abs=TOL)
    assert box.max.Y == pytest.approx(P.bulge, abs=TOL)
    assert box.min.Z == pytest.approx(0, abs=TOL)
    assert box.max.Z == pytest.approx(B.top_h, abs=TOL)
    assert 58 < box.size.X < 62 and 7 < box.size.Z < 8


def test_flat_back_big_enough_for_tape():
    back = [f for f in make().faces() if abs(f.center().Z) < TOL]
    assert sum(f.area for f in back) > 1000


def test_stays_clear_of_the_block():
    part = make()
    assert overlap(part, block(grow=P.gap - 0.01)) == pytest.approx(0, abs=TOL)
    # ...and reaches it: growing the block past the gap bites into the part along both faces.
    assert overlap(part, block(grow=P.gap + 0.5)) > 100


def test_same_part_fits_both_upper_corners():
    """Its mirror image across the diagonal is itself, so a quarter turn makes the other hand."""
    part = make()
    assert overlap(part, part.mirror(DIAGONAL)) == pytest.approx(part.volume, rel=1e-4)


def test_cable_enters_and_leaves_against_the_block():
    assert ramp().bounding_box().max.X == pytest.approx(-P.run_gap, abs=TOL)
    assert P.run_gap < 1.5


def test_cable_swings_out_no_further_than_it_has_to():
    """The floor is set by the bend radius: the swing with nothing at all at the block's corner."""
    floor = B.bend_r + B.cable_d - B.bend_r * 2**-0.5
    assert floor == pytest.approx(13.32, abs=0.01)
    assert main().bounding_box().min.X == pytest.approx(-(P.bulge - B.clearance), abs=TOL)
    assert P.bulge < 15.5
    assert P.bulge - floor < 2


def test_path_is_three_arcs_that_meet_tangent():
    """Tangent arcs that curve opposite ways have axes two radii apart, in line with where they meet."""
    dx, dy = MAIN[0] - P.ramp_centre[0], MAIN[1] - P.ramp_centre[1]
    assert hypot(dx, dy) == pytest.approx(2 * B.centre_r)
    meet = radians(P.ramp_arc)
    assert (dx, dy) == pytest.approx((2 * B.centre_r * cos(meet), 2 * B.centre_r * sin(meet)))
    # Where the ramp starts, the cable runs parallel to the block's face.
    assert P.ramp_centre[0] + B.centre_r == pytest.approx(-P.run_x)
    whole = main() + ramp() + ramp().mirror(DIAGONAL)
    assert len(whole.solids()) == 1


def test_bend_is_never_tighter_than_the_cable_allows():
    assert B.bend_r >= 4 * B.cable_d
    corner_to_axis = (P.inset + P.gap) * 2**0.5
    assert corner_to_axis == pytest.approx(B.bend_r - P.apex_t)


def test_cable_seats_without_interference():
    part = make()
    for piece in (main(), ramp(), ramp().mirror(DIAGONAL)):
        assert overlap(part, piece) == pytest.approx(0, abs=TOL)


def test_lip_covers_the_cable_through_the_main_arc():
    part = make()
    for start in (65, 100, 130, 165, 200):
        assert overlap(part, main(dh=1.0, span=(start, 8))) > 0.5


def test_clasps_cover_the_cable_at_both_ends():
    part = make()
    lifted = ramp(dh=1.0, span=CLASP)
    assert overlap(part, lifted) > 0.5
    assert overlap(part, lifted.mirror(DIAGONAL)) > 0.5


def test_cable_can_be_put_into_a_clasp_from_the_block_side():
    """Moved toward the block until it is clear of the lip, the cable goes straight in and misses the block."""
    part = make()
    shift = P.lip_cover + 0.1
    assert shift < P.run_gap
    for lift in (0.0, 2.0, 4.0, 8.0):
        entering = ramp(dr=shift, dh=lift, span=CLASP)
        assert overlap(part, entering) == pytest.approx(0, abs=TOL)
        assert overlap(block(), entering) == pytest.approx(0, abs=TOL)


def test_ramp_fill_holds_nothing():
    """Between clasp and lobe the cable lifts straight out; the fill only closes the gap to the block."""
    part = make()
    for lift in (1.0, 4.0, 8.0):
        assert overlap(part, ramp(dh=lift, span=FILL)) == pytest.approx(0, abs=TOL)
    # ...and it does close it: the cable cannot move toward the block there.
    assert overlap(part, ramp(dr=0.5, span=FILL)) > 0.5


def test_lines_up_with_the_baseline_clip():
    assert B is BASELINE
    assert 2 * B.bore_r == pytest.approx(6.05)
    assert B.centre_h == pytest.approx(4.525)


def test_rings_are_grooves_not_cuts():
    plain = make(replace(P, rings=0))
    removed = plain.volume - make().volume
    assert 40 < removed < 0.05 * plain.volume
    back = lambda part: sum(f.area for f in part.faces() if abs(f.center().Z) < TOL)
    assert back(make()) == pytest.approx(back(plain), rel=1e-6)


@pytest.mark.parametrize(
    "bad",
    [
        {"apex_t": 30.0},  # main arc's axis outside the block
        {"apex_t": 1.0},  # too thin at the block's corner
        {"run_gap": 0.9},  # cable cannot pass the clasp's lip
        {"run_gap": 13.0},  # cable already outside the main arc: no ramp
        {"clasp_len": 20.0},  # longer than the ramp
        {"ring_pitch": 1.5},  # groove into the lip
    ],
)
def test_rejects_parameters_that_cannot_work(bad):
    with pytest.raises(ValueError):
        replace(P, **bad)
