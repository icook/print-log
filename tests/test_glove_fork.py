from math import cos, radians, sin

import pytest
from build123d import Box, Cylinder, Pos, Rotation

from geometry import TOL, overhangs, overlap, seats
from models.glove_fork import DEFAULT as P, SIDE, GloveFork, fork_xs, make, outline, printed
from models.pegblock import RACK, holes

L = radians(P.lean)
XS = fork_xs(P)


@pytest.fixture(scope="module")
def part():
    return make()


def in_plane(x, s, shape):
    """`shape`, placed at x across and s up the frame (its own plane), as a frame is."""
    return Pos(x, RACK.rear, P.root_z) * Rotation(90 - P.lean, 0, 0) * Pos(0, s, 0) * shape


def edge_at(points, s):
    """x of the line through the first two points, where it is s up the frame."""
    (x0, y0), (x1, y1) = points[0], points[1]
    return x0 + (x1 - x0) * (s - y0) / (y1 - y0)


def test_one_valid_solid_with_the_expected_box_and_volume(part):
    assert len(part.solids()) == 1 and part.is_valid
    b = part.bounding_box()
    half = (XS[-1] + P.base_w / 2) + SIDE
    assert (b.min.X, b.max.X) == pytest.approx((-half, half), abs=TOL)
    assert b.min.Y == pytest.approx(RACK.face, abs=TOL) and b.min.Z == pytest.approx(RACK.bottom, abs=TOL)
    sharp = make(rounded=False).bounding_box()
    ty, tz = P.tip
    assert sharp.max.Y == pytest.approx(ty + P.leg_t / 2 * cos(L), abs=TOL)  # the tip's reach out from the wall
    assert sharp.max.Z == pytest.approx(tz + P.leg_t / 2 * sin(L), abs=TOL)  # and its height
    assert b.max.Y == pytest.approx(sharp.max.Y, abs=P.edge) and b.max.Z == pytest.approx(sharp.max.Z, abs=P.edge)
    assert 78e3 < part.volume < 100e3  # about 87 cm3 of plastic


def test_the_tip_is_where_length_and_lean_put_it():
    ty, tz = P.tip
    assert ty == pytest.approx(RACK.rear + P.length * sin(L)) and tz == pytest.approx(P.root_z + P.length * cos(L))
    assert (ty - RACK.rear, tz - P.root_z) == pytest.approx((109.3, 130.2), abs=0.1)  # 170 at 40 degrees from upright
    sharp = make(rounded=False)
    for x in XS:
        inside = in_plane(x, P.length - 1.0, Box(1, 1, 1))  # a mm under the tip's top, on the middle line
        assert overlap(sharp, inside) > 0.9
        beyond = in_plane(x, P.length + 1.0, Box(1, 1, 1))
        assert overlap(sharp, beyond) < TOL


def test_seats_on_the_posts_and_the_wall_covers_every_pad(part):
    assert P.pegs == 12
    assert seats(part, P.pegs, RACK)
    assert printed().bounding_box().min.Z == pytest.approx(0, abs=TOL)
    assert holes(P.pegs, RACK)[-1] + RACK.boss / 2 <= (XS[-1] + P.base_w / 2) + SIDE


def test_prints_over_no_air():
    assert overhangs(make(rounded=False), RACK) == []


def test_the_window_between_each_frames_legs_is_open_and_the_legs_are_solid(part):
    outer, window = outline(P)
    for x in XS:
        for s in (30.0, 80.0, 140.0):
            half = edge_at(window, s)
            assert half > 3.0  # room for the 6 mm probe
            probe = in_plane(x, s, Cylinder(3.0, 40))  # through the middle, normal to the plane
            assert overlap(part, probe) < TOL
            leg = in_plane(x + (edge_at(window, s) + edge_at(outer, s)) / 2, s, Box(1, 1, 3))  # the right leg's middle
            assert overlap(part, leg) > 2.0
    assert (edge_at(outer, 0) - edge_at(window, 0)) > P.leg_w  # a leg is 8 wide across the plane, a little more across x


def test_neighbouring_frames_leave_10_mm_of_air_at_their_roots(part):
    assert P.pitch - P.base_w >= 10.0
    for a, b in zip(XS, XS[1:]):
        between = Pos((a + b) / 2, RACK.rear + 40, 50) * Box(10.0, 80, 140)  # x, out from the wall's face, up
        assert overlap(part, between) < TOL


def test_the_wall_is_raised_past_the_screws_and_the_frames_stand_above_it(part):
    assert P.wall_top > 0  # the screws' heads at z = 0 are behind the raised wall: said in the docstring
    b = part.bounding_box()
    assert b.max.Z > P.wall_top


@pytest.mark.parametrize("kw", [dict(lean=50), dict(lean=46), dict(lean=0), dict(gable=10), dict(base_w=70),
                                dict(tip_w=70), dict(tip_w=16), dict(forks=0), dict(pitch_holes=2), dict(leg_w=3),
                                dict(length=50), dict(edge=3)])
def test_nonsense_is_refused(kw):
    with pytest.raises(ValueError):
        GloveFork(**kw)
