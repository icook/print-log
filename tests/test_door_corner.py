from dataclasses import replace
from math import pi

import pytest
from build123d import Axis, Box, Circle, Plane, Pos, Rot, revolve

from geometry import TOL, overlap
from models.door_corner import BASELINE, DoorCornerParams, make

P = DoorCornerParams()
B = P.bend


def cable(dr=0.0, dh=0.0, arc=(90, 90)):
    """The cable through the turn, moved out by dr and off the wall by dh. arc is (start, sweep)."""
    section = Pos(B.centre_r + dr, B.centre_h + dh) * Circle(B.cable_d / 2)
    ring = Rot(0, 0, arc[0]) * revolve(Plane.XZ * section, Axis.Z, arc[1])
    return Pos(P.inset, -P.inset, 0) * ring


def block(grow=0.0):
    """The casing's corner block, which fills x > 0, y < 0, grown by grow on its two faces."""
    return Pos(50 - grow, -50 + grow, 0) * Box(100, 100, 100)


def test_one_valid_solid():
    part = make()
    assert len(part.solids()) == 1
    assert part.is_valid


def test_bounding_box():
    box = make().bounding_box()
    assert box.min.X == pytest.approx(P.inset - P.r_out, abs=TOL)
    assert box.max.X == pytest.approx(P.inset, abs=TOL)
    assert box.min.Y == pytest.approx(-P.inset, abs=TOL)
    assert box.max.Y == pytest.approx(P.r_out - P.inset, abs=TOL)
    assert box.min.Z == pytest.approx(0, abs=TOL)
    assert box.max.Z == pytest.approx(B.top_h, abs=TOL)
    assert 30 < box.size.X < 32 and 7 < box.size.Z < 8


def test_flat_back_big_enough_for_tape():
    back = [f for f in make().faces() if abs(f.center().Z) < TOL]
    assert sum(f.area for f in back) > 450


def test_stays_clear_of_the_block():
    part = make()
    assert overlap(part, block(grow=P.gap - 0.01)) == pytest.approx(0, abs=TOL)
    # ...and reaches it: growing the block past the gap bites into both legs.
    assert overlap(part, block(grow=P.gap + 0.5)) > 20


def test_same_part_fits_both_upper_corners():
    """Its mirror image across the diagonal is itself, so a quarter turn makes the other hand."""
    part = make()
    flipped = part.mirror(Plane(origin=(0, 0, 0), z_dir=(1, 1, 0)))
    assert overlap(part, flipped) == pytest.approx(part.volume, rel=1e-4)


def test_cable_seats_without_interference():
    assert overlap(make(), cable()) == pytest.approx(0, abs=TOL)


def test_lip_covers_the_cable_through_the_whole_turn():
    part = make()
    for start in (90, 130, 170):
        assert overlap(part, cable(dh=1.0, arc=(start, 10))) > 0.5


def test_keeper_closes_the_mouth_at_the_middle_of_the_arc():
    assert B.cable_d - 0.8 <= P.mouth < B.cable_d
    part = make()
    middle, end = (132, 6), (95, 6)
    assert overlap(part, cable(dr=1.0, arc=middle)) > 0.5  # the keeper is in the way
    assert overlap(part, cable(dr=1.0, arc=end)) == pytest.approx(0, abs=TOL)  # free to slide in


def test_lines_up_with_the_baseline_clip():
    assert B is BASELINE
    assert 2 * B.bore_r == pytest.approx(6.05)
    assert B.centre_h == pytest.approx(4.525)


def test_rings_are_grooves_not_cuts():
    plain = make(replace(P, rings=0))
    removed = plain.volume - make().volume
    assert 15 < removed < 0.05 * plain.volume
    back = lambda part: sum(f.area for f in part.faces() if abs(f.center().Z) < TOL)
    assert back(make()) == pytest.approx(back(plain), rel=1e-6)


def test_cable_keeps_its_bend_radius_clear_of_the_block():
    assert P.run_offset - B.cable_d / 2 > 0
    corner_to_axis = P.inset * 2**0.5
    assert corner_to_axis < B.bend_r - 2


@pytest.mark.parametrize(
    "bad",
    [
        {"apex_t": 30.0},  # bend axis outside the block
        {"relief": 5.0},  # nothing left at the block's corner
        {"keeper_wrap": 40.0},  # mouth too tight for a jacket to squeeze through
        {"ring_pitch": 1.5},  # groove into the lip
    ],
)
def test_rejects_parameters_that_cannot_work(bad):
    with pytest.raises(ValueError):
        replace(P, **bad)


def test_rejects_a_cove_too_loose_for_the_keeper():
    with pytest.raises(ValueError):
        DoorCornerParams(bend=replace(BASELINE, clearance=0.3))
