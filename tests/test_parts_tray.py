from dataclasses import replace
from math import cos, radians, sin

import pytest
from build123d import Align, Box, Cylinder, Pos, RegularPolygon, Vector, extrude

from geometry import TOL, overhangs, overlap, seats
from models.parts_tray import DEFAULT, Tray, face_plane, label, make, printed, top_at_back
from models.pegblock import RACK

P, R = DEFAULT, RACK
MIN = Align.MIN
SLOTS = {"micro": (P.micro_card, P.micro_slot, P.micro_depth, 4), "usb": (P.usb_card, P.usb_slot, P.usb_depth, 3),
         "sd": (P.sd_card, P.sd_slot, P.sd_depth, 2)}


@pytest.fixture(scope="module")
def tray():
    return make()


@pytest.fixture(scope="module")
def sharp():
    return make(rounded=False)


def stand_in(kind, extra=0.0):
    """A card or plug as a box in its pocket's frame: width x thickness (+extra) x (depth + 10 above the face)."""
    card, _, depth, _ = SLOTS[kind]
    return Pos(0, 0, -depth) * Box(card[0], card[1] + extra, depth + 10, align=(Align.CENTER, Align.CENTER, MIN))


def test_one_valid_solid_with_the_expected_box(tray):
    assert len(tray.solids()) == 1 and tray.is_valid
    b = tray.bounding_box()
    # 66.8 wide (3 pads + 1 mm each side), from the posts' face to 38.5 mm in front of the wall, bed to the wall-end top
    assert (b.max.X - b.min.X, b.min.Y, b.max.Y - b.min.Y) == pytest.approx((66.8, 15.7, 41.07), abs=0.05)
    assert (b.min.Z, b.max.Z) == pytest.approx((-22.0, 0.70), abs=0.05)
    assert printed().bounding_box().min.Z == pytest.approx(0, abs=TOL)


def test_seats_on_three_posts(tray):
    assert seats(tray, P.pegs, R)


def test_prints_without_support(sharp):
    assert overhangs(sharp, R) == []


def test_top_face_tilts_as_asked(sharp):
    t = radians(P.tilt)
    expect = Vector(0, sin(t), cos(t))
    top = max((f for f in sharp.faces() if f.normal_at().dot(expect) > 0.999), key=lambda f: f.area)
    assert top.area > 1500
    assert top.normal_at().dot(expect) == pytest.approx(1.0, abs=1e-6)
    assert top.center().Z > R.bottom + P.front_h  # lies above the front edge's height
    assert top_at_back(P) - (R.bottom + P.front_h) == pytest.approx(P.depth_y() * (sin(t) / cos(t)), abs=1e-9)
    assert sharp.bounding_box().max.Z == pytest.approx(top_at_back(P), abs=1e-6)


@pytest.mark.parametrize("kind", SLOTS)
def test_a_card_fits_its_slots_and_one_thicker_does_not(sharp, kind):
    _, _, _, count = SLOTS[kind]
    pockets = [k for k in P.pockets() if k.kind == kind]
    assert len(pockets) == count
    for k in pockets:
        frame = face_plane(P, k.x, k.s, R)
        assert overlap(sharp, frame * stand_in(kind)) < TOL
        assert overlap(sharp, frame * stand_in(kind, 0.6)) > 1.0


def test_a_7_mm_hex_and_an_m6_thread_sit_in_each_nozzle_pocket(sharp):
    nozzles = [k for k in P.pockets() if k.kind == "nozzle"]
    assert len(nozzles) == 4
    for k in nozzles:
        frame = face_plane(P, k.x, k.s, R)
        hexa = Pos(0, 0, -P.hex_depth) * extrude(RegularPolygon(radius=7 / 3 ** 0.5, side_count=6), amount=10)
        thread = Pos(0, 0, -P.hex_depth - P.bore_depth) * Cylinder(3.0, P.bore_depth, align=(Align.CENTER, Align.CENTER, MIN))
        assert overlap(sharp, frame * hexa) < TOL and overlap(sharp, frame * thread) < TOL
        wide = Pos(0, 0, -P.hex_depth) * extrude(RegularPolygon(radius=7.8 / 3 ** 0.5, side_count=6), amount=10)
        assert overlap(sharp, frame * wide) > 1.0  # a 7.8 mm hex does not


def test_solid_under_every_pocket_floor(sharp):
    for k in P.pockets():
        frame = face_plane(P, k.x, k.s, R)
        probe = Pos(0, 0, -k.depth - 1.0) * Box(k.w - 1, k.t - 0.4, 2.0)  # 1 mm of solid, right under the floor
        assert overlap(sharp, frame * probe) == pytest.approx(probe.volume, abs=TOL)
    assert P.floor_clearance() >= P.floor_t
    # and straight down to the bed from the lowest floor point
    k = min(P.pockets(), key=lambda k: P.front_h + (k.s - k.t / 2) * sin(radians(P.tilt)) - k.depth * cos(radians(P.tilt)))
    frame = face_plane(P, k.x, k.s - k.t / 2, R)
    low = frame.origin + Vector(0, -k.depth * sin(radians(P.tilt)), -k.depth * cos(radians(P.tilt)))
    drop = Pos(low.X, low.Y, (low.Z + R.bottom) / 2) * Box(1, 1, low.Z - R.bottom - 0.2)
    assert overlap(sharp, drop) == pytest.approx(drop.volume, abs=TOL)


def test_pockets_stay_in_front_of_the_wall_and_apart(sharp):
    wall_y = R.face + R.stand
    for k in P.pockets():
        sn = sin(radians(P.tilt))
        back = P.depth_y() - ((k.s + k.t / 2) * cos(radians(P.tilt)) + k.depth * sn)
        assert back >= P.back_t - 1e-9 and wall_y + back > wall_y + 1.9
    rows = {}
    for k in P.pockets():
        rows.setdefault(k.kind, []).append(k)
    assert [len(v) for v in rows.values()] == [4, 4, 3, 2]
    firsts = [v[0].s for v in rows.values()]
    assert firsts == sorted(firsts)  # nozzles at the front, SD at the back


def test_raised_labels_are_4_mm_tall_and_add_plausible_plastic():
    one = label(P, "0.4")
    b = one.bounding_box()
    assert b.size.Y >= 4.0 and b.max.Z == pytest.approx(P.text_raise, abs=1e-6)
    with_text, without = make(rounded=False), make(replace(P, labels=False), rounded=False)
    gain = with_text.volume - without.volume
    assert 8 < gain < 80  # four 3-glyph labels, 0.6 mm proud: tens of mm3
    assert with_text.bounding_box().max.Y == pytest.approx(without.bounding_box().max.Y, abs=1e-6)


@pytest.mark.parametrize("bad", [{"tilt": 30.0}, {"tilt": 10.0}, {"front_h": 5.0}, {"front_h": 8.0},
                                 {"usb_slot": (12.0, 5.0)}, {"gap": 1.5}, {"nozzles": ()}, {"bore_d": 8.0}])
def test_nonsense_parameters_are_refused(bad):
    with pytest.raises(ValueError):
        Tray(**bad)
