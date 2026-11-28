from dataclasses import replace

import pytest
from build123d import Box, Pos, Rot

from geometry import TOL
from models.peg_coupon import COUPON as C
from models.peg_coupon import make


def across_peg(part, i: int):
    """A thin slice through peg i, halfway along it, turned so the peg lies along +X."""
    turned = Rot(0, 0, -i * 360 / len(C.widths)) * part
    return (turned & Pos(C.apothem + C.reach / 2, 0, 5) * Box(0.2, 10, 20)).bounding_box()


def test_one_valid_solid_lying_on_the_bed():
    part = make()
    assert len(part.solids()) == 1
    assert part.is_valid
    box = part.bounding_box()
    span = 2 * (C.apothem + C.reach)
    assert (box.size.X, box.size.Y) == pytest.approx((span, span), abs=TOL)
    assert (box.min.Z, box.max.Z) == pytest.approx((0, max(C.widths) * C.flat), abs=TOL)


def test_every_peg_is_as_wide_as_its_label_and_sits_on_the_bed():
    part = make()
    for i, width in enumerate(C.widths):
        box = across_peg(part, i)
        assert box.size.Y == pytest.approx(width, abs=TOL)
        assert (box.min.Z, box.max.Z) == pytest.approx((0, width * C.flat), abs=TOL)


def test_widths_must_bracket_the_nominal_hole():
    assert min(C.widths) < C.hole < max(C.widths)
    with pytest.raises(ValueError):
        replace(C, widths=(6.6, 6.8, 7.0))
