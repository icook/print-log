from dataclasses import replace
from math import radians, sin, sqrt

import numpy as np
import pytest
from build123d import Box, Cylinder, Pos, Rot, Vector

from fea import solve
from geometry import TOL
from models.plier_holder2 import HOLDER as H
from models.plier_holder2 import _haunch, _plate, _ring, _rounded, _sharp, _wall, coupon, make, printed, printed_coupon
from studies import plier_holder2 as study


@pytest.fixture(scope="module")
def part():
    return make()


def empty(part, box) -> bool:
    return (part & box).volume == pytest.approx(0, abs=1e-6)


def test_one_valid_solid_of_the_stated_size(part):
    assert len(part.solids()) == 1
    assert part.is_valid
    box = part.bounding_box()
    reach = H.inside(H.shelf) + H.front_t
    assert (box.min.X, box.max.X) == pytest.approx((-H.width / 2, H.width / 2), abs=TOL)
    assert reach - 1 < box.max.Y <= reach + TOL  # the ring's top front edge is rounded
    assert box.min.Y == pytest.approx(-H.behind, abs=0.01)
    assert box.max.Z == pytest.approx(H.hook_r + H.hook_d / 2, abs=TOL)
    assert box.min.Z == pytest.approx(H.bottom, abs=0.01)


def test_the_coupon_is_the_plates_top_with_both_pegs():
    c = coupon()
    assert len(c.solids()) == 1 and c.is_valid
    box = c.bounding_box()
    assert box.max.Y == pytest.approx(H.plate_t, abs=TOL)
    assert box.min.Z == pytest.approx(H.u_top, abs=0.01)
    assert printed_coupon().bounding_box().min.Z == pytest.approx(0, abs=TOL)


def test_the_slot_is_clear_through_the_ring_in_front_of_the_haunch(part):
    """A gauge 0.2 mm inside the slot, as wide as the slot, drops through the ring between the
    haunch and the front's corner cuts."""
    back, front = H.haunch_reach + 0.2, H.inside(H.ring_bottom) - H.slot_k - 0.2
    assert front - back > 15  # 15.65 mm at the ring's bottom, where the leaning front is nearest
    gauge = Box(H.slot_w - 0.4, front - back, H.ring + 20)
    assert empty(part, Pos(0, (back + front) / 2, (H.shelf + H.ring_bottom) / 2) * gauge)


def test_the_haunch_closes_only_the_corner_away_from_the_bed(part):
    probe = Box(1, 1, 1)
    z = (H.shelf + H.ring_bottom) / 2
    assert not empty(part, Pos(H.slot_w / 2 - 1, H.haunch_reach - 3, z) * probe)
    assert empty(part, Pos(-H.slot_w / 2 + 1, H.plate_t + 2.5, z) * probe)
    assert empty(part, Pos(H.slot_w / 2 - 1, H.haunch_reach - 3, H.ring_bottom - 1) * probe)  # and only in the ring


def test_the_front_is_open_below_the_ring(part):
    """Below the ring nothing crosses the slot, so a handle can come out forwards."""
    tall = H.ring_bottom - 0.5 - H.bottom
    gauge = Box(H.slot_w - 0.4, 200, tall)
    assert empty(part, Pos(0, H.plate_t + 0.2 + 100, H.bottom + tall / 2) * gauge)
    ring = Box(H.slot_w - 0.4 - 2 * H.slot_k, 2, 1)  # and the ring is closed at its front
    assert not empty(part, Pos(0, H.inside(H.shelf - 1) + 1.2, H.shelf - 1) * ring)


def test_one_wall_and_one_leg_on_the_bed_side(part):
    z = (H.ring_bottom + H.bottom) / 2
    slab = Box(60, 0.2, 0.2)
    wall = (part & Pos(0, H.plate_t + 0.5, z) * slab).bounding_box()
    assert (wall.min.X, wall.max.X) == pytest.approx((-H.width / 2, -H.width / 2 + H.wall_t), abs=0.02)
    leg = (part & Pos(0, H.plate_t / 2, H.bottom + 10) * slab).bounding_box()
    assert (leg.min.X, leg.max.X) == pytest.approx((-H.width / 2, -H.width / 2 + H.leg_w), abs=0.02)


@pytest.mark.parametrize("piece", [_plate, _ring, _haunch, _wall])
def test_every_edge_is_rounded(piece):
    """Each piece is rounded whole; the joints between them are buried in the plate or flush."""
    assert _sharp(_rounded(piece(H), H.edge_r)) == []


def test_the_hook_and_snap_stay_a_millimetre_off_the_wall_behind_the_board():
    assert H.behind <= H.clear_behind - 1
    assert H.tip_a <= H.clear_behind - 1
    with pytest.raises(ValueError):
        replace(H, hook_r=10.0)


def test_it_hangs_on_through_the_rimmed_holes_of_both_boards():
    """Room for the hook on the way on, and how far a prong bends on that path (computed)."""
    for hole, room, bend in ((H.hole, 0.307, 0.674), (6.48, 0.360, 0.568), (H.fit, 0.267, 0.869)):
        got = H.hang(hole)
        assert got == pytest.approx((room, bend), abs=0.01)
        assert got[1] < H.snap_slot / 2 - 0.5  # the prongs do not meet across their slot


def test_a_taller_plate_leaves_the_hook_less_room_then_jams_in_the_rim():
    assert replace(H, above=8.0).hang()[0] == pytest.approx(0.153, abs=0.01)
    assert replace(H, above=10.0).hang()[0] < 0


def test_the_prongs_sit_in_the_middle_of_their_hole_when_the_hook_hangs_on_its_own():
    assert H.snap_z == pytest.approx(-H.pitch + (H.hole - H.hook_d) / 2)


def test_the_rims_back_edge_sits_on_the_barbs_ramp_in_both_boards():
    assert 0 < H.catch_a < H.depth < H.crest_a
    for hole, seated, squeeze in ((H.hole, 0.10, 0.34), (6.48, 0.02, 0.26)):
        assert H.seated(hole) == pytest.approx(seated, abs=0.001)  # still squeezed when home: no play
        assert H.squeeze(hole) == pytest.approx(squeeze, abs=0.001)
        assert H.seated(hole) < H.barb  # and not past the top of the ramp
    assert H.seated(H.hole) - H.barb < -0.25  # a rim 0.25 mm deeper than measured still lands on the ramp


def test_the_prongs_are_as_wide_as_the_peg_that_fitted_and_barbed_behind_the_rim(part):
    slab = lambda a, size: Pos(0, -a, H.snap_z) * Box(size, 0.02, size)  # noqa: E731
    plain = (part & slab(1.0, 12)).bounding_box()
    chord = 2 * sqrt((H.prong_d / 2) ** 2 - (H.snap_slot / 2) ** 2)  # the slot takes out the widest part
    assert (plain.size.X, plain.size.Z) == pytest.approx((chord, H.prong_d), abs=0.01)
    barbed = (part & slab(H.crest_a + H.crest / 2, 12)).bounding_box()
    assert barbed.size.Z == pytest.approx(H.prong_d + 2 * H.barb, abs=0.01)
    assert barbed.size.X < H.prong_d  # the barbs stand up and down only: the same circle, moved out
    tip = (part & slab(H.tip_a - 0.05, 12)).bounding_box()
    assert tip.size.Z < 2 * H.nose + 0.1


def test_the_prongs_are_free_to_bend(part):
    """The slot between them runs from their tips to the pocket's floor, and the pocket is clear round them."""
    long = H.tip_a + H.pocket_depth - H.snap_r - 0.1
    slot = Box(H.prong_d + 0.5, long, H.snap_slot - 0.1)
    assert empty(part, Pos(0, long / 2 - H.tip_a, H.snap_z) * slot)
    deep = H.pocket_depth - H.snap_r - 0.1
    round_them = Cylinder(H.pocket_d / 2 - 0.1, deep) - Cylinder(H.prong_d / 2 + 0.1, deep)
    assert empty(part, Pos(0, deep / 2, H.snap_z) * Rot(90, 0, 0) * round_them)
    floor = Pos(0, H.pocket_depth + 0.75, H.snap_z) * Rot(90, 0, 0) * Cylinder(H.pocket_d / 2, 1.4)
    assert (part & floor).volume == pytest.approx(floor.volume, rel=1e-6)  # 1.5 mm of plate in front of it


def test_the_magnet_pocket_holds_a_10_by_3_disc_flush(part):
    disc = Pos(0, 1.5, -H.pitch / 2) * Rot(90, 0, 0) * Cylinder(5.0, 3.0)
    assert empty(part, disc)
    in_front = Pos(0, H.magnet_t + 0.9, -H.pitch / 2) * Rot(90, 0, 0) * Cylinder(5.0, 1.0)
    assert (part & in_front).volume == pytest.approx(in_front.volume, rel=1e-6)


def test_it_prints_on_its_side_on_a_face_big_enough_to_stick():
    p = printed()
    assert p.bounding_box().min.Z == pytest.approx(0, abs=TOL)
    on_bed = [f for f in p.faces() if abs(f.center().Z) < TOL and abs(f.normal_at().Z + 1) < TOL]
    assert sum(f.area for f in on_bed) > 800


def overhangs(h):
    """Faces of the sharp-edged holder that lean out more than `overhang` from upright as it
    prints, leaving out the bed and the two pegs: (face, lowest corner, highest corner)."""
    limit = -sin(radians(h.overhang)) - 1e-3
    up = np.array(h.up)
    found = []
    for face in make(h, rounded=False).faces():
        points, triangles = face.tessellate(0.02, 0.2)
        v = np.array([(p.X, p.Y, p.Z) for p in points])
        steep = []
        for t in triangles:
            centre = v[list(t)].mean(axis=0)
            n = face.normal_at(Vector(*centre))
            if np.array([n.X, n.Y, n.Z]) @ up > limit:
                continue
            on_bed = abs(centre[0] + h.width / 2) < 1e-3
            in_pocket = centre[1] < h.pocket_depth + 0.1 and np.hypot(centre[0], centre[2] - h.snap_z) < h.prong_d / 2 + 0.6
            if not (on_bed or centre[1] < 1e-6 or in_pocket):
                steep.append(v[list(t)])
        if steep:
            steep = np.concatenate(steep)
            found.append((face, steep.min(axis=0), steep.max(axis=0)))
    return found


def test_in_front_of_the_board_only_one_bridge_prints_over_air():
    """Everything but the hook and the prongs: no face leans out past `overhang` except the
    underside of the ring's upper side wall, a flat bridge from the haunch to the front's corner cut."""
    found = overhangs(H)
    assert len(found) == 1
    face, low, high = found[0]
    n = face.normal_at()
    assert (n.X, n.Y, n.Z) == pytest.approx((-1, 0, 0), abs=1e-6)
    assert (low[0], high[0]) == pytest.approx((H.slot_w / 2, H.slot_w / 2), abs=1e-6)
    assert (low[2], high[2]) == pytest.approx((H.ring_bottom, H.shelf), abs=1e-6)
    assert low[1] == pytest.approx(H.haunch_reach, abs=0.01)  # it starts on the haunch
    assert high[1] == pytest.approx(H.inside(H.shelf) - H.slot_k, abs=0.01)  # and lands on the front
    assert high[1] - low[1] == pytest.approx(H.span(H.shelf), abs=0.01)
    assert H.span(H.shelf) <= H.bridge  # 24.45 mm


@pytest.mark.parametrize("changes", [{"slot_w": 20.0}, {"slot_k": 10.0}, {"corner_r": 14.0}, {"bridge": 20.0},
                                     {"bottom": -35.0}, {"prong_d": 6.4}, {"prong_t": 2.5}, {"pocket_depth": 4.0},
                                     {"magnet_t": 4.0}, {"barb": 1.5}])
def test_parts_must_fit(changes):
    with pytest.raises(ValueError):
        replace(H, **changes)


def test_a_prong_is_a_spring_stiff_enough_to_hold_and_soft_enough_to_pass():
    """One prong pushed in at its barb (computed; the modulus is assumed, the strain is not)."""
    st = study.snap_study()
    result = solve("plier-holder-2-snap", st, st.cases[0])
    barb = study.barb_top(H)(result.points.T)
    moved = -result.moved[barb, 2].mean()  # mm for SQUEEZE newtons
    stiffness = study.SQUEEZE / moved
    assert stiffness == pytest.approx(15.8, rel=0.1)  # N per mm, in PETG
    pulled, _ = result.worst(st.watch[0][1])
    strain = pulled / st.material.modulus / moved  # at the root, per mm the barb moves
    assert strain == pytest.approx(0.067, rel=0.1)
    assert strain * H.squeeze(H.hole) < 0.025  # 2.3 % as the barb passes the smaller hole
    assert strain * H.seated(H.hole) < 0.008  # 0.7 % held, home


def test_the_pry_is_carried_by_the_hook_and_the_plate_under_the_snap():
    st = study.study()
    result = solve("plier-holder-2", st, st.cases[0])
    assert result.reaction == pytest.approx([0, 0, study.PUSH], abs=1e-3)
    carried, pulling = result.rests[0]
    assert carried > 0
