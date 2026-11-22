"""Outside corner: carries the cable round a corner that sticks out.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nothing here has been printed or tried on the cable.

One shape, used two ways:
    door corner   The corner block at the top of a door casing. The part is stuck to the wall by
                  its back and fits against the block's two faces. make()
    wall corner   A wall corner that sticks out into the room. The same shape turned so that its
                  back is its underside; it is stuck to the two walls by the faces that would
                  fit against the block. wall_corner()
Below, "the block" is whichever of the two the cable goes round.

The cable cannot follow the corner, because Cat6 wants a bend no tighter than four cable
diameters, so it has to swing out round it. This part shapes that whole swing, so the cable
starts and ends as close to the block as it runs on either side.

The cable's path is three arcs of the same radius, each tangent to the next:
    ramp       leaves the block's face, curving away from it
    main arc   rounds the corner, about an axis inside the block
    ramp       comes back to the block's other face

How it holds the cable, with nothing that flexes. A bent cable pushes toward the inside of its
bend, and the inside changes sides along this path, so the holding feature does too:
    main arc   a solid lobe between block and cable, with a cove and a lip as in bend.py.
    clasp      the last stretch of each ramp: a fence with the same cove and lip, but outside
               the cable, where the ramp's bend pushes it.
    ramp fill  between a clasp and the main arc: a wedge that fills the space between block and
               cable. It holds nothing; it is there so no gap shows.
The lips face opposite ways, so the cable's own spring keeps it under all three.

Fitting the cable: seat it behind both clasps, where there is room to pass their lips on the
block side, then stretch the loop over the lobe and let it drop under the lip.

Two sockets in the top of the lobe, one beside each face of the block, take an adornment: see
mount.py.

Coordinates (millimetres):
    z = 0   the flat face the part is printed on: the back (door) or the underside (wall)
    The block's corner is the z axis and the block fills x > 0, y < 0. For a door this is the
    upper left corner, seen from the room. The main arc's axis is inside the block, at
    (inset, -inset). The part is its own mirror image across the diagonal, so the same print
    turned a quarter turn fits the upper right corner.

Print orientation: on the z = 0 face, z up. The lips are the only overhangs and stop at 45
degrees, so it needs no supports.
"""

from dataclasses import dataclass, field
from math import atan2, cos, degrees, radians, sqrt

from build123d import Circle, Location, Part, Plane, Pos, Rectangle, Rot, Sketch, extrude

from .bend import FAR, MIN, BendParams, swept, void
from .mount import MOUNT, socket

DIAGONAL = Plane(origin=(0, 0, 0), z_dir=(1, 1, 0))  # mirror plane through the block's corner


@dataclass(frozen=True)
class OutsideCornerParams:
    """The defaults are the door corner. WALL_CORNER, below, is the wall corner."""

    bend: BendParams = field(default_factory=BendParams)
    apex_t: float = 1.8  # material at the block's corner, on the diagonal; sets how far out the cable swings
    gap: float = 0.5  # clearance to the block's two faces, for paint and caulk; 0 if taped to them
    relief: float = 0.0  # cut-back at the block's corner, for a wall's corner bead
    run_gap: float = 1.2  # between the block's face and the cable where the cable enters and leaves
    clasp_len: float = 8.0  # length of each clasp, along the cable
    rings: int = 1  # grooves in the top of the lobe, echoing the rings turned into a casing's block
    ring_pitch: float = 3.6
    ring_w: float = 2.0
    ring_depth: float = 0.8

    def __post_init__(self) -> None:
        b = self.bend
        if self.inset <= 0:
            raise ValueError("apex_t this large puts the main arc's axis outside the block")
        if self.apex_t - self.relief < 1.2:
            raise ValueError("under 1.2 mm at the block's corner is too thin to print")
        if self.run_gap < self.lip_cover + 0.2:
            raise ValueError("run_gap too small: the cable cannot pass the clasp's lip")
        if self.run_x >= b.centre_r - self.inset:
            raise ValueError("run_gap this wide puts the cable outside the main arc: there is no ramp")
        if not 0 < self.clasp_arc < self.ramp_arc:
            raise ValueError("clasp_len has to be shorter than the ramp")
        if self.rings and self.ring_pitch - self.ring_w / 2 < b.tip_r - b.bend_r + 0.8:
            raise ValueError("the first groove would cut into the lip")
        if self.rings and self.ring_pitch < self.ring_w + 0.8:
            raise ValueError("grooves this close leave under 0.8 mm between them")
        if self.socket_r + MOUNT.keep_out > self._lobe_top:
            raise ValueError("no room for the socket between the block and the groove or the cove")

    @property
    def inset(self) -> float:
        """How far inside the block's corner the main arc's axis sits, along each face."""
        return (self.bend.bend_r - self.apex_t) / sqrt(2) - self.gap

    @property
    def r_out(self) -> float:
        """Radius of the cable's far surface about the axis of the arc it is on."""
        return self.bend.centre_r + self.bend.bore_r

    @property
    def bulge(self) -> float:
        """How far the cable's far surface swings out from each face of the block."""
        return self.r_out - self.inset

    @property
    def lip_cover(self) -> float:
        """How far the cable has to move sideways to come out from under a lip."""
        b = self.bend
        return b.cable_d / 2 - b.bore_r * cos(radians(b.lip_wrap))

    @property
    def run_x(self) -> float:
        """Distance of the cable's axis from the block's face where it enters and leaves."""
        return self.run_gap + self.bend.cable_d / 2

    @property
    def _ramp_offset(self) -> tuple[float, float]:
        """From the left ramp's axis to the main arc's axis: (across, along) the block's side."""
        c = self.bend.centre_r
        across = self.inset + self.run_x + c
        return across, sqrt((2 * c) ** 2 - across**2)

    @property
    def ramp_centre(self) -> tuple[float, float]:
        """Axis of the left ramp. The right ramp's is its mirror image across the diagonal."""
        across, along = self._ramp_offset
        return self.inset - across, -self.inset - along

    @property
    def ramp_arc(self) -> float:
        """Degrees each ramp turns through."""
        across, along = self._ramp_offset
        return degrees(atan2(along, across))

    @property
    def clasp_arc(self) -> float:
        return degrees(self.clasp_len / self.bend.centre_r)

    @property
    def tail(self) -> float:
        """How far along each face of the block the part reaches from the corner."""
        return -self.ramp_centre[1]

    @property
    def _reach(self) -> float:
        """A radius about the ramp's axis that is past the block's face for the whole ramp."""
        return -self.ramp_centre[0] / cos(radians(self.ramp_arc)) + 1

    @property
    def socket_r(self) -> float:
        """Distance of each socket's centre from the main arc's axis."""
        return self.inset + self.gap + MOUNT.edge_offset

    @property
    def _lobe_top(self) -> float:
        """Radius out to which the lobe's top is flat and solid for the depth of a socket."""
        b = self.bend
        if self.rings:
            return b.tip_r - self.rings * self.ring_pitch - self.ring_w / 2
        return b.centre_r - b.bore_r


# A wall corner: taped to the walls, so no gap; cut back for the corner bead, with more material
# at the corner to allow it; the cable as far off the wall as the baseline clips hold it; and no
# grooves, since the top faces the ceiling.
_B = BendParams()
WALL_CORNER = OutsideCornerParams(
    apex_t=3.2, gap=0.0, relief=2.0, run_gap=_B.standoff - _B.cable_d / 2, rings=0
)


def sockets(p: OutsideCornerParams = OutsideCornerParams()) -> list[Location]:
    """Where the two adornment sockets are: in the lobe's top, beside each face of the block."""
    left = Pos(p.inset - p.socket_r, -p.inset, p.bend.top_h) * Rot(0, 0, 90) * Rot(180, 0, 0)
    upper = Pos(p.inset, p.socket_r - p.inset, p.bend.top_h) * Rot(180, 0, 0)
    return [left, upper]


def _lobe(p: OutsideCornerParams) -> Part:
    """Main arc, about its own axis: solid from the axis out to the cable, with the cove and lip.

    The grooves in its top are round-bottomed and counted inward from the lip. They run the length
    of the lobe and pass behind the block's corner.
    """
    b = p.bend
    section = Rectangle(p.r_out, b.top_h, align=MIN) - void(b, p.r_out)
    rho = (p.ring_w**2 / 4 + p.ring_depth**2) / (2 * p.ring_depth)  # radius giving ring_w at the top
    for i in range(1, p.rings + 1):
        section -= Pos(b.tip_r - i * p.ring_pitch, b.top_h + rho - p.ring_depth) * Circle(rho)
    return Rot(0, 0, 90 - p.ramp_arc) * swept(section, 90 + 2 * p.ramp_arc)


def _ramp(p: OutsideCornerParams) -> Part:
    """Left ramp, about its own axis, from the tail (on +x) round to where the main arc takes over.

    About this axis the block is at larger r and the inside of the bend at smaller r.
    """
    b = p.bend
    # Clasp: bend.turn's section, with the back carried on to the block.
    clasp = Pos(b.fence_r, 0) * Rectangle(p._reach - b.fence_r, b.top_h, align=MIN) - void(b, p._reach)
    # Fill: solid on the block side, a cove up to the cable's axis, open above and outside.
    inner = b.centre_r - b.bore_r
    fill: Sketch = Pos(inner, 0) * Rectangle(p._reach - inner, b.top_h, align=MIN)
    fill -= Pos(b.centre_r, b.centre_h) * Circle(b.bore_r)
    fill -= Pos(inner, b.base_t) * Rectangle(b.bore_r, b.top_h, align=MIN)
    fill -= Pos(b.centre_r, b.centre_h) * Rectangle(b.bore_r, b.top_h, align=MIN)
    return swept(clasp, p.clasp_arc) + Rot(0, 0, p.clasp_arc) * swept(fill, p.ramp_arc - p.clasp_arc)


def make(p: OutsideCornerParams = OutsideCornerParams()) -> Part:
    ramp = Pos(*p.ramp_centre, 0) * _ramp(p)
    part = Pos(p.inset, -p.inset, 0) * _lobe(p) + ramp + ramp.mirror(DIAGONAL)
    block = Pos(-p.gap, p.gap) * Rot(0, 0, -90) * Rectangle(FAR, FAR, align=MIN)
    if p.relief:
        block += Pos(-p.gap, p.gap) * Circle(p.relief)
    part -= extrude(block, p.bend.top_h)
    for at in sockets(p):
        part -= at * socket(MOUNT.guide_depth)
    return part


def wall_corner() -> Part:
    return make(WALL_CORNER)
