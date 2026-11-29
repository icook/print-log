"""A row of tapered fins for tweezers, on the pegboard's keyed back.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nobody has measured a tweezers, printed this or tried it;
every tool dimension below is assumed.

How it works. Each fin is a narrow wedge seen from the front: thin at the top, wider at the bottom,
standing out from the back wall. A tweezers is held in one hand, tips down, one leg each side of a
fin with the flat of each leg's width lying against the wall, and slid straight down. The legs are
open at the tips and close toward the joined end, so they pass the thin top of the fin without
touching it; lower down the widening fin meets the legs and spreads them a little, until the
tweezers' own spring presses them on the taper. Gravity and that grip hold it. It lifts straight
off, and the hand lets go of nothing but the tweezers.

Why a taper. Tweezers joined at one end, `joined` mm above the tips, whose legs stand `tip_gap` apart
across their outsides at the tips when relaxed, have an inside gap of (tip_gap - 2 * leg_t) * d / joined
at distance d from the joined end: with the defaults 6 mm at the tips, closing 0.067 mm per mm going
up (the outsides, tip_gap / joined, close 0.10 per mm). The fin must widen faster going down than
the legs open (fin slope > tip_gap / joined), or the legs would never meet it. With the defaults
the fin widens (7 - 1.2) / 45 = 0.129 mm per mm and the tweezers 0.10. And the fin must be wider at
the bed than the legs' inside gap at the tips, or tips resting on the bed never touch it: 7 mm
against 6. Where the legs first touch (`first_touch`): lowering the tweezers, the tips meet the
fin where it is 6 mm wide, 7.8 mm above the bed (37.2 mm below the top); tips on the bed are 1 mm
wider than relaxed (0.5 mm per leg), and the legs lie on the fin over about 16 mm up from the tips.
NOTE ON THE BRIEF'S NUMBER: if the 9 mm were the gap between the legs' insides at the tips,
a 7 mm fin could never touch them; so `tip_gap` is read as measured across the outsides of the open
tips, with the legs `leg_t` thick.

Assumed dimensions (all parameters): tweezers 120 long, legs 10 wide and 1.5 thick, tips 9 apart
across their outsides relaxed, joined 90 mm above the tips; fins 45 tall, 1.2 thick at the top, 7 at
the bed, standing 14 out from the wall's front; the top edge and the free front edge eased 0.5 mm so
a leg does not catch; 4 fins at 13 mm pitch, 6 mm apart at the bed (a leg's thickness plus 2 mm is
3.5); the holder spans 2 holes.

How it prints. Upright as it hangs, on the bed at z = -22, with no supports: each fin stands on the
bed at its widest and narrows as it rises, its sides leaning in about 3.7 degrees, and the wall is
raised with the fins so each is joined to it for its whole height. Nothing overhangs. The fins are
thin at the top (1.2 mm, a few perimeters wide); that is the weak part.

Screws. The wall and the fins stand in front of the posts' screw heads (the fins' footprint covers
x within 5 mm of both holes) and so hide them from the driver: the screws cannot be tightened with
this holder on.

Load. A pair of tweezers weighs little. The load is a sideways grip on each fin, which bends it
about its foot where it joins the wall; the fin's thin top bends most. A sideways knock on a fin
loads its root across the layers' grain: the layers lie horizontally, along the fin's width.
"""

from dataclasses import dataclass
from math import hypot

from build123d import Face, Part, Plane, Polygon, Pos, extrude, fillet

from .pegblock import RACK, UNDER, holes, keyed, wall
from .pegblock import printed as _printed
from .plier_rack import BURY, _block, _rounded, Rack


@dataclass(frozen=True)
class Fins:
    length: float = 120.0  # tweezers' overall length (assumed)
    leg_w: float = 10.0  # a leg's flat, its width: it lies against the wall (assumed)
    leg_t: float = 1.5  # a leg's thickness (assumed)
    tip_gap: float = 9.0  # across the outsides of the open tips, relaxed (assumed)
    joined: float = 90.0  # where the legs meet, above the tips (assumed)
    height: float = 45.0  # each fin from the bed to its top (assumed design)
    top_t: float = 1.2  # a fin's thickness at the top (assumed design)
    bottom_t: float = 7.0  # a fin's thickness at the bed (assumed design)
    out: float = 14.0  # a fin stands this far in front of the wall (assumed design)
    count: int = 4  # fins
    pitch: float = 13.0  # between fins, centre to centre (assumed design)
    pegs: int = 2  # holes the holder spans
    ease: float = 0.5  # rounding of a fin's top edge and free front edge (assumed)
    margin: float = 2.0  # wall beyond the outer fins' feet, each side (assumed design)
    gap_room: float = 2.0  # a fin's neighbour is a leg's thickness plus this far off at the bed

    def __post_init__(self) -> None:
        if self.count < 1 or self.pegs < 1 or self.height <= 0:
            raise ValueError("at least one fin and one hole, and a fin has a height")
        if not 0 < self.top_t < self.bottom_t:
            raise ValueError("a fin is thinner at the top than at the bed")
        if self.slope <= self.tip_gap / self.joined:
            raise ValueError(f"the fin widens {self.slope:.3f} mm per mm, the tweezers {self.tip_gap / self.joined:.3f}: "
                             "the legs would never meet it")
        if self.bottom_t <= self.inner_tip:
            raise ValueError(f"the fin is {self.bottom_t} mm at the bed, the legs {self.inner_tip} mm apart inside at the tips: "
                             "they never touch it")
        if self.pitch - self.bottom_t < self.leg_t + self.gap_room:
            raise ValueError("fins too close at the bed for a leg between them")
        if self.out < self.ease * 2 or self.ease < 0 or self.ease * 2 >= self.top_t:
            raise ValueError("the easing must be positive and under half the fin's top thickness")
        if self.tip_gap <= 2 * self.leg_t or self.joined >= self.length or self.out > 1.4 * self.leg_w:
            raise ValueError("tweezers' tips, joint or leg width out of range for the fin")

    @property
    def slope(self) -> float:
        """How much wider the fin gets per mm going down."""
        return (self.bottom_t - self.top_t) / self.height

    @property
    def inner_tip(self) -> float:
        """The legs' inside gap at the tips, relaxed."""
        return self.tip_gap - 2 * self.leg_t

    def width(self, h: float) -> float:
        """The fin's thickness h mm above the bed."""
        return self.bottom_t - self.slope * h

    def gap(self, h: float) -> float:
        """The legs' inside gap h mm above the tips, relaxed."""
        return self.inner_tip * (self.joined - h) / self.joined

    def first_touch(self) -> float:
        """Height above the bed of the fin where the relaxed tips first meet it, lowering the tweezers:
        where the fin is as wide as the tips' inside gap."""
        return (self.bottom_t - self.inner_tip) / self.slope

    def xs(self) -> tuple[float, ...]:
        """Centres of the fins, across the wall, centred on x = 0."""
        return tuple(i * self.pitch - (self.count - 1) * self.pitch / 2 for i in range(self.count))


DEFAULT = Fins()


def _fin(p: Fins, x: float, r: Rack, rounded: bool) -> Part:
    """One fin: a wedge from `UNDER` below the bed (cut off flat by `keyed`) to its top, its back sunk
    `BURY` into the wall; the top and front edges eased when `rounded`."""
    z0, z1 = r.bottom - UNDER, r.bottom + p.height
    w0, w1 = p.bottom_t + p.slope * UNDER, p.top_t
    y0, y1 = r.rear - BURY, r.rear + p.out
    outline = Polygon((x - w0 / 2, z0), (x + w0 / 2, z0), (x + w1 / 2, z1), (x - w1 / 2, z1), align=None)
    fin = extrude(Plane.XZ.offset(-y0) * Face(outline.wire()), y1 - y0, dir=(0, 1, 0))
    if not rounded:
        return fin
    keep = [e for e in fin.edges()
            if e.bounding_box().min.Y > y0 + 1e-3 and e.bounding_box().max.Z > z0 + 1e-3]  # not the back face, not the foot
    return fillet(keep, p.ease)


def make(p: Fins = DEFAULT, r: Rack = RACK, rounded: bool = True) -> Part:
    """The holder as it hangs: a wall up to the fins' tops, the fins on it, keyed to `p.pegs` holes."""
    xs = p.xs()
    reach = max(abs(xs[0]), abs(xs[-1])) + (p.bottom_t + p.slope * UNDER) / 2 + p.margin
    pads = max(abs(holes(p.pegs, r)[0]), abs(holes(p.pegs, r)[-1])) + r.boss / 2
    half = max(reach, pads)
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    body = smooth(wall(-half, half, r.bottom + p.height, r))
    for x in xs:
        body += _fin(p, x, r, rounded)
    return keyed(body, p.pegs, r, rounded)


def printed() -> Part:
    """Resting on z = 0, as it prints."""
    return _printed(make())


def legs(p: Fins, x: float, tip_z: float, r: Rack = RACK, reach: float = 60.0) -> Part:
    """Two thin slabs standing for a tweezers' legs, tips at tip_z, on the fin at x, each leg_w wide
    out from the wall's front, relaxed (the gap closes toward the joint). For the fit tests."""
    g = p.inner_tip / 2
    k = g / p.joined
    out = []
    for s in (-1, 1):
        a = (s * g, tip_z)
        b = (s * (g + p.leg_t), tip_z)
        c = (s * (g - k * reach + p.leg_t), tip_z + reach)
        d = (s * (g - k * reach), tip_z + reach)
        poly = Polygon((x + a[0], a[1]), (x + b[0], b[1]), (x + c[0], c[1]), (x + d[0], d[1]), align=None)
        out.append(extrude(Plane.XZ.offset(-r.rear) * Face(poly.wire()), p.leg_w, dir=(0, 1, 0)))
    return out[0] + out[1]
