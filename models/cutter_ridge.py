"""A knife-edge ridge for flush cutters and wire strippers: a horizontal rail standing off in front
of the back wall, its top a sharp roof; the tools are opened slightly and draped over it, jaws up.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nobody has printed it or hung a tool on it.

How the tool goes in and comes out. Open the pliers a little, hold them jaws up over the rail from
above, and lower them: the pivot comes to rest on the peak, one handle hangs down behind the rail,
in the clear space between rail and wall, and the other hangs down in front. The two handles
straddle the ridge, and that, with gravity, keeps the tool there; nothing grips. It lifts straight
off with one hand. Several tools sit side by side along the rail. The roof is 60 degrees included,
so a tool that is a little off centre slides down a slope until a handle meets the rail.

Assumed, not measured (all tool dimensions are guesses): the thickest handle 12 mm; a tool 15 mm
wide along the rail; three or four tools along 60 mm of rail. The rail, the roof angle, the peak's
rounding (0.6 mm, so it does not cut into a hand's grip on a handle; if that rounding fails to
build, flatten the peak 0.8 mm wide instead) and the arms are chosen, not measured.

How it prints. Upright as it hangs, on the bed at z = -22, no supports: the back wall, the rail and
the two end arms are walls standing on the bed, and the roof's slopes face up. The rail's end faces
and the arms' tops are vertical or flat. The space behind the rail is open at top and bottom, so the
rear handle drops through it.

The screws' heads: nothing of the body is within reach of a screw. The wall stops at the shelf
(z = -8), the arms at z = -7 and the rail at z = -6, all under the screws' axis at z = 0, so the
heads are not covered; the tools hung on the rail are, however, in front of them when in place.
Rounding: the wall and the pads are rounded; the arms and the rail are sharp-edged but for the
peak's own rounding and the 0.4 mm chamfer on the bed (rounding them with the wall failed in the
bed chamfer).

Which way the load bends it: a tool's weight rests on the peak and pushes the rail down and, as the
tool leans, sideways; the rail is held to the wall only by its two end arms, so a load on the
middle of the rail bends it toward the bed and the arms in their own plane. A tool's rear handle
pressing on the wall is carried by the wall itself, against the posts.
"""

from dataclasses import dataclass
from math import cos, radians, sin, tan

from build123d import BuildLine, BuildSketch, CenterArc, Part, Plane, Polyline, Pos, extrude, make_face

from .pegblock import RACK, UNDER, Rack, holes, keyed, wall
from .pegblock import printed as _printed
from .plier_rack import BURY, _block, _rounded


@dataclass(frozen=True)
class Ridge:
    pegs: int = 3  # holes the holder spans (chosen)
    gap: float = 16.0  # clear space from the wall's front to the rail's back for the rear handle (assumed: 12 mm thick handle plus room)
    handle_t: float = 12.0  # thickest handle the gap is meant for (assumed)
    rail_w: float = 6.0  # the rail's width at its base, front to back (chosen)
    peak_angle: float = 60.0  # the roof's included angle, so each slope is half of this from upright (chosen)
    peak_r: float = 0.6  # rounding of the peak so it does not cut a handle's grip; 0 for a sharp edge (chosen)
    peak_z: float = -6.0  # the highest point of the rail (chosen); the rail is this far above the bed less r.bottom
    clear: float = 60.0  # between the end arms: room for three or four tools of 15 mm (assumed)
    arm_t: float = 3.0  # the end arms' thickness along the rail (chosen)
    arm_top: float = -7.0  # top of the end arms; they must not stand above the peak (chosen)

    def __post_init__(self) -> None:
        if not 20 <= self.peak_angle <= 90 or self.peak_r < 0:
            raise ValueError("the roof's included angle must be 20 to 90 degrees and its rounding not negative")
        if self.gap < self.handle_t + 2:
            raise ValueError(f"a {self.gap} mm gap leaves under 2 mm round a {self.handle_t} mm handle")
        if self.arm_top > self.peak_z:
            raise ValueError("the end arms must not stand above the peak")
        if self.arm_t < 1.5 or self.clear < 15 or self.rail_w < 3:
            raise ValueError("an arm under 1.5 mm, a rail under 3 mm or a clear length under 15 mm is not a part")
        if self.pegs < 1:
            raise ValueError("at least one hole")
        if self.drop > self.peak_z - RACK.bottom - 2 or self.peak_r > self.rail_w / 4:
            raise ValueError("the roof must be lower than the rail's top and its rounding a good deal less than the rail's width")

    @property
    def slope(self) -> float:
        """Each roof slope's lean from upright, in degrees."""
        return self.peak_angle / 2

    @property
    def drop(self) -> float:
        """From the roof's sharp apex down to where the slopes meet the rail's vertical sides."""
        return self.rail_w / 2 / tan(radians(self.slope))

    @property
    def length(self) -> float:
        """The rail's length, and so the body's width: the clear length and an arm each end."""
        return self.clear + 2 * self.arm_t


DEFAULT = Ridge()


def _rail(p: Ridge, r: Rack, yc: float) -> Part:
    """The rail's section (a vertical-sided post with a roof, peak rounded) extruded along x, centred
    on x = 0 at y = yc, from UNDER below the bed to its peak at p.peak_z."""
    a = radians(p.slope)
    rho = p.peak_r
    top = p.peak_z
    apex = top + (rho / sin(a) - rho)  # a sharp apex above the rounded top
    hw, z0 = p.rail_w / 2, r.bottom - UNDER
    with BuildSketch(Plane.YZ) as sk:
        with BuildLine():
            shoulder = apex - p.drop
            if rho > 0:
                zc = apex - rho / sin(a)  # the arc's centre; it meets each slope at 90 degrees to it
                t = (rho * cos(a), zc + rho * sin(a))  # tangent point on the +y slope
                Polyline((yc - hw, z0), (yc + hw, z0), (yc + hw, shoulder), (yc + t[0], t[1]))
                CenterArc((yc, zc), rho, p.slope, 180 - 2 * p.slope)
                Polyline((yc - t[0], t[1]), (yc - hw, shoulder), (yc - hw, z0))
            else:
                Polyline((yc - hw, z0), (yc + hw, z0), (yc + hw, shoulder), (yc, apex), (yc - hw, shoulder), (yc - hw, z0))
        make_face()
    return Pos(-p.length / 2, 0, 0) * extrude(sk.sketch, p.length)


def make(p: Ridge = DEFAULT, r: Rack = RACK, rounded: bool = True) -> Part:
    """The holder as it hangs, on the bed at r.bottom."""
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    half = p.length / 2
    x_wall = max(half, max(abs(x) for x in holes(p.pegs, r)) + r.boss / 2)
    back = wall(-x_wall, x_wall, r=r)
    yc = r.rear + p.gap + p.rail_w / 2
    rail = _rail(p, r, yc)
    z0 = r.bottom - UNDER
    arm = lambda x0: _block(x0, x0 + p.arm_t, r.rear - BURY, yc, z0, p.arm_top)  # noqa: E731
    body = smooth(back) + arm(-half) + arm(half - p.arm_t) + rail
    return keyed(body, p.pegs, r, rounded)


def printed() -> Part:
    return _printed(make())
