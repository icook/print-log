"""A comb of keyhole slots for screwdrivers: a shelf standing out from the pegboard, one keyhole for each
screwdriver, side by side across the board.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nobody has printed it or measured a screwdriver.

How a screwdriver goes in and comes out, one-handed. Each keyhole, seen from above, is a narrow channel
cut in from the shelf's front edge, leading back to a round through-hole a little wider than the
channel. The channel is wider than a shaft and narrower than a handle, so the screwdriver is carried in
from the front with its shaft in the channel, the whole way at one height: its tip never has to be lifted
over anything (a closed hole would need the tip lifted clear of the shelf and then lowered through it).
Over the through-hole it is lowered, and the handle's nose settles in the funnel, a deep countersink
round the hole's top. Gravity holds it there: the funnel's walls lean in at 45 degrees, so the handle
cannot slide out sideways without being lifted, and the shaft hangs through the hole. It comes out the
reverse way: lift an inch, draw it forward along the channel. The channel's mouth is chamfered at the
shelf's front edge so a shaft is steered into it.

Dimensions assumed, not measured, all in the `Comb` fields below: shaft up to 8 mm; handle up to 28 mm
across; handle 35 mm across for the clearance to the back wall; 30 mm between keyholes.

Printing. Upright as it hangs, on the bed face at `r.bottom`, the same way up as the keys, with no
supports: the shelf is a solid slab from the bed to its top, the holes are upright cuts through it, and
the funnel opens upward, so nothing is printed over air. Its sharp-edged form has no overhanging face.
The slab is heavy in filament (about 14 mm thick all the way back to the wall); it has not been
hollowed. The holder hides no screw head: nothing of it is in front of the screws (z = 0), it ends at
the shelf.

Which way the load bends it. Each handle's weight acts on the funnel's rim, 30 to 40 mm out from the
board, so the load pulls the shelf's front down and levers the back wall's top away from the board; the
keys at the pads take that as an upward-and-outward pull at the top. Nothing computed says how strong
this is. A row of five pads spans the width, so the load is shared; an upward knock lifts the whole
holder off its posts.
"""

from dataclasses import dataclass
from math import radians, tan

from build123d import Cone, Cylinder, Part, Polygon, Pos, extrude

from .pegblock import RACK, UNDER, holes, keyed, printed as _printed, wall
from .plier_rack import BURY, Rack, _block, _rounded

PEGS = 5  # pegboard holes the wall spans: the pads must be covered, and five fit under the shelf's width
SIDE = 2.0  # the back wall is this much wider than the shelf each side, so the shelf's sides meet it on its flat face


@dataclass(frozen=True)
class Comb:
    keyholes: int = 4  # screwdrivers the comb holds
    pitch: float = 30.0  # between keyholes: the handle's 28 mm and 2 mm to spare (assumed)
    shaft: float = 8.0  # the thickest shaft to pass the channel (assumed)
    channel: float = 9.0  # the channel's width: the shaft and 1 mm (assumed)
    hole: float = 11.0  # the through-hole's diameter: a little wider than the channel (assumed)
    rim: float = 22.0  # the funnel's diameter at the shelf's top: the handle's nose sits in it (assumed)
    funnel_angle: float = 45.0  # the funnel's wall from upright (assumed; 45 prints without supports)
    handle: float = 28.0  # the widest handle to keep out of the hole and the channel (assumed)
    clear: float = 35.0  # a handle this wide must clear the back wall when hung (assumed)
    front_lip: float = 8.0  # shelf in front of the funnel's rim, at least (assumed)
    end_lip: float = 5.0  # shelf beside the end keyholes' funnel rims (assumed)
    mouth: float = 3.0  # the channel's mouth is chamfered this much each side at the shelf's front edge (assumed)

    def __post_init__(self) -> None:
        if not 0 < self.shaft < self.channel < self.hole < self.rim:
            raise ValueError("it needs shaft < channel < hole < rim, or the shaft cannot pass and the handle will not settle")
        if self.channel >= self.handle or self.rim >= self.handle:
            raise ValueError(f"the {self.handle} mm handle must be wider than the channel and the funnel's rim")
        if self.pitch < self.rim + 4:
            raise ValueError(f"keyholes {self.pitch} mm apart leave under 4 mm of solid between {self.rim} mm funnels")
        if self.keyholes < 1 or not 0 < self.funnel_angle <= RACK.overhang:
            raise ValueError("at least one keyhole, and a funnel wall that prints without support")
        if self.front_lip < 8 or self.mouth < 0 or self.end_lip < 3:
            raise ValueError("at least 8 mm of shelf in front of the funnel and 3 mm beside the end ones")
        if self.clear < self.handle:
            raise ValueError("the clearance width must be at least the handle's")

    def depth_to_hole(self, r: Rack = RACK) -> float:
        """Front of the back wall to the hole's centre: half the handle plus 4.5 mm (22 mm for 35)."""
        return self.clear / 2 + 4.5

    @property
    def funnel_depth(self) -> float:
        """From the rim down to the through-hole."""
        return (self.rim - self.hole) / 2 / tan(radians(self.funnel_angle))

    @property
    def width(self) -> float:
        return (self.keyholes - 1) * self.pitch + self.rim + 2 * self.end_lip


DEFAULT = Comb()


def _y_hole(c: Comb, r: Rack) -> float:
    return r.rear + c.depth_to_hole(r)


def _y_front(c: Comb, r: Rack) -> float:
    """The shelf's front edge: `front_lip` beyond the funnel's rim."""
    return _y_hole(c, r) + c.rim / 2 + c.front_lip


def _cut(c: Comb, r: Rack, x: float) -> Part:
    """What one keyhole removes: channel, through-hole and funnel, over the whole shelf's height."""
    y, front, m = _y_hole(c, r), _y_front(c, r), c.mouth
    z0, z1 = r.bottom - UNDER - 1, r.shelf + 1
    w = c.channel / 2
    plan = Polygon((-w, y), (w, y), (w, front - m), (w + m + 1, front + 1), (-w - m - 1, front + 1), (-w, front - m),
                   align=None)  # the channel, flaring at its mouth at 45 degrees
    channel = Pos(x, 0, z0) * extrude(plan, z1 - z0)
    bore = Pos(x, y, (z0 + z1) / 2) * Cylinder(c.hole / 2, z1 - z0)
    top = r.shelf + 1  # the funnel runs one past the top, so the cut is clean
    rise = c.funnel_depth + (top - r.shelf)
    funnel = Pos(x, y, top - rise / 2) * Cone(c.hole / 2, c.rim / 2 + (top - r.shelf) * tan(radians(c.funnel_angle)), rise)
    return channel + bore + funnel


def keyhole_xs(c: Comb = DEFAULT) -> tuple[float, ...]:
    return tuple(i * c.pitch - (c.keyholes - 1) * c.pitch / 2 for i in range(c.keyholes))


def make(p: Comb = DEFAULT, r: Rack = RACK, rounded: bool = True, pegs: int = PEGS) -> Part:
    """The holder as it hangs, on `pegs` holes (brush_comb.py asks for other widths)."""
    xs = holes(pegs, r)
    half = p.width / 2
    if xs[-1] + r.boss / 2 > half:
        raise ValueError(f"{pegs} pads reach {xs[-1] + r.boss / 2:.1f} mm from the middle, past the shelf's {half:.1f}")
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    back = wall(-half - SIDE, half + SIDE, r=r)
    slab = _block(-half, half, r.rear - BURY, _y_front(p, r), r.bottom - UNDER, r.shelf)  # sunk 1 mm in the wall
    slab = smooth(slab)
    for x in keyhole_xs(p):
        slab -= _cut(p, r, x)
    return keyed(smooth(back) + slab, pegs, r, rounded)


def printed() -> Part:
    """On z = 0, as it prints, at the default dimensions."""
    return _printed(make())
