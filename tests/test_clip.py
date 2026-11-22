import pytest
from build123d import Box, Cylinder, Pos

from geometry import TOL, overlap
from models.clip import MARK_LEN, MARK_W, ClipParams, make


@pytest.mark.parametrize("cable_d", [5.6, 6.0, 6.4])
def test_one_valid_solid(cable_d):
    part = make(ClipParams(cable_d=cable_d, opening=cable_d - 1.4))
    assert len(part.solids()) == 1
    assert part.is_valid
    assert part.volume > 0


def test_bounding_box():
    p = ClipParams()
    box = make(p).bounding_box()
    assert box.min.Y == pytest.approx(0, abs=TOL), "back face sits on y = 0"
    assert box.min.Z == pytest.approx(0, abs=TOL), "rests on the bed"
    assert box.size.Z == pytest.approx(p.length, abs=TOL)
    assert box.size.X == pytest.approx(2 * p.outer_r, abs=TOL), "nothing wider than the ring"
    # The mouth removes the very front of the ring, so the part is a little shallower than it.
    assert p.centre_y < box.max.Y < 2 * p.outer_r


def test_back_is_a_full_width_flat_for_adhesive():
    p = ClipParams()
    part = make(p)
    back = part.faces().filter_by(lambda f: abs(f.center().Y) < TOL)
    assert len(back) == 1
    assert back[0].area == pytest.approx(p.back_w * p.length, abs=TOL)
    assert p.back_w == pytest.approx(2 * p.outer_r)


def test_a_flange_wider_than_the_ring_is_allowed():
    p = ClipParams(base_w=14.0)
    assert make(p).bounding_box().size.X == pytest.approx(14.0, abs=TOL)


def test_cable_fits_the_bore():
    p = ClipParams()
    cable = Pos(0, p.centre_y, p.length / 2) * Cylinder(p.cable_d / 2, p.length)
    assert overlap(make(p), cable) == pytest.approx(0, abs=TOL)


def test_mouth_is_narrower_than_the_cable():
    p = ClipParams()
    part = make(p)
    # A bar swept out through the front of the ring, where the cable has to pass.
    reach = 2 * p.outer_r

    def probe(width):
        return Pos(0, p.centre_y + reach / 2, p.length / 2) * Box(width, reach, p.length)

    assert overlap(part, probe(p.opening - 0.05)) == pytest.approx(0, abs=TOL), "mouth is open"
    assert overlap(part, probe(p.cable_d)) > 0.1, "cable has to spring the arms to get in"


def test_rejects_a_mouth_wider_than_the_cable():
    with pytest.raises(ValueError):
        ClipParams(cable_d=6.0, opening=6.0)


def test_marks_notch_the_back_and_nothing_else():
    p = ClipParams(marks=3)
    part = make(p)
    assert len(part.solids()) == 1
    assert part.is_valid
    back = sum(f.area for f in part.faces() if abs(f.center().Y) < TOL)
    assert back == pytest.approx(p.back_w * p.length - 3 * MARK_W * MARK_LEN, abs=TOL)
    cable = Pos(0, p.centre_y, p.length / 2) * Cylinder(p.cable_d / 2, p.length)
    assert overlap(part, cable) == pytest.approx(0, abs=TOL)


def test_rejects_more_marks_than_fit_across_the_back():
    with pytest.raises(ValueError):
        ClipParams(marks=4)
