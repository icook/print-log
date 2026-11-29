from dataclasses import replace

import pytest
from build123d import Box, Pos

from geometry import TOL, overhangs, overlap, seats
from models.tape_rail import DEFAULT, RACK, TREAD, TapeRail, geometry, geometry_bar, make, make_bar, printed, printed_bar

P, R = DEFAULT, RACK
G = geometry(P, R)


@pytest.fixture(scope="module")
def part():
    return make()


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def tongue(drop, x=0.0):
    """The clip's tongue, 22 x 1.5 x 40, its hook at `drop` below the bar's top, centred in the gap."""
    yc = G["bar_back"] - P.gap / 2
    z1 = G["bar_top"] - drop
    return box(x - P.tongue_w / 2, x + P.tongue_w / 2, yc - P.tongue_t / 2, yc + P.tongue_t / 2, z1 - P.tongue_len, z1)


def tape(lift=0.0):
    """The tape's body, 80 wide, 42 deep, 75 tall, on the ledge in front of the bar."""
    return box(-40, 40, G["bar_front"], G["bar_front"] + 42, G["floor"] + lift, G["floor"] + lift + 75)


def test_one_valid_solid_with_the_bounding_box(part):
    assert len(part.solids()) == 1 and part.is_valid
    b = part.bounding_box()
    assert (b.min.X, b.max.X) == pytest.approx((-32, 32), abs=TOL)
    assert (b.min.Y, b.max.Y) == pytest.approx((R.face, 73.2), abs=TOL)
    assert (b.min.Z, b.max.Z) == pytest.approx((R.bottom, 29.5), abs=TOL)  # the bar's top: 3 + 48.5 above the bed


def test_the_default_shape_is_unchanged(part):
    assert part.volume == pytest.approx(24976.2, abs=0.5)  # before `ledge_arm`, `top_w` and the bar-only holder
    b = part.bounding_box()
    assert (b.size.X, b.size.Y, b.size.Z) == pytest.approx((64.0, 57.5, 51.5), abs=TOL)
    assert (P.ledge_arm, P.top_w) == (0.0, 0.0)


def test_it_seats_on_the_posts_of_two_holes(part):
    assert seats(part, 2, R)
    assert printed(P).bounding_box().min.Z == pytest.approx(0, abs=TOL)


def test_it_prints_over_no_air():
    assert overhangs(make(rounded=False), R) == []


def test_the_clips_tongue_slides_down_into_the_gap_to_the_floor(part):
    for drop in (-10, 0, 3, 8, G["bar_top"] - G["floor"] - P.tongue_len):  # above, at the top, and to the floor
        assert overlap(part, tongue(drop)) < TOL, drop
    assert tongue(G["bar_top"] - G["floor"] - P.tongue_len).bounding_box().min.Z == pytest.approx(G["floor"], abs=TOL)


def test_the_gap_is_open_at_the_top(part):
    above = box(-P.bar_w / 2, P.bar_w / 2, G["bar_back"] - P.gap, G["bar_back"], G["bar_top"], G["bar_top"] + 30)
    assert overlap(part, above) < TOL
    inside = box(-P.bar_w / 2 + 1, P.bar_w / 2 - 1, G["bar_back"] - P.gap + 1, G["bar_back"], G["floor"], G["bar_top"])
    assert overlap(part, inside) < TOL  # empty all the way down to the floor, between the joins (1 mm off the corners' fillets)


def test_the_tape_body_stands_on_the_ledge_in_front_of_the_bar(part):
    assert overlap(part, tape()) < TOL
    assert overlap(part, tape(-0.5)) > 1.0  # 0.5 mm lower it would be in the ledge: it rests there and goes no lower
    behind = box(-40, 40, G["bar_front"] - 2, G["bar_front"] + 1, G["floor"], G["floor"] + 75)
    assert overlap(part, behind) > 1.0  # and is stopped by the bar from going back


def test_the_lip_stops_the_tape_walking_off_the_front(part):
    assert G["lip_back"] >= G["bar_front"] + 42 - TOL  # the lip is clear of a tape 42 deep
    walked = box(-40, 40, G["lip_back"] - 1, G["lip_back"] + 1, G["floor"] + 0.2, G["floor"] + P.lip_h - 0.2)
    assert overlap(part, walked) > 1.0


def test_the_bars_top_is_the_clip_drop_less_the_allowance_above_the_ledge():
    assert G["bar_top"] - G["floor"] == pytest.approx(P.clip_drop - P.allowance, abs=TOL)
    assert G["bar_top"] - G["floor"] < P.clip_drop  # the ledge takes the tape before the clip bottoms out


def test_the_bars_top_is_chamfered_on_both_sides(part):
    for y in (G["bar_back"] + 0.2, G["bar_front"] - 0.2):  # a sliver at the top's edge is cut away
        assert overlap(part, box(-10, 10, y - 0.1, y + 0.1, G["bar_top"] - 0.3, G["bar_top"] + 1)) < TOL
    mid = (G["bar_back"] + G["bar_front"]) / 2
    assert overlap(part, box(-10, 10, mid - 0.1, mid + 0.1, G["bar_top"] - 0.3, G["bar_top"] + 1)) > 0.01


def test_nonsense_parameters_are_refused():
    with pytest.raises(ValueError):
        TapeRail(gap=2.5)  # no room round the tongue
    with pytest.raises(ValueError):
        TapeRail(bar_w=24)  # the tongue would not pass between the joins
    with pytest.raises(ValueError):
        TapeRail(clip_drop=40)  # the tongue would bottom out
    with pytest.raises(ValueError):
        make(replace(P, ledge_w=30))  # the wall would not cover the pads


# Lighter variants. Each is checked sharp for overhangs, as the default is, and rounded for the rest.
TRIMMED = replace(P, ledge_w=40, ledge_out=20, ledge_t=2, bar_t=2.0, chamfer=0.5, join_w=2.0)
FORKED = replace(TRIMMED, ledge_arm=10)
NARROW = replace(P, top_w=40)
BAR = DEFAULT


@pytest.mark.parametrize("variant", [TRIMMED, FORKED, NARROW, replace(P, ledge_arm=12, ledge_w=40)])
def test_a_lighter_variant_is_one_seated_solid_that_prints_over_no_air(variant, part):
    lighter = make(variant)
    assert len(lighter.solids()) == 1 and lighter.is_valid
    assert lighter.volume < part.volume
    assert seats(lighter, 2, R)
    assert overhangs(make(variant, rounded=False), R) == []


def test_trimmed_is_narrower_and_shorter_with_the_bar_as_tall_as_before():
    b = make(TRIMMED).bounding_box()
    assert (b.size.X, b.size.Z) == pytest.approx((44.0, 50.5), abs=TOL)  # ledge 40 + the wall's 2 each side; 2 mm slab, 1 mm lower
    assert b.max.Y == pytest.approx(geometry(TRIMMED)["ledge_front"], abs=TOL)


def test_the_forked_ledge_has_a_window_between_its_arms_and_a_lip_on_the_bed():
    g = geometry(FORKED)
    arm = 20 - FORKED.ledge_arm
    mid = (g["bar_front"] + TREAD + g["lip_back"]) / 2  # between the tread and the lip
    window = box(-arm + 1, arm - 1, mid - 3, mid + 3, R.bottom, g["floor"])
    assert overlap(make(FORKED), window) < TOL  # no slab between the arms
    on_arm = box(arm + 1, 19, mid - 3, mid + 3, R.bottom + 0.2, g["floor"] - 0.2)
    assert overlap(make(FORKED), on_arm) == pytest.approx(on_arm.volume, abs=0.5)
    lip = box(-arm + 1, arm - 1, g["lip_back"] + 0.5, g["ledge_front"] - 0.5, R.bottom + 0.2, g["floor"] + FORKED.lip_h - 0.2)
    assert overlap(make(FORKED), lip) == pytest.approx(lip.volume, abs=0.5)  # the lip stands on the bed from arm to arm
    assert make(FORKED).volume < make(TRIMMED).volume


def test_the_wall_above_the_shelf_can_be_as_narrow_as_the_bar():
    narrow = make(NARROW)
    side = lambda z0, z1: box(21, 29, R.face + R.stand + 0.2, R.rear - 0.2, z0, z1)  # noqa: E731
    assert overlap(narrow, side(R.shelf + 1, G["bar_top"] - 1)) < TOL  # beyond the joins, above the shelf: nothing
    assert overlap(narrow, side(R.bottom + 1, R.shelf - 1)) > 1.0  # below it the wall still covers the pads
    assert narrow.bounding_box().max.Z == pytest.approx(29.5, abs=TOL)
    with pytest.raises(ValueError):
        TapeRail(top_w=30)  # the joins would hang off the wall


def test_the_arms_and_the_wall_above_are_refused_when_they_make_nonsense():
    with pytest.raises(ValueError):
        TapeRail(ledge_arm=2)  # under 3 mm
    with pytest.raises(ValueError):
        TapeRail(ledge_arm=29)  # no window left


# The bar-only holder: no ledge, the weight on the clip.
@pytest.fixture(scope="module")
def bar():
    return make_bar()


def test_bar_only_is_one_valid_solid_with_the_bounding_box(bar):
    assert len(bar.solids()) == 1 and bar.is_valid
    b = bar.bounding_box()
    assert (b.min.X, b.max.X) == pytest.approx((-21, 21), abs=TOL)  # bar and joins 19, the wall 2 more each side
    assert (b.min.Y, b.max.Y) == pytest.approx((R.face, geometry_bar(BAR)["bar_front"]), abs=TOL)
    assert (b.min.Z, b.max.Z) == pytest.approx((R.bottom, R.shelf), abs=TOL)  # no higher than the shelf: the screws' heads stay clear
    assert bar.volume < make().volume / 5


def test_bar_only_seats_and_prints_over_no_air(bar):
    assert seats(bar, 2, R)
    assert overhangs(make_bar(rounded=False), R) == []
    assert printed_bar().bounding_box().min.Z == pytest.approx(0, abs=TOL)


def test_the_tongue_passes_through_the_gap_and_hangs_below_the_holder(bar):
    g = geometry_bar(BAR)
    yc = g["bar_back"] - BAR.gap / 2
    for drop in (-10, 0, 14, 30):  # hook at the top, then lowered until the tongue's end is below the bed
        z1 = g["bar_top"] - drop
        tongue = box(-BAR.tongue_w / 2, BAR.tongue_w / 2, yc - BAR.tongue_t / 2, yc + BAR.tongue_t / 2, z1 - BAR.tongue_len, z1)
        assert overlap(bar, tongue) < TOL, drop
    assert g["bar_top"] - 30 - BAR.tongue_len < R.bottom  # the last one is out of the bottom


def test_bar_only_has_no_ledge_and_its_top_is_chamfered(bar):
    g = geometry_bar(BAR)
    in_front = box(-30, 30, g["bar_front"] + 0.5, g["bar_front"] + 20, R.bottom, R.shelf)
    assert overlap(bar, in_front) < TOL
    mid = (g["bar_back"] + g["bar_front"]) / 2
    assert overlap(bar, box(-10, 10, g["bar_back"] + 0.2 - 0.1, g["bar_back"] + 0.2 + 0.1, g["bar_top"] - 0.3, g["bar_top"] + 1)) < TOL
    assert overlap(bar, box(-10, 10, mid - 0.1, mid + 0.1, g["bar_top"] - 0.3, g["bar_top"] + 1)) > 0.01
