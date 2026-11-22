"""Inchworm: a grooved rope humped up mid-step, sitting on the cable.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED, and not yet judged on the wall. Coordinates and print
orientation: see relief.py. Printed on its back with no supports.

The body is one rope of half-elliptical section following the spine, with a domed head at the front
end. The segments are shallow grooves cut across the rope. They are 0.8 mm wide, two passes of a
0.4 mm nozzle; whether they show in white is for the print to say. The mount socket is in the back
of the flat front, along the rope's middle. The rope is only 4 mm wide, so the socket's side walls
are thin where a groove crosses them.
"""

from dataclasses import dataclass, field

from build123d import Bezier, Cylinder, Line, Part, Plane, Pos, Rectangle, Vector, Wire, extrude

from .relief import Seat, dome, rope, seated, socket_at, socketed

# The spine, as (x, y) control points, for a rope ROPE_W wide whose bottom edge is on y = 0.
# A flat tail, the hump (one cubic Bezier), a flat front, and the neck lifting the head.
ROPE_W = 4.0
HALF_W = ROPE_W / 2
TAIL = [(-13.0, HALF_W), (-6.5, HALF_W)]
HUMP = [(-6.5, HALF_W), (-8.0, 12.8), (5.5, 12.8), (4.0, HALF_W)]
FRONT = [(4.0, HALF_W), (12.0, HALF_W)]
NECK = [(12.0, HALF_W), (14.2, HALF_W), (15.6, 3.4), (15.8, 5.4)]
HEAD = (16.0, 6.2)
SOCKET = socket_at((FRONT[0][0] + FRONT[1][0]) / 2)  # the mount socket, in the middle of the flat front
EYE = (17.0, 6.9)


@dataclass(frozen=True)
class InchwormParams:
    seat: Seat = field(default_factory=Seat)
    rope_h: float = 4.5  # how far the body stands off the wall
    head_r: float = 2.5
    head_h: float = 5.3
    groove_w: float = 0.8
    groove_depth: float = 0.6
    pitch: float = 2.7  # spacing of the grooves along the spine
    eye_d: float = 1.0  # a dimple, not a hole
    eye_depth: float = 0.6

    def __post_init__(self) -> None:
        if self.groove_depth >= min(ROPE_W / 2, self.rope_h) - 0.8:
            raise ValueError("grooves this deep leave under 0.8 mm of body")


def _spine() -> list:
    return [Line(*TAIL), Bezier(*HUMP), Line(*FRONT), Bezier(*NECK)]


def _groove_cutters(p: InchwormParams) -> Part:
    """Thin slabs across the spine, one every pitch, each just bigger than the rope's section.

    Just bigger, because a slab that reaches the next stretch of rope cuts a sliver loose there.
    """
    spine = Wire(_spine())
    count = int(spine.length // p.pitch)
    slabs = None
    for i in range(1, count):
        t = i * p.pitch / spine.length
        tangent = spine % t
        across = Vector(0, 0, 1).cross(tangent)
        face = Plane(origin=spine @ t, x_dir=across, z_dir=tangent) * Rectangle(ROPE_W + 1, 2 * p.rope_h + 1)
        slab = extrude(face, p.groove_w / 2, both=True)
        slabs = slab if slabs is None else slabs + slab
    return slabs


def make(p: InchwormParams = InchwormParams()) -> Part:
    body = rope(_spine(), ROPE_W, p.rope_h)
    skin = body - rope(_spine(), ROPE_W - 2 * p.groove_depth, p.rope_h - p.groove_depth)
    body -= skin & _groove_cutters(p)

    head = Pos(*HEAD) * dome(p.head_r, p.head_h)
    eye = Pos(*EYE, p.head_h) * Cylinder(p.eye_d / 2, 2 * p.head_h)
    eye &= Pos(*HEAD) * (dome(p.head_r, p.head_h) - dome(p.head_r - p.eye_depth, p.head_h - p.eye_depth))
    return socketed(seated(body + head - eye, p.seat), SOCKET)
