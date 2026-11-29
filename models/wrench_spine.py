"""A fanned spine for combination wrenches: a tall spine standing on the bed, with a column of short,
parallel fins on its front. Each fin rises away from the spine at 45 degrees, up and outward.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nobody has printed it or put a wrench in it.

How the tool goes in and comes out. A combination wrench lies in a gap, one per gap, its long axis
along x, sticking out of both sides of the rack, on the fin that is the gap's floor. The fins lean
back toward the board, so gravity slides it down the fin until its lower end meets the step at the
fin's root, which holds it a little short of the spine (see `Fan.stop`). Take it out one-handed by
lifting the head and pulling it up and out along the fin; put it in by laying it on the fin and
letting go. The gaps run from small at the top to large at the bottom, so the sizes read as a
ladder. The fin that caps the top gap holds no wrench.

The fins must lean back to work, and that costs reading room. A wrench's flat face tilts up and
toward the board, so it is read from above and in front, and the fin over it covers it from the
spine out to that fin's tip. The fins are only as wide as the spine (two holes' pads, about 39 mm),
so a wrench longer than that shows its whole face past both sides of the rack; the stamped size is
assumed to be out there, not under a fin. Where a wrench crosses the rack, with the default 14 mm
`fin_l` and a head 20 mm across the slope, the fin above hides all of it: the fins' length is set
by what holds the wrench up, not by what shows.

Dimensions, all ASSUMED (nobody has measured the tools):
  gaps    6 to 11 mm, one per wrench from small to large, smallest at the TOP; each measured square to
          the fins, from a fin's top face to the underside of the fin above
  fin_t   3 mm, each fin's thickness
  fin_l   14 mm, the free part of a fin: from the step's stopping face out to the tip, along the slope
  step    2 mm, the height of the step at each fin's root, above the fin's top face
  tip_c   1 mm, the chamfer on the fins' free tips
  spine_t 4 mm, the spine's thickness in y; its width is two holes' pads
The step stands at `gap * tan(fin angle)` (`gap` at 45 degrees) along the slope from where the fin's top face meets the
spine. That distance is forced by the 45 degree wedge between a fin and the vertical spine: a wrench
as thick as the gap only clears the spine's face when its lower end is that far out. The brief this
came from put the fins 14 mm long from the spine; with a wedge that deep it would leave nothing under
the wrench, so `fin_l` is counted from the step instead.

Why 45 degrees: the fins' undersides are overhangs when printing upright, and the steepest that
prints without supports is `r.overhang` (45, assumed). The brief said 30 to 45 degrees from
horizontal; 30 would need supports. The angle is `r.overhang`, not a number typed here. The bottom
fin starts `foot` (1.5 mm) above the bed: its underside meeting the bed exactly on a line leaves
`keyed`'s bed chamfer nothing to cut into.

How it prints. Upright as it hangs, on the bed at `r.bottom`, with no supports. The spine is a plain
upright slab. Each fin grows out of it as a 45 degree overhang, the steepest each layer's spread
can cover; the step and the fins' tops lean up and back, so nothing else hangs over air. The fins'
tips are chamfered; the rest is rounded when `rounded`.

Hides the screws' heads: the spine stands in front of both screws, from the bed up well above them,
and the fins and the wrenches cover it too. The holder cannot be tightened with it on the board.

Which way the load bends it. A wrench's weight on a fin leans on the fin's top face, pushing it down
and back toward the spine, so the fin is bent at its root, and the step takes the sliding part. The
wrenches' weight in front of the board turns the whole holder to pull its top away from the board,
loading the keys' necks and the pads: the key is 14 mm tall and is the weak link. Nothing here says
how strong it is.
"""

from dataclasses import dataclass
from math import cos, radians, sin, tan

from build123d import Part, Plane, Polygon, extrude

from .pegblock import RACK, UNDER, Rack, holes, keyed, printed as _printed, wall
from .plier_rack import _rounded

BURY = 1.5  # a fin's back end is sunk this far into the spine, so the roundings are hidden


def slope(r: Rack) -> float:
    """A fin's angle from horizontal, in radians. `r.overhang` is how far a face may lean out from
    upright, so the flattest fin that prints is the one leaning that far: 45 from upright is 45 from
    horizontal, and the two only agree there."""
    return radians(90.0 - r.overhang)


@dataclass(frozen=True)
class Fan:
    gaps: tuple[float, ...] = (6.0, 7.0, 8.0, 9.0, 10.0, 11.0)  # a wrench's thickness at most, square to the fins, smallest at the TOP (assumed)
    fin_t: float = 3.0  # each fin's thickness (assumed: three or four walls of 0.8)
    fin_l: float = 14.0  # a fin's free length, from the step's stopping face to the tip, along the slope (assumed)
    step: float = 2.0  # the step's height above the fin's top face (assumed)
    tip_c: float = 1.0  # chamfer on each fin's free tip (assumed)
    spine_t: float = 4.0  # the spine's thickness in y (assumed); never under the pegblock back wall
    foot: float = 1.5  # the bottom fin's underside leaves the spine's face this far above the bed (assumed)
    cap: float = 3.0  # the spine rises this far over where the top fin's top face meets it (assumed)

    def __post_init__(self) -> None:
        if not self.gaps or any(g < 2 * self.step for g in self.gaps):
            raise ValueError("a fan needs at least one gap, each at least twice the step's height")
        if self.fin_t <= 2 * self.tip_c or self.fin_l < 2 * self.step:
            raise ValueError("a fin must be thicker than its two tip chamfers, and long enough to hold a wrench")
        if self.spine_t <= BURY or self.step <= 0:
            raise ValueError("the spine must be thicker than the fins' buried ends, and the step must exist")

    def stop(self, r: Rack, gap: float) -> float:
        """Along a fin's top face from where it meets the spine, to the step's stopping face."""
        return gap * tan(slope(r))

    def tops(self, r: Rack) -> tuple[float, ...]:
        """z where each fin's top face meets the spine's front face, bottom fin first. One more than
        there are gaps: the last is the fin that caps the top gap. The bottom fin's underside leaves
        the spine's face `foot` above the bed."""
        c = cos(slope(r))
        z = [r.bottom + self.foot + self.fin_t / c]
        for gap in reversed(self.gaps):
            z.append(z[-1] + (gap + self.fin_t) / c)
        return tuple(z)

    def front(self, r: Rack) -> float:
        """y of the spine's front face."""
        return r.face + r.stand + self.spine_t


DEFAULT = Fan()


def _at(p: Fan, r: Rack, z: float, u: float, n: float) -> tuple[float, float]:
    """(y, z) of the point u along a fin's top face from the spine, n above that face."""
    a = slope(r)
    return p.front(r) + u * cos(a) - n * sin(a), z + u * sin(a) + n * cos(a)


def _slab(p: Fan, r: Rack, z: float, pts: list[tuple[float, float]], x0: float, x1: float) -> Part:
    """The outline `pts`, given as (n, u): u along a fin's top face from the spine, n above that face
    (where the fin's top face meets the spine at height z), x0 to x1."""
    side = Polygon(*[_at(p, r, z, u, n) for n, u in pts], align=None)
    return extrude(Plane.YZ.offset(x0) * side, x1 - x0, dir=(1, 0, 0))


def _back(r: Rack, n: float) -> float:
    """u of the vertical line BURY behind the spine's face, at height n over a fin's top face."""
    a = slope(r)
    return n * tan(a) - BURY / cos(a)


def _fin(p: Fan, r: Rack, z: float, gap: float | None, x0: float, x1: float) -> Part:
    """The plate whose top face meets the spine at height z, from the stop (counted from the first
    gap's for the cap fin, which has no step) out `fin_l`, its back end sunk BURY into the spine, its
    two tip corners chamfered."""
    t, c = p.fin_t, p.tip_c
    tip = p.stop(r, p.gaps[0] if gap is None else gap) + p.fin_l
    pts = [(-t, _back(r, -t)), (0, _back(r, 0)), (0, tip - c), (-c, tip), (-t + c, tip), (-t, tip - c)]
    return _slab(p, r, z, pts, x0, x1)


def _step(p: Fan, r: Rack, z: float, gap: float, x0: float, x1: float) -> Part:
    """The step between the spine and a fin's stopping face, sunk 1 mm into the fin so that it is
    rounded on its own and leaves the corner at its foot sharp."""
    h, stop = p.step, p.stop(r, gap)
    return _slab(p, r, z, [(-1.0, _back(r, -1.0)), (h, _back(r, h)), (h, stop), (-1.0, stop)], x0, x1)


def make(p: Fan = DEFAULT, r: Rack = RACK, rounded: bool = True) -> Part:
    """The spine and its fins as they hang."""
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    xs = holes(2, r)
    x0, x1 = xs[0] - r.boss / 2, xs[1] + r.boss / 2
    zs = p.tops(r)
    spine = wall(x0, x1, zs[-1] + p.cap, r, p.spine_t)
    body = smooth(spine)
    for i, z in enumerate(zs):
        gap = p.gaps[-1 - i] if i < len(p.gaps) else None  # the cap fin holds no wrench
        body += smooth(_fin(p, r, z, gap, x0, x1))
        if gap is not None:
            body += smooth(_step(p, r, z, gap, x0, x1))
    return keyed(body, 2, r, rounded)


def printed() -> Part:
    return _printed(make())
