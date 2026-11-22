"""Shared pieces for relief figures: rounded shapes printed on their back and taped to the wall.

A relief figure does not hold the cable. It goes on in one of two ways:
    on the wall    stuck just above the cable, with its bottom edge resting on the cable so that
                   it looks as if it sits there.
    on a guide     keyed onto a guide's top by the socket in its back: see mount.py. The socket
                   is SOCKET_Y in from the bottom edge, so that on a door corner the figure sits
                   beside the casing's block and not over it.

Coordinates for every relief figure (millimetres):
    x   along the cable
    y   up the wall; y = 0 is the figure's bottom edge
    z   off the wall; z = 0 is the flat back, the face that is printed on and taped

Print orientation: on the back, z up. Every shape here is convex going up, so the only overhang
is the seat, the shallow scoop where the bottom edge fits over the cable. Seat rejects a scoop
deep enough to overhang by more than 45 degrees.
"""

from dataclasses import dataclass
from math import cos, radians

from build123d import Align, Axis, Cylinder, Ellipse, Location, Part, Plane, Pos, Rectangle, Rot, Vector, revolve, sweep

from .mount import MOUNT, socket

SOCKET_Y = 2.0  # centre of a figure's socket above its bottom edge


@dataclass(frozen=True)
class Seat:
    """Where the cable runs under a figure's bottom edge."""

    cable_d: float = 6.0  # cable outer diameter, as measured
    clearance: float = 0.2  # radial gap between cable and scoop
    standoff: float = 4.4  # cable axis off the wall: the straight clip's centre_y
    sink: float = 0.8  # how far the bottom edge drops below the top of the cable

    def __post_init__(self) -> None:
        if not 0 <= self.sink <= self.bore_r * (1 - cos(radians(45))):
            raise ValueError("sink this deep makes the scoop overhang by more than 45 degrees")

    @property
    def bore_r(self) -> float:
        return self.cable_d / 2 + self.clearance

    @property
    def axis_y(self) -> float:
        """Height of the cable axis. Negative: the cable is below the figure."""
        return self.sink - self.bore_r


def cable(seat: Seat, r: float, length: float = 200.0) -> Part:
    """A straight run of cable of radius r where the seat expects it, centred on x = 0."""
    return Pos(0, seat.axis_y, seat.standoff) * Rot(0, 90, 0) * Cylinder(r, length)


def seated(part: Part, seat: Seat) -> Part:
    """Scoop the cable's path out of a figure's bottom edge."""
    return part - cable(seat, seat.bore_r)


def socket_at(x: float) -> Location:
    """A figure's mount socket: in its back, centred x along it, its long side along the cable."""
    return Pos(x, SOCKET_Y, 0)


def socketed(part: Part, at: Location) -> Part:
    return part - at * socket(MOUNT.figure_depth)


def dome(r: float, h: float) -> Part:
    """Half an ellipsoid, flat side on z = 0: radius r on the wall, standing h off it."""
    quarter = Ellipse(r, h) & Rectangle(r, h, align=(Align.MIN, Align.MIN))
    return revolve(Plane.XZ * quarter, Axis.Z, 360)


def rope(edges: list, w: float, h: float) -> Part:
    """A rope along edges drawn on the wall: w wide, standing h off it, rounded at ends and corners."""
    section = Ellipse(w / 2, h) & Rectangle(w, h, align=(Align.CENTER, Align.MIN))
    part = None
    for edge in edges:
        tangent = edge % 0
        across = Vector(0, 0, 1).cross(tangent)
        piece = sweep(Plane(origin=edge @ 0, x_dir=across, z_dir=tangent) * section, edge)
        if not piece.is_valid:
            raise ValueError("the path bends tighter than half the rope's width, so the rope folds into itself")
        part = piece if part is None else part + piece
    # Joints go on after every sweep is fused; fusing them edge by edge gives an invalid solid.
    for end in [edges[0] @ 0] + [edge @ 1 for edge in edges]:
        part += Pos(end.X, end.Y) * dome(w / 2, h)
    return part
