from dataclasses import replace
from math import radians, tan

import pytest
from build123d import Box, Pos, Rot

from geometry import TOL, overhangs, overlap, seats
from models.pegblock import RACK, holes, printed
from models.wrench_spine import DEFAULT as P
from models.wrench_spine import Fan, make
from models.wrench_spine import printed as printed_part

R = RACK
LENGTH = 120.0  # a wrench stand-in: sticks out of both sides of the 39.4 mm rack (assumed)
WIDTH = 20.0  # and is this wide across the slope (assumed: a head)
FINS = list(enumerate(reversed(P.gaps)))  # (fin from the bottom, the gap it holds)


@pytest.fixture(scope="module")
def part():
    return make()


def wrench(i: int, thick: float, at: float):
    """A box `thick` thick lying on fin i's top face, its lower end `at` along the slope from the spine."""
    return (Pos(0, P.front(R), P.tops(R)[i]) * Rot(90 - R.overhang, 0, 0)
            * Pos(0, at + WIDTH / 2, thick / 2) * Box(LENGTH, WIDTH, thick))


def test_one_valid_solid_of_the_stated_size(part):
    assert len(part.solids()) == 1 and part.is_valid
    b = part.bounding_box()
    half = (holes(2)[1] - holes(2)[0] + R.boss) / 2
    assert (b.min.X, b.max.X) == pytest.approx((-half, half), abs=TOL)
    assert (b.min.X, b.max.X) == pytest.approx((-19.699, 19.699), abs=0.01)
    assert (b.min.Y, b.min.Z) == pytest.approx((R.face, R.bottom), abs=TOL)
    assert b.max.Y == pytest.approx(41.39, abs=0.05)  # the bottom fin's tip, which is the longest
    assert b.max.Z == pytest.approx(94.76, abs=0.05)  # 116.8 mm above the bed: the cap fin's tip
    assert printed_part().bounding_box().min.Z == pytest.approx(0, abs=TOL)
    assert part.volume / 1000 == pytest.approx(39.9, abs=0.3)  # cm3


def test_it_seats_on_the_posts(part):
    assert seats(part, 2, R)


def test_the_fins_at_exactly_the_overhang_print_over_no_air():
    assert overhangs(make(rounded=False), R) == []


def test_fin_angle_is_the_racks_overhang_not_a_number_here():
    leaning = replace(R, overhang=40.0)  # may lean out only 40 from upright: the fins stand at 50 from horizontal
    assert overhangs(make(P, leaning, rounded=False), leaning) == []
    assert P.stop(R, 10) == pytest.approx(10 * tan(radians(90 - R.overhang)))
    assert overhangs(make(rounded=False), replace(R, overhang=44.0)) != []  # tighter limit: the 45 degree fins now fail


def test_the_tops_start_from_the_bed_and_step_by_each_gap_and_a_fin():
    z = P.tops(R)
    assert len(z) == len(P.gaps) + 1
    assert z[0] == pytest.approx(R.bottom + P.foot + P.fin_t / 0.70710678, abs=1e-3)
    for lower, upper, gap in zip(z, z[1:], reversed(P.gaps)):
        assert upper - lower == pytest.approx((gap + P.fin_t) * 1.41421356, abs=1e-3)


@pytest.mark.parametrize("i,gap", FINS)
def test_a_wrench_one_mm_under_the_gap_lies_on_its_fin_clear_of_the_fin_above_and_the_spine(part, i, gap):
    for at in (P.stop(R, gap), P.stop(R, gap) + P.fin_l / 2, P.stop(R, gap) + P.fin_l):
        assert overlap(part, wrench(i, gap - 1, at)) < TOL


@pytest.mark.parametrize("i,gap", FINS)
def test_a_wrench_one_mm_over_the_gap_does_not_fit(part, i, gap):
    for at in (P.stop(R, gap), P.stop(R, gap) + P.fin_l / 2):
        assert overlap(part, wrench(i, gap + 1, at)) > 1.0


@pytest.mark.parametrize("i,gap", FINS)
def test_the_step_stops_a_sliding_wrench_before_the_spine(part, i, gap):
    stop = P.stop(R, gap)
    slid = [at for at in (stop + 0.25 * k for k in range(40, -41, -1)) if overlap(part, wrench(i, gap - 1, at)) > TOL]
    assert slid and max(slid) - stop < 0.3  # sliding down from 10 mm out, the first contact is the step at `stop`
    assert overlap(part, wrench(i, gap - 1, stop - 0.5)) > 0.1  # a wrench nearer the spine is in the step
    assert overlap(part, wrench(i, gap - 1, stop)) < TOL  # and at the stop it is clear of the spine


def test_the_bottom_fin_is_a_floor_for_the_biggest_gap(part):
    assert max(P.gaps) == dict(FINS)[0]
    assert overlap(part, wrench(0, max(P.gaps) - 1, P.stop(R, max(P.gaps)))) < TOL


def test_a_nonsense_fan_is_refused():
    for bad in (dict(gaps=()), dict(gaps=(2.0, 7.0)), dict(fin_t=1.5, tip_c=1.0), dict(spine_t=1.0), dict(fin_l=3.0)):
        with pytest.raises(ValueError):
            Fan(**bad)


def test_printed_is_the_registry_callable():
    assert printed(make()).bounding_box().min.Z == pytest.approx(0, abs=TOL)
