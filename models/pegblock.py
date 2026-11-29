"""The keyed back every pegboard holder shares: a pad and a keyway over each hole, cut for the screw
posts of plier_rack.py, so any holder built on it slides down onto posts already on the board.
Read this instead of plier_rack.py; the geometry is there and only there, and this module calls it.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. The pads, keyways and posts are plier_rack's, whose key is
new and unproven (see its docstring); nothing here adds a dimension of its own.

Coordinates are the rack's: x across the board, y out from the board with its face at y = 0, z up
with the screws' axis at z = 0. With the default `RACK` (computed from it, not typed here):

    bed, the holder's bottom       z = -22.0    `r.bottom`; the body is built `UNDER` (2 mm) below it
    shelf, the key's top           z = -8.0     `r.shelf`; the key is 14 mm tall, `r.ring`
    posts' faces                   y = 15.7     `r.face`; a pad bears on them
    keyway depth                   2.6 mm       `r.stand`
    back wall starts at            y = 18.3     `r.face + r.stand`; `r.rear` = 20.7 is its front
    posts                          8.6 wide, from the bed up to z = 7.15 (`r.top`)
    hole spacing                   25.4 mm      `r.pitch`
    pad width                      `r.boss`, a keyway cut through the middle of it

What a body must be. A holder is a body plus `keyed`; the author writes the body, `keyed` adds
the pads and cuts the keyways. The body

  - includes a back wall from `wall(x0, x1, ...)`, which covers at least `r.boss / 2` either side
    of every hole, from the bed up to the shelf, so the pads sit wholly in it. `wall` is built
    `UNDER` below the bed and `keyed` cuts it flat; any other part of the body that reaches the
    bed is built the same way, so that no rounding or chamfer lands on the cut;
  - has nothing at y < `r.face + r.stand` anywhere. That space belongs to the posts, their keys and
    the pads. The pads and keyways are made in it; a body there fuses with them or fouls a post;
  - has nothing below the bed: the bottom of the holder is the bed at `r.bottom`;
  - is rounded by its author, if it is to be rounded: `keyed` rounds the pads and eases the bed,
    and does not round the body. Round each piece of the body on its own with
    `plier_rack._rounded(piece, r.edge_r)`, a piece's joins sunk `plier_rack.BURY` (1 mm) into its
    neighbour so the roundings are hidden, and then fuse them, as `plier_rack` does. Rounding a
    fused wall and shelf in one go fails in OpenCascade (found: the concave edges where they join).

A body MAY rise above the shelf (z > -8) as long as it stays at y >= `r.face + r.stand`: the key
and keyway end at the shelf, and the screws' heads are at z = 0, 8 mm above it. Anything of the body
in front of a screw (x within about 5 mm of a hole, z within about 5 mm of 0, at any y beyond the
posts) hides that screw's head from the driver, so it cannot be tightened with the holder on. That
is allowed, but the holder's own docstring must say it.

How it prints. Upright as it hangs, on the bed face at `r.bottom`, the key and keyway the same way
up, with no supports. So no downward-facing face of the body may lean out more than `r.overhang`
(45 degrees, assumed) from upright, and nothing may be printed over air. The test helper
`overhangs(part, r)` (tests/geometry.py) finds such faces on a sharp-edged part (`rounded=False`).
The edges on the bed are cut back `r.bed_c` (0.4 mm) at 45 degrees, so the first layer's spread
stays inside the outline; the keyways are as much wider at the bed.

`rounded` is the one switch, as in plier_rack. Rounded, `keyed` rounds each pad (`r.edge_r`),
eases the keyway's foot, and chamfers every edge of the cut part that lies on the bed
(`plier_rack._eased`). OpenCascade can fail on that chamfer for a footprint with tiny edges: a
feature on the bed narrower than about twice `r.bed_c` (0.8 mm), or two edges closer than that,
leaves nothing for the chamfer to cut into. `keyed` does not catch the failure: keep the body's
footprint on the bed to clean edges, or build it `rounded=False`.

The key is 14 mm tall, and nothing computed says how strong it is: the stress study in
plier_rack joins its pieces solid. Heavy tools should span more holes, so the load is shared by
more keys. A holder rests on its keys and its pads' faces against the posts, and is held down by
friction and weight; an upward knock lifts it off.

Use:

    from models.pegblock import RACK, UNDER, holes, keyed, printed, wall
    from models.plier_rack import _block, _rounded

    def make(r=RACK, rounded=True):
        smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece
        xs = holes(2, r)                                            # two holes, centred on x = 0
        back = wall(xs[0] - r.boss / 2, xs[1] + r.boss / 2, r=r)   # covers both pads
        stub = _block(xs[0] - 8, xs[0] + 8, r.rear - 1, r.rear + 20, r.bottom - UNDER, r.bottom + 6)
        return keyed(smooth(back) + smooth(stub), 2, r, rounded)  # the stub's back end is sunk in the wall

    printed(make())                                                 # on z = 0, as it prints
"""

from build123d import Part, Pos

from .plier_rack import RACK, UNDER, Rack, _bed, _block, _eased, _key, _on_bed, _pad, _rounded, post  # noqa: F401


def holes(pegs: int, r: Rack = RACK) -> tuple[float, ...]:
    """x of each hole a holder spans, centred on x = 0: the same as `Rack.keys` for that many pegs."""
    return tuple(i * r.pitch - (pegs - 1) * r.pitch / 2 for i in range(pegs))


def wall(x0: float, x1: float, z1: float | None = None, r: Rack = RACK, t: float | None = None) -> Part:
    """The back wall every holder starts from: from y = r.face + r.stand, `t` thick (default
    `r.plate_t`), x0 to x1, from `UNDER` below the bed up to z1 (default `r.shelf`). Cover at
    least `r.boss / 2` either side of every hole, up to the shelf: the pads end there. A wall
    thinner than `r.plate_t` would let a pad's front through it."""
    t = r.plate_t if t is None else t
    z1 = r.shelf if z1 is None else z1
    if t < r.plate_t:
        raise ValueError(f"the back wall is {t} mm thick; the pads behind it assume {r.plate_t} mm")
    if z1 < r.shelf:
        raise ValueError(f"the back wall stops at z = {z1}, under the shelf at {r.shelf}, where the pads end")
    y = r.face + r.stand
    return _block(x0, x1, y, y + t, r.bottom - UNDER, z1)


def keyed(body: Part, pegs: int, r: Rack = RACK, rounded: bool = True) -> Part:
    """Body + a pad over each hole (rounded when `rounded`), cut off at the bed, the bed's edges
    eased when `rounded`, and a keyway through each pad. The holder as it hangs. What plier_rack's
    `block` does after its loops."""
    xs = holes(pegs, r)
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    part = body
    for x in xs:
        part += smooth(_pad(r, x, r.boss, r.face))
    part = _eased(_bed(part, r), r, rounded)
    for x in xs:  # through the pad from the bed to its top, and no further into the wall than the pad
        way = _key(r, x, r.key_grow, r.stand, r.face - 1, r.shelf + 1, r.bed_c if rounded else 0.0)
        part -= way + Pos(0, 0, -1) * way  # and on through the bed
    return part


def posts(pegs: int, r: Rack = RACK) -> Part:
    """A post with its key over every hole, as they sit on the board: what a holder must clear and
    slide onto. For fit checks."""
    one = post(r)
    return sum((Pos(x, 0, 0) * one for x in holes(pegs, r)[1:]), Pos(holes(pegs, r)[0], 0, 0) * one)


def printed(part: Part) -> Part:
    """Resting on z = 0, as it prints."""
    return _on_bed(part)
