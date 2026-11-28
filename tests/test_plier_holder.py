from dataclasses import replace
from math import radians, tan

import pytest
from build123d import Box, Cylinder, Pos, Rot

from fea import solve
from geometry import TOL
from models.plier_holder import HOLDER as H
from models.plier_holder import _plate, _ring, _rounded, _sharp, _wall, make, printed
from studies import plier_holder as study

@pytest.fixture(scope="module")
def part():
    return make()


def empty(part, box) -> bool:
    return (part & box).volume == pytest.approx(0, abs=1e-6)


def test_one_valid_solid_of_the_stated_size(part):
    assert len(part.solids()) == 1
    assert part.is_valid
    box = part.bounding_box()
    hook_back = -H.behind
    assert (box.min.X, box.max.X) == pytest.approx((-H.width / 2, H.width / 2), abs=TOL)
    assert H.reach - H.edge_r < box.max.Y <= H.reach + TOL  # the ring's top front edge is rounded
    assert hook_back - TOL < box.min.Y < hook_back + 0.6  # the hook's rounded end stops a little short
    assert box.max.Z == pytest.approx(max(H.hook_r + H.hook_d / 2, H.above), abs=TOL)
    assert box.min.Z == pytest.approx(H.bottom, abs=0.01)  # the legs' 0.7 mm flat feet are all rounding


def test_it_clears_a_holder_in_the_next_column():
    assert H.width == pytest.approx(H.pitch - H.gap)


def test_the_slot_is_clear_from_the_ring_to_the_foot(part):
    """A gauge 0.2 mm inside the slot drops from above the ring to below the walls' foot."""
    back, front = H.plate_t + 0.2, H.inside(H.ring_bottom) - H.slot_r
    gauge = Box(H.slot_w - 0.4, front - back, H.shelf + 10 - H.bottom)
    assert empty(part, Pos(0, (back + front) / 2, (H.shelf + 10 + H.bottom - 10) / 2) * gauge)


def test_the_front_is_open_below_the_ring(part):
    """Below the ring nothing crosses the slot, so a handle can come out forwards."""
    tall = H.ring_bottom - 0.5 - H.bottom
    gauge = Box(H.slot_w - 0.4, 200, tall)
    assert empty(part, Pos(0, H.plate_t + 0.2 + 100, H.bottom + tall / 2) * gauge)
    ring = Box(H.slot_w - 0.4, 5, 1)  # and the ring is closed at its front
    assert not empty(part, Pos(0, H.inside(H.shelf - 1) + 2, H.shelf - 1) * ring)


@pytest.mark.parametrize("piece", [_plate, _ring, lambda h: _wall(h, 1), lambda h: _wall(h, -1)])
def test_every_edge_is_rounded(piece):
    """Each piece is rounded whole; the joints between them are buried in the plate or flush."""
    assert _sharp(_rounded(piece(H), H.edge_r)) == []


def test_the_walls_keep_the_rings_thickness_to_the_foot(part):
    for z in (H.ring_bottom + 1, (H.ring_bottom + H.bottom) / 2, H.bottom + H.land + 10):
        y = H.plate_t + 0.5  # every wall reaches this far out at every height
        cut = (part & Pos(-H.width / 4, y, z) * Box(H.width / 2, 0.2, 0.2)).bounding_box()
        assert cut.size.X == pytest.approx(H.wall_t, abs=0.02)


def test_the_plates_legs_keep_the_walls_full_width(part):
    """A leg as thin as an earlier draft's walls, 0.8 mm, let a 5 N shove move the foot 26 mm
    (computed)."""
    cut = (part & Pos(-H.width / 4, H.plate_t / 2, H.bottom + 10) * Box(H.width / 2, 1, 0.2)).bounding_box()
    assert cut.size.X == pytest.approx((H.width - H.u_w) / 2, abs=0.02)
    assert (H.width - H.u_w) / 2 > H.wall_t  # the U is narrower than the slot


def test_the_hook_stays_a_millimetre_off_the_wall_behind_the_board():
    assert H.behind <= H.clear_behind - 1
    with pytest.raises(ValueError):
        replace(H, hook_r=10.0)


def test_it_hangs_on_through_the_rimmed_holes_of_both_boards():
    assert H.goes_on() > 0.2  # 0.233 mm in the 6.32 mm holes (computed)
    assert H.goes_on(H.fit) > 0.15  # 0.176 even in a hole as small as the coupon peg that fitted


def test_a_hook_as_thick_as_the_peg_or_a_taller_plate_jams_in_the_rim():
    assert replace(H, hook_d=H.peg_d).goes_on(H.fit) < 0  # and 0.03 mm in a 6.32 hole: too close to count
    assert replace(H, above=8.0).goes_on() < 0


def test_pegs_are_one_hole_apart_and_widen_into_the_plate(part):
    tapered = H.peg_d - 2 * tan(radians(H.peg_taper))  # the lower peg, 1 mm out from its root
    for z, d, at_1mm in ((0, H.hook_d, H.hook_d), (-H.pitch, H.peg_d, tapered)):
        clear = (part & Pos(0, -1, z) * Box(20, 0.02, d + 1)).bounding_box()
        assert clear.size.X == pytest.approx(at_1mm, abs=0.01)
        at_plate = (part & Pos(0, -0.1, z) * Box(20, 0.02, d + 3)).bounding_box()
        assert d + 0.2 < at_plate.size.X < H.fit  # wider, and still under what fitted


def test_the_magnet_pocket_holds_a_10_by_3_disc_flush(part):
    disc = Pos(0, 1.5, -H.pitch / 2) * Rot(90, 0, 0) * Cylinder(5.0, 3.0)
    assert empty(part, disc)
    in_front = Pos(0, H.magnet_t + 0.9, -H.pitch / 2) * Rot(90, 0, 0) * Cylinder(5.0, 1.0)
    assert (part & in_front).volume == pytest.approx(in_front.volume, rel=1e-6)


def test_it_prints_on_its_side_on_a_face_big_enough_to_stick():
    p = printed()
    assert p.bounding_box().min.Z == pytest.approx(0, abs=TOL)
    on_bed = [f for f in p.faces() if abs(f.center().Z) < TOL and abs(f.normal_at().Z + 1) < TOL]
    assert sum(f.area for f in on_bed) > 800  # 2220 mm2: the ring, the wall, the plate and its leg


@pytest.mark.parametrize("changes", [{"slot_w": 20.0}, {"slot_r": 10.0}, {"corner_r": 15.0}, {"land": 50.0},
                                     {"bottom": -35.0}, {"peg_d": 6.4}, {"magnet_t": 4.0}])
def test_parts_must_fit(changes):
    with pytest.raises(ValueError):
        replace(H, **changes)


def test_the_pry_that_broke_the_old_holder_is_carried_by_the_peg_tip():
    st = study.study()
    result = solve("plier-holder", st, st.cases[0])  # 2 mm and coarser: Gmsh fails on a curved face
    assert result.reaction == pytest.approx([0, 0, study.PUSH], abs=1e-3)
    carried, pulling = result.rests[0]
    assert 1.5 * study.PUSH < carried < 3 * study.PUSH  # the lever: the lip is ~55 mm out, the peg 25 down
    assert pulling < 0.1 * carried
