"""A tilted saddle for a hammer or a mallet: an open-front U cradle on the pegboard.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nobody has printed it or put a tool in it.

It holds a hammer by its head. Seen from above it is a U: the back wall against the board, and two
arms running out from it with a slot between them, open at the front. The handle goes in through the
open front and hangs down in the slot; the head rests across the tops of the two arms, in front of
the wall. The arms' top surfaces slope down toward the board (`tilt`), so the heavy head slides back
against the wall instead of tipping forward, and each arm ends in a raised front lip. One hand lifts
the hammer by the handle, up and a little forward over the lips, and out; putting it back is the
same in reverse and gravity finishes it. The mallet preset (`MALLET`, `mallet-saddle`) is the same
shape with wider slot, wider and longer arms, three holes, and a shallow concave scoop in each arm's
top, a cylinder of radius `head_r` across the arms, for a cylindrical head. `head_r=None` is flat
tops: the hammer.

Assumed dimensions (nobody has measured a tool): the neck is 34 mm wide in the slot, the slot 38 mm,
the head rests 30 mm front to back, so the arms are 45 mm long from the wall to the lip, 10 wide, the
lip 4 high and 5 long, the tilt 8 degrees (allowed 5 to 10). The mallet's slot is 40 mm, its arms 14
wide and 70 long, its head a cylinder of radius 30 mm. The slot's inner top edges are chamfered
`chamfer` mm so a neck drops in without catching.

Printing. Upright as it hangs, on the bed at `r.bottom`, no supports. Each arm is a solid bar from the
bed up to its sloped top, so nothing overhangs: the sloped top faces up, the lip's back face leans
over the arm by only `tilt`. The slot has no floor: the handle hangs on through the bed's plane.

Screws. The hammer's two screws are at x = +-12.7, inside the slot between the arms, so nothing of
the saddle is in front of them; the hammer's head and handle are, when it hangs there. The mallet
spans three holes and its outer two (x = +-25.4) are behind its arms, whose tops rise to the screws'
height toward the front: those two heads are partly hidden from a driver. Take the tool out first.
The load is the head's weight on the arms, which bends each arm forward and down about its foot on
the bed, and pulls the wall's top away from the board by the arms' lever; the keys share it, so the
mallet spans more holes.

Stiffening fields (stress study: studies/hammer_saddle.py; every default leaves the shape exactly as
it was, same volume and bounding box). They are for ranking; none is proven by a print:
`root_r` / `root_r_in` fillet where an arm's outer / slot side meets the wall, each a block minus a
vertical cylinder sunk into the arm and the wall; the slot side is capped at the slot's play less
0.5 mm (1.5) so it stays out of the neck, and neither goes below y = r.face + r.stand (the pad's
floor). `wall_t` thickens the back wall (`pegblock.wall(t=...)`); the arms start at its front, so
`arm_len` is still measured from it. `root_w` widens each arm toward the wall, on the outer side
only (the slot side stays put for the neck), narrowing to `arm_w` at the tip. `pegs=3` spans three
holes (an extra post).
"""

from dataclasses import dataclass
from math import radians, sin, tan

from build123d import Cylinder, Part, Plane, Polygon, Pos, Rot, extrude

from .pegblock import RACK, UNDER, Rack, holes, keyed, wall
from .pegblock import printed as _printed
from .plier_rack import BURY, _block, _rounded


@dataclass(frozen=True)
class Saddle:
    pegs: int = 2  # holes spanned (the wall covers each and the arms' full width)
    neck: float = 34.0  # width of the handle where it enters the slot (assumed, a claw hammer)
    slot: float = 38.0  # gap between the arms (assumed): 2 mm of play each side of the neck
    arm_w: float = 10.0  # width of each arm (assumed)
    arm_len: float = 45.0  # from the wall's front face to the lip, along the slope's footprint (assumed head depth 30)
    lip_h: float = 4.0  # the lip stands this far above the arm's top where it meets it (assumed)
    lip_l: float = 5.0  # and is this long, front to back (assumed)
    tilt: float = 8.0  # degrees the arms' tops slope down toward the board; 5 to 10 allowed (assumed)
    chamfer: float = 4.0  # the slot's inner top edges are cut back this far, 45 degrees, so a neck drops in
    lip_chamfer: float = 1.5  # the same on the lips' inner top edges
    head_r: float | None = None  # radius of the cylindrical head the arms' tops are scooped for; None = flat (assumed 30 for a mallet)
    scoop_d: float = 2.0  # how deep the scoop is at its middle, if there is one (assumed)
    root_r: float = 0.0  # radius of a fillet where each arm's OUTER side meets the wall; 0 = the sharp join
    root_r_in: float = 0.0  # the same on the slot side: at most the slot's play less 0.5 mm (1.5), so it clears the neck
    wall_t: float | None = None  # the back wall's thickness; None = the rack's `plate_t` (2.4). The arms start at its front
    root_w: float | None = None  # the arms' width at the wall's front, narrowing to `arm_w` at the lip; None = no taper

    def __post_init__(self) -> None:
        if not 5.0 <= self.tilt <= 10.0:
            raise ValueError(f"the tilt is {self.tilt} degrees; 5 to 10 slides the head back without making it hard to lift off")
        if self.slot - self.neck < 2.0:
            raise ValueError(f"the slot is {self.slot} mm for a {self.neck} mm neck: it needs 2 mm of play")
        if self.arm_w < 2 * self.chamfer or self.chamfer <= 0 or self.lip_chamfer < 0 or self.lip_chamfer >= self.arm_w / 2:
            raise ValueError("the chamfer must leave the arm a flat on top of it, and the lip's must fit inside the arm")
        if self.lip_h <= 0 or self.lip_l <= 0 or self.arm_len <= 0 or self.pegs < 1:
            raise ValueError("the arms, the lip and the holes spanned must be positive")
        if self.root_r < 0 or self.root_r_in < 0:
            raise ValueError("a root fillet's radius cannot be negative")
        if self.root_r_in > (self.slot - self.neck) / 2 - 0.5:
            raise ValueError(f"a slot-side fillet of {self.root_r_in} mm would reach the neck: play is {(self.slot - self.neck) / 2} mm, keep 0.5 clear")
        if self.wall_t is not None and self.wall_t < RACK.plate_t:
            raise ValueError(f"the back wall is {self.wall_t} mm thick; the pads behind it assume {RACK.plate_t} mm")
        if self.root_w is not None and self.root_w < self.arm_w:
            raise ValueError(f"the arms are {self.root_w} mm wide at the wall and {self.arm_w} at the lip: the taper only widens toward the wall")
        if self.head_r is not None:
            if not 0 < self.scoop_d < self.head_r:
                raise ValueError("a scoop must be shallower than the head's radius")
            if self.scoop_half > self.arm_len / 2 - 1:
                raise ValueError("the scoop is wider than the arm is long")

    @property
    def scoop_half(self) -> float:
        """Half the scoop's length along the slope."""
        return (2 * self.head_r * self.scoop_d - self.scoop_d**2) ** 0.5 if self.head_r else 0.0

    @property
    def half(self) -> float:
        """x of the arms' outer sides at their widest (at the wall when tapered)."""
        return self.slot / 2 + (self.arm_w if self.root_w is None else self.root_w)

    @property
    def tip(self) -> float:
        """x of the arms' outer sides at the lip."""
        return self.slot / 2 + self.arm_w

    def front(self, r: Rack = RACK) -> float:
        """y of the back wall's front face: where the arms start and `arm_len` is measured from."""
        return r.face + r.stand + (r.plate_t if self.wall_t is None else self.wall_t)


DEFAULT = Saddle()
MALLET = Saddle(pegs=3, neck=36.0, slot=40.0, arm_w=14.0, arm_len=70.0, head_r=30.0)


def top_z(p: Saddle, y: float, r: Rack = RACK) -> float:
    """z of the arms' sloped top at y (flat part, no scoop): the shelf at the wall's front, rising toward the front."""
    return r.shelf + (y - p.front(r)) * tan(radians(p.tilt))


def _prism_x(points: list[tuple[float, float]], x0: float, x1: float) -> Part:
    """A prism along x from the polygon (y, z)."""
    return Pos(x0, 0, 0) * extrude(Plane.YZ * Polygon(*points, align=None), x1 - x0)


def _prism_y(points: list[tuple[float, float]], y0: float, y1: float) -> Part:
    """A prism along y from the polygon (x, z)."""
    return Pos(0, y1, 0) * extrude(Plane.XZ * Polygon(*points, align=None), y1 - y0)


def _bar(p: Saddle, y0: float, y1: float, z0: float, z1: float, front: float) -> Part:
    """The arm's plan as a vertical prism, x_in to x_out: a rectangle, or with `root_w` a trapezoid
    that narrows on the outer side only, from the wall's front to the lip's back."""
    x_in, tip = p.slot / 2, p.tip
    if p.root_w is None:
        return _block(x_in, tip, y0, y1, z0, z1)
    out = p.half
    plan = [(x_in, y0), (out, y0), (out, front), (tip, front + p.arm_len), (tip, y1), (x_in, y1)]
    return Pos(0, 0, z0) * extrude(Polygon(*plan, align=None), z1 - z0)


def _fillet(x: float, side: float, y: float, r: float, z0: float, z1: float) -> Part:
    """A fillet in plan where an arm's side at x meets the wall's front at y, on the side `side` (+1 outward
    in x, -1 toward the slot): a block minus a vertical cylinder tangent to both, its edges sunk BURY into
    the arm and the wall so the join is one smooth concave arc."""
    ends = sorted((x + side * r, x - side * BURY))  # the cusp's end, and BURY inside the arm
    box = _block(ends[0], ends[1], y - BURY, y + r, z0, z1)
    return box - Pos(x + side * r, y + r, (z0 + z1) / 2) * Cylinder(r, z1 - z0 + 2)


def _arm(p: Saddle, r: Rack, side: int, rounded: bool = False) -> Part:
    """One arm, side = -1 or +1: a bar from `UNDER` below the bed to its sloped top, the lip beyond it.
    Its back end is sunk BURY into the wall. The bar's edges are rounded before the slope, the chamfers
    and the scoop are cut (rounding the cut solid fails in OpenCascade: its edges are tiny), so the lip's
    top and the vertical edges are round and the rest are sharp or chamfered. A root fillet is fused on
    after the rounding and before the slope is cut, so its top follows the slope and the chamfer."""
    F = p.front(r)
    y0, y1 = F - BURY, F + p.arm_len + p.lip_l
    x_in, x_out = p.slot / 2, p.half
    top = top_z(p, F + p.arm_len, r) + p.lip_h
    z0 = r.bottom - UNDER
    bar = _bar(p, y0, y1, z0, top, F)
    bar = _rounded(bar, r.edge_r) if rounded else bar
    if p.root_r:  # outer side: the wall is widened to carry it (see `make`)
        bar += _fillet(x_out, +1, F, p.root_r, z0, top)
    if p.root_r_in:  # slot side: stays clear of the neck's rectangle by 0.5 mm (see `__post_init__`)
        bar += _fillet(x_in, -1, F, p.root_r_in, z0, top)
    # above the slope: a prism with a vertical end where the lip begins, a flat run in the wall
    ya, yb = y0 - 1, F + p.arm_len
    sloped = _prism_x([(ya, top_z(p, ya, r)), (yb, top_z(p, yb, r)), (yb, top + 1), (ya, top + 1)], x_in - 1 - p.root_r_in, x_out + 1 + p.root_r)
    bar -= sloped
    # the slot's inner top edge: a 45 degree wedge along the slope, in the tilted frame
    c = p.chamfer
    xl = x_in - 1 - p.root_r_in
    wedge = _prism_y([(xl, -c - 1), (x_in + c + 1, 1), (xl, 1)], -3, p.arm_len)
    bar -= Pos(0, F, r.shelf) * Rot(p.tilt, 0, 0) * wedge
    # the lip's inner top edge
    k = p.lip_chamfer
    if k:
        bar -= _prism_y([(x_in - 1, top - k - 1), (x_in + k + 1, top + 1), (x_in - 1, top + 1)], F + p.arm_len, y1 + 1)
    if p.head_r is not None:  # the scoop: a cylinder across the arms, its axis above the slope by head_r - scoop_d
        mid = p.arm_len / 2
        axis = Pos(0, F, r.shelf) * Rot(p.tilt, 0, 0) * Pos(0, mid, p.head_r - p.scoop_d) * Rot(0, 90, 0)
        bar -= axis * Cylinder(p.head_r, 4 * p.half)
    return bar if side > 0 else Pos(0, 0, 0) * bar.mirror(Plane.YZ)


def make(p: Saddle = DEFAULT, r: Rack = RACK, rounded: bool = True) -> Part:
    """The saddle as it hangs: the back wall over the holes, two arms, a lip on each, keyed."""
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    xs = holes(p.pegs, r)
    # past the arms and their outer fillets: flush ends leave slivers the bed chamfer fails on
    reach = max(xs[-1] + r.boss / 2, p.half + p.root_r + 2 * r.edge_r)
    body = smooth(wall(-reach, reach, r=r, t=p.wall_t))
    for side in (-1, 1):
        body += _arm(p, r, side, rounded)
    return keyed(body, p.pegs, r, rounded)


def printed(p: Saddle = DEFAULT, r: Rack = RACK) -> Part:
    """The hammer saddle resting on z = 0, as it prints."""
    return _printed(make(p, r))


def printed_mallet() -> Part:
    """The mallet saddle resting on z = 0."""
    return _printed(make(MALLET))
