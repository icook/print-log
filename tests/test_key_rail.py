import pytest
from build123d import Box, Cylinder, Pos, Rot

from geometry import TOL, overhangs, overlap
from models import plate_rack
from models.key_rail import RAIL, Rail, make, printed
from models.pegblock import RACK, posts
from models.plier_rack import ONE, block

R = RACK


@pytest.fixture(scope="module")
def rail():
    return make()


def rod(x, d, y0, y1):
    """A cylinder along y at z = 0, from y0 to y1."""
    return Pos(x, (y0 + y1) / 2, 0) * Rot(90, 0, 0) * Cylinder(d / 2, y1 - y0)


def test_one_valid_solid_and_its_box(rail):
    assert len(rail.solids()) == 1 and rail.is_valid
    b = rail.bounding_box()
    x0, x1 = RAIL.x_range()
    assert (b.min.X, b.max.X) == pytest.approx((x0, x1), abs=TOL)
    assert (b.min.Y, b.max.Y) == pytest.approx((R.face - RAIL.thick, R.face + R.key_d), abs=TOL)  # keys stand out of the face
    assert (b.min.Z, b.max.Z) == pytest.approx((R.bottom, R.top), abs=TOL)
    assert b.size.X == pytest.approx(12 * R.pitch + 2 * RAIL.margin, abs=TOL)  # 319.8
    assert 70000 < rail.volume < 80000  # 76.3 cm3 at the defaults


def test_the_margin_covers_half_a_pad_past_the_end_holes():
    x0, x1 = RAIL.x_range()
    assert x1 - RAIL.key_xs()[-1] >= R.boss / 2 and RAIL.key_xs()[0] - x0 >= R.boss / 2


def test_the_rails_keys_are_the_posts_keys(rail):
    front = Pos(0, R.face + 20, 0) * Box(1000, 40, 1000)  # everything in front of the face: only keys
    mine, theirs = rail & front, posts(RAIL.keys) & front
    assert mine.volume > 100
    assert mine.volume == pytest.approx(theirs.volume, abs=TOL)
    assert overlap(mine, theirs) == pytest.approx(theirs.volume, abs=TOL)  # same volume, not just the same amount


def test_the_back_is_flat_and_the_face_is_the_posts(rail):
    behind = Pos(0, R.face - RAIL.thick - 5, 0) * Box(1000, 10, 1000)
    assert overlap(rail, behind) == pytest.approx(0, abs=TOL)  # nothing behind the back
    just_in = Pos(0, R.face - RAIL.thick + 0.25, (R.bottom + 2 + R.top - 2) / 2) * Box(20, 0.5, R.top - R.bottom - 4)
    assert overlap(rail, just_in) == pytest.approx(just_in.volume, abs=TOL)  # solid right to the back (clear of the roundings)


@pytest.mark.parametrize("dx", [0, 1, 2, 5, 9])
@pytest.mark.parametrize("holder", [block(ONE), plate_rack.make()], ids=["loops-1", "plate-rack"])
def test_real_holders_seat_on_it(rail, holder, dx):
    pegs = 2  # both holders span two holes
    xs = RAIL.key_xs()
    shift = xs[dx] - (-R.pitch / 2)  # the holder's first hole lands on rail key dx
    assert shift + R.pitch / 2 + R.boss / 2 <= RAIL.x_range()[1] + 100  # (anywhere along it)
    for lift in (0, 5, 10, 15, 30):
        assert overlap(Pos(shift, 0, lift) * holder, rail) < TOL, (dx, lift)
    assert pegs == 2


def test_a_holder_one_mm_proud_is_caught(rail):
    assert overlap(Pos(0, -1.0, 0) * block(ONE), rail) > 1.0  # the test can fail


def test_the_wood_screws_are_on_end_and_even_keys():
    xs = RAIL.screw_xs()
    assert len(xs) == 4 and xs[0] == RAIL.key_xs()[0] and xs[-1] == RAIL.key_xs()[-1]
    assert all(x in RAIL.key_xs() for x in xs)
    gaps = [b - a for a, b in zip(xs, xs[1:])]
    assert max(gaps) - min(gaps) <= R.pitch + TOL


def test_every_screw_hole_is_open_right_through(rail):
    for x in RAIL.screw_xs():
        shank = rod(x, RAIL.shank_d - 0.02, R.face - RAIL.thick - 2, R.face + 5)
        assert overlap(rail, shank) < TOL, x
        assert overlap(rail, rod(x, RAIL.shank_d + 1.0, R.face - RAIL.thick, R.face - RAIL.thick + 1)) > 1.0  # and no wider


def test_the_heads_cone_is_recessed(rail):
    for x in RAIL.screw_xs():
        in_front = rod(x, RAIL.head_d - 0.02, R.face, R.face + 3)  # a disc of head diameter just in front of the face
        assert overlap(rail, in_front) < TOL
        deep = rod(x, RAIL.head_d - 0.02, R.face - RAIL.sink - 0.5, R.face - RAIL.sink - 0.1)  # past the cone's depth
        assert overlap(rail, deep) > 1.0
        assert 2.0 < RAIL.sink < 2.6  # about 2.3 mm


def test_solid_behind_the_cone():
    assert RAIL.thick - RAIL.sink >= 3.0


def test_the_screws_clear_the_keys_and_the_strips_top(rail):
    for x in RAIL.screw_xs():
        key = Pos(x, R.face + 1, (R.bottom + R.shelf) / 2) * Box(RAIL.head_d, 2, R.shelf - R.bottom)
        assert overlap(rail, key) > 1.0  # the key is there below the screw...
    assert R.shelf < -RAIL.head_d / 2 and RAIL.head_d / 2 < R.top  # ...and clear of the cone


def test_it_prints_over_no_air_but_the_screw_holes(rail):
    found = overhangs(make(rounded=False), R)
    cut = [(x - RAIL.head_d / 2 - TOL, x + RAIL.head_d / 2 + TOL) for x in RAIL.screw_xs()]

    def in_a_hole(lo, hi):  # the tops of the bores and cones: they face down, along a horizontal axis
        return (any(a <= lo.X and hi.X <= b for a, b in cut) and lo.Z >= -RAIL.head_d / 2 - TOL
                and hi.Z <= RAIL.head_d / 2 + TOL and lo.Y >= R.face - RAIL.thick - TOL and hi.Y <= R.face + TOL)

    assert [f for f in found if not in_a_hole(*[__import__("build123d").Vector(*v) for v in f[1:]])] == []


def test_printed_rests_on_z_0():
    assert printed().bounding_box().min.Z == pytest.approx(0, abs=TOL)


def test_fewer_keys_and_screws_still_make_a_rail():
    p = Rail(keys=5, screws=2)
    m = make(p)
    assert len(m.solids()) == 1 and m.is_valid
    assert m.bounding_box().size.X == pytest.approx(4 * R.pitch + 2 * p.margin, abs=TOL)


@pytest.mark.parametrize("bad", [dict(keys=0), dict(screws=1), dict(screws=14), dict(thick=5.0), dict(thick=-1.0),
                                 dict(margin=0.0), dict(head_d=4.0), dict(head_angle=0.0)])
def test_nonsense_is_refused(bad):
    with pytest.raises(ValueError):
        Rail(**bad)


@pytest.mark.parametrize("bad", [dict(margin=5.0), dict(head_d=30.0)])
def test_a_margin_or_head_that_does_not_fit_the_rack_is_refused(bad):
    with pytest.raises(ValueError):
        make(Rail(**bad))
