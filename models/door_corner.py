"""Door corner: carries the cable round the upper outside corner of a door casing.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nothing here has been printed or tried on the cable.

The casing has a square corner block that stands further off the wall than this part is tall.
The cable cannot follow the block's corner, because Cat6 wants a bend no tighter than four cable
diameters, so it has to swing out round it. This part fills the space between the block and the
cable: it is stuck to the wall, fits against the block's two faces, and its rounded edge is what
the cable bends around. The grooves in its top echo the rings turned into the block.

How it holds the cable, with nothing that flexes:
    cove and lip   as in bend.py. The cable pushes toward the inside of the bend and seats itself
                   under the lip.
    keeper         a short wall on the outside of the cable at the middle of the arc, as high as
                   the cable's axis. Lip tip to keeper is narrower than the cable, so the cable's
                   jacket has to give a little to pass. That is the click.

The cove's size and height off the wall are the baseline clip's (see BASELINE), so a cable held by
baseline clips on either side arrives at the right height.

Coordinates (millimetres):
    z = 0   the flat back, the face that is printed on and taped to the wall
    The block's corner is the z axis and the block fills x > 0, y < 0: this is the door's upper
    left corner, seen from the room. The bend axis is inside the block, at (inset, -inset).
    The part is its own mirror image across the diagonal, so the same print turned a quarter
    turn fits the upper right corner.

Print orientation: on its back, z up. The lip is the only overhang and stops at 45 degrees, so
it needs no supports.
"""

from dataclasses import dataclass, field
from math import cos, degrees, hypot, radians, sin, sqrt

from build123d import Circle, Part, Pos, Rectangle, Rot, Sketch, extrude

from .bend import FAR, MIN, BendParams, swept, void

# Measured from the published clip that was printed as the baseline and found to fit the cable:
# a 6.05 mm bore on a 1.5 mm plate. Published as 6 mm, so the clearance is what is left over.
BASELINE = BendParams(clearance=0.025, base_t=1.5)

MAX_SQUEEZE = 0.8  # most the cable's jacket can be asked to give on the way past the keeper


@dataclass(frozen=True)
class DoorCornerParams:
    bend: BendParams = field(default_factory=lambda: BASELINE)
    apex_t: float = 6.0  # material on the diagonal, between the part's inner corner and the cable
    gap: float = 0.5  # clearance to the block's two faces, for paint and caulk
    relief: float = 1.0  # cut-back at the block's corner
    keeper_len: float = 5.0  # along the cable; longer is harder to press the cable past
    keeper_t: float = 1.6
    keeper_wrap: float = 0.0  # degrees the keeper rises above the cable's axis; over 0 overhangs
    rings: int = 2  # grooves in the top
    ring_pitch: float = 3.6
    ring_w: float = 2.0
    ring_depth: float = 0.8

    def __post_init__(self) -> None:
        b = self.bend
        if self.inset <= 0:
            raise ValueError("apex_t this large puts the bend axis outside the block")
        if self.apex_t - self.relief < 2.0:
            raise ValueError("relief leaves under 2 mm of the part at the block's corner")
        if not 0 <= self.keeper_wrap <= 45:
            raise ValueError("keeper_wrap over 45 degrees needs supports")
        if not b.cable_d - MAX_SQUEEZE <= self.mouth < b.cable_d:
            raise ValueError("the mouth has to be narrower than the cable, by no more than MAX_SQUEEZE")
        if self.rings and self.ring_pitch - self.ring_w / 2 < b.tip_r - b.bend_r + 0.8:
            raise ValueError("the first groove would cut into the lip")
        if self.rings and self.ring_pitch < self.ring_w + 0.8:
            raise ValueError("grooves this close leave under 0.8 mm between them")

    @property
    def inset(self) -> float:
        """How far inside the block's corner the bend axis sits, along each face."""
        return (self.bend.bend_r - self.apex_t) / sqrt(2) - self.gap

    @property
    def r_out(self) -> float:
        """Outer radius of the back: as far as the cable hides it."""
        return self.bend.centre_r + self.bend.bore_r

    @property
    def run_offset(self) -> float:
        """Distance of the cable's axis from each face of the block where it leaves the part."""
        return self.bend.centre_r - self.inset

    @property
    def mouth(self) -> float:
        """Lip tip to keeper tip: the gap the cable is pressed through."""
        b, wrap = self.bend, radians(self.keeper_wrap)
        lip = (b.tip_r, b.centre_h + b.bore_r * sin(radians(b.lip_wrap)))
        keeper = (b.centre_r + b.bore_r * cos(wrap), b.centre_h + b.bore_r * sin(wrap))
        return hypot(keeper[0] - lip[0], keeper[1] - lip[1])


def _rings(p: DoorCornerParams) -> Sketch:
    """Round-bottomed grooves in the top, drawn as (r, h), counted inward from the lip."""
    rho = (p.ring_w**2 / 4 + p.ring_depth**2) / (2 * p.ring_depth)  # radius giving ring_w at the top
    grooves = Sketch()
    for i in range(1, p.rings + 1):
        grooves += Pos(p.bend.tip_r - i * p.ring_pitch, p.bend.top_h + rho - p.ring_depth) * Circle(rho)
    return grooves


def _keeper(p: DoorCornerParams) -> Part:
    """The wall outside the cable, centred on the diagonal, about the bend axis."""
    b = p.bend
    top = b.centre_h + b.bore_r * sin(radians(p.keeper_wrap))
    section = Pos(b.centre_r, 0) * Rectangle(b.bore_r + p.keeper_t, top, align=MIN)
    section -= Pos(b.centre_r, b.centre_h) * Circle(b.bore_r)
    arc = degrees(p.keeper_len / p.r_out)
    return Rot(0, 0, 135 - arc / 2) * swept(section, arc)


def make(p: DoorCornerParams = DoorCornerParams()) -> Part:
    b = p.bend
    section = Rectangle(p.r_out, b.top_h, align=MIN) - void(b, p.r_out) - _rings(p)
    quarter = Rot(0, 0, 90) * swept(section, 90) + _keeper(p)
    part = Pos(p.inset, -p.inset, 0) * quarter
    # The block, grown by the gap, and a rounder cut at its corner.
    block = Pos(-p.gap, p.gap) * Rot(0, 0, -90) * Rectangle(FAR, FAR, align=MIN)
    block += Pos(-p.gap, p.gap) * Circle(p.relief)
    return part - extrude(block, b.top_h)
