"""A rail of the pegboard posts' keys for a wall with no pegboard: a strip screwed to solid wood
with wood screws, carrying a row of keys at the posts' pitch and in the rack's own coordinates, so
any holder built on `pegblock.keyed` slides down onto it unchanged. For hanging the holders above a
utility sink.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. The keys are plier_rack's, whose key is new and unproven
(see its docstring); the rail calls `plier_rack._key` and adds no key dimension of its own. The wall,
the screws and the strip's thickness are assumed, not measured. Nothing printed yet.

Coordinates are the rack's (see pegblock.py): x across, y out from the wall, z up with the posts'
screws at z = 0. The strip's face is at y = `r.face` (where a post's face is, so a holder's pads
bear on it exactly as on posts); its back, `thick` behind that, is the face that goes against the
wood. Its height is a post's, from the bed at `r.bottom` up to `r.top`, and its keys stand on its
face from the bed up to `r.shelf`, as a post's key does. It is `keys` keys at `r.pitch` centred on
x = 0, `margin` of strip beyond the first and last hole.

Wood screws. Each is a countersunk hole along y at z = 0 (where a post's screw is: above the keys,
which end at `r.shelf`, so a holder never covers one) at the x of some of the keys, `screws` of them
spread evenly along the rail, the first and last at its end keys. Assumed, all of them: a #8 flat
head wood screw, 4.5 mm clearance hole, 8.5 mm head, 82 degree cone. The head sits flush with the
face (y = `r.face`), its cone `sink` deep (about 2.3 mm); `thick` is validated to leave at least 3 mm
of solid behind the cone. A holder's pads reach z = `r.shelf` and no higher, so they never reach the
heads. The screws' length, and whether the wood holds them, is for the person at the wall.

How it prints. Upright as the posts print: standing on the bed face at `r.bottom`, the keys widening
toward the bed so each is cut back where it meets the bed, no supports; the strip is the posts' own
cross-section, only wider in x, and `printed()` rests it on z = 0. At the default 13 keys it is
about 320 mm long: bigger than a bed of the usual 256 mm may allow, so it may have to lie along the
bed's diagonal (the bed's size is not measured). Or print it in two rails of fewer keys: any `keys`
and `screws` is allowed. The countersinks' and holes' tops are the only things printed over air:
the bores' roofs are small bridges and the cones lean past 45 degrees; expect some drooping there.

Load. A holder hangs on the keys by its weight and pulls out and down on the strip. The wood
screws take the pull in shear along z at their heads' cones and in tension out of the wall; between
them the strip is a beam from screw to screw carrying the holder's pulls, which bends it about the
x axis, its thin direction: a strip 8 mm thick spans the spacing between two screws, about 100 mm
at the defaults. Add screws or thickness for a heavy holder. Nothing computed here says the rail
holds.

Use:

    from models.key_rail import RAIL, make, printed
    printed(make(Rail(keys=7, screws=3)))
"""

from dataclasses import dataclass
from math import radians, tan

from build123d import Cylinder, Part, Pos, Rot

from .pegblock import RACK, UNDER, Rack, _bed, _block, _eased, _key, _on_bed, _rounded
from .plier_rack import BURY, _turned


@dataclass(frozen=True)
class Rail:
    keys: int = 13  # keys on the rail, at the rack's pitch, centred on x = 0: 13 is about 320 mm
    margin: float = 7.5  # strip beyond the first and last hole; at least r.boss / 2 (7.0), checked in `make`
    thick: float = 8.0  # the strip's depth, from its back (against the wood) to its face (assumed)
    screws: int = 4  # wood screws, at the x of keys spread evenly, the first and last at the end keys
    shank_d: float = 4.5  # clearance hole for a #8 flat-head wood screw (assumed)
    head_d: float = 8.5  # its head, at the face (assumed)
    head_angle: float = 82.0  # across the head's cone (assumed)
    behind: float = 3.0  # least solid to leave behind the cone

    def __post_init__(self) -> None:
        if self.keys < 1 or self.margin <= 0 or self.thick <= 0:
            raise ValueError("at least one key, and a margin and a thickness over 0")
        if not 2 <= self.screws <= self.keys:
            raise ValueError(f"{self.screws} screws: at least 2, and no more than one at each of the {self.keys} keys")
        if not 0 < self.shank_d < self.head_d or not 0 < self.head_angle < 180:
            raise ValueError("the head must be wider than the shank, and the cone's angle between 0 and 180")
        if self.thick - self.sink < self.behind:
            raise ValueError(f"{self.thick} mm thick leaves {self.thick - self.sink:.1f} mm behind the "
                             f"{self.sink:.1f} mm countersink; at least {self.behind} mm needed")

    @property
    def sink(self) -> float:
        """Depth of the countersink: the head's cone from its rim down to the shank."""
        return (self.head_d - self.shank_d) / 2 / tan(radians(self.head_angle / 2))

    def key_xs(self, r: Rack = RACK) -> tuple[float, ...]:
        """Where the keys are: the holes of a holder that spans `keys` pegs."""
        return tuple(i * r.pitch - (self.keys - 1) * r.pitch / 2 for i in range(self.keys))

    def screw_xs(self, r: Rack = RACK) -> tuple[float, ...]:
        """The keys whose x has a wood screw: spread evenly, the first and last included."""
        xs, last = self.key_xs(r), self.keys - 1
        return tuple(xs[round(i * last / (self.screws - 1))] for i in range(self.screws))

    def x_range(self, r: Rack = RACK) -> tuple[float, float]:
        xs = self.key_xs(r)
        return xs[0] - self.margin, xs[-1] + self.margin


RAIL = Rail()


def _check(p: Rail, r: Rack) -> None:
    if p.margin < r.boss / 2:
        raise ValueError(f"the margin {p.margin} is under {r.boss / 2:.1f} mm, half a pad: a holder's end pad would hang off")
    if p.head_d / 2 + 1 > r.top or -p.head_d / 2 - 1 < r.shelf:
        raise ValueError("the head's cone must clear the keys' top (the shelf) and the strip's top by 1 mm")
    if p.head_d / 2 > p.margin:
        raise ValueError("a head at an end key would overhang the strip's end")


def _holes(p: Rail, r: Rack) -> Part:
    """What the wood screws take: the shank through the strip and a head's cone in its face, carried
    1 mm out past the face at the same slope."""
    slope = tan(radians(p.head_angle / 2))
    cut = None
    for x in p.screw_xs(r):
        one = Pos(x, r.face - p.thick / 2, 0) * Rot(90, 0, 0) * Cylinder(p.shank_d / 2, p.thick + 2)
        one += Pos(x, 0, 0) * _turned([(r.face - p.sink, 0), (r.face - p.sink, p.shank_d / 2),
                                       (r.face + 1, p.head_d / 2 + slope), (r.face + 1, 0)])
        cut = one if cut is None else cut + one
    return cut


def make(p: Rail = RAIL, r: Rack = RACK, rounded: bool = True) -> Part:
    """The rail as it is fixed to the wall: the strip, the keys on its face, the screw holes."""
    _check(p, r)
    x0, x1 = p.x_range(r)
    strip = _block(x0, x1, r.face - p.thick, r.face, r.bottom - UNDER, r.top)
    part = _rounded(strip, r.edge_r) if rounded else strip
    part = _eased(_bed(part, r), r, rounded)
    for x in p.key_xs(r):  # a post's own key, over the same z range, sunk into the strip
        part += _key(r, x, 0.0, r.key_d, r.face - BURY, r.shelf, -r.bed_c if rounded else 0.0)
    return part - _holes(p, r)


def printed(p: Rail = RAIL, r: Rack = RACK) -> Part:
    """Resting on z = 0, as it prints."""
    return _on_bed(make(p, r))
