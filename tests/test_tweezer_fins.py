import pytest
from build123d import Box, Pos

from geometry import TOL, overhangs, overlap, seats
from models.pegblock import RACK
from models.tweezer_fins import DEFAULT, Fins, _fin, legs, make, printed

P, R = DEFAULT, RACK
BED = R.bottom


@pytest.fixture(scope="module")
def part():
    return make()


@pytest.fixture(scope="module")
def sharp():
    return make(rounded=False)


def width_at(part, x: float, z: float) -> float:
    """Thickness across x of the fin centred on x, in a 0.02 mm slice at height z, halfway out."""
    cut = part & Pos(x, R.rear + P.out / 2, z) * Box(P.pitch - 0.5, 2, 0.02)
    box = cut.bounding_box()
    return box.max.X - box.min.X


def test_one_valid_solid_with_the_expected_bounding_box(part):
    assert len(part.solids()) == 1 and part.is_valid
    box = part.bounding_box()
    # 25.13 = outer fin centre 19.5 + half its foot 3.5 + the 2 mm a fin's foot widens through UNDER (0.13) + 2 margin
    assert (box.min.X, box.max.X) == pytest.approx((-25.1289, 25.1289), abs=1e-3)
    assert (box.min.Y, box.max.Y) == pytest.approx((R.face, R.rear + P.out), abs=TOL)  # pads on the posts, fins 14 out
    assert (box.min.Z, box.max.Z) == pytest.approx((BED, BED + P.height), abs=TOL)  # on the bed, wall as tall as the fins


def test_it_seats_on_the_posts_and_rests_on_the_bed(part):
    assert seats(part, P.pegs, R)
    assert printed().bounding_box().min.Z == pytest.approx(0, abs=TOL)


def test_it_prints_with_no_overhang(sharp):
    assert overhangs(sharp, R) == []


def test_a_fin_is_thin_at_the_top_wide_at_the_bed_and_widens_linearly(sharp):
    for x in P.xs():
        top, foot = width_at(sharp, x, BED + P.height - 0.02), width_at(sharp, x, BED + 0.02)
        assert top == pytest.approx(P.top_t, abs=0.01)
        assert foot == pytest.approx(P.bottom_t, abs=0.01)
        for h in (10.0, 22.5, 35.0):  # on the straight line between the two
            assert width_at(sharp, x, BED + h) == pytest.approx(P.top_t + (P.bottom_t - P.top_t) * (1 - h / P.height), abs=0.01)


def test_legs_at_the_relaxed_gap_pass_the_fins_top_and_are_spread_lower_down(sharp):
    x = P.xs()[1]
    touch = P.first_touch()
    assert touch == pytest.approx(7.76, abs=0.01)
    for h in (P.height + 5, P.height, 30.0, 15.0, touch + 0.5):  # tips this high above the bed: not touching
        assert overlap(legs(P, x, BED + h), sharp) < TOL
    for h in (touch - 1.0, 3.0, 0.0):  # lower: the fin is wider than the tips are apart, it must spread them
        assert overlap(legs(P, x, BED + h), sharp) > 0.5
    assert overlap(legs(P, x, BED), sharp) > overlap(legs(P, x, BED + 3.0), sharp)  # and more the lower they go


def test_a_pair_of_legs_meets_only_the_fin_it_is_on(sharp):
    for x in P.xs():
        on = overlap(legs(P, x, BED), sharp)
        assert on > 0.5
        assert on == pytest.approx(overlap(legs(P, x, BED), _fin(P, x, R, False)), abs=TOL)


def test_neighbouring_fins_leave_room_for_a_leg_at_the_bed(sharp):
    cut = sharp & Pos(0, R.rear + P.out / 2, BED + 0.02) * Box(80, 2, 0.02)
    boxes = sorted((s.bounding_box() for s in cut.solids()), key=lambda b: b.min.X)
    assert len(boxes) == P.count
    for a, b in zip(boxes, boxes[1:]):
        assert b.min.X - a.max.X >= P.leg_t + 2.0  # 6 mm here
    assert P.pitch - P.bottom_t == pytest.approx(boxes[1].min.X - boxes[0].max.X, abs=0.02)


def test_every_fin_is_joined_to_the_wall_for_its_whole_height(part):
    for x in P.xs():
        joint = Pos(x, R.rear, (BED + 0.5 + BED + P.height - 1.0) / 2) * Box(1.0, 1.0, P.height - 1.5)  # across wall and fin
        assert overlap(part, joint) == pytest.approx(joint.volume, abs=TOL)


@pytest.mark.parametrize("change", [
    {"bottom_t": 3.0},  # widens 0.04 per mm: slower than the tweezers close
    {"bottom_t": 5.0, "top_t": 1.2},  # slope 0.084, same
    {"top_t": 7.5},  # a fin thicker at the top
    {"tip_gap": 3.0},  # tips closed: no gap between legs 1.5 thick
    {"pitch": 8.0},  # no room for a leg between fins
    {"count": 0},
])
def test_nonsense_parameters_are_refused(change):
    with pytest.raises(ValueError):
        Fins(**change)
