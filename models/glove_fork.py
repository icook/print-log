"""A row of A-frames for drying palm-dipped cotton work gloves, one glove to a frame, cuff down and
fingers up over the frame so the cuff is held open, water runs out of the cuff and air reaches the inside.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nobody has printed it or put a glove on it.

How a glove goes on and off. Slide the cuff down over the frame's tip and on down its legs until the
cuff is stretched on the wider part: the glove hangs from the legs, its fingers up. Pull it up and off
the tip. The frame is open between its legs, so air goes through, and nothing in it holds water: the legs
are narrow, rounded bars that lean over and shed it, and the wall's top is the only flat face that
faces up (2.4 mm wide).

Shape. Each frame is a flat A, a plane leaning out from the wall at `lean` degrees from upright: the
two legs are `base_w` apart outside to outside at the wall and converge in the plane to a rounded tip
`tip_w` wide, `length` measured in the plane from the wall to the tip's top. The window between the legs
is closed at the top by a gable, two faces `gable` degrees from level in the plane, not a flat bridge,
and not an arch, whose crown would face too steeply down. Legs are `leg_w` wide in the plane by `leg_t`
thick, edges rounded `edge` so the knit does not catch. Frames stand `pitch_holes` holes apart on one
keyed back wall, which is raised above the shelf to root the legs in: the legs' roots are sunk `BURY`
into the wall.

Assumed, not measured, all fields below: the sizes above (a work glove's cuff stretching over a frame
64 wide at the root is a guess), the lean, the leg section and the gable.

Printing. Upright as it hangs, on the bed face at `r.bottom`, with no supports. A frame's plane leans
out at `lean` from upright, so its underside's normal tips `lean` below level: up to 45 degrees
(`r.overhang`) prints without support, and a steeper lean is refused. The window's gable and the legs' inner edges are checked the same way. The
slab of each frame is a tilted extrusion: its stair-stepped layers show on the underside. PETG, partly
spray-painted: edges are rounded.

Hidden screws. The back wall is raised to just above where the legs root, which hides the screws'
heads (z = 0) from the driver: the holder cannot be tightened on the board while it hangs.

Which way the load bends it. A wet glove's weight hangs on the legs as a downward load at the cuff, a
long lever (the frame reaches about 110 mm out): it pulls each leg's root and the wall's top away from
the board, which the keys take as an upward-and-outward pull at the top. A glove's tug as it is pulled
off pulls the same way, harder. Nothing computed says how strong this is.
"""

from dataclasses import dataclass
from math import cos, hypot, radians, sin, sqrt, tan

from build123d import BuildLine, BuildSketch, Line, Part, Polygon, Pos, Rotation, ThreePointArc, extrude, make_face

from .pegblock import RACK, UNDER, holes, keyed, printed as _printed, wall
from .plier_rack import BURY, Rack, _block, _rounded

EXT = 8.0  # the frame's outline runs this far past its root, into the wall, to be cut off there
SIDE = 3.0  # the wall reaches this far past the outermost leg, for the leg's roots to sit well inside


@dataclass(frozen=True)
class GloveFork:
    forks: int = 4  # frames in a row
    pitch_holes: int = 3  # holes between frames' centres: 76.2 mm
    base_w: float = 64.0  # legs outside to outside at the wall (assumed)
    tip_w: float = 24.0  # the tip's width, outside to outside (assumed)
    length: float = 170.0  # from the wall to the tip's top, along the frame (assumed)
    lean: float = 40.0  # the frame's plane from upright, degrees (assumed)
    leg_w: float = 8.0  # a leg's width in the plane (assumed)
    leg_t: float = 6.0  # the frame's thickness across the plane (assumed)
    gable: float = 35.0  # each face of the window's roof from level in the plane, degrees (assumed)
    cap: float = 9.0  # the solid above the window's roof, in the plane (assumed)
    edge: float = 1.5  # roundings of the frame's edges (assumed)
    root_z: float = RACK.shelf + 6.0  # the frame's middle where it leaves the wall's face (assumed)
    gap: float = 10.0  # the least air between neighbouring frames at their roots

    def __post_init__(self) -> None:
        if self.forks < 1 or self.pitch_holes < 1:
            raise ValueError("at least one frame, a hole apart or more")
        if not 0 < self.lean <= RACK.overhang:
            raise ValueError(f"a frame {self.lean} degrees from upright has an underside past the printable {RACK.overhang} degrees")
        if not 0 < self.gable < 90:
            raise ValueError("the window's roof must lean")
        if cos(radians(self.gable)) * cos(radians(self.lean)) > sin(radians(RACK.overhang)):
            raise ValueError("the window's roof would face down more steeply than the printable overhang")
        if self.tip_w >= self.base_w or self.tip_w < 2 * self.leg_w + 4:
            raise ValueError("legs must converge, to a tip wide enough for both legs and a window")
        if self.leg_w < 6 or self.leg_t < 4 or self.edge * 2 >= min(self.leg_w, self.leg_t):
            raise ValueError("legs under 6 x 4 mm, or roundings that leave no flat, will not do")
        if self.length < self.base_w:
            raise ValueError("a frame shorter than it is wide is no A")
        if self.pitch - self.base_w < self.gap:
            raise ValueError(f"frames {self.pitch} mm apart leave {self.pitch - self.base_w:.1f} mm between roots; {self.gap} needed")

    @property
    def pitch(self) -> float:
        return self.pitch_holes * RACK.pitch

    @property
    def pegs(self) -> int:
        """Holes the wall spans: enough for its pads' coverage to reach the outermost leg's outside."""
        reach = (self.forks - 1) * self.pitch / 2 + self.base_w / 2
        n = 1
        while (n - 1) * RACK.pitch / 2 + RACK.boss / 2 < reach:
            n += 1
        return n

    @property
    def wall_top(self) -> float:
        """High enough for a frame's whole cross-section where it leaves the wall."""
        return self.root_z + self.leg_t / 2 / sin(radians(self.lean)) + 1.5

    @property
    def tip(self) -> tuple[float, float]:
        """y and z of the tip's top, on the frame's middle line, the sharp-edged build."""
        L = radians(self.lean)
        return RACK.rear + self.length * sin(L), self.root_z + self.length * cos(L)


DEFAULT = GloveFork()


def fork_xs(p: GloveFork = DEFAULT) -> tuple[float, ...]:
    return tuple(i * p.pitch - (p.forks - 1) * p.pitch / 2 for i in range(p.forks))


def _tangent(q, c, rho):
    """The tangent from q to the circle at c of radius rho that touches its right side."""
    wx, wy = q[0] - c[0], q[1] - c[1]
    d2 = wx * wx + wy * wy
    k = rho * sqrt(d2 - rho * rho) / d2
    pts = [(c[0] + rho * rho / d2 * wx + s * k * -wy, c[1] + rho * rho / d2 * wy + s * k * wx) for s in (1, -1)]
    return max(pts, key=lambda t: t[0])


def outline(p: GloveFork = DEFAULT):
    """The frame's plan in its own plane: (outer points, window points), x across and y up the frame
    from the wall, each from the right-hand root round to the left. The outer outline is two tangent
    legs and a round tip; the window is bounded by the legs' inner edges and a gable."""
    rho = p.tip_w / 2
    c = (0.0, p.length - rho)
    q = (p.base_w / 2, 0.0)
    t = _tangent(q, c, rho)
    dx, dy = t[0] - q[0], t[1] - q[1]
    n = hypot(dx, dy)
    dx, dy = dx / n, dy / n  # the right leg's direction, up and in
    inx, iny = -dy, dx  # unit normal pointing into the frame, to the left of the direction... checked below
    if inx > 0:
        inx, iny = -inx, -iny
    ox, oy = q[0] + inx * p.leg_w, q[1] + iny * p.leg_w  # the inner edge of the right leg passes through here
    apex = p.length - p.cap
    g = tan(radians(p.gable))
    # inner edge: (ox, oy) + u (dx, dy); gable: y = apex - x g. Solve x = ox + u dx, y = oy + u dy.
    u = (apex - g * ox - oy) / (dy + g * dx)
    v = (ox + u * dx, oy + u * dy)
    below = (ox - EXT * dx, oy - EXT * dy)
    root = (q[0] - EXT * dx, q[1] - EXT * dy)
    outer = [root, t, (0.0, p.length), (-t[0], t[1]), (-root[0], root[1])]
    window = [below, v, (0.0, apex), (-v[0], v[1]), (-below[0], below[1])]
    return outer, window


def _frame(p: GloveFork, rounded: bool) -> Part:
    """One frame, upright in its own plane (x across, y up it, z across the thickness), rounded."""
    outer, window = outline(p)
    with BuildSketch() as sk:
        with BuildLine():
            Line(outer[0], outer[1])
            ThreePointArc(outer[1], outer[2], outer[3])
            Line(outer[3], outer[4])
            Line(outer[4], outer[0])
        make_face()
    body = extrude(sk.sketch, p.leg_t / 2, both=True)
    win = extrude(Polygon(*window, align=None), p.leg_t, both=True)
    frame = body - win
    return _rounded(frame, p.edge) if rounded else frame


def make(p: GloveFork = DEFAULT, r: Rack = RACK, rounded: bool = True) -> Part:
    """The holder as it hangs."""
    half = (p.pegs - 1) * r.pitch / 2 + r.boss / 2
    half = max(half, (p.forks - 1) * p.pitch / 2 + p.base_w / 2 + SIDE)
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    back = smooth(wall(-half, half, z1=p.wall_top, r=r))
    one = _frame(p, rounded)
    tilt = Rotation(90 - p.lean, 0, 0)  # the plane's y axis goes to (0, sin lean, cos lean)
    keep = _block(-500, 500, r.rear - BURY, r.rear + 500, r.bottom, r.rear + 500)  # nothing behind the wall's front but BURY
    body = back
    for x in fork_xs(p):
        body += (Pos(x, r.rear, p.root_z) * tilt * one) & keep
    return keyed(body, p.pegs, r, rounded)


def printed() -> Part:
    """On z = 0, as it prints."""
    return _printed(make())
