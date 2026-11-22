from math import pi

import pytest
from build123d import Bezier, Line

from geometry import TOL
from models.relief import Seat, dome, rope


def test_dome_is_half_an_ellipsoid_flat_on_the_wall():
    part = dome(5.0, 3.0)
    box = part.bounding_box()
    assert part.is_valid
    assert part.volume == pytest.approx(2 / 3 * pi * 5.0**2 * 3.0, rel=1e-4)
    assert (box.min.Z, box.max.Z) == pytest.approx((0, 3.0), abs=TOL)
    assert (box.min.X, box.max.X) == pytest.approx((-5.0, 5.0), abs=TOL)


def test_rope_follows_a_cornered_path_as_one_solid_with_a_flat_back():
    path = [Line((0, 0), (10, 0)), Bezier((10, 0), (8, 12), (22, 12), (20, 0))]
    part = rope(path, 4.0, 3.0)
    box = part.bounding_box()
    assert len(part.solids()) == 1
    assert part.is_valid
    assert (box.min.Z, box.max.Z) == pytest.approx((0, 3.0), abs=TOL)
    assert box.min.X == pytest.approx(-2.0, abs=TOL), "the end is rounded, half a width past the path"


def test_rope_rejects_a_bend_tighter_than_half_its_width():
    with pytest.raises(ValueError):
        rope([Bezier((10, 0), (9, 8), (16, 8), (15, 0))], 4.0, 3.0)


def test_seat_rejects_a_scoop_that_needs_supports():
    Seat(sink=0.9)
    with pytest.raises(ValueError):
        Seat(sink=1.0)
    with pytest.raises(ValueError):
        Seat(sink=-0.1)
