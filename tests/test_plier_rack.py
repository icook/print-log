from dataclasses import replace
from math import radians, sin, sqrt, tan

import numpy as np
import pytest
from build123d import Axis, Box, Cylinder, Polygon, Pos, Rot, Vector, revolve

from fea import solve
from geometry import TOL, overlap
from models.plier_rack import MOUNT as M
from models.plier_rack import (ONE, PAIR, THICKER, VARIANTS, WIDER, _pad, _post, _ring, _rounded, _sharp, anchor,
                               anchor_printed, anchors, anchors_thicker, anchors_wider)
from models.plier_rack import RACK as R
from models.plier_rack import block, make, post, printed, printed_loops1, printed_loops2, printed_loops3, printed_post
from studies import plier_rack as study

SIZES = [R, PAIR, ONE]


@pytest.fixture(scope="module")
def part():
    return make()


@pytest.fixture(scope="module")
def loops():
    return block()


def empty(part, box) -> bool:
    return overlap(part, box) == pytest.approx(0, abs=1e-6)


def at_screw(side: int, solid):
    """A solid drawn about the anchor's own axis, put at one of the rack's two screws."""
    return Pos(side * R.span / 2, 0, 0) * solid


# --- the pieces -------------------------------------------------------------------------------


@pytest.mark.parametrize("r", SIZES)
def test_the_rack_in_one_piece_is_one_valid_solid_of_the_stated_size(r):
    p = make(r)
    assert len(p.solids()) == 1
    assert p.is_valid
    box = p.bounding_box()
    assert (box.min.X, box.max.X) == pytest.approx((-r.back_w / 2, r.back_w / 2), abs=TOL)  # the end pads
    assert box.min.Y == pytest.approx(0, abs=TOL)
    assert r.reach - 1 < box.max.Y <= r.reach + TOL  # the loops' top front edge is rounded
    assert (box.min.Z, box.max.Z) == pytest.approx((r.bottom, r.top), abs=TOL)


@pytest.mark.parametrize("r", SIZES)
def test_a_block_of_loops_is_one_valid_solid_of_the_stated_size(r):
    p = block(r)
    assert len(p.solids()) == 1
    assert p.is_valid
    box = p.bounding_box()
    assert (box.min.X, box.max.X) == pytest.approx((-r.back_w / 2, r.back_w / 2), abs=TOL)
    assert box.min.Y == pytest.approx(r.face, abs=TOL)  # its pads bear on the posts' faces
    assert r.reach - 1 < box.max.Y <= r.reach + TOL
    assert (box.min.Z, box.max.Z) == pytest.approx((r.bottom, r.shelf), abs=TOL)


def test_a_post_is_one_valid_solid_of_the_stated_size():
    p = post()
    assert len(p.solids()) == 1
    assert p.is_valid
    box = p.bounding_box()
    assert (box.min.X, box.max.X) == pytest.approx((-M.post_w / 2, M.post_w / 2), abs=TOL)
    assert (box.min.Y, box.max.Y) == pytest.approx((0, M.seat + R.key_d), abs=TOL)  # the key stands out of its face
    assert (box.min.Z, box.max.Z) == pytest.approx((R.bottom, R.top), abs=TOL)


def test_the_loops_stand_in_front_of_the_posts_so_the_slots_width_is_free():
    """Nothing beside a slot but its walls: a slot is the widest handle and its play, whatever the
    holes' spacing. The play is chosen so that a slot and a wall are one hole spacing."""
    assert R.slot_w == pytest.approx(R.grip + R.play) == pytest.approx(23.4)
    assert R.slot_w + R.wall == pytest.approx(R.pitch)
    assert (R.width, PAIR.width, ONE.width) == pytest.approx((79.0, 53.6, 28.2))
    assert R.rear == pytest.approx(M.seat + R.stand + R.plate_t) == pytest.approx(20.7)
    assert R.reach == pytest.approx(71.38, abs=0.01)  # 17.5 mm further out than with the loops between the posts


@pytest.mark.parametrize("r", SIZES)
def test_a_wall_stands_over_every_hole_the_block_spans(r):
    """One hole more than loops, so each wall, and each end wall, is in front of a keyway."""
    assert r.pegs == r.loops + 1
    assert r.span == pytest.approx(r.loops * 25.4)  # the measured 25.4 mm between holes
    for x in r.keys:
        assert all(not x0 - 0.9 < x < x1 + 0.9 for x0, x1 in map(r.slot_x, range(r.loops)))
    assert r.ends == (r.keys[0], r.keys[-1])


@pytest.mark.parametrize("build", [make, block])
@pytest.mark.parametrize("r", SIZES)
def test_a_handle_with_its_play_drops_through_every_slot(build, r):
    """A gauge as wide as the widest handle and its play goes through every loop, from the leaning
    back at its thickest to where its corners meet the rounding of the slot's front corners."""
    p = build(r)
    wide = r.grip + r.play - 0.1
    inset = r.slot_r - (r.slot_w - wide) / 2  # the gauge's corner, from the rounding's centre
    short = r.slot_r - sqrt(r.slot_r**2 - inset**2) + 0.1
    back, front = r.rear + r.funnel + 0.2, r.inside(r.bottom) - short
    assert front - back > 28  # 28.3 mm at the bed, where the front is nearest
    gauge = Box(wide, front - back, r.ring + 20)
    for i in range(r.loops):
        x0, x1 = r.slot_x(i)
        assert empty(p, Pos((x0 + x1) / 2, (back + front) / 2, (r.shelf + r.bottom) / 2) * gauge)


def test_the_loops_are_closed_all_round(loops):
    z = (R.shelf + R.bottom) / 2
    probe = Box(1, 1, 1)
    for i in range(R.loops):
        x0, x1 = R.slot_x(i)
        assert not empty(loops, Pos((x0 + x1) / 2, R.inside(z) + 1.2, z) * probe)  # the front
        assert not empty(loops, Pos((x0 + x1) / 2, R.rear - 1.2, z) * probe)  # the back wall
        assert not empty(loops, Pos(x0 - 1, R.rear + 25, z) * probe)  # the wall at each side
        assert not empty(loops, Pos(x1 + 1, R.rear + 25, z) * probe)


def test_the_back_of_a_slot_leans_in_toward_the_bed_unless_it_is_left_flat():
    """The back funnel: 3 mm thick at the bed, nothing at the top. PAIR's second loop has none."""
    probe = Box(4, 0.8, 0.8)
    low, high = R.bottom + 1.5, R.shelf - 1.5
    pair = block(PAIR)
    mid = lambda r, i: sum(r.slot_x(i)) / 2  # noqa: E731
    assert R.back(R.bottom) == pytest.approx(R.rear + R.funnel)
    assert R.back(R.shelf) == pytest.approx(R.rear)
    assert not empty(pair, Pos(mid(PAIR, 0), PAIR.rear + 1.5, low) * probe)
    assert empty(pair, Pos(mid(PAIR, 0), PAIR.rear + 1.5, high) * probe)
    assert empty(pair, Pos(mid(PAIR, 1), PAIR.rear + 0.6, low) * probe)
    assert PAIR.back(PAIR.bottom, 1) == pytest.approx(PAIR.rear)


# --- the key ------------------------------------------------------------------------------------


def bite(b, r, x, on, move=(0, 0, 0)) -> float:
    """Volume a post shares with the block round the keyway at hole x, the block moved by `move`.
    Only the middle half of the keyway's height is taken: whole, OpenCascade returns nothing for a
    block moved toward +x, though the two plainly overlap."""
    band = Pos(x, r.face + r.stand / 2, (r.shelf + r.bottom) / 2) * Box(r.boss + 2, r.stand + 1, r.ring / 2)
    return overlap(Pos(*move) * (b & band), on)


@pytest.mark.parametrize("r", SIZES)
def test_a_block_slides_down_onto_a_post_at_every_hole_and_lifts_off_again(r):
    """Level with its posts a block touches none of them: `key_fit` at each flank. It goes on from
    above, and neither pulls off forward nor shifts sideways: the flanks undercut."""
    b, p = block(r), post(r)
    for x in r.keys:
        on = Pos(x, 0, 0) * p
        assert overlap(b, on) < TOL
        assert bite(b, r, x, on) < TOL
        assert overlap(Pos(0, 0, r.ring + 5) * b, on) < TOL  # clear above it
        assert bite(b, r, x, on, (0, 0, 6)) < TOL  # and on the way down
        assert bite(b, r, x, on, (0, 1.0, 0)) > 1.0
        assert bite(b, r, x, on, (1.0, 0, 0)) > 1.0
        assert bite(b, r, x, on, (-1.0, 0, 0)) > 1.0
        assert bite(b, r, x, on, (0, -0.5, 0)) > 1.0  # its pads are against the post's face


def test_the_key_is_a_wedge_that_takes_up_whatever_room_the_print_leaves(loops):
    """The key widens toward the bed by 5 degrees a side. A block printed exactly as drawn slides
    `key_drop` below level before its keyways bind: 2 mm for 0.15 mm of room, so the height a block
    seats at shows how the room printed (0.66 mm lower for each 0.05 mm looser)."""
    assert R.key_w(R.shelf) == pytest.approx(R.key_neck)
    assert R.key_w(R.bottom) == pytest.approx(R.key_neck + 2 * R.ring * tan(radians(R.key_taper)))
    assert R.key_w(R.bottom) + 2 * R.key_under < M.post_w  # 8.42 of 8.6 mm: the key stays on its post
    assert R.key_drop == pytest.approx(1.98, abs=0.01)
    x = R.keys[0]
    on = Pos(x, 0, 0) * post()
    assert bite(loops, R, x, on, (0, 0, -(R.key_drop - 0.1))) < TOL
    assert bite(loops, R, x, on, (0, 0, -(R.key_drop + 0.5))) > 0.1


def test_the_screw_can_be_driven_with_a_block_on_its_post():
    """The key and the block end at the loops' top, 8 mm below the screw: the head is in the open."""
    assert R.shelf < -M.head_d / 2 - 4
    assert empty(block(), Pos(R.keys[0], M.seat + 10, 0) * Rot(90, 0, 0) * Cylinder(M.head_d / 2 + 2, 30))


def test_a_post_alone_carries_the_racks_own_bore(part):
    """The rack in one piece has the same posts, on the first and last hole."""
    p, cut = post(rounded=False), Box(M.post_w - 0.02, M.seat - 0.02, 40)
    one = make(rounded=False)
    for x in R.ends:
        mine = (Pos(x, 0, 0) * p) & Pos(x, M.seat / 2, 0) * cut
        assert (mine - one).volume == pytest.approx(0, abs=1e-3)


# --- how they print -------------------------------------------------------------------------------


@pytest.mark.parametrize("piece", [_ring, lambda r: _post(r, 1), lambda r: _pad(r, 0, r.boss, r.face)])
def test_every_edge_is_rounded(piece):
    """Each piece is rounded whole; the joints between them are sunk in their neighbours."""
    assert _sharp(_rounded(piece(R), R.edge_r)) == []


@pytest.mark.parametrize("build, area", [(printed, 400), (printed_post, 100), (printed_loops1, 150),
                                         (printed_loops2, 250), (printed_loops3, 350)])
def test_it_prints_as_it_hangs_on_a_bed_face_with_its_edges_cut_back(build, area):
    p = build()
    assert p.is_valid and len(p.solids()) == 1
    assert p.bounding_box().min.Z == pytest.approx(0, abs=TOL)
    on_bed = [f for f in p.faces() if abs(f.center().Z) < TOL and abs(f.normal_at().Z + 1) < TOL]
    assert sum(f.area for f in on_bed) > area
    first, above = (p & Pos(0, 0, z) * Box(300, 300, 0.01) for z in (0.01, R.bed_c + 0.2))
    assert first.bounding_box().size.X == pytest.approx(above.bounding_box().size.X - 2 * R.bed_c, abs=0.05)


def test_the_keys_and_keyways_are_eased_at_the_bed_like_every_other_edge(loops):
    """The first layer spreads: a key is 0.4 mm narrower each side on the bed, a keyway as much wider."""
    x, level = R.keys[0], R.bottom + 0.02
    slab = lambda y: Pos(x, y, level) * Box(12, 0.02, 0.02)  # noqa: E731  across the key, just above the bed
    key = overlap(post(), Pos(-x, 0, 0) * slab(M.seat + 1.2))
    sharp = overlap(post(rounded=False), Pos(-x, 0, 0) * slab(M.seat + 1.2))
    assert key == pytest.approx(sharp - 2 * (R.bed_c - 0.02) * 0.02 * 0.02, rel=0.02)
    way = 12 * 0.02 * 0.02 - overlap(loops, slab(M.seat + 1.2))
    was = 12 * 0.02 * 0.02 - overlap(block(rounded=False), slab(M.seat + 1.2))
    assert way == pytest.approx(was + 2 * (R.bed_c - 0.02) * 0.02 * 0.02, rel=0.02)


def overhangs(part, r):
    """Faces of a sharp-edged piece that lean out more than `overhang` from upright as it prints,
    leaving out the bed: (normal, lowest corner, highest corner) of each."""
    limit = -sin(radians(r.overhang)) - 1e-3
    found = []
    for face in part.faces():
        points, triangles = face.tessellate(0.02, 0.2)
        v = np.array([(p.X, p.Y, p.Z) for p in points])
        steep = []
        for t in triangles:
            centre = v[list(t)].mean(axis=0)
            n = face.normal_at(Vector(*centre))
            if np.array([n.X, n.Y, n.Z]) @ np.array(r.up) < limit and centre[2] > r.bottom + 1e-3:
                steep.append(v[list(t)])
        if steep:
            steep = np.concatenate(steep)
            found.append((face.normal_at(), steep.min(axis=0), steep.max(axis=0)))
    return found


@pytest.mark.parametrize("build, r, posts", [(make, R, 2), (make, ONE, 2), (post, R, 1)])
def test_nothing_prints_over_air_but_the_roofs_of_the_bores_and_the_tops_of_the_screw_holes(build, r, posts):
    """Upright, the only faces past `overhang` are, in each post, the flat roof of the anchor's bore
    (a 4.9 mm bridge), the top of the screw's 3.8 mm hole and the top of its countersink. None
    needs support."""
    found = overhangs(build(r, rounded=False), r)
    flat = [f for f in found if f[0].Z == pytest.approx(-1, abs=1e-6)]
    assert len(flat) == posts and len(found) <= 5 * posts  # a hole's top and a countersink's are one or two faces each
    for normal, low, high in found:
        assert 0 < low[2] <= high[2] <= M.bore_h / 2 + 1e-6  # above the screws' axis
        if normal.Z == pytest.approx(-1, abs=1e-6):
            assert high[0] - low[0] == pytest.approx(M.bore_w, abs=1e-6)
            assert (low[1], high[1]) == pytest.approx((0, M.bore), abs=1e-6)
        else:
            assert high[0] - low[0] < M.head_d and high[2] < M.head_d / 2
            assert M.bore - 1e-6 <= low[1] <= high[1] <= M.seat + 1e-6


@pytest.mark.parametrize("r", SIZES)
def test_a_block_of_loops_prints_over_no_air_at_all(r):
    assert overhangs(block(r, rounded=False), r) == []


# --- the anchor and its bore --------------------------------------------------------------------


def test_the_anchor_is_one_valid_solid_of_the_stated_size():
    a = anchor()
    assert len(a.solids()) == 1 and a.is_valid
    box = a.bounding_box()
    assert (box.min.X, box.max.X) == pytest.approx((-M.flat / 2, M.flat / 2), abs=TOL)
    assert (box.min.Y, box.max.Y) == pytest.approx((-M.tail, M.root + M.thread), abs=TOL)
    assert (box.min.Z, box.max.Z) == pytest.approx((-M.lug / 2, M.lug / 2), abs=TOL)
    assert M.root + M.thread + M.tail == pytest.approx(17.45, abs=0.01)  # long


def test_the_relaxed_anchor_passes_the_smaller_hole_up_to_its_lugs():
    a = anchor()
    behind = a & Pos(0, -10 - 1e-3, 0) * Box(20, 20, 20)  # everything behind the lugs
    through = Pos(0, -10, 0) * Rot(90, 0, 0) * Cylinder(M.hole / 2, 20)
    assert (behind - through).volume == pytest.approx(0, abs=1e-6)
    assert M.barb_d < M.hole  # 0.11 mm clear each side
    lugs = a & Pos(0, M.lug_t / 2, 0) * Box(20, M.lug_t - 0.02, 20)
    assert lugs.bounding_box().size.Z == pytest.approx(M.lug, abs=TOL)
    assert M.lug > M.hole_max + 1.4  # the lugs overlap the larger hole's edge by 0.76 mm each


def test_spread_by_the_screw_the_barbs_catch_behind_both_boards_holes():
    assert M.slot == pytest.approx(M.screw_d - 2 * M.spread)  # the screw is wider than the slot by twice the spread
    assert M.catch(M.hole) == pytest.approx(0.59)
    assert M.catch(M.hole_max) == pytest.approx(0.51)
    assert M.neck_d / 2 + M.spread < M.hole / 2 - 0.1  # and the spread neck does not bind in the smaller
    assert M.neck == pytest.approx(M.rim + M.slack)  # the ramps start 0.4 mm behind the measured rim
    # Spread, the neck stands clear of the hole's wall, so the screw must draw the anchor forward
    # until the ramps reach the rim's back edge: well within what the bore lets it travel.
    assert (M.wedge(M.hole), M.wedge(M.hole_max)) == pytest.approx((-0.20, -0.28), abs=0.005)
    assert (M.draw(M.hole), M.draw(M.hole_max)) == pytest.approx((0.56, 0.64), abs=0.005)
    assert M.draw(M.hole_max) < M.travel - 0.5
    assert M.squeeze == 0 and replace(M, barb_d=6.4).squeeze == pytest.approx(0.04)


def test_the_screws_way_through_follows_the_spread_prongs():
    """Relaxed, the way through narrows toward the prongs' ends, so the screw spreads them as it
    advances. It is cut to the curve of a fully spread prong: once spread, the prongs stand `relief`
    clear of the threads in front of the board, and the screw bears on the slot's faces behind it."""
    a = anchor()
    pin = lambda r, y0, y1: Pos(0, (y0 + y1) / 2, 0) * Rot(90, 0, 0) * Cylinder(r, y1 - y0)  # noqa: E731
    for y in (0.5, 2.0, 4.0, 5.5):
        clear = M.screw_d / 2 + M.relief - M.bend(y)  # what is open at y before the prong moves out by bend(y)
        assert overlap(a, pin(clear - 0.04, y - 0.05, y + 0.05)) < 1e-4
        assert overlap(a, pin(clear + 0.1, y - 0.05, y + 0.05)) > 1e-3
    assert M.bend(-M.neck) == pytest.approx(M.spread)
    assert overlap(a, pin(M.screw_d / 2, -M.neck - M.ramp - M.land, -M.neck)) > 1.0  # it bears here
    assert overlap(a, pin(M.screw_d / 2, M.root + 0.5, M.root + M.thread - 0.5)) > 1.0  # and threads here
    assert M.pilot_d < M.screw_d < M.clear_d


@pytest.mark.parametrize("side", [-1, 1])
def test_the_anchor_sits_in_its_bore_and_can_be_drawn_forward(part, side):
    """With its lugs on the board's face it touches nothing; drawn toward the head by `travel` it
    still touches nothing; a little further and its block meets the bore's end."""
    a = anchor()
    assert overlap(part, at_screw(side, a)) < TOL
    assert overlap(part, at_screw(side, Pos(0, M.travel - 0.01, 0) * a)) < TOL
    assert overlap(part, at_screw(side, Pos(0, M.travel + 0.3, 0) * a)) > 0.5
    assert overlap(part, at_screw(side, Rot(0, 20, 0) * a)) > 0.5  # and the bore's flats stop it turning
    assert M.bore_w - M.flat == pytest.approx(2 * M.fit)
    assert M.bore_h - M.lug == pytest.approx(2 * (M.spread + M.fit))


def head(d: float):
    """A flat head `d` across with its top flush with the post's face, and 3 mm of shank behind it."""
    y0, y1 = M.seat - (d - M.screw_d) / 2 / tan(radians(M.head_angle / 2)), M.seat
    cone = revolve(Polygon((0, y0), (M.screw_d / 2, y0), (d / 2, y1), (0, y1), align=None), Axis.Y, 360)
    return cone + Pos(0, y0 - 1.5, 0) * Rot(90, 0, 0) * Cylinder(M.screw_d / 2, 3)


@pytest.mark.parametrize("side", [-1, 1])
def test_the_screw_goes_through_the_post_and_its_flat_head_sinks_flush(part, side):
    shank = Pos(0, M.seat / 2, 0) * Rot(90, 0, 0) * Cylinder(M.clear_d / 2 - 0.05, M.seat + 2)
    assert empty(part, at_screw(side, shank))
    assert overlap(part, at_screw(side, head(M.head_d - 0.05))) < TOL  # the widest head the standard allows
    assert overlap(part, at_screw(side, head(M.head_d + 0.6))) > 0.5  # and the cone is no wider than that
    assert M.sink == pytest.approx(1.90, abs=0.01)
    assert M.seat - M.bore == pytest.approx(M.seat_t)
    assert M.seat_t - M.sink > 1.2  # 1.7 mm of the post's front wall is left behind the head
    assert R.top - M.bore_h / 2 == pytest.approx(R.cap)


def test_the_screw_and_the_anchor_stay_a_millimetre_off_the_wall_behind_the_board():
    assert M.reach == pytest.approx(9.7)  # the tip of a 25.4 mm screw, behind the board's face
    assert M.tail == pytest.approx(6.85)
    assert M.behind <= M.clear_behind - 1
    assert M.reach >= M.reach_min  # and it comes far enough through to spread the prongs fully


@pytest.mark.parametrize("screw_len, seat, prong", [(20.0, 14.35, 8.65), (25.4, 15.7, 10.0), (31.75, 17.25, 11.55),
                                                    (38.1, 23.6, 17.9)])
def test_the_screws_length_sets_how_far_the_posts_stand_out(screw_len, seat, prong):
    """A short screw brings the post's face nearer the board, with shorter prongs; a long one moves
    it out so the tip stays off the wall. Of the kit's flat heads the 25.4, 31.75 and 38.1 mm build
    (19.05, 50.8 and 76.2 do not: see below), and each one's anchor fits its own post's bore."""
    m = replace(M, screw_len=screw_len)
    assert m.seat == pytest.approx(seat, abs=0.01)
    assert m.prong_len == pytest.approx(prong, abs=0.01)
    assert m.strain <= m.strain_max
    assert m.behind <= m.clear_behind - 1
    r = replace(R, mount=m)
    a, p = anchor(m), post(r, rounded=False)
    assert a.is_valid and len(a.solids()) == 1
    assert p.is_valid and len(p.solids()) == 1
    assert p.bounding_box().max.Y == pytest.approx(m.seat + r.key_d, abs=TOL)
    assert overlap(p, Pos(0, m.travel - 0.01, 0) * a) < TOL
    assert r.rear == pytest.approx(m.seat + r.stand + r.plate_t)  # and the loops move out with the posts' faces


@pytest.mark.parametrize("changes", [{"screw_len": 12.7}, {"screw_len": 19.05}, {"screw_len": 50.8}, {"screw_len": 76.2},
                                     {"barb_d": 8.4}, {"spread": 1.0}, {"spread": 0.2}, {"clear_behind": 7.0},
                                     {"taper": 1.0}, {"taper": 0.6}, {"slack": 1.0},
                                     {"screw_d": 2.4}, {"head_d": 9.0}, {"seat_t": 2.4}])
def test_the_mount_must_fit(changes):
    with pytest.raises(ValueError):
        replace(M, **changes)


@pytest.mark.parametrize("changes", [{"loops": 0}, {"pegs": 0}, {"pegs": 6}, {"play": 1.0}, {"lean": 50.0},
                                     {"slot_r": 12.0}, {"funnel": 7.0}, {"flat_back": (3,)}, {"rise": 4.0},
                                     {"key_taper": 8.0}, {"ring": 18.0}, {"key_neck": 1.5}, {"plate_t": 1.0}])
def test_the_rack_must_fit(changes):
    with pytest.raises(ValueError):
        replace(R, **changes)


# --- the trial prints -------------------------------------------------------------------------------


def test_an_anchor_prints_lying_on_one_flat_with_its_marks_on_top():
    plain, marked = anchor_printed(), anchor_printed(marks=3)
    box = plain.bounding_box()
    assert (box.min.Z, box.max.Z) == pytest.approx((0, M.flat), abs=TOL)
    on_bed = [f for f in plain.faces() if abs(f.center().Z) < TOL and abs(f.normal_at().Z + 1) < TOL]
    assert sum(f.area for f in on_bed) > 45  # 52.6 mm2: small, so it is one to watch on the bed
    grooves = plain - marked
    assert grooves.volume > 1.0
    assert grooves.bounding_box().min.Z > M.flat - 0.5
    assert marked.is_valid and len(marked.solids()) == 1


def test_the_second_sets_anchors_are_marked_with_notches_through_the_upper_edge():
    plain, marked = anchor_printed(), anchor_printed(notches=3)
    cuts = plain - marked
    assert len(cuts.solids()) == 3 and marked.is_valid and len(marked.solids()) == 1
    box = cuts.bounding_box()
    assert box.min.Z > M.flat - 0.5  # on top as it prints
    edge, inner = max(abs(box.min.X), abs(box.max.X)), min(abs(box.min.X), abs(box.max.X))
    assert edge == pytest.approx(M.lug / 2, abs=TOL) and inner > M.pilot_d / 2 + 1.0  # at the edge, off the pilot


def test_the_wider_anchors_each_outdo_the_one_before_and_all_of_the_first_set():
    first = [replace(M, **changes) for changes, _ in VARIANTS]
    wider = [replace(M, **changes) for changes, _ in WIDER]
    assert [marks for _, marks in WIDER] == [1, 2, 3]
    for get in (lambda v: v.barb_d, lambda v: v.spread, lambda v: v.taper, lambda v: v.barb_d + 2 * v.spread,
                lambda v: v.catch(v.hole_max), lambda v: v.wedge(v.hole_max)):
        values = [max(get(v) for v in first), *[get(v) for v in wider]]
        assert values == sorted(values) and len(set(values)) == 4
    assert [v.barb_d + 2 * v.spread for v in wider] == pytest.approx([8.5, 8.9, 9.3])  # across the spread barbs
    assert [v.catch(v.hole_max) for v in wider] == pytest.approx([1.01, 1.21, 1.41])
    # Spread, their necks press into the hole's wall at the back of the rim instead of standing clear.
    assert [v.wedge(v.hole) for v in wider] == pytest.approx([0.11, 0.28, 0.46], abs=0.005)
    assert [v.wedge(v.hole_max) for v in wider] == pytest.approx([0.03, 0.20, 0.38], abs=0.005)
    assert all(v.draw(v.hole_max) == 0 for v in wider)


@pytest.mark.parametrize("changes", [changes for changes, _ in WIDER])
def test_a_wider_anchor_goes_through_the_smaller_hole_squeezed_and_fits_the_post_as_printed(changes):
    v = replace(M, **changes)
    a = anchor(v)
    assert a.is_valid and len(a.solids()) == 1
    # The barbs are wider than the hole and pass it with the prongs pressed together, inside the slot.
    assert 0 < v.squeeze < v.slot / 2 - 0.15
    through = Pos(0, -10, 0) * Rot(90, 0, 0) * Cylinder(M.hole / 2, 20)
    in_hole = a & Pos(0, -(v.rim + v.neck_r) / 2, 0) * Box(20, v.rim - v.neck_r, 20)  # the neck, where it sits in the rim
    assert (in_hole - through).volume == pytest.approx(0, abs=1e-6)
    assert in_hole.bounding_box().size.Z == pytest.approx(2 * v.neck_at(v.rim), abs=0.01)  # widest at the rim's back
    assert 2 * v.neck_at(v.rim) < M.hole - 0.2
    # Nothing that meets the post differs from the anchor the post was printed for.
    for name in ("flat", "lug", "lug_t", "thread", "travel", "seat", "root", "bore", "screw_len", "pilot_d", "neck_d"):
        assert getattr(v, name) == pytest.approx(getattr(M, name)), name
    assert v.lug + 2 * v.bend(0) + 2 * M.fit < M.bore_h  # the lugs still have room to spread in the printed bore
    p = post(R, rounded=False)
    assert overlap(p, a) < TOL and overlap(p, Pos(0, M.travel - 0.01, 0) * a) < TOL
    assert v.tail < v.reach < v.clear_behind - 1  # the screw's end passes right through the barbs, off the wall


def test_the_wider_set_is_two_of_each_on_one_sprue():
    row = anchors_wider()
    assert row.is_valid and len(row.solids()) == 1
    box = row.bounding_box()
    assert box.min.Z == pytest.approx(0, abs=TOL) and box.max.Z == pytest.approx(M.flat, abs=TOL)
    cut = row - Pos(box.center().X, 0.45, 0) * Box(box.size.X + 2, 1.5 + 0.02, 0.8 + 0.02)  # snip the sprue off
    pieces = sorted(cut.solids(), key=lambda s: s.center().X)
    assert len(pieces) == 2 * len(WIDER) == 6
    for (changes, marks), a, b in zip(WIDER, pieces[0::2], pieces[1::2]):
        assert a.volume == pytest.approx(b.volume, rel=1e-6)
        assert a.bounding_box().size.X == pytest.approx(M.lug, abs=0.01)  # relaxed, no barb is wider than the lugs
    volumes = [p.volume for p in pieces[0::2]]
    assert volumes == sorted(volumes) and len({round(v, 3) for v in volumes}) == len(WIDER)


def test_the_anchor_set_is_two_of_each_variant_on_one_sprue():
    row = anchors()
    assert row.is_valid and len(row.solids()) == 1
    box = row.bounding_box()
    assert box.min.Z == pytest.approx(0, abs=TOL)
    count = 2 * len(VARIANTS)
    assert count == 8
    cut = row - Pos(box.center().X, 0.45, 0) * Box(box.size.X + 2, 1.5 + 0.02, 0.8 + 0.02)  # snip the sprue off
    pieces = sorted(cut.solids(), key=lambda s: s.center().X)
    assert len(pieces) == count
    for (changes, marks), a, b in zip(VARIANTS, pieces[0::2], pieces[1::2]):
        v = replace(M, **changes)  # each variant is itself a mount that fits
        assert a.volume == pytest.approx(b.volume, rel=1e-6)
        assert a.bounding_box().size.X == pytest.approx(max(v.lug, v.barb_d), abs=0.01)
    assert len({round(p.volume, 3) for p in pieces}) == len(VARIANTS)


# --- computed ---------------------------------------------------------------------------------------


def test_a_prong_springs_out_for_the_screw_without_being_stretched_too_far():
    """One prong pushed out where the screw bears (computed; the modulus is assumed, the strain is
    not). The neck, behind the lugs, is stretched more than the root."""
    st = study.prong_study()
    result = solve("plier-rack-prong", st, st.cases[0])
    land = study.land(M)(result.points.T)
    moved = result.moved[land, 2].mean()  # mm for SPREAD newtons
    assert study.SPREAD / moved == pytest.approx(3.7, rel=0.1)  # N per mm, in PETG
    root = result.worst(st.watch[0][1])[0] / st.material.modulus / moved  # per mm of spread
    neck = result.worst(st.watch[1][1])[0] / st.material.modulus / moved
    assert root == pytest.approx(0.0212, rel=0.1)
    assert neck == pytest.approx(0.0269, rel=0.1)
    assert neck * M.spread == pytest.approx(M.strain, rel=0.1)  # the rule the mount checks itself by
    assert neck * M.spread < M.strain_max  # 1.9 % against the assumed 2.5 %


def test_the_pry_is_carried_by_the_two_seats_and_the_backs_bottom_edge():
    """A hand's push down on the middle loop (computed at 1.5 mm elements; the load and the modulus
    are assumed). The posts and the back wall hardly move: the give is the loops' walls bending."""
    st = study.study()
    result = solve("plier-rack", st, st.cases[0])
    assert result.reaction == pytest.approx([0, 0, study.PUSH], abs=1e-3)
    carried, pulling = result.rests[0]
    assert carried == pytest.approx(138, rel=0.1)  # N on the board, along the back's bottom edge
    assert result.travel[0] == pytest.approx(2.03, rel=0.1)  # mm
    worst = {name: result.worst(place)[0] for name, place in st.watch}
    assert worst["loops' front"] == pytest.approx(12.1, rel=0.1)  # MPa
    assert worst["walls between and beside the loops"] == pytest.approx(12.2, rel=0.1)
    for x in R.keys:  # in front of every post the back wall stays put while the loops' front drops
        back = result.moved[result.near((x, R.rear - 1.0, R.shelf - 1.0))]
        front = result.moved[result.near((x, R.reach - 2.0, R.shelf - 1.0))]
        assert abs(back[2]) < 0.1
        assert front[2] < -0.9


def test_a_push_on_the_end_loop_bends_its_walls_no_harder_than_the_first_holders_ring():
    """The same push on the loop at one end (computed at 1.5 mm; load and modulus assumed). The walls
    read 20 MPa, where the first holder's ring read 19: `ring` is what holds that, as its cube."""
    st = study.study()
    result = solve("plier-rack", st, st.cases[3])
    assert result.reaction == pytest.approx([0, 0, study.PUSH], abs=1e-3)
    assert result.travel[0] == pytest.approx(2.21, rel=0.1)
    assert result.worst(st.watch[1][1])[0] == pytest.approx(20.4, rel=0.1)
    assert st.watch[1][0].startswith("walls")


def test_the_third_sets_anchors_are_marked_with_notches_through_both_edges():
    plain, marked = anchor_printed(), anchor_printed(notches=2, under=2)
    cuts = plain - marked
    assert len(cuts.solids()) == 4 and marked.is_valid and len(marked.solids()) == 1
    box = cuts.bounding_box()
    assert box.min.Z > M.flat - 0.5  # on top as it prints
    assert box.min.X == pytest.approx(-M.lug / 2, abs=TOL) and box.max.X == pytest.approx(M.lug / 2, abs=TOL)
    assert all(abs(c.center().X) > M.pilot_d / 2 + 1.0 for c in cuts.solids())  # off the pilot


def test_the_thicker_anchors_fill_the_hole_nearer_the_boards_face_than_the_widest_before_them():
    widest = replace(M, **WIDER[-1][0])
    thicker = [replace(M, **changes) for changes, _ in THICKER]
    assert [marks for _, marks in THICKER] == [1, 2]
    for v in thicker:  # the barbs, the spread and the nose are the widest's: only the neck differs
        assert (v.barb_d, v.spread, v.nose, v.slot) == (widest.barb_d, widest.spread, widest.nose, widest.slot)
    for depth in (1.0, 1.5, 2.0, 3.0):  # spread, across the neck this far behind the board's face
        across = [2 * (v.neck_at(depth) + v.bend(-depth)) for v in (widest, *thicker)]
        assert across == sorted(across) and len(set(across)) == 3
    # 1.25 mm behind the face, about where the back of thin steel would be, the widest stood clear of both holes' walls.
    press = [[v.neck_at(1.25) + v.bend(-1.25) - hole / 2 for v in (widest, *thicker)] for hole in (M.hole, M.hole_max)]
    assert press[0] == pytest.approx([-0.11, 0.06, 0.26], abs=0.01)
    assert press[1] == pytest.approx([-0.19, -0.02, 0.18], abs=0.01)
    assert [v.wedge(v.hole) for v in thicker] == pytest.approx([0.57, 0.65], abs=0.01)  # and at the 3.0 mm `rim`


@pytest.mark.parametrize("changes", [changes for changes, _ in THICKER])
def test_a_thicker_anchor_goes_through_the_smaller_hole_and_fits_the_post_as_printed(changes):
    v = replace(M, **changes)
    a = anchor(v)
    assert a.is_valid and len(a.solids()) == 1
    assert 0 < v.squeeze < v.slot / 2 - 0.15
    through = Pos(0, -10, 0) * Rot(90, 0, 0) * Cylinder(M.hole / 2, 20)
    in_hole = a & Pos(0, -(v.rim + v.neck_r) / 2, 0) * Box(20, v.rim - v.neck_r, 20)  # the neck, relaxed, in the rim
    assert (in_hole - through).volume == pytest.approx(0, abs=1e-6)
    assert v.neck_d + 2 * v.taper <= M.hole - 0.2  # 0.1 mm a side at its thickest
    assert v.neck_d < v.prong_d  # still a step down from the prongs in front of the board
    for name in ("flat", "lug", "lug_t", "thread", "travel", "seat", "root", "bore", "screw_len", "pilot_d"):
        assert getattr(v, name) == pytest.approx(getattr(M, name)), name
    assert v.lug + 2 * v.bend(0) + 2 * M.fit < M.bore_h
    p = post(R, rounded=False)
    assert overlap(p, a) < TOL and overlap(p, Pos(0, M.travel - 0.01, 0) * a) < TOL
    assert v.tail < v.reach < v.clear_behind - 1


def test_the_third_set_is_one_of_each_and_under_a_cubic_centimetre():
    row = anchors_thicker()
    assert row.is_valid and len(row.solids()) == 1
    box = row.bounding_box()
    assert box.min.Z == pytest.approx(0, abs=TOL) and box.size.Z == pytest.approx(M.flat, abs=TOL)
    assert box.size.X == pytest.approx(12.0 + M.lug, abs=0.01)
    pieces = (row & Pos(0, -50, 0) * Box(200, 100 - 2 * 0.3, 200)).solids()  # snipped off the sprue
    assert len(pieces) == len(THICKER) == 2
    assert row.volume < 1000

