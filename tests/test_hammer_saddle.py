from math import radians, tan

import pytest
from build123d import Box, Cylinder, Pos, Rot

from geometry import TOL, overhangs, overlap, seats
from models.hammer_saddle import DEFAULT, MALLET, Saddle, make, printed, printed_mallet, top_z
from models.pegblock import RACK as R, holes

PEGS = {"hammer": 2, "mallet": 3}
HEAD_DEPTH = 30.0  # assumed: the hammer head's depth where it rests
HEAD_H = 25.0  # the stand-in head's height


@pytest.fixture(scope="module")
def hammer():
    return make()


@pytest.fixture(scope="module")
def mallet():
    return make(MALLET)


def slope(p: Saddle):
    """The frame of the arms' sloped top: origin at the wall's front face at the shelf, y along the slope."""
    return Pos(0, R.rear, R.shelf) * Rot(p.tilt, 0, 0)


def head_box(p: Saddle, front: float):
    """A box for a hammer head, its underside in the slope's plane, `front` from the wall along the slope,
    spanning both arms, its back top corner touching the wall's plane."""
    return slope(p) * Pos(0, front - HEAD_DEPTH / 2, HEAD_H / 2) * Box(2 * p.half, HEAD_DEPTH, HEAD_H)


def column(x: float, y: float):
    return Pos(x, y, 0) * Box(0.2, 0.2, 200)


def arm_top(part, p: Saddle, y: float) -> float:
    hit = part & column(p.slot / 2 + p.arm_w - 1.0, y)
    return hit.bounding_box().max.Z


def test_the_hammer_saddle_is_one_valid_solid_with_the_expected_box(hammer):
    assert len(hammer.solids()) == 1 and hammer.is_valid
    box = hammer.bounding_box()
    assert (box.min.X, box.max.X) == pytest.approx((-30.6, 30.6), abs=1e-3)  # arms 58 wide, the wall 1.6 either side
    assert (box.min.Y, box.max.Y) == pytest.approx((R.face, R.rear + 45 + 5), abs=1e-3)
    assert (box.min.Z, box.max.Z) == pytest.approx((R.bottom, top_z(DEFAULT, R.rear + 45) + 4), abs=1e-3)
    assert hammer.volume / 1000 == pytest.approx(19.7, abs=0.3)


def test_the_mallet_saddle_is_one_valid_solid_with_the_expected_box(mallet):
    assert len(mallet.solids()) == 1 and mallet.is_valid
    box = mallet.bounding_box()
    assert (box.min.X, box.max.X) == pytest.approx((-35.6, 35.6), abs=1e-3)  # arms 68 wide
    assert (box.min.Y, box.max.Y) == pytest.approx((R.face, R.rear + 70 + 5), abs=1e-3)
    assert (box.min.Z, box.max.Z) == pytest.approx((R.bottom, top_z(MALLET, R.rear + 70) + 4), abs=1e-3)
    assert mallet.volume / 1000 == pytest.approx(42.4, abs=0.5)


def test_the_registry_callables_rest_on_the_bed():
    for part in (printed(), printed_mallet()):
        assert part.bounding_box().min.Z == pytest.approx(0, abs=TOL)


@pytest.mark.parametrize("name", ["hammer", "mallet"])
def test_it_seats_on_the_posts(name, hammer, mallet):
    assert seats({"hammer": hammer, "mallet": mallet}[name], PEGS[name], R)


@pytest.mark.parametrize("p", [DEFAULT, MALLET])
def test_it_prints_over_no_air(p):
    assert overhangs(make(p, rounded=False), R) == []


def test_the_neck_passes_in_through_the_front_and_hangs_in_the_slot(hammer):
    neck = Box(DEFAULT.neck, 12, 80)  # the handle's width, all the way down through the saddle
    for y in (90, 70, 60, 45, 30, R.rear + 0.01):  # from in front, along the arms, to the wall
        assert overlap(Pos(0, y + 6, -10) * neck, hammer) < TOL
    wide = Box(DEFAULT.slot + 2, 12, 80)
    assert overlap(Pos(0, 50, -10) * wide, hammer) > 100  # the slot is not wider than it says


def test_the_head_rests_on_the_arms_against_the_wall_and_the_lips_stop_it(hammer):
    p = DEFAULT
    rest = head_box(p, HEAD_DEPTH + HEAD_H * tan(radians(p.tilt)) + 0.02)  # back top corner at the wall's plane
    assert overlap(rest, hammer) < TOL
    assert overlap(Pos(0, 0, -0.3) * rest, hammer) > 100  # and it is held up by the arms, not floating in the slot
    # pushed forward along the slope, the box meets the lip the whole way until its back is past it
    for front in range(int(p.arm_len) + 1, int(p.arm_len + p.lip_l + HEAD_DEPTH) - 1):
        assert overlap(head_box(p, front), hammer) > 1.0, front


def test_the_arm_top_is_lower_at_the_wall_than_at_the_front_by_what_the_tilt_says(hammer):
    lo, hi = R.rear + 2, R.rear + 40
    drop = arm_top(hammer, DEFAULT, hi) - arm_top(hammer, DEFAULT, lo)
    assert drop == pytest.approx((hi - lo) * tan(radians(DEFAULT.tilt)), abs=0.02)
    assert arm_top(hammer, DEFAULT, lo) == pytest.approx(top_z(DEFAULT, lo), abs=0.02)
    assert arm_top(hammer, DEFAULT, R.rear + 46) == pytest.approx(top_z(DEFAULT, R.rear + 45) + 4, abs=0.02)  # the lip


def test_the_slot_edge_is_chamfered_so_the_neck_drops_in(hammer):
    p = DEFAULT
    y = R.rear + 20
    flat = Pos(0, y, top_z(p, y) - 0.01) * Box(p.slot + 2 * p.chamfer - 0.2, 4, 0.02)  # sunk just under the top
    inner = Pos(0, y, top_z(p, y) - 0.5) * Box(p.slot + 2.0, 4, 0.02)
    assert overlap(inner, hammer) < overlap(flat, hammer) + 1.0  # wider open at the top than 0.5 down
    assert overlap(flat, hammer) < 2 * 4 * 0.02 * (p.chamfer / 2 + 0.2) * 1.2  # the chamfer is cut away from the top


def test_the_mallet_head_sits_in_the_scoop_and_cannot_roll_out(mallet):
    p = MALLET
    axis = slope(p) * Pos(0, p.arm_len / 2, p.head_r - p.scoop_d) * Rot(0, 90, 0)
    head = axis * Cylinder(p.head_r, 4 * p.half)
    assert overlap(head, mallet) < 1.0  # sits in the scoop (a flat-topped arm would be cut by it)
    assert overlap(Pos(0, 0, -0.5) * head, mallet) > 100  # and is held up by the arms
    flat = make(Saddle(**{**MALLET.__dict__, "head_r": None}))
    assert overlap(head, flat) > 100  # without the scoop the same cylinder would be cutting into the arms
    # forward along the slope the cylinder climbs out of the scoop and into the lip
    ahead = slope(p) * Pos(0, p.arm_len / 2 + 12, p.head_r - p.scoop_d) * Rot(0, 90, 0) * Cylinder(p.head_r, 4 * p.half)
    assert overlap(ahead, mallet) > 100


@pytest.mark.parametrize("bad", [dict(tilt=4.0), dict(tilt=12.0), dict(slot=35.0), dict(arm_w=6.0), dict(head_r=30.0, arm_len=20.0), dict(lip_h=0.0)])
def test_nonsense_parameters_are_refused(bad):
    with pytest.raises(ValueError):
        Saddle(**bad)


# --- the resilience variants: each new field's default leaves today's shape as it was -------------------------

HAMMER_VOLUME, MALLET_VOLUME = 19688.566, 42362.360  # mm3, recorded before the fields were added (rounded builds)

VARIANTS = {
    "outer fillet 6": dict(root_r=6.0),
    "inner fillet 1.5": dict(root_r_in=1.5),
    "fillet 4 both": dict(root_r=4.0, root_r_in=1.5),
    "wall 3.5": dict(wall_t=3.5),
    "wall 5": dict(wall_t=5.0),
    "three pegs": dict(pegs=3),
    "taper 16": dict(root_w=16.0),
    "combination": dict(root_r=4.0, root_r_in=1.5, root_w=14.0, wall_t=3.5),
}
_made: dict = {}


def variant(name: str):
    if name not in _made:
        _made[name] = (Saddle(**VARIANTS[name]), make(Saddle(**VARIANTS[name])))
    return _made[name]


def test_the_new_fields_leave_the_default_and_the_mallet_exactly_as_they_were(hammer, mallet):
    assert hammer.volume == pytest.approx(HAMMER_VOLUME, abs=0.1)
    assert mallet.volume == pytest.approx(MALLET_VOLUME, abs=0.1)
    box = hammer.bounding_box()
    assert (box.min.X, box.max.X, box.min.Y, box.max.Y) == pytest.approx((-30.6, 30.6, R.face, R.rear + 50), abs=1e-3)
    assert (box.min.Z, box.max.Z) == pytest.approx((R.bottom, 2.32434), abs=1e-3)
    box = mallet.bounding_box()
    assert (box.min.X, box.max.X, box.min.Y, box.max.Y) == pytest.approx((-35.6, 35.6, R.face, R.rear + 75), abs=1e-3)
    assert (box.min.Z, box.max.Z) == pytest.approx((R.bottom, 5.83786), abs=1e-3)
    assert (DEFAULT.root_r, DEFAULT.root_r_in, DEFAULT.wall_t, DEFAULT.root_w) == (0.0, 0.0, None, None)
    assert DEFAULT.front() == pytest.approx(R.rear) and DEFAULT.half == pytest.approx(29.0)
    assert top_z(DEFAULT, R.rear + 20) == pytest.approx(R.shelf + 20 * tan(radians(DEFAULT.tilt)))


@pytest.mark.parametrize("name", VARIANTS)
def test_each_variant_is_one_valid_solid_that_seats_and_prints_over_no_air(name):
    p, part = variant(name)
    assert len(part.solids()) == 1 and part.is_valid
    assert seats(part, p.pegs, R)
    assert overhangs(make(p, rounded=False), R) == []


def test_each_variant_adds_material_and_leaves_the_posts_space_alone():
    posts_space = Pos(0, (R.face + R.stand) / 2, -10) * Box(200, R.stand - 0.1, 60)  # y from the posts' face to the wall's back
    keep = overlap(posts_space, make(DEFAULT))
    for name in VARIANTS:
        p, part = variant(name)
        assert part.volume > HAMMER_VOLUME + 100, name
        # beside the pads (|x| > pad half + 0.5) nothing may stand at y < face + stand, as before
        beside = Pos(0, (R.face + R.stand) / 2, -10) * (Box(200, R.stand - 0.1, 60) - Box(2 * R.boss * p.pegs + 20, R.stand, 60))
        assert overlap(beside, part) < TOL, name
        assert overlap(posts_space, part) >= keep - 1.0 or p.pegs != DEFAULT.pegs, name


def test_the_outer_fillet_fills_the_corner_between_the_arm_and_the_wall():
    p, part = variant("outer fillet 6")
    x, y = p.half + 6 * (1 - 0.5**0.5) - 0.0, R.rear + 6 * (1 - 0.5**0.5) - 0.0  # on the arc's 45 degree point, just inside it
    assert overlap(Pos(x - 0.2, y - 0.2, -12) * Box(0.1, 0.1, 6), part) > 0.01  # filled just short of the arc
    assert overlap(Pos(p.half + 5.9, R.rear + 5.9, -12) * Box(0.1, 0.1, 6), part) < TOL  # and empty out in the corner of the square
    assert part.bounding_box().max.X == pytest.approx(p.half + 6 + 2 * R.edge_r, abs=1e-3)  # the wall carries it


def test_the_slot_side_fillet_stays_clear_of_the_neck_with_half_a_mm_to_spare():
    p, part = variant("inner fillet 1.5")
    neck = Box(p.neck + 1.0, 12, 80)  # the neck's rectangle and half a mm either side
    for y in (R.rear + 0.01, R.rear + 6, 60):
        assert overlap(Pos(0, y + 6, -10) * neck, part) < TOL, y
    # and it is there: the corner just past the arm's slot side, against the wall, has material
    assert overlap(Pos(p.slot / 2 - 0.3, R.rear + 0.3, -12) * Box(0.2, 0.2, 6), part) > 0.01


def test_a_thicker_wall_moves_the_arms_out_and_keeps_the_arm_length_from_its_front():
    for name, t in (("wall 3.5", 3.5), ("wall 5", 5.0)):
        p, part = variant(name)
        front = R.face + R.stand + t
        assert p.front() == pytest.approx(front)
        box = part.bounding_box()
        assert box.max.Y == pytest.approx(front + p.arm_len + p.lip_l, abs=1e-3)  # arm_len from the wall's front
        assert box.max.Z == pytest.approx(top_z(DEFAULT, R.rear + 45) + 4, abs=1e-3)  # the slope and lip rise the same
        assert arm_top(part, p, front + 20) - arm_top(part, p, front + 2) == pytest.approx(18 * tan(radians(p.tilt)), abs=0.02)
        assert overlap(Pos(0, front - t / 2, -12) * Box(6, t - 0.1, 6), part) == pytest.approx(6 * (t - 0.1) * 6, abs=1.0)  # wall, clear of the keyways


def test_the_arms_taper_on_the_outer_side_only_so_the_slot_stays_parallel():
    p, part = variant("taper 16")
    xo = lambda y: max(c for c in range(0, 40) if overlap(Pos(c + 0.5, y, -12) * Box(0.1, 0.1, 6), part) > 1e-4) + 1  # noqa: E731
    assert xo(R.rear + 1) >= 34 and xo(R.rear + 44) <= 30  # wide at the wall, back to the arm's width at the lip
    for y in (R.rear + 1, R.rear + 20, R.rear + 44):  # the slot's side is the same all the way
        assert overlap(Pos(0, y, -10) * Box(p.slot - 0.2, 0.5, 40), part) < TOL
        assert overlap(Pos(p.slot / 2 + 0.2, y, -12) * Box(0.1, 0.5, 6), part) > 1e-3
    assert part.bounding_box().max.X == pytest.approx(p.half + 2 * R.edge_r, abs=1e-3)


def test_three_pegs_puts_a_key_behind_each_arm_and_one_in_the_slot():
    p, part = variant("three pegs")
    assert holes(3, R) == pytest.approx((-25.4, 0.0, 25.4))
    box = part.bounding_box()
    assert (box.min.X, box.max.X) == pytest.approx((-32.4, 32.4), abs=1e-3)  # the outer pads, 7 mm each side of the hole
    for x in (-25.4, 0.0, 25.4):  # a keyway in the wall's back at each hole: no material in the key's neck
        assert overlap(Pos(x, R.face + 1, -15) * Box(R.key_neck - 0.5, 1.5, 10), part) < TOL


@pytest.mark.parametrize("bad", [
    dict(wall_t=2.0), dict(root_w=9.0), dict(root_r=-1.0), dict(root_r_in=-0.5),
    dict(root_r_in=1.6),  # the slot's play is 2 mm each side: a fillet may take 1.5, leaving 0.5 clear of the neck
])
def test_the_new_fields_refuse_what_cannot_be_built_or_would_foul_the_neck(bad):
    with pytest.raises(ValueError):
        Saddle(**bad)
