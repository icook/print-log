"""A pegboard holder for a tape measure that has a spring belt clip on its side: it hangs the tape
by its own belt clip, on a bar, and carries the tape's weight on a ledge.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nobody has printed it or put a tape on it.

How the tape goes in and comes out. The tape is held in one hand, clip side to the board. The clip's
tongue is lowered into the gap behind the bar; the clip's hook rides over the bar's top edge, which
is chamfered on both sides to find it. The tape's body then hangs in front of the bar and its bottom
meets the ledge. The bar's top is set `allowance` (1.5 mm, assumed) less than `clip_drop` above the
ledge, so the ledge is meant to take the weight just before the clip bottoms out on the bar, and
the weight does not hang on the spring clip. To take it off, lift the tape a few millimetres and
draw it out and away from the board: gravity does the rest of the holding. A low lip on the
ledge's front edge is there so the tape cannot walk off forward.

The bar stands parallel to the back wall with a gap behind it (`gap`), joined to the wall at its two
ends only; the free middle between those joins is the width the tongue passes through. The gap is
open at the top and has a floor, the ledge's slab, which runs on under the bar to the wall; the
floor is below the tongue's end by the clip's reserve of length. The gap is not open at the bottom:
the ledge is one slab from wall to lip, so the tape's load goes into the wall through the slab as
well as through the bar.

Assumed dimensions (nobody has measured the tape or its clip): `clip_drop` 50 mm, from the clip's
inside top to the tape's bottom; the tongue 22 wide, 1.5 thick, 40 long; the tape body 80 wide,
42 deep, 75 tall; the gap 4.5 mm; the allowance 1.5 mm. The bar is 3 thick, its free middle 32
wide, with two 3 mm end joins; the ledge 3 thick, 45 out from the bar's front, 60 wide, with a
2 mm lip 3 mm thick on its front edge. It spans two holes; the wall is 60 wide, as wide as
the ledge, and rises to the bar's top, 29.5 mm above the screws' axis.

Screws' heads: hidden. The wall rises above the shelf to the bar's top, z = 29.5, across the holes,
and the bar and the ledge stand in front of it, so the screws cannot be reached with the holder on. The screws go in first, the
holder slides down onto the posts after.

How it prints. Upright as it hangs, on the bed, with no supports: the wall, the bar and the end
joins are vertical plates, the ledge a slab on the bed, the lip a low wall on the slab's edge, the
bar's top two chamfers lean 45 degrees or less from upright facing up. Nothing is printed over air.

Which way the load bends it. The tape's weight acts down on the ledge's slab about 20 to 50 mm in
front of the wall: that tries to roll the ledge down at its front and pull the bar's top forward,
and it loads the keys in the pads. The bar is 3 mm thick and joined to the wall at its two ends
and to the slab along its foot. The weight is carried by the two keys, so it is not a heavy-tape holder.

Lighter variants, all by parameter, none changing the defaults above. NONE IS PRINTED.
`ledge_w`, `ledge_out`, `ledge_t`, `bar_t`, `join_w` trim the plates (the ledge may not be narrower than
the pads). `ledge_arm` over 0 swaps the one slab for two arms that wide at its sides and a window
between them, the slab staying as a 3 mm tread under the bar and the lip running across the arms'
fronts. `top_w` over 0 narrows the wall above the shelf, so the pads and the lower wall stay as wide
as the ledge. The tape's own depth (assumed 42 mm) sets how far out the ledge may stop: a ledge
shorter than about half of it lets the tape tip off forward, which no solve here checks.

`make_bar` / `printed_bar` (registered `tape-bar`) is the bar alone: the wall to the shelf, the bar and
its end joins from the bed to the shelf, no ledge, no lip. The tape's weight then hangs on its spring
clip and nothing else takes it. Screws' heads: NOT hidden. The wall and the bar stop at the shelf
(z = -8), 8 mm under the screws' axis, so no part of it is in front of a head and a driver reaches
the screws with the holder on, unlike `make`. The wall is as wide as the bar and its joins plus `wall_extra`. It
prints upright on the bed, the bar a vertical plate, with the same keyways as `make`.
"""

from dataclasses import dataclass

from build123d import Part, Plane, Polygon, Pos, extrude

from .pegblock import RACK, UNDER, holes, keyed, wall
from .pegblock import printed as _printed
from .plier_rack import BURY, Rack, _block, _rounded


@dataclass(frozen=True)
class TapeRail:
    clip_drop: float = 50.0  # from the clip's inside top to the tape's bottom (assumed)
    allowance: float = 1.5  # the bar's top stops this short of clip_drop above the ledge, so the ledge takes the weight (assumed)
    tongue_w: float = 22.0  # the clip's tongue, across (assumed)
    tongue_t: float = 1.5  # the clip's tongue, thick (assumed)
    tongue_len: float = 40.0  # the clip's tongue, from the hook down (assumed)
    gap: float = 4.5  # room behind the bar, wall to bar, for the tongue (assumed)
    bar_t: float = 3.0  # the bar's thickness, front to back
    bar_w: float = 32.0  # the bar's free middle, between the two end joins
    join_w: float = 3.0  # each end join, across
    ledge_t: float = 3.0  # the ledge's slab, thick
    ledge_out: float = 45.0  # from the bar's front to the ledge's front edge
    ledge_w: float = 60.0  # across; the wall is as wide
    lip_h: float = 2.0  # the lip's height above the slab
    lip_t: float = 3.0  # the lip's thickness, front to back
    chamfer: float = 1.0  # on the bar's top edge, each side
    ledge_arm: float = 0.0  # 0: the ledge is one slab. Over 0: two arms this wide at the slab's sides, the lip joining their fronts
    top_w: float = 0.0  # 0: the wall is one plate to the bar's top. Over 0: above the shelf it is this wide, centred
    wall_extra: float = 2.0  # the wall stands out past each side of the ledge by this much, so the rounded edges of the two do not meet
    pegs: int = 2  # holes the holder spans

    def __post_init__(self) -> None:
        if self.gap < self.tongue_t + 1.5:
            raise ValueError(f"a {self.gap} mm gap has under 1.5 mm of room round a {self.tongue_t} mm tongue")
        if self.bar_w < self.tongue_w + 4:
            raise ValueError(f"the bar's free middle is {self.bar_w} mm: the {self.tongue_w} mm tongue needs 2 mm each side")
        if not 0 <= self.allowance <= 3:
            raise ValueError("the allowance is the millimetre or two the ledge takes the weight before the clip bottoms out")
        if self.rise < self.tongue_len + 3:
            raise ValueError(f"the gap is {self.rise:.1f} mm deep above its floor: the {self.tongue_len} mm tongue needs 3 more")
        if self.chamfer * 2 >= self.bar_t - 0.8 or self.chamfer <= 0:
            raise ValueError("the bar's top chamfers must leave a 0.8 mm flat")
        if self.ledge_out <= self.lip_t + 1 or self.lip_h >= self.rise or self.lip_h < 0 or self.lip_t < 1.2:
            raise ValueError("the lip must be 1.2 mm thick or more and fit on the ledge, lower than the bar")
        if self.pegs < 1:
            raise ValueError("at least one hole")
        if self.top_w and self.top_w < self.bar_w + 2 * self.join_w:
            raise ValueError("the wall above the shelf must be as wide as the bar and its two joins")
        if self.ledge_arm and not 3 <= self.ledge_arm <= self.ledge_w / 2 - 2:
            raise ValueError("a ledge arm is 3 mm or wider and leaves a window between the arms")

    @property
    def rise(self) -> float:
        """The bar's top above the ledge's top."""
        return self.clip_drop - self.allowance


DEFAULT = TapeRail()
TREAD = 3.0  # with arms, the slab stays this far in front of the bar: the floor of the gap and the bar's foot


def geometry(p: TapeRail, r: Rack = RACK) -> dict[str, float]:
    """The planes the holder is made of, in the rack's coordinates."""
    top = r.bottom + p.ledge_t
    back = r.rear + p.gap  # the bar's back face
    front = back + p.bar_t  # its front face
    return dict(floor=top, bar_top=top + p.rise, bar_back=back, bar_front=front, ledge_front=front + p.ledge_out,
                lip_back=front + p.ledge_out - p.lip_t)


def _bar(p: TapeRail, g: dict[str, float], r: Rack, rounded: bool, z0: float | None = None) -> Part:
    """The bar and its two end joins in one piece: a U seen from above, open to the wall's side, from
    sunk in the slab to the bar's top. The bar's top edge is then chamfered on both sides across the
    free middle only, so the clip finds it."""
    inner = p.bar_w / 2
    outer = inner + p.join_w
    z0 = g["floor"] - BURY if z0 is None else z0
    z1, c = g["bar_top"], p.chamfer
    y0, y1 = r.rear - BURY, g["bar_front"]
    u = _block(-outer, outer, y0, y1, z0, z1) - _block(-inner, inner, y0 - 1, g["bar_back"], z0 - 1, z1 + 1)
    u = _rounded(u, r.edge_r) if rounded else u
    for back in (True, False):  # a triangular prism along x at each top edge, cut from the free middle
        y, d = (g["bar_back"], 1) if back else (g["bar_front"], -1)
        tri = Polygon((y - d * 0.01, z1 + 0.01), (y + d * c, z1 + 0.01), (y - d * 0.01, z1 - c), align=None)
        u -= extrude(Plane.YZ * tri, inner, both=True)  # both ways: the face's winding sets its direction
    return u


def make(p: TapeRail = DEFAULT, r: Rack = RACK, rounded: bool = True) -> Part:
    """The holder as it hangs."""
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    g = geometry(p, r)
    h = p.ledge_w / 2
    xs = holes(p.pegs, r)
    if h < max(abs(xs[0]), abs(xs[-1])) + r.boss / 2:
        raise ValueError(f"the {p.ledge_w} mm ledge is narrower than the pads over {p.pegs} holes")
    bed = r.bottom - UNDER
    if p.top_w:  # the wall's lower part to the shelf, as wide as the ledge and the pads; above it, narrower
        back = smooth(wall(-h - p.wall_extra, h + p.wall_extra, r.shelf, r))
        back += smooth(_block(-p.top_w / 2, p.top_w / 2, r.face + r.stand, r.rear, r.shelf - BURY, g["bar_top"]))
    else:
        back = smooth(wall(-h - p.wall_extra, h + p.wall_extra, g["bar_top"], r))
    if p.ledge_arm:  # a tread under the bar, two arms from it, and the lip from the bed across their fronts
        tread = g["bar_front"] + TREAD
        slab = _block(-h, h, r.rear - BURY, g["ledge_front"] - BURY, bed, g["floor"])
        slab -= _block(-h + p.ledge_arm, h - p.ledge_arm, tread, g["ledge_front"], bed - 1, g["floor"] + 1)
        lip = _block(-h, h, g["lip_back"], g["ledge_front"], bed, g["floor"] + p.lip_h)
    else:
        slab = _block(-h, h, r.rear - BURY, g["ledge_front"], bed, g["floor"])
        lip = _block(-h, h, g["lip_back"], g["ledge_front"], g["floor"] - BURY, g["floor"] + p.lip_h)
    body = back + smooth(slab) + smooth(lip) + _bar(p, g, r, rounded)
    return keyed(body, p.pegs, r, rounded)


def printed(p: TapeRail = DEFAULT, r: Rack = RACK) -> Part:
    """Resting on z = 0, as it prints."""
    return _printed(make(p, r))


def geometry_bar(p: TapeRail, r: Rack = RACK) -> dict[str, float]:
    """The planes of the bar-only holder: no ledge, the bar and its joins up from the bed to the shelf."""
    back = r.rear + p.gap
    return dict(floor=r.bottom, bar_top=r.shelf, bar_back=back, bar_front=back + p.bar_t)


def make_bar(p: TapeRail = DEFAULT, r: Rack = RACK, rounded: bool = True) -> Part:
    """The bar-only holder as it hangs: the wall to the shelf, the bar and its end joins from the bed to
    the shelf, nothing else. Of `TapeRail` it uses the gap, the bar, the joins, the chamfer, the
    tongue and `wall_extra`."""
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    g = geometry_bar(p, r)
    h = p.bar_w / 2 + p.join_w + p.wall_extra
    if h < max(abs(x) for x in holes(p.pegs, r)) + r.boss / 2:
        raise ValueError(f"the {2 * h:.1f} mm wall is narrower than the pads over {p.pegs} holes")
    back = wall(-h, h, g["bar_top"], r)
    return keyed(smooth(back) + _bar(p, g, r, rounded, z0=r.bottom - UNDER), p.pegs, r, rounded)


def printed_bar(p: TapeRail = DEFAULT, r: Rack = RACK) -> Part:
    """Resting on z = 0, as it prints."""
    return _printed(make_bar(p, r))
