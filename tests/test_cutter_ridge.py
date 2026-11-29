from math import cos, radians, sin

import pytest
from build123d import Box, Pos

from geometry import TOL, overhangs, overlap, seats
from models.cutter_ridge import DEFAULT as P, Ridge, make, printed
from models.pegblock import RACK, holes

REAR = RACK.rear  # the wall's front, y = 20.7
RAIL_BACK = REAR + P.gap  # 36.7


@pytest.fixture(scope="module")
def part():
    return make()


@pytest.fixture(scope="module")
def sharp():
    return make(rounded=False)


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def test_one_valid_solid_with_its_bounding_box(part):
    assert len(part.solids()) == 1 and part.is_valid
    b = part.bounding_box()
    # 66 along x (60 clear and an arm each end), 15.7 to 42.7 in y (pads to the rail's front), -22 to -6 in z
    assert (b.min.X, b.max.X) == pytest.approx((-33, 33), abs=TOL)
    assert (b.min.Y, b.max.Y) == pytest.approx((RACK.face, RAIL_BACK + P.rail_w), abs=TOL)
    assert (b.min.Z, b.max.Z) == pytest.approx((RACK.bottom, P.peak_z), abs=TOL)
    assert printed().bounding_box().min.Z == pytest.approx(0, abs=TOL)


def test_it_seats_on_three_holes(part):
    assert len(holes(P.pegs)) == 3
    assert seats(part, P.pegs, RACK)


def test_it_prints_over_no_air(sharp):
    assert overhangs(sharp, RACK) == []


def test_a_rear_handle_passes_between_rail_and_wall(part):
    handle = box(-5, 5, REAR + 2, REAR + 2 + P.handle_t, RACK.bottom - 5, P.peak_z + 20)  # 12 thick, 10 wide
    assert overlap(part, handle) < TOL
    for x in (-24, 0, 24):  # and under every tool along the rail
        assert overlap(part, Pos(x, 0, 0) * handle) < TOL
    # a handle a little too thick is stopped: it would cut into the wall or the rail
    assert overlap(part, box(-5, 5, REAR - 0.5, RAIL_BACK + 0.5, -20, 0)) > 1.0


def test_four_tools_fit_side_by_side_between_the_arms(part):
    for i in range(4):
        x0 = -28 + 14 * i
        rear = box(x0, x0 + 14, REAR + 2, RAIL_BACK - 2, RACK.bottom - 5, P.peak_z + 20)
        front = box(x0, x0 + 14, RAIL_BACK + P.rail_w + 2, RAIL_BACK + P.rail_w + 14, RACK.bottom - 5, P.peak_z + 20)
        assert overlap(part, rear) < TOL and overlap(part, front) < TOL
    assert overlap(part, box(30.5, 32.5, REAR + 2, RAIL_BACK - 2, -20, 0)) > 1.0  # the arm is there


def test_the_pivot_rests_on_the_peak(part):
    pivot = box(-7, 7, RAIL_BACK + 1, RAIL_BACK + P.rail_w - 1, P.peak_z, P.peak_z + 8)
    assert overlap(part, pivot) < TOL
    assert overlap(part, Pos(0, 0, -0.3) * pivot) > 1e-3  # lowered it is stopped by the peak


def test_the_peak_is_the_highest_part_and_a_knife_edge(part):
    assert part.bounding_box().max.Z == pytest.approx(P.peak_z, abs=TOL)
    strip = part & box(-20, 20, 0, 60, P.peak_z - 0.05, P.peak_z + 1)  # a line across it at peak height
    b = strip.bounding_box()
    assert b.max.Y - b.min.Y <= 1.0
    assert b.min.Y == pytest.approx(RAIL_BACK + P.rail_w / 2 - (b.max.Y - b.min.Y) / 2, abs=0.01)
    assert P.arm_top <= P.peak_z


def test_the_roof_slopes_are_30_degrees_from_upright(sharp):
    slopes = []
    for f in sharp.faces():
        n = f.normal_at()
        if f.center().Y > RAIL_BACK and 0.1 < n.Z < 0.9:  # leaning faces of the rail, not the pads
            slopes.append((n.Y, n.Z))
    assert len(slopes) >= 2
    for ny, nz in slopes:
        assert nz == pytest.approx(sin(radians(30)), abs=1e-3)
        assert abs(ny) == pytest.approx(cos(radians(30)), abs=1e-3)


@pytest.mark.parametrize("bad", [{"gap": 13.0}, {"arm_top": -5.0}, {"peak_angle": 5.0}, {"arm_t": 0.5}])
def test_nonsense_is_rejected(bad):
    with pytest.raises(ValueError):
        Ridge(**bad)
