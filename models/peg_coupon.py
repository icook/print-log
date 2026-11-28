"""Peg coupon: a hub with pegs of stepped widths, to find the peg that fits the pegboard's holes.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. The hole size it is built round is the nominal 6.35 mm of
a quarter-inch pegboard and has not been measured on the board. Finding the real fit is the
coupon's job: push each peg into a hole and note the widest one that goes in by hand, and whether
it wobbles.

A peg here is a round bar with a flat on its top and bottom. Its width, the number engraved beside
it, is the diameter of the round part, which is what meets the hole. The flats are there because
the mounts print on their side, pegs lying on the bed, so that the layers run along each peg and
on into the part. A peg lying down cannot print round: the flat underneath is what it sits on.
The pegs on a real mount will have this same section, so the fit found here carries over.

Straight pegs only. A peg that hooks behind the sheet depends on the sheet's thickness, which is
not known yet.

Print orientation: as modelled, flat on the bed, engraved side up. No supports.
"""

from dataclasses import dataclass

from build123d import Axis, Circle, Mode, Part, Plane, Pos, Rectangle, RegularPolygon, Rot, Text
from build123d import chamfer, extrude


@dataclass(frozen=True)
class Coupon:
    widths: tuple[float, ...] = (5.6, 5.8, 6.0, 6.2, 6.4, 6.6, 6.8, 7.0)
    hole: float = 6.35  # nominal hole in the board; NOT MEASURED
    flat: float = 0.75  # a peg's height as a share of its width: the round sides start at 49 degrees
    reach: float = 12.0  # how far a peg stands out from the hub
    lead: float = 0.6  # chamfer round a peg's tip, so it finds the hole
    apothem: float = 14.0  # hub centre to the face a peg stands on
    hub_h: float = 5.0
    text: float = 4.0  # height of the engraved numbers
    engrave: float = 0.6

    def __post_init__(self) -> None:
        if not min(self.widths) < self.hole < max(self.widths):
            raise ValueError("the widths should straddle the nominal hole, or the coupon cannot bracket it")
        if max(self.widths) * self.flat > self.hub_h + 1:
            raise ValueError("the widest peg stands well above the hub; raise hub_h")


COUPON = Coupon()


def peg_section(width: float, c: Coupon = COUPON):
    """Across a peg: a circle of the stated width with a flat top and bottom."""
    return Circle(width / 2) & Rectangle(width, width * c.flat)


def peg(width: float, c: Coupon = COUPON) -> Part:
    """One peg along +X from the hub's face at x = apothem, sitting on z = 0."""
    sunk = 1.0  # into the hub, so the two join as one solid
    bar = extrude(peg_section(width, c), c.reach + sunk)
    bar = chamfer(bar.edges().group_by(Axis.Z)[-1], c.lead)
    lying = Plane(origin=(c.apothem - sunk, 0, width * c.flat / 2), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return lying * bar


def make(c: Coupon = COUPON) -> Part:
    sides = len(c.widths)
    turn = 360 / sides
    part = extrude(Rot(0, 0, turn / 2) * RegularPolygon(c.apothem, sides, major_radius=False), c.hub_h)
    for i, width in enumerate(c.widths):
        part += Rot(0, 0, i * turn) * peg(width, c)
    for i, width in enumerate(c.widths):
        label = Text(f"{width:.1f}", font_size=c.text)
        at = Rot(0, 0, i * turn) * Pos(c.apothem - c.text / 2 - 1.5, 0, c.hub_h) * Rot(0, 0, -90)
        part -= extrude(at * label, -c.engrave, mode=Mode.PRIVATE)
    return part
