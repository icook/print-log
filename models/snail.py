"""Snail: a domed shell with a spiral groove on a low rounded body, sitting on the cable.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED, and not yet judged on the wall. Coordinates and print
orientation: see relief.py. Printed on its back with no supports.

The body is BODY extruded off the wall with its top edge rounded. The shell is half an ellipsoid
overlapping the body's back. The spiral is a groove 0.8 mm wide, two passes of a 0.4 mm nozzle;
whether it shows in white is for the print to say. The eye stalks lie against the wall, so they
are ridges, not free-standing rods. The mount socket is in the body's back, under the shell.
"""

from dataclasses import dataclass, field
from math import cos, pi, radians, sin

from build123d import Axis, Bezier, Line, Part, Polygon, Pos, extrude, fillet, make_face

from .relief import Seat, dome, rope, seated, socket_at, socketed

# The body's outline as (x, y), tail at the left, drawn anticlockwise from the tail tip: along the
# bottom edge, up the face and over the head, then back along the body's top to the tail.
TAIL = (-13.0, 0.0)
CHIN = (8.0, 0.0)
BODY = [
    Line(TAIL, CHIN),
    Bezier(CHIN, (12.0, 0.0), (13.3, 5.1), (13.0, 8.6)),  # face
    Bezier((13.0, 8.6), (12.8, 11.0), (9.8, 10.8), (9.6, 8.6)),  # top of the head
    Bezier((9.6, 8.6), (9.2, 5.6), (8.0, 3.6), (5.0, 3.6)),  # neck
    Line((5.0, 3.6), (-3.0, 3.6)),
    Bezier((-3.0, 3.6), (-7.0, 3.6), (-11.0, 3.4), TAIL),
]
SHELL = (-2.5, 8.4)  # centre of the shell
SOCKET = socket_at(SHELL[0])  # the mount socket, under the shell where the figure is thickest
STALKS = [((10.6, 9.0), (9.8, 14.4)), ((12.2, 9.0), (13.9, 14.2))]  # each from the head to its eye


@dataclass(frozen=True)
class SnailParams:
    seat: Seat = field(default_factory=Seat)
    shell_r: float = 6.8
    shell_h: float = 7.5  # how far the shell stands off the wall
    body_h: float = 5.0
    edge_r: float = 1.2  # rounding of the body's top edge
    groove_w: float = 0.8
    groove_depth: float = 0.8
    turns: float = 1.75  # of the spiral
    spiral_end: float = -60.0  # degrees: where the outer end of the spiral points
    stalk_w: float = 1.6
    stalk_h: float = 2.0
    eye_r: float = 1.2
    eye_h: float = 2.6

    def __post_init__(self) -> None:
        if self.groove_depth > self.shell_h / 4:
            raise ValueError("a groove over a quarter of the shell's height weakens it")
        if self.edge_r >= self.body_h:
            raise ValueError("edge_r has to be smaller than body_h")


def _spiral(p: SnailParams) -> Polygon:
    """The groove's footprint on the wall: a band of constant width, winding out from the centre."""
    r_in, r_out = 0.9, p.shell_r - 1.2
    sweep_angle = p.turns * 2 * pi
    steps = int(p.turns * 36)
    inner, outer = [], []
    for i in range(steps + 1):
        t = i / steps
        r = r_in + (r_out - r_in) * t
        a = radians(p.spiral_end) + sweep_angle * (1 - t)
        inner.append(((r - p.groove_w / 2) * cos(a), (r - p.groove_w / 2) * sin(a)))
        outer.append(((r + p.groove_w / 2) * cos(a), (r + p.groove_w / 2) * sin(a)))
    return Polygon(*inner, *reversed(outer), align=None)


def _shell(p: SnailParams) -> Part:
    shell = dome(p.shell_r, p.shell_h)
    skin = shell - dome(p.shell_r - p.groove_depth, p.shell_h - p.groove_depth)
    return shell - (extrude(_spiral(p), p.shell_h + 1) & skin)


def _body(p: SnailParams) -> Part:
    body = extrude(make_face(BODY), p.body_h)
    return fillet(body.edges().group_by(Axis.Z)[-1], p.edge_r)


def make(p: SnailParams = SnailParams()) -> Part:
    part = _body(p) + Pos(*SHELL) * _shell(p)
    for root, eye in STALKS:
        part += rope([Line(root, eye)], p.stalk_w, p.stalk_h)
        part += Pos(*eye) * dome(p.eye_r, p.eye_h)
    return socketed(seated(part, p.seat), SOCKET)
