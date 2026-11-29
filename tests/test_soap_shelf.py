import pytest
from build123d import Box, Cylinder, Pos

from geometry import TOL, overhangs, overlap, seats
from models.pegblock import RACK, holes
from models.soap_shelf import DEFAULT as P, SIDE, SoapShelf, make, printed, slot_xs, slot_ys, y_front, y_inner

HALF = P.outer_w / 2
INNER = P.clear_w / 2
TALL = 150.0


@pytest.fixture(scope="module")
def part():
    return make()


def bottle(x0, y0, w=P.bottle_w, d=P.bottle_d):
    """A tall stand-in standing on the deck with its back-left corner at (x0, y0)."""
    return Pos(x0 + w / 2, y0 + d / 2, RACK.shelf + TALL / 2) * Box(w, d, TALL)


def test_one_valid_solid_with_the_expected_box_and_volume(part):
    assert len(part.solids()) == 1 and part.is_valid
    b = part.bounding_box()
    assert (b.min.X, b.max.X) == pytest.approx((-HALF - SIDE, HALF + SIDE), abs=TOL)
    assert (b.min.Y, b.max.Y) == pytest.approx((RACK.face, y_front(P, RACK)), abs=TOL)
    assert (b.min.Z, b.max.Z) == pytest.approx((RACK.bottom, RACK.shelf + P.fence_h), abs=TOL)
    assert 140e3 < part.volume < 170e3  # about 154 cm3 of plastic
    assert y_inner(P, RACK) - RACK.rear == pytest.approx(70.0)


def test_seats_on_the_posts(part):
    assert seats(part, P.pegs, RACK)
    assert printed().bounding_box().min.Z == pytest.approx(0, abs=TOL)
    assert holes(P.pegs, RACK)[-1] + RACK.boss / 2 <= HALF  # the wall covers every pad


def test_prints_over_no_air():
    assert overhangs(make(rounded=False), RACK) == []


def test_two_bottles_stand_on_the_deck_inside_the_fence(part):
    left, right = bottle(-INNER, RACK.rear), bottle(INNER - P.bottle_w, RACK.rear)
    assert P.spare_w > 0 and P.spare_d > 0
    assert overlap(part, left) < TOL and overlap(part, right) < TOL
    assert overlap(left, right) < TOL
    lowered = Pos(0, 0, -1) * left  # a stand-in a mm lower is in the deck: it is resting on it
    assert overlap(part, lowered) > 1.0


def test_bottles_shifted_past_the_spare_room_hit_the_fence(part):
    out = 3.0
    left, right = bottle(-INNER - out, RACK.rear), bottle(INNER - P.bottle_w + out, RACK.rear)
    assert overlap(part, left) > 1.0 and overlap(part, right) > 1.0  # the side walls
    front = bottle(-P.bottle_w / 2, RACK.rear + P.spare_d + out)  # 3 mm past the spare depth, mid-front
    assert overlap(part, front) > 1.0
    flush = bottle(-P.bottle_w / 2, RACK.rear + P.spare_d)
    assert overlap(part, flush) < TOL


def test_each_drain_slot_is_open_right_through(part):
    y0, y1 = slot_ys(P, RACK)
    xs = slot_xs(P)
    assert len(xs) >= 10
    for x in xs:
        probe = Pos(x, (y0 + y1) / 2, 0) * Box(P.slot_w - 0.2, y1 - y0 - 0.2, 100)
        assert overlap(part, probe) < TOL


def test_slots_leave_6_mm_of_solid_and_stop_short_of_fence_and_wall(part):
    y0, y1 = slot_ys(P, RACK)
    xs = slot_xs(P)
    assert P.slot_pitch - P.slot_w >= 6
    for a, b in zip(xs, xs[1:]):
        between = Pos((a + b) / 2, (y0 + y1) / 2, -15) * Box(P.slot_pitch - P.slot_w - 0.2, y1 - y0, 12)
        assert overlap(part, between) == pytest.approx(between.volume, abs=TOL)
    assert y0 - RACK.rear >= P.slot_margin and y_inner(P, RACK) - y1 >= P.slot_margin
    assert INNER - (xs[-1] + P.slot_w / 2) >= P.slot_margin - TOL
    for y in (y0 - 1, y1 + 1):  # solid across the whole deck just beyond each slot's ends
        strip = Pos(0, y, -15) * Box(2 * INNER - 2, 0.5, 12)
        assert overlap(part, strip) == pytest.approx(strip.volume, abs=TOL)


def test_a_30_mm_disc_cannot_fall_into_a_slot(part):
    y0, y1 = slot_ys(P, RACK)
    for x in (slot_xs(P)[3], slot_xs(P)[7], slot_xs(P)[-4]):
        disc = Pos(x, (y0 + y1) / 2, RACK.shelf + 5 - 1) * Cylinder(P.smallest_base / 2, 10)  # 1 mm lower than resting
        assert overlap(part, disc) > 1.0
        rests = Pos(x, (y0 + y1) / 2, RACK.shelf + 5) * Cylinder(P.smallest_base / 2, 10)
        assert overlap(part, rests) < TOL


def test_each_front_corner_is_open_down_to_deck_level(part):
    y = y_front(P, RACK) - P.fence_t / 2
    for sign in (-1, 1):
        probe = Pos(sign * (HALF - P.fence_t / 2), y, RACK.shelf + 10) * Box(1.0, 1.0, 20)  # deck top to above the fence
        assert overlap(part, probe) < TOL
        along = Pos(sign * (HALF - P.fence_t / 2), y - P.notch + 2.0, RACK.shelf + 10) * Box(1.0, 1.0, 20)
        assert overlap(part, along) < TOL
        # past the notch the fence stands
        wall_there = Pos(sign * (HALF - P.fence_t / 2), y - P.notch - 3, RACK.shelf + 6) * Box(1.0, 1.0, 8)
        assert overlap(part, wall_there) > 1.0
        front_there = Pos(sign * (HALF - P.notch - 3), y, RACK.shelf + 6) * Box(1.0, 1.0, 8)
        assert overlap(part, front_there) > 1.0
        deck = Pos(sign * (HALF - P.fence_t / 2), y, RACK.shelf - 1) * Box(1.0, 1.0, 1.0)
        assert overlap(part, deck) > 0.5  # and the deck is there under the notch


@pytest.mark.parametrize("kw", [dict(slot_w=11), dict(slot_w=2), dict(slot_pitch=10), dict(deck_depth=60), dict(wing=0),
                                dict(bottle_w=100), dict(fence_t=1.0), dict(notch=40), dict(slot_margin=1), dict(pegs=1)])
def test_nonsense_is_refused(kw):
    with pytest.raises(ValueError):
        SoapShelf(**kw)
