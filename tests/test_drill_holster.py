from math import cos, radians, sin, tan

import pytest
from build123d import Box, Cylinder, Pos, Rot

from geometry import TOL, overhangs, overlap, seats
from models.drill_holster import DEFAULT, Holster, make, printed
from models.pegblock import RACK

P, R = DEFAULT, RACK
SIDE = P.gap / 2 + P.rail_w  # the rails' outer faces


def top(y: float) -> float:
    """Height of the rails' top surface at y, by the rise."""
    return R.shelf + tan(radians(P.rise)) * (y - R.rear)


def housing(lift: float, y0: float = R.rear + 10, length: float = 50.0):
    """A cylinder standing in for the motor housing: axis along the rails' slope, `lift` above the
    place where its underside would touch the rails' top at x = 0."""
    a = radians(P.rise)
    cyl = Cylinder(P.housing / 2, length)  # axis z
    cyl = Rot(-90 + P.rise, 0, 0) * cyl  # axis along +y, tilted up by the rise
    return Pos(0, y0 + length / 2 * cos(a), top(y0) + P.housing / 2 + lift + length / 2 * sin(a)) * cyl


@pytest.fixture(scope="module")
def holster():
    return make()


@pytest.fixture(scope="module")
def sharp():
    return make(rounded=False)


@pytest.fixture(scope="module")
def rails(sharp):
    """Each rail on its own: the holster cut away at the wall (x only, to keep the two apart)."""
    from models.plier_rack import _block
    ahead = _block(-100, 100, R.rear + 1, 200, -100, 100)
    return sharp & ahead


def test_one_valid_solid_and_its_box(holster):
    assert len(holster.solids()) == 1 and holster.is_valid
    b = holster.bounding_box()
    # 3 holes: the wall's ends stand 2 mm past the rails' outer faces (x = -35 to 35); pads on the posts (y = 15.7)
    # to the rails' tips (y = 20.7 + 85); the bed to the nub's top at its wall side (z = -22 to 3.9)
    top_nub = top(R.rear + P.rail_l - P.nub_l) + P.nub_h
    assert (b.min.X, b.max.X) == pytest.approx((-SIDE - P.margin, SIDE + P.margin), abs=TOL)
    assert (b.min.Y, b.max.Y) == pytest.approx((R.face, R.rear + P.rail_l), abs=TOL)
    assert (b.min.Z, b.max.Z) == pytest.approx((R.bottom, top_nub), abs=TOL)
    assert 30 < holster.volume / 1000 < 50


def test_it_seats_on_the_posts_of_three_holes(holster):
    assert seats(holster, P.pegs, R)
    assert printed().bounding_box().min.Z == pytest.approx(0, abs=TOL)


def test_it_prints_over_no_air(sharp):
    assert overhangs(sharp, R) == []


def test_the_grip_neck_passes_in_through_the_front_and_sits_at_the_wall(sharp):
    depth = 40.0  # fore and aft, assumed: only its width counts
    neck = lambda y_back: Pos(0, y_back + depth / 2, -60) * Box(P.neck, depth, 120)  # noqa: E731
    # from outside the tips to the wall end, on the way in and at its end, nothing is touched
    for y_back in (R.rear + P.rail_l + 20, R.rear + P.rail_l, R.rear + 60, R.rear + 30, R.rear):
        assert overlap(sharp, neck(y_back)) < TOL
    assert neck(R.rear).bounding_box().min.Y == pytest.approx(R.rear)
    # ...while a neck wider than the gap is stopped by the rails
    wide = Pos(0, R.rear + 60, -60) * Box(P.gap + 2, 40, 120)
    assert overlap(sharp, wide) > 1.0


def test_the_mouth_is_wider_than_the_gap_at_the_front(rails):
    """At the tips the rails' inner faces are cut back by the mouth chamfer: the gap opens out."""
    def solid_at(x, y):
        return overlap(rails, Pos(x, y, R.bottom + 10) * Box(0.2, 0.2, 10)) > 0.1
    x_in = P.gap / 2 + 0.5  # just inside the rail's inner face
    assert solid_at(x_in, R.rear + 40)  # along the rail
    assert not solid_at(x_in, R.rear + P.rail_l - 0.5)  # at the tip the chamfer has taken it
    assert solid_at(x_in + P.mouth, R.rear + P.rail_l - 0.5)  # and leaves the rail's flat beyond
    assert not solid_at(P.gap / 2 - 0.5, R.rear + 40)  # the gap itself is clear


def test_the_housing_rests_on_both_rails(sharp, rails):
    # lowest height of the housing at which it clears the rails (bisection on the lift)
    lo, hi = -25.0, 5.0
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if overlap(rails, housing(mid)) > TOL else (lo, mid)
    rest = hi
    assert overlap(rails, housing(rest + 0.01)) < TOL < overlap(rails, housing(rest - 0.3))
    # lowered a little, the same bite is taken from the two rails: it rests on both, evenly
    left, right = (sharp & Pos(s * 30, 0, 0) * Box(60, 400, 400) for s in (-1, 1))
    bite = overlap(rails, housing(rest - 0.3))
    assert overlap(left, housing(rest - 0.3)) > 0.05 * bite
    assert overlap(left, housing(rest - 0.3)) == pytest.approx(overlap(right, housing(rest - 0.3)), rel=0.02)
    # and at rest, a housing lying between the wall and the nubs is clear of them
    assert overlap(sharp, housing(rest + 0.01, y0=R.rear + 5, length=60.0)) < TOL


def test_the_rails_rise_by_the_rise(rails):
    """The top at the tip is higher than at the wall by what `rise` says."""
    def height(y):  # the rail's top at y: the highest point of a thin slice across the +x rail
        slab = Pos(P.gap / 2 + P.rail_w / 2, y, 0) * Box(P.rail_w, 0.01, 200)
        return (rails & slab).bounding_box().max.Z
    wall_end, tip_end = R.rear + 2, R.rear + P.rail_l - P.nub_l - 1  # up to where the nub starts
    assert height(wall_end) == pytest.approx(top(wall_end), abs=0.01)
    assert height(tip_end) - height(wall_end) == pytest.approx(tan(radians(P.rise)) * (tip_end - wall_end), abs=0.01)
    assert top(R.rear + P.rail_l) - top(R.rear) == pytest.approx(P.rail_l * tan(radians(P.rise)))
    assert height(R.rear + P.rail_l - 0.01) == pytest.approx(top(R.rear + P.rail_l), abs=0.6)  # the tip is lower than the nub's top


def test_the_nub_stands_above_the_rail_top_at_the_tip(sharp):
    y_tip = R.rear + P.rail_l
    nub = Pos(P.gap / 2 + P.rail_w / 2 + 2, y_tip - P.nub_l / 2, top(y_tip) + P.nub_h / 2 + 0.2) * Box(2, P.nub_l - 2, P.nub_h - 1)
    assert overlap(sharp, nub) > 1.0  # solid above the rail's top at the tip
    top_nub = top(y_tip - P.nub_l) + P.nub_h
    assert top_nub > top(y_tip) + 3.0


@pytest.mark.parametrize("bad", [dict(rise=2.0), dict(rise=9.0), dict(gap=39.0), dict(housing=45.0),
                                 dict(edge=5.0), dict(nub_l=1.0), dict(pegs=1)])
def test_post_init_rejects_nonsense(bad):
    with pytest.raises(ValueError):
        Holster(**bad)
