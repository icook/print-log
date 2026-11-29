import pytest
from build123d import Pos

from geometry import TOL, overhangs, overlap, seats
from models.pegblock import RACK, UNDER, holes, keyed, posts, printed, wall
from models.plier_rack import ONE, PAIR, _block, _loops, _rounded, block

SIZES = [RACK, PAIR, ONE]


def demo(r, pegs, rounded=True):
    """A wall across the holes and a small shelf stub on it: the least a holder is."""
    xs = holes(pegs, r)
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    back = wall(xs[0] - r.boss / 2, xs[-1] + r.boss / 2, r=r)
    stub = _block(xs[0] - 8, xs[0] + 8, r.rear - 1, r.rear + 20, r.bottom - UNDER, r.bottom + 6)  # sunk 1 mm in the wall
    return keyed(smooth(back) + smooth(stub), pegs, r, rounded)


@pytest.mark.parametrize("r", SIZES)
def test_keyed_reproduces_the_plier_racks_own_block(r):
    mine, theirs = keyed(_loops(r, True), r.pegs, r), block(r)
    assert mine.volume == pytest.approx(theirs.volume, abs=1e-3)
    a, b = mine.bounding_box(), theirs.bounding_box()
    assert (a.min.X, a.min.Y, a.min.Z, a.max.X, a.max.Y, a.max.Z) == pytest.approx(
        (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z), abs=1e-6)


@pytest.mark.parametrize("r", SIZES)
def test_keyed_reproduces_the_plier_racks_own_sharp_block(r):
    mine, theirs = keyed(_loops(r, False), r.pegs, r, rounded=False), block(r, rounded=False)
    assert mine.volume == pytest.approx(theirs.volume, abs=1e-3)


@pytest.mark.parametrize("r", SIZES)
def test_a_plain_holder_is_one_valid_solid_that_seats_on_the_posts(r):
    p = demo(r, r.pegs)
    assert len(p.solids()) == 1 and p.is_valid
    box = p.bounding_box()
    assert (box.min.Y, box.min.Z) == pytest.approx((r.face, r.bottom), abs=TOL)  # pads on the posts, on the bed
    assert seats(p, r.pegs, r)
    assert printed(p).bounding_box().min.Z == pytest.approx(0, abs=TOL)


@pytest.mark.parametrize("r", SIZES)
def test_a_plain_holder_prints_over_no_air(r):
    assert overhangs(demo(r, r.pegs, rounded=False), r) == []


def test_seats_fails_for_a_holder_that_foul_the_posts_or_a_key_that_is_not_cut():
    r = RACK
    assert not seats(Pos(0, -1.0, 0) * demo(r, 2), 2, r)  # pushed into the keys' space
    xs = holes(2, r)
    uncut = wall(xs[0] - r.boss / 2, xs[1] + r.boss / 2, r=r) + _block(xs[0] - 8, xs[0] + 8, r.face, r.rear, r.bottom, r.shelf)
    assert not seats(uncut, 2, r)


@pytest.mark.parametrize("r", SIZES)
def test_holes_are_the_racks_keys(r):
    assert holes(r.pegs, r) == pytest.approx(r.keys, abs=1e-9)
    assert holes(1, r) == (0.0,)


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_posts_are_one_post_at_each_hole(n):
    p = posts(n)
    assert len(p.solids()) == n
    xs = sorted(s.center().X for s in p.solids())
    assert xs == pytest.approx(holes(n), abs=1e-6)
    assert overlap(p, Pos(0, 0, 0) * p) == pytest.approx(p.volume, abs=TOL)


def test_a_wall_refuses_what_the_pads_would_show_through():
    with pytest.raises(ValueError):
        wall(-10, 10, t=RACK.plate_t - 0.5)
    with pytest.raises(ValueError):
        wall(-10, 10, z1=RACK.shelf - 1)


@pytest.mark.parametrize("r", SIZES)
def test_a_body_taller_than_the_old_bed_cut_keeps_its_height(r):
    xs = holes(r.pegs, r)
    back = wall(xs[0] - r.boss / 2, xs[-1] + r.boss / 2, r.top + 120, r)  # well over r.top + 50
    box = keyed(_rounded(back, r.edge_r), r.pegs, r).bounding_box()
    assert box.max.Z == pytest.approx(r.top + 120, abs=TOL)
