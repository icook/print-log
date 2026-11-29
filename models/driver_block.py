"""Two pegboard holders for thin-shafted hand tools: a stadium block for precision screwdrivers
(`make_block`, registry `driver-block`) and a front-slotted comb for L-shaped Allen keys
(`make_comb`, registry `hex-key-comb`). Both are a body passed through `pegblock.keyed`.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Every tool dimension below is ASSUMED; nobody has
measured a screwdriver or a key.

STADIUM BLOCK. A solid block stands out from the back wall in two tiers, like stadium seating: the
back tier (nearer the board) is `rise` higher than the front tier, so every handle can be seen and
reached over the row in front. Each tier has a row of vertical holes through to the bed. The top of
each hole is a conical funnel (60 degrees, 30 from the hole's axis) from `funnel_d` across down to
the hole, deep enough to drop a shaft in without aiming. A driver is put in point first from
above: the shaft finds the funnel, slides down through the hole and out of the bottom, and the
handle's nose stops in the funnel, so it hangs by its handle with the shaft below the bed. To take
it out, lift the handle with one hand. Gravity keeps the nose in the funnel; the driver is held by
nothing else. The holes are `hole_d` wide for shafts up to 4 mm, the handles are up to 13 across
so a row's holes and the two rows are 16 apart, 3 mm to spare between neighbouring handles.
Assumed: shaft 4, hole 5, funnel 10 across at the top, handle 13, front tier top at the shelf
(z = -8), back tier 10 higher, 5 holes a tier. The block spans 4 holes of the board (the walls
over the pads need at least that width; the funnels alone would need 3 holes' width).

Prints upright as it hangs, on the bed, no supports: a block with vertical holes and funnels whose
walls face up, so no face leans out. The holes' rims on the bed are eased.
The block hides the screws' heads: its back tier and wall rise to z = 2, and the screws are at
z = 0 right behind it, so the holder goes on the posts before the screws are tightened and the
screws cannot be tightened with it on. The load is the drivers' weight, 28 to 52 mm out from the
board, bending the keys at the top of the pads.

FRONT-SLOTTED COMB. A flat shelf stands out from the back wall, from the bed up to the shelf
height at its front edge (z = -8), with a row of slots cut in from the front edge, one per key,
each `size + 0.6` wide and ending in a round end, the mouth flared. A key is slid in from the
front with its long leg hanging down through the slot, and its short leg lying along the top of
the shelf pointing back toward the board, on the solid shelf behind the slot's end. The slot
stops; the short leg rests on solid. The shelf top slopes down toward the board by 5 degrees,
so a key settles back against its slot's end. To take one out, lift the short leg off and slide
the key forward. The keys are ordered smallest to largest along x.

The brief asked for tiers stepped front to back, like the screwdriver block. This is one row
instead, because a key slid in from the front cannot pass through a tier in front of it: its long
leg hangs through the slot and would foul the shelf in front. Assumed: sizes 1.5, 2, 2.5, 3, 4, 5,
6, 8, 10 mm across flats; slot 0.6 wider than that; slot 10 long from the front edge; at least
36 behind the slot's end for the longest short leg (assumed 36 for the 10 mm key, and for every
size, so the short legs of the small keys are shorter than the room); 5 between neighbouring slots.
It spans 4 holes.

Prints upright on the bed, no supports: a wedge-topped slab with vertical slots cut right through
the bed to the top, nothing overhangs. The slots' flared mouths are cut in plan (vertical walls),
not chamfered. It does not hide the screws' heads: the shelf and the back wall stop at z = -8, 8 mm
below the screws' axis. The load is the keys' weight at the front of a 46 mm deep shelf (its top
falls from -8 at the front to about -12 at the wall); it bends the keys at the top of the pads.
"""

from dataclasses import dataclass
from math import radians, tan

from build123d import Box, Cone, Cylinder, Part, Plane, Polygon, Pos, extrude

from .pegblock import RACK, UNDER, Rack, holes, keyed, printed as _printed, wall
from .plier_rack import _block, _rounded

# A piece rounded on its own is sunk this far into its neighbour when their sides are flush: less than
# twice `edge_r` (1.6 mm) leaves a sliver where the two roundings part, and the bed chamfer then fails.
SINK = 2.0

# --------------------------------------------------------------------------------------------
# The stadium block, for precision screwdrivers.
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Driver:
    shaft_d: float = 4.0  # widest shaft to go down a hole (assumed)
    hole_d: float = 5.0  # a hole's diameter: the shaft's, plus 0.5 each side (assumed)
    funnel_d: float = 10.0  # a funnel's diameter at the top, where it meets the tier's top (assumed)
    funnel_angle: float = 30.0  # the funnel's wall from the hole's axis, degrees: a 60 degree cone (assumed)
    handle_d: float = 13.0  # widest handle (assumed); the pitch is this and 3 to spare
    pitch: float = 16.0  # between holes along a row, and between the two rows (assumed from the handle)
    holes: int = 5  # holes in a tier (assumed)
    rise: float = 10.0  # the back tier is this much higher than the front tier (assumed)
    pegs: int = 4  # holes of the board it spans: the walls over the pads need this width (assumed)
    side: float = 8.0  # solid beyond an end hole's axis: the funnel's radius and 3 of wall

    def __post_init__(self) -> None:
        if not 0 < self.shaft_d < self.hole_d < self.funnel_d:
            raise ValueError("the shaft must be narrower than the hole, and the hole than its funnel")
        if self.funnel_d > self.pitch - 3.0 or self.handle_d > self.pitch:
            raise ValueError(f"a funnel {self.funnel_d} mm wide in a {self.pitch} mm pitch leaves under 3 mm of "
                             f"solid between holes, or the handle does not fit the pitch")
        if not 0 < self.funnel_angle < 60 or self.rise < 2 or self.holes < 1 or self.pegs < 1:
            raise ValueError("funnel angle 0..60 degrees, a rise of 2 mm at least, 1 hole and 1 peg at least")

    @property
    def funnel_depth(self) -> float:
        """From the funnel's rim down to where it meets the hole."""
        return (self.funnel_d - self.hole_d) / 2 / tan(radians(self.funnel_angle))


DRIVER = Driver()


def _funnel(p: Driver, x: float, y: float, z_top: float, bottom: float) -> Part:
    """The cutter for one hole: a cylinder from below `bottom` to the funnel's foot, and the cone
    on it, run on 1 mm above the top so the cut is clean."""
    d = p.funnel_depth
    over = 1.0
    r_top = p.funnel_d / 2 + over * tan(radians(p.funnel_angle))
    cone = Pos(x, y, z_top - d + (d + over) / 2) * Cone(p.hole_d / 2, r_top, d + over)
    h = (z_top - d) - (bottom - UNDER - 1)
    bore = Pos(x, y, bottom - UNDER - 1 + h / 2 + 0.5) * Cylinder(p.hole_d / 2, h + 1)
    return bore + cone


def make_block(p: Driver = DRIVER, r: Rack = RACK, rounded: bool = True) -> Part:
    """The stadium block as it hangs."""
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    xs = holes(p.pegs, r)
    width = max((p.holes - 1) * p.pitch + 2 * p.side, xs[-1] - xs[0] + r.boss)
    x0, x1 = -width / 2, width / 2
    z_back, z_front = r.shelf + p.rise, r.shelf
    y_back = r.rear + p.handle_d / 2 + 1.0  # a handle's side 1 mm off the wall
    y_front = y_back + p.pitch
    y_step = y_back + p.pitch / 2
    y_end = y_front + p.pitch / 2
    back = wall(x0, x1, z_back, r)
    tier_back = _block(x0, x1, r.rear - SINK, y_step, r.bottom - UNDER, z_back)  # sunk into the wall
    tier_front = _block(x0, x1, y_step - SINK, y_end, r.bottom - UNDER, z_front)  # sunk into the back tier
    body = smooth(back) + smooth(tier_back) + smooth(tier_front)
    for i in range(p.holes):
        x = (i - (p.holes - 1) / 2) * p.pitch
        body -= _funnel(p, x, y_back, z_back, r.bottom)
        body -= _funnel(p, x, y_front, z_front, r.bottom)
    return keyed(body, p.pegs, r, rounded)


make = make_block


def printed() -> Part:
    return _printed(make_block())


# --------------------------------------------------------------------------------------------
# The front-slotted comb, for L-shaped Allen keys.
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Comb:
    sizes: tuple[float, ...] = (1.5, 2, 2.5, 3, 4, 5, 6, 8, 10)  # keys, across the flats, smallest first (assumed)
    clearance: float = 0.6  # a slot is its key's size plus this (assumed)
    slot_len: float = 10.0  # from the shelf's front edge to the tip of a slot's round end (assumed)
    behind: float = 36.0  # solid shelf behind the slot's end, for the longest short leg (assumed)
    land: float = 5.0  # between neighbouring slots, and beyond the end ones (assumed)
    mouth: float = 1.0  # each side of a slot's mouth is flared this much at 45 degrees (assumed)
    slope: float = 5.0  # the shelf's top falls toward the board by this, degrees (assumed)
    pegs: int = 4  # holes of the board it spans (assumed)

    def __post_init__(self) -> None:
        if not self.sizes or list(self.sizes) != sorted(self.sizes) or self.sizes[0] <= 0:
            raise ValueError("sizes must be positive and smallest first")
        if self.land < 3 or self.mouth < 0 or self.mouth > self.land / 2 - 1 or self.clearance < 0.2:
            raise ValueError("a land under 3 mm, a mouth wider than the land allows, or a clearance under 0.2 mm")
        if self.slot_len <= self.widths()[-1] / 2 or self.behind < 20 or not 0 <= self.slope <= 15 or self.pegs < 1:
            raise ValueError("the slot must be longer than its round end; 20 mm behind it at least; slope 0 to 15 degrees")

    def widths(self) -> tuple[float, ...]:
        return tuple(s + self.clearance for s in self.sizes)

    @property
    def width(self) -> float:
        """Across the whole shelf."""
        return sum(self.widths()) + (len(self.sizes) + 1) * self.land

    def centres(self) -> tuple[float, ...]:
        """x of each slot's centre, centred on x = 0."""
        out, x = [], -self.width / 2 + self.land
        for w in self.widths():
            out.append(x + w / 2)
            x += w + self.land
        return tuple(out)

    def front(self, r: Rack = RACK) -> float:
        """y of the shelf's front edge."""
        return r.rear + self.behind + self.slot_len

    def top(self, y: float, r: Rack = RACK) -> float:
        """z of the shelf's sloped top at y."""
        return r.shelf - (self.front(r) - y) * tan(radians(self.slope))


COMB = Comb()


def _slot(p: Comb, w: float, x: float, r: Rack) -> Part:
    """The cutter for one slot: straight from a round end to the front, the mouth flared, through
    from below the bed to above the shelf."""
    front, c = p.front(r), p.mouth
    z0, z1 = r.bottom - UNDER - 1, r.shelf + 1
    end_c = front - p.slot_len + w / 2  # centre of the round end
    straight = Pos(x, (end_c + front - c) / 2, (z0 + z1) / 2) * Box(w, front - c - end_c, z1 - z0)
    round_end = Pos(x, end_c, (z0 + z1) / 2) * Cylinder(w / 2, z1 - z0)
    e = c + 1.0  # the flare runs on 1 mm past the front, at the same 45 degrees
    flare = extrude(Plane.XY.offset(z0) * Pos(x, 0) * Polygon(
        (-w / 2, front - c), (w / 2, front - c), (w / 2 + e, front + 1), (-w / 2 - e, front + 1), align=None), z1 - z0)
    return straight + round_end + flare


def make_comb(p: Comb = COMB, r: Rack = RACK, rounded: bool = True) -> Part:
    """The comb as it hangs."""
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    xs = holes(p.pegs, r)
    width = max(p.width, xs[-1] - xs[0] + r.boss)
    x0, x1 = -width / 2, width / 2
    front, y0 = p.front(r), r.rear - SINK  # sunk into the wall
    drop = (front - y0) * tan(radians(p.slope))
    z_back = r.shelf - drop
    # a wedge, from below the bed to the sloped top, seen from the side and run along x
    side = Polygon((y0, r.bottom - UNDER), (front, r.bottom - UNDER), (front, r.shelf), (y0, z_back), align=None)
    wedge = extrude(Plane.YZ.offset(x0) * side, width)
    body = smooth(wall(x0, x1, r=r)) + smooth(wedge)
    for x, w in zip(p.centres(), p.widths()):
        body -= _slot(p, w, x, r)
    return keyed(body, p.pegs, r, rounded)


def printed_hex() -> Part:
    return _printed(make_comb())
