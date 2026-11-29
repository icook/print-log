"""Spool peg: a dowel sticking out of the pegboard, rising 10 degrees toward its tip, for a solder
spool or a roll of Kapton tape to hang on by its bore, with a small lip at the tip so a spool cannot
shake off forward, and, for solder, a 3 mm guide hole straight through the nose in front of the lip.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Every tool dimension below is assumed: nobody has measured
a spool, a roll or a bore.

How the tool goes on and off, one-handed. Slide the spool's bore over the tip, lift its front a
little to ride over the lip (the lip's front is a 45 degree lead-in; its back is square), and let it
drop: the peg rises toward the tip, so gravity runs the spool back toward the wall, away from the
lip, and the lip stands in front of the spool's flange. To take it off, lift the front of the spool
over the lip and draw it forward. Solder comes off the spool, forward past the flange, and through
the 3 mm guide hole in the nose, so fresh solder can be pulled from the wall without taking the spool
off; the hole is inside the peg's outline, so the spool still slides off over it. A roll of Kapton
tape (core 25 or 76 mm, assumed) simply hangs loose on the peg.

Assumed: spool bore at least 16 mm (so the peg is 12 mm across and the lip stands 3 mm above it);
a spool up to 60 mm long on the peg (so the peg is 70 mm from the wall's front to the lip); the lip
4 mm long with a 45 degree lead-in; 8 mm of nose carrying the guide hole; the 10 degree rise; the
peg's root at about z = -14, so its underside is still above the bed there.

Spans two holes (`keyed(..., 2)`): the back wall and its pads carry on to the second hole so the
holder cannot turn on one screw. The peg stands on the FIRST hole's side, not between the holes.
It is flush with the bed side of the wall (see the print) and so its axis is `boss/2 - flat/2`
(3 mm with the defaults) on the bed side of the first hole, not exactly over it.

It hides the screw's head at the first hole: the peg passes in front of it (x within 5 mm of the
hole, z within 5 mm of 0), from about 45 mm out. The second hole's head is clear. The back wall rises
`wall_up` above the shelf (2 mm), at y >= `r.face + r.stand`; it stays clear of the screws' z band
only just, so it does not hide the second head.

How it prints. ON ITS SIDE, not upright, on the plane x = (first hole) - `r.boss`/2: the peg is a
cantilever loaded sideways to its axis by a spool's weight, and printed upright its layers would lie
across that load and snap along them. On its side the strands run from the wall out along the peg.
The peg is a round bar flattened on both sides (flats `flat` apart), so its lower flat lies on the bed
in the plane of the wall's edge; the lip, the gusset under the root and the wall are all extrusions
along x from that plane, so they print without supports. The guide hole's axis is along x, which is
vertical on the printer: it prints clean. The holder as it hangs still stands on the bed of the
upright frame, z = `r.bottom`, with nothing at y < `r.face + r.stand` but the pads.

Accepted overhang: the keyways are then channels lying on their sides, and their upper flanks are
short overhangs (about 2.6 mm long, `r.stand`) steeper than 45 degrees. Nothing else in the printing
orientation leans past 45 degrees. How the key fits printed this way is one more unknown; so is
whether the lip, 3 mm proud, is enough to hold a spool.

Which way the load bends it. The peg's weight load is down and a little forward: a cantilever about
the wall, so the wall and pads at the first hole are pulled out at the top and pushed in at the
bottom, and the keyways and the posts' faces take the moment. A spool pulling on its solder at the
guide hole adds a pull forward and down.

printed(), the registry's `spool-peg`, is the holder lying on that side, resting on z = 0.
"""

from dataclasses import dataclass
from math import cos, radians, sin

from build123d import Align, Box, Cylinder, Location, Part, Plane, Polygon, Pos, Rot, chamfer, extrude

from .pegblock import RACK, holes, keyed, wall
from .plier_rack import Rack, _block, _on_bed


@dataclass(frozen=True)
class SpoolPeg:
    bore: float = 16.0  # smallest spool bore to hang on it (assumed)
    height: float = 12.0  # the peg's round bar: diameter, so the radius at its top and bottom is half (assumed)
    flat: float = 8.0  # the bar flattened on both sides, this far apart; no wider than the pad, `r.boss`, and narrow enough that the round next to the bed flat leans 45 degrees or more (assumed)
    length: float = 70.0  # from the wall's front to the lip, along the axis: a spool up to 60 mm long (assumed)
    lip_h: float = 3.0  # the lip stands this far above the bar's top (assumed)
    lip_l: float = 4.0  # the lip's length along the axis (assumed)
    lip_top: float = 1.0  # of which this is flat at the top; the rest of it is the lead-in down to the bar (assumed)
    nose: float = 8.0  # beyond the lip, carrying the guide hole (assumed)
    hole_d: float = 3.0  # the solder's guide hole, through the nose along x (assumed)
    rise: float = 10.0  # the peg's axis rises this many degrees toward its tip (assumed)
    root_z: float = -14.0  # height of the axis at the wall's front; the underside stays above the bed (assumed)
    gusset: float = 12.0  # a wedge under the peg's root, this long along the axis, from the wall (assumed)
    overhang: float = 45.0  # steepest lean from upright that prints without support (assumed, as `Rack.overhang`)
    wall_up: float = 2.0  # the back wall rises this far above the shelf, to cover the peg's root (assumed)

    def __post_init__(self) -> None:
        if not 0 < self.flat < self.height:
            raise ValueError("the flats must cut the round bar: 0 < flat < height")
        if self.lip_l - self.lip_top < self.lip_h:
            raise ValueError("the lip's lead-in must be 45 degrees or gentler: lip_l - lip_top >= lip_h")
        if self.nose < self.hole_d + 2 or self.height < self.hole_d + 4:
            raise ValueError("the guide hole needs 1 mm of plastic round it along the nose and 2 mm above and below")
        if not 0 < self.rise <= 20 or self.length <= 0 or self.lip_h <= 0 or self.hole_d <= 0:
            raise ValueError("rise must be 0 to 20 degrees, and the length, lip and hole must be positive")
        if self.flat / 2 > self.radius * cos(radians(self.overhang)):
            raise ValueError("the round beside the lower flat would overhang more than 45 degrees: flat/2 <= radius cos 45")
        if self.cap_r <= self.flat / 2:
            raise ValueError("the lip's rounding must be wider than the flats")
        if self.height / 2 + abs(self.lip_h - self.bore / 2 + self.height / 2) > self.bore / 2:
            raise ValueError("a spool lifted by the lip's height must clear the bar")

    @property
    def radius(self) -> float:
        return self.height / 2

    @property
    def cap_r(self) -> float:
        """The lip's top is an arc of this radius, 1 mm under the bore's: a spool lifted over it clears."""
        return self.bore / 2 - 1.0

    @property
    def tip(self) -> float:
        """The axis length from the wall's front to the nose's end."""
        return self.length + self.lip_l + self.nose

    @property
    def hole_s(self) -> float:
        """Where the guide hole's axis crosses the peg's, along the axis."""
        return self.length + self.lip_l + self.nose / 2


DEFAULT = SpoolPeg()


def axis(p: SpoolPeg = DEFAULT, r: Rack = RACK) -> Plane:
    """The peg's own frame, as it hangs: origin on its axis at the wall's front, z along the axis (toward
    the tip, rising `rise` degrees), y up, perpendicular to it, x across (x_dir = -x of the rack)."""
    xs = holes(2, r)
    x = xs[0] - r.boss / 2 + p.flat / 2
    a = radians(p.rise)
    return Plane(origin=(x, r.rear, p.root_z), x_dir=(-1, 0, 0), z_dir=(0, cos(a), sin(a)))


def _peg(p: SpoolPeg, r: Rack) -> Part:
    """The bar with its lip and its guide hole, built in its own frame and put in place, from sunk in
    the wall to its tip."""
    R = p.radius
    bar = Pos(0, 0, -4) * Cylinder(R, p.tip + 4, align=(Align.CENTER, Align.CENTER, Align.MIN))
    bar &= Box(p.flat, 4 * R, 400)
    s0 = p.length
    cap = extrude(Plane.YZ * Polygon((0, s0), (R + p.lip_h, s0), (R + p.lip_h, s0 + p.lip_top), (R, s0 + p.lip_l),
                                     (0, s0 + p.lip_l), align=None), p.flat / 2, both=True)
    cap &= Pos(0, R + p.lip_h - p.cap_r, 0) * Cylinder(p.cap_r, 400)
    one = bar + cap
    one -= Pos(0, 0, p.hole_s) * Rot(0, 90, 0) * Cylinder(p.hole_d / 2, 40)
    placed = Location(axis(p, r)) * one
    return placed & _block(-500, 500, r.rear - 1.5, r.rear + 500, -500, 500)  # the sunk end stays in the wall


def _gusset(p: SpoolPeg, r: Rack) -> Part:
    """A wedge under the peg's root: on the wall from just over the bed, rising along the bar's underside.
    An extrusion along x like everything else, so it prints as it is."""
    a = radians(p.rise)
    c, s = cos(a), sin(a)

    def pt(along: float, perp: float) -> tuple[float, float]:
        return (r.rear + along * c - perp * s, p.root_z + along * s + perp * c)

    deep = -3.0  # inside the bar at its flats, which are 3.3 mm under its axis at most
    sunk = (-1.0 + deep * s) / c  # along the axis where the line `deep` under it is at y = rear - 1
    top0 = (r.rear - 1.0, p.root_z + sunk * s + deep * c)
    wedge = Polygon((r.rear - 1.0, r.bottom + 1.0), top0, pt(p.gusset, deep), pt(p.gusset, -p.radius + 0.4), align=None)
    xa = holes(2, r)[0] - r.boss / 2
    return extrude(Pos(xa, 0, 0) * (Plane.YZ * wedge), p.flat, dir=(1, 0, 0))


def make(p: SpoolPeg = DEFAULT, r: Rack = RACK, rounded: bool = True) -> Part:
    """The holder as it hangs. `rounded` chamfers the edges of the bed plane (the side it prints on), by
    `r.bed_c`; the rest is sharp."""
    if p.flat > r.boss:
        raise ValueError(f"the flats are {p.flat} mm apart; the pads, and so the bed plane's edge, are {r.boss:.1f}")
    if p.root_z - p.radius - 1.0 < r.bottom:
        raise ValueError("the peg's root would reach the bed")
    xs = holes(2, r)
    xa = xs[0] - r.boss / 2
    top = p.root_z + p.radius / cos(radians(p.rise)) + 2.0
    back = wall(xa, xs[1] + r.boss / 2, max(r.shelf + p.wall_up, top), r)
    part = keyed(back + _peg(p, r) + _gusset(p, r), 2, r, rounded=False)
    if rounded and r.bed_c:
        on_side = [e for e in part.edges()
                   if abs(e.bounding_box().min.X - xa) < 1e-6 and abs(e.bounding_box().max.X - xa) < 1e-6]
        part = chamfer(on_side, r.bed_c)
    return part


def printed(p: SpoolPeg = DEFAULT, r: Rack = RACK, rounded: bool = True) -> Part:
    """Lying on its side, the bed side (x lowest) down, resting on z = 0: as it prints."""
    return _on_bed(Rot(0, -90, 0) * make(p, r, rounded))
