"""A cantilevered T-bar for bar clamps and F-clamps: one rail standing straight out from the middle
of the back wall, level, with an upright stop at its front end. Clamps hang on it by the fixed jaw
hooked over the rail, bars hanging down, stacked one in front of the other along the rail.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Every tool dimension below is ASSUMED: nobody has measured
the clamps.

Use. Lift a clamp, set its fixed jaw over the rail from above near the stop, and let go: the jaw
straddles the rail and gravity keeps it down, the bar hangs below on one side of the rail. Take the
next clamp in front of the last, towards the wall. The stop, 8 mm above the rail's top, keeps the
front clamp from sliding off the end. To take one off, lift it straight up. Seen from above the part
is a T: the back wall is the crossbar and the rail the stem. In plan a triangular gusset on each
side widens the rail's root towards the wall's ends; it is as tall as the rail and no taller, so it
costs nothing to print and does not stand in the way of a jaw above it.

Assumed. Rail 12 wide and 110 long from the wall's front, of which the stop takes the last 6; the
stop stands 8 above the rail's top; room for six jaws of 15 mm each between the wall and the stop
(seven would need 105 mm of the 104 there is); gussets reach 15 mm along the rail and out to the
wall's ends. The wall is `pegblock.wall` over two holes. The rail's top is 2 mm rounded along its
two long edges so that a jaw does not sit on a sharp corner.

Print. Upright, standing on the bed at z = -22 as it hangs, no supports. The rail is a solid bar
from the bed to the shelf (z = -8) and the stop rises above it at the tip; the stop's inner face is
upright and its outer top is chamfered, a face that leans back as it rises, so nothing hangs over
air. The gussets are plan shapes, extruded straight up. The screws' heads are not hidden: the rail
and the stop are 12 mm wide at x = 0, 6.7 mm clear of each hole's axis, and the gussets are no
higher than the shelf, 8 mm under the heads.

Load. The clamps' weight bends the rail down, in the plane of its layers: the layers lie flat, the
rail runs along them, and the bending stress runs along the printed lines, not across the layers,
which is the strong way for a printed part. The 14 mm key carries a long lever arm here, nearly
the rail's length with the clamps hung along it, and its strength is NOT computed: the plier_rack
stress study does not cover this load. Spanning two holes shares the pull between two keys.
"""

from dataclasses import dataclass

from build123d import Axis, Plane, Polygon, Pos, extrude, fillet, mirror

from .pegblock import RACK, UNDER, holes, keyed, wall
from .pegblock import printed as _printed
from .plier_rack import BURY, Part, Rack, _block, _rounded


@dataclass(frozen=True)
class ClampBar:
    pegs: int = 2  # holes the wall spans, a key over each
    rail_w: float = 12.0  # rail's width, across the board (assumed)
    rail_len: float = 110.0  # rail's length from the wall's front to its tip (assumed)
    stop_len: float = 6.0  # the stop's thickness, the rail's last part (assumed)
    stop_h: float = 8.0  # the stop's height above the rail's top, at its inner face (assumed)
    stop_chamfer: float = 2.0  # the stop's outer top edge is cut back this much each way (assumed)
    jaw: float = 15.0  # a clamp's fixed jaw along the rail, with its play (assumed)
    jaws: int = 6  # clamps that are to fit between the wall and the stop
    gusset_len: float = 15.0  # each gusset's reach along the rail from the wall's front (assumed)
    top_r: float = 2.0  # rounding of the rail's two top long edges (assumed)

    def __post_init__(self) -> None:
        if self.pegs < 1:
            raise ValueError("at least one hole")
        if self.rail_w < 6 or self.stop_len < 2 or self.stop_h < 2:
            raise ValueError("the rail needs 6 mm across, the stop 2 mm of thickness and 2 mm of height")
        if self.top_r * 2 >= self.rail_w or self.stop_chamfer >= min(self.stop_len, self.stop_h):
            raise ValueError("the roundings must leave a flat on the rail's top and on the stop")
        if self.jaws * self.jaw > self.room:
            raise ValueError(f"{self.jaws} jaws of {self.jaw} mm need {self.jaws * self.jaw} mm; "
                             f"{self.room} mm lie between the wall and the stop")
        if not 0 < self.gusset_len < self.room:
            raise ValueError("the gussets must reach out along the rail, and stop short of the stop")

    @property
    def room(self) -> float:
        """Rail between the wall's front and the stop's inner face."""
        return self.rail_len - self.stop_len


DEFAULT = ClampBar()


def _stop(p: ClampBar, r: Rack, rounded: bool) -> Part:
    """The stop and the rail's tip: a column from under the bed to `stop_h` above the shelf, its
    outer top edge chamfered. Drawn from the side and extruded across the rail."""
    y0 = r.rear + p.room
    y1, c, top = y0 + p.stop_len, p.stop_chamfer, r.shelf + p.stop_h
    side = Polygon((y0, r.bottom - UNDER), (y1, r.bottom - UNDER), (y1, top - c), (y1 - c, top), (y0, top), align=None)
    column = extrude(Plane.YZ * Pos(0, 0) * side.face(), p.rail_w, both=True)
    return _rounded(column, r.edge_r) if rounded else column


def _rail(p: ClampBar, r: Rack, rounded: bool) -> Part:
    """The bar from the wall to the stop's foot, the two top long edges rounded `top_r`. Its ends
    are sunk into the wall and the stop."""
    y0 = r.rear - BURY
    bar = _block(-p.rail_w / 2, p.rail_w / 2, y0, r.rear + p.room + BURY, r.bottom - UNDER, r.shelf)
    if rounded:
        bar = fillet(bar.edges().filter_by(Axis.Y).filter_by_position(Axis.Z, r.shelf - 0.1, r.shelf + 0.1), p.top_r)
    return bar


def _gussets(p: ClampBar, r: Rack, x_end: float, rounded: bool) -> Part:
    """A triangle in plan at each side of the rail's root, from the wall's end to the rail
    `gusset_len` out, as tall as the rail; its edges sunk into the wall and the rail."""
    y0, h = r.rear, r.shelf - (r.bottom - UNDER)
    w, deep = p.rail_w / 2, 2.0  # the wall is 2.4 mm thick: the gusset's outer edge is sunk 2 mm into it
    slope = p.gusset_len / (x_end - w)  # the hypotenuse, run on 1.5 mm into the rail
    tri = Polygon((x_end, y0 - deep), (x_end, y0), (w - 1.5, y0 + p.gusset_len + 1.5 * slope), (w - 1.5, y0 - deep), align=None)
    piece = extrude(Pos(0, 0, r.bottom - UNDER) * tri.face(), h)
    piece = _rounded(piece, r.edge_r) if rounded else piece
    return piece + mirror(piece, Plane.YZ)  # the other side: a mirrored face would extrude the wrong way


def make(p: ClampBar = DEFAULT, r: Rack = RACK, rounded: bool = True) -> Part:
    """The T-bar as it hangs."""
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    xs = holes(p.pegs, r)
    x0, x1 = xs[0] - r.boss / 2, xs[-1] + r.boss / 2
    back = smooth(wall(x0, x1, r=r))
    body = back + _rail(p, r, rounded) + _gussets(p, r, x1, rounded) + _stop(p, r, rounded)
    return keyed(body, p.pegs, r, rounded)


def printed() -> Part:
    """Resting on z = 0, as it prints."""
    return _printed(make())
