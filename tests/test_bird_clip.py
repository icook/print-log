import pytest
from build123d import Box, Cylinder, Pos

from geometry import TOL, overlap
from models import clip
from models.bird_clip import OUTLINE, BirdParams, make


def test_one_valid_solid():
    part = make()
    assert len(part.solids()) == 1
    assert part.is_valid


def test_bird_adds_to_the_clip_without_touching_the_cable_path():
    p = BirdParams()
    c = p.clip
    part = make(p)
    assert part.volume > clip.make(c).volume + 100

    cable = Pos(0, c.centre_y, c.length / 2) * Cylinder(c.cable_d / 2, c.length)
    assert overlap(part, cable) == pytest.approx(0, abs=TOL)
    reach = 2 * c.outer_r
    mouth = Pos(0, c.centre_y + reach / 2, c.length / 2) * Box(c.opening - 0.05, reach, c.length)
    assert overlap(part, mouth) == pytest.approx(0, abs=TOL)


def test_bird_stands_on_the_bed_against_the_wall_and_above_the_cable():
    p = BirdParams()
    box = make(p).bounding_box()
    assert box.min.Z == pytest.approx(0, abs=TOL)
    assert box.min.Y == pytest.approx(0, abs=TOL)
    assert box.max.X > p.clip.outer_r + 8, "the bird shows above the cable"
    assert box.max.Y == pytest.approx(clip.make(p.clip).bounding_box().max.Y, abs=TOL), (
        "the bird stays behind the front of the clip"
    )


def test_back_stays_flat_and_gains_adhesive_area():
    p = BirdParams()
    back = sum(f.area for f in make(p).faces() if abs(f.center().Y) < TOL)
    assert back > p.clip.back_w * p.clip.length + 100


def test_outline_prints_without_supports():
    """Printed tail down, +u is up. See the print orientation note in the model's docstring."""
    tip = max(range(len(OUTLINE)), key=lambda i: OUTLINE[i][0])
    upper = OUTLINE[: tip + 1]
    lower = OUTLINE[tip:][::-1]  # tail to beak, like the upper edge
    assert OUTLINE[0][0] == 0 and OUTLINE[-1] == (0.0, 0.0), "the tail end sits flat on the bed"
    for (u0, v0), (u1, v1) in zip(upper, upper[1:]):
        assert u1 > u0
        assert (v1 - v0) / (u1 - u0) <= 1.0, f"upper edge overhangs past 45 degrees at u={u0}"
    for (u0, v0), (u1, v1) in zip(lower, lower[1:]):
        assert u1 >= u0
        assert v1 >= v0, f"lower edge overhangs at u={u0}"
