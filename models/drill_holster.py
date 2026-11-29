"""A forked holster for a cordless drill: two parallel rails run straight out from the back wall with
a gap between them, open at the front, on three pegboard holes.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nobody has measured a drill or printed this.

How the drill goes in and comes out. Push it in from the front, grip first: the grip's neck hangs
down in the gap between the rails and the motor housing, just above the grip, lies across the two
rails; the chuck points out toward the room. The gap's mouth is chamfered in plan so the grip is
steered into it, and the rails' inner top edges are chamfered where the housing sits. The rails'
tops rise `rise` degrees from the wall to their tips, so gravity settles the housing back toward
the wall; each rail ends in a small upturned nub, whose front face is sloped so the housing rides
over it going in (the wall side of the nub is steep and holds the housing back). Lift the chuck end a
little to clear the nubs and pull it out with one hand. The drill is about 2 kg (assumed); the 14 mm
key's strength under that load is not computed, which is why the holster spans 3 holes.

Assumed dimensions (all of them, nothing is measured): the grip's neck 38 mm wide side to side, the
gap 42, the motor housing 60 mm across, the drill's mass, the rails' width, length and rise, the
nubs' size, the chamfers. The drill itself has not been looked at.

How it prints. Upright as it hangs, on the bed, with no supports. Each rail is a solid bar from the
bed up to its sloped top, with the nub on its tip, and the bars' faces lean out over nothing; the
wall behind them is the keyed back of `pegblock`. The bars stand free of each other on the bed and
are joined only by the wall: they print as two walls of a thin wall, so check the first layers.

Screws. The two outer holes' screw heads are hidden: the rails stand over them (x within 5 mm, z up
to the rails' tops, which pass z = -5 well before the tips), so the outer two screws cannot be
tightened with the holder on. The middle hole is in the gap and stays open.

Which way the load bends it. The housing's weight presses the rails down: they bend about the wall,
as a bar fixed at one end, in the plane of their layers (the layers are horizontal, and the load is
vertical, so the layers are bent flat against each other's grain: along the plane, not across it);
the wall behind them is 2.4 mm thick and carries the moment into the keys. The upward knock of
pulling the drill out lifts on the keys.
"""

from dataclasses import dataclass
from math import radians, tan

from build123d import Axis, Face, Part, Plane, Vector, Wire, extrude

from .pegblock import RACK, UNDER, holes, keyed, printed as _printed, wall  # noqa: F401
from .plier_rack import BURY, Rack, _block, _rounded


@dataclass(frozen=True)
class Holster:
    pegs: int = 3  # holes it spans, because the drill is heavy (design choice)
    neck: float = 38.0  # the grip's neck, side to side (assumed)
    gap: float = 42.0  # between the rails; 2 mm of room each side of the neck (assumed)
    housing: float = 60.0  # the motor housing's diameter, resting on the rails (assumed)
    rail_w: float = 12.0  # each rail's width (assumed)
    rail_l: float = 85.0  # each rail's length from the wall's front to its tip (assumed)
    rise: float = 5.0  # degrees the rails' tops rise from the wall to the tips (assumed, 3 to 8)
    nub_h: float = 5.0  # the nub's height over the rail's top at its wall side (assumed)
    nub_l: float = 6.0  # the nub's length along the rail (assumed)
    edge: float = 2.0  # chamfer on each rail's inner top edge, where the housing sits (assumed)
    margin: float = 2.0  # the wall stands out this far beyond the rails' outer faces, so their roundings do not meet its end
    mouth: float = 6.0  # chamfer of each rail's inner front corner, in plan, steering the grip in (assumed)

    def __post_init__(self) -> None:
        if not 3.0 <= self.rise <= 8.0:
            raise ValueError(f"the rails rise {self.rise} degrees; the design allows 3 to 8")
        if self.gap < self.neck + 2:
            raise ValueError(f"the {self.gap} mm gap leaves under 1 mm each side of the {self.neck} mm neck")
        if self.housing < self.gap + 2 * self.edge + 4:
            raise ValueError(f"a {self.housing} mm housing would fall into the {self.gap} mm gap")
        if not 0 < self.edge < self.rail_w / 3 or not 0 <= self.mouth < self.rail_w - 2:
            raise ValueError("the edge chamfer and the mouth must leave a flat on the rail")
        if self.nub_l < 2 or self.nub_h < 2 or self.nub_l + 4 > self.rail_l or self.rail_w < 6:
            raise ValueError("the nub or the rail is too small to print or to hold")
        if self.pegs < 2:
            raise ValueError("a drill needs at least two holes")


DEFAULT = Holster()


def _profile(p: Holster, r: Rack, x0: float, x1: float) -> Part:
    """The rail seen from the side (y, z) extruded from x0 to x1: a bar from under the bed to its
    sloped top, nub on the tip; its back end sunk BURY in the wall."""
    t = tan(radians(p.rise))
    top = lambda y: r.shelf + t * (y - r.rear)  # noqa: E731
    y0, y1 = r.rear - BURY, r.rear + p.rail_l
    n0 = y1 - p.nub_l  # the nub's wall side
    nz = top(n0) + p.nub_h
    pts = [(y0, r.bottom - UNDER), (y1, r.bottom - UNDER), (y1, top(y1)), (n0 + 2.0, nz), (n0, nz), (n0, top(n0)), (y0, top(y0))]
    face = Face(Wire.make_polygon([Vector(x0, y, z) for y, z in pts], close=True))
    return Part(extrude(face, x1 - x0, dir=Vector(1, 0, 0)))


def _rail(p: Holster, r: Rack, rounded: bool) -> Part:
    """The rail on the +x side: the bar rounded, then cut by the mouth and the edge chamfer."""
    xi = p.gap / 2
    rail = _profile(p, r, xi, xi + p.rail_w)
    rail = _rounded(rail, r.edge_r) if rounded else rail
    y1 = r.rear + p.rail_l
    z0 = r.bottom - 5
    if p.mouth:  # the inner front corner cut at 45 degrees in plan, from the bed up
        m = p.mouth
        corner = Wire.make_polygon([Vector(xi - 1, y1 - m - 1, z0), Vector(xi + m + 1, y1 + 1, z0), Vector(xi - 1, y1 + 1, z0)], close=True)
        rail -= Part(extrude(Face(corner), 80, dir=Vector(0, 0, 1)))
    c = p.edge  # the inner top edge chamfered along the slope, up to the nub's wall side
    tri = Wire.make_polygon([Vector(xi - 1, r.rear - 3, r.shelf - c - 1), Vector(xi + c + 1, r.rear - 3, r.shelf + 1),
                             Vector(xi - 1, r.rear - 3, r.shelf + 1)], close=True)
    cutter = Part(extrude(Face(tri), p.rail_l + 6, dir=Vector(0, 1, 0)))
    cutter = cutter.rotate(Axis((0, r.rear, r.shelf), (1, 0, 0)), p.rise)
    rail -= cutter & _block(-500, 500, -50, y1 - p.nub_l, -500, 500)
    return rail


def make(p: Holster = DEFAULT, r: Rack = RACK, rounded: bool = True) -> Part:
    """The holster as it hangs, keyed over `p.pegs` holes."""
    xs = holes(p.pegs, r)
    reach = p.gap / 2 + p.rail_w + p.margin  # past the rails' outer faces
    back = wall(min(xs[0] - r.boss / 2, -reach), max(xs[-1] + r.boss / 2, reach), r=r)
    right = _rail(p, r, rounded)
    left = right.mirror(Plane.YZ)
    body = (_rounded(back, r.edge_r) if rounded else back) + right + left
    return keyed(body, p.pegs, r, rounded)


def printed() -> Part:
    """The default holster resting on the bed, for the registry."""
    return _printed(make())
