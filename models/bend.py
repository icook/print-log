"""Bend guides: parts that carry one round cable through a 90 degree turn.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nothing here has been printed or tried on the cable, and
the idea they share is itself unproven.

The idea: none of these is a snap clip. A stiff cable held in an arc pushes toward the inside of
the bend at the middle of the arc. So each guide is a cove on the inside of the bend with a lip
that curls over the cable, and the cable's own push seats it under the lip. Nothing flexes. At the
two ends of the arc the push is the other way, outward, so each guide wants a straight clip a few
centimetres away on either side.

The cove and the cable's height off the wall are those of the published clip that was printed as
the baseline and fits the cable: a 6.05 mm bore with its axis 4.525 mm off the wall.

    turn             The door inside corner: where the baseboard meets a door casing and the
                     cable turns up the casing, staying on the one wall. A strip on the inside
                     of the bend, no wider than the cable and its fence, with a flat back stuck
                     to the wall. The corner the cable cuts across is left open. Its fence has
                     a rounded shoulder and rolls down to the plate at each end, so no square
                     edge shows. It is too narrow for an adornment socket.
    concave_corner   The wall corner: an inside corner where two walls meet. A cap that fills
                     the corner over the cable, with a flat taped to each wall. The cable is
                     underneath, in a trough that opens downward, and rests on a lip at the
                     foot of the cap's room side. What shows is the top and the room side, and
                     their edges are rounded. The cable pulls away from the corner, so the
                     tape carries the load. Two sockets in the top take an adornment: see
                     mount.py. Fitting: cable first, then hook the lip under the cable and
                     press the cap up into the corner.

The corner that sticks out at the top of a door casing is in outside_corner.py.

Cat6 wants a bend no tighter than four cable diameters, so the cable cannot follow a corner
closely: it cuts across it.

Section coordinates, used by every helper below (millimetres):
    r   distance from the bend axis; the inside of the bend is toward smaller r
    h   along the bend axis, from the face the part is printed on

Print orientation: as modelled, z up, on the z = 0 face, with no supports.
    turn             on its flat back. The lip is the only overhang and stops at 45 degrees.
    concave_corner   as it is mounted, on its open underside, so that the rounded top is printed
                     last. The lip is on the bed. The top half of the cove and the roof of the
                     trough are an unsupported span of about 7 mm between the room side and the
                     wall side, which the printer has to bridge.
"""

from dataclasses import dataclass
from math import cos, radians, sin, sqrt

from build123d import (
    Align, Axis, Box, Circle, Cylinder, Location, Part, Plane, Polygon, Pos, Rectangle, Rot, Sketch,
    extrude, fillet, revolve,
)

from .mount import MOUNT, socket

MIN = (Align.MIN, Align.MIN)
FAR = 200.0  # larger than any part here; used for half-planes


@dataclass(frozen=True)
class BendParams:
    cable_d: float = 6.0  # cable outer diameter, as measured
    clearance: float = 0.025  # radial gap between cable and cove: the baseline clip's 6.05 mm bore
    bend_r: float = 25.0  # inside radius of the bend, measured to the cable's surface
    base_t: float = 1.5  # material under the cable: the baseline clip's plate
    wall: float = 1.6  # fence thickness on the inside of the bend (turn and concave corner)
    lip_wrap: float = 45.0  # degrees the lip curls over the cable; 45 is the support-free limit
    lip_t: float = 1.0  # lip thickness at its tip
    standoff: float = 4.525  # cable axis off the wall on the straight runs, as the baseline clip holds it
    drop_in: float = 1.2  # concave corner: extra trough width, so the cable drops in past the lip
    end_t: float = 2.0  # concave corner: thickness left against the wall at the two cut ends
    apex_relief: float = 2.0  # concave corner: cut-back at the wall corner, for caulk or mud
    edge_r: float = 2.0  # rounding of the edges that show (turn and concave corner)
    cap_t: float = 2.6  # concave corner: material over the cable

    def __post_init__(self) -> None:
        if self.bend_r < 4 * self.cable_d:
            raise ValueError("bend_r under four cable diameters is too tight for Cat6")
        if not 0 < self.lip_wrap <= 45:
            raise ValueError("lip_wrap over 45 degrees needs supports; 0 or less holds nothing")
        if self.cap_t < self.edge_r + 0.4:
            raise ValueError("cap_t too thin: rounding the cap's edge would cut through to the cable")
        if self.edge_r > self.tip_r - self.fence_r - 0.4:
            raise ValueError("edge_r too large: it would round the lip away")

    @property
    def bore_r(self) -> float:
        return self.cable_d / 2 + self.clearance

    @property
    def centre_r(self) -> float:
        """Radius of the cable's centreline."""
        return self.bend_r + self.cable_d / 2

    @property
    def centre_h(self) -> float:
        """Height of the cable axis above the printed face."""
        return self.base_t + self.bore_r

    @property
    def tip_r(self) -> float:
        """Radius of the lip's tip. The cable has to move out past this to leave."""
        return self.centre_r - self.bore_r * cos(radians(self.lip_wrap))

    @property
    def top_h(self) -> float:
        return self.centre_h + self.bore_r * sin(radians(self.lip_wrap)) + self.lip_t

    @property
    def fence_r(self) -> float:
        """Inner face of the fence."""
        return self.centre_r - self.bore_r - self.wall

    @property
    def trough_r(self) -> float:
        """Concave corner: outer face of the trough the cable drops into."""
        return self.centre_r + self.bore_r + self.drop_in

    @property
    def trough_mouth(self) -> float:
        return self.trough_r - self.tip_r

    @property
    def concave_centre(self) -> float:
        """Concave corner: distance of the bend axis from each wall."""
        return self.standoff + self.centre_r

    @property
    def open_h(self) -> float:
        """Height of the room the cable has under the lip's top: the depth of every cove here."""
        return self.top_h - self.base_t

    @property
    def cap_h(self) -> float:
        """Concave corner: height of the whole part."""
        return self.open_h + self.cap_t

    @property
    def concave_leg(self) -> float:
        """Concave corner: length along each wall."""
        c = self.concave_centre
        return c - sqrt(self.trough_r**2 - (c - self.end_t) ** 2)


def void(p: BendParams, r_out: float) -> Sketch:
    """What is cut from a solid section to leave the cove and its lip, out as far as r_out."""
    above = p.top_h + 1
    cove = Pos(p.centre_r, p.centre_h) * Circle(p.bore_r)
    beside = Pos(p.centre_r, p.base_t) * Rectangle(r_out - p.centre_r, above, align=MIN)
    over = Pos(p.tip_r, p.centre_h) * Rectangle(r_out - p.tip_r, above, align=MIN)
    return cove + beside + over


def swept(section: Sketch, arc: float) -> Part:
    """Sweep a section, drawn as (r, h), around the z axis."""
    return revolve(Plane.XZ * section, Axis.Z, arc)


def _shoulder(p: BendParams, r: float, h: float) -> Sketch:
    """What to cut from a section's corner at (r, h), toward larger r and below h, to round it."""
    e = p.edge_r
    return Pos(r, h - e) * Rectangle(e, e, align=MIN) - Pos(r + e, h - e) * Circle(e)


def _nose(p: BendParams, r_in: float, r_out: float) -> Part:
    """What to cut from an end that lies on the plane y = 0, so that it rolls down to the plate."""
    box = Pos(r_in - 1, 0, p.base_t) * Box(r_out - r_in + 2, p.open_h, p.open_h + 1, align=Align.MIN)
    roll = Pos((r_in + r_out) / 2, p.open_h, p.base_t) * Rot(0, 90, 0) * Cylinder(p.open_h, r_out - r_in + 4)
    return box - roll


SWAP_XY = Plane(origin=(0, 0, 0), z_dir=(1, -1, 0))  # mirror plane that exchanges x and y


def turn(p: BendParams = BendParams()) -> Part:
    """Quarter turn on one wall. The back, on z = 0, is stuck to the wall; the bend axis is z.

    It is no wider than the cable and its fence, so that it reads as part of the cable and not as
    a block in the corner the cable cuts across. The fence's shoulder is rounded, and at each end
    the fence rolls down to the plate.
    """
    r_out = p.centre_r + p.bore_r  # the back reaches as far as the cable hides it
    block = Pos(p.fence_r, 0) * Rectangle(r_out - p.fence_r, p.top_h, align=MIN)
    block -= _shoulder(p, p.fence_r, p.top_h)
    nose = _nose(p, p.fence_r, r_out)
    return swept(block - void(p, r_out), 90) - nose - nose.mirror(SWAP_XY)


def concave_sockets(p: BendParams = BendParams()) -> list[Location]:
    """Where the two adornment sockets are: in the cap's top, one along each wall.

    Each is as far from the corner as the cable's trough allows, because an adornment lies along
    the wall and its end has to clear the other wall. One of the two suits a given adornment,
    depending on which side of its own socket it is longer.
    """
    c, off = p.concave_centre, MOUNT.edge_offset
    far = c - sqrt(p.trough_r**2 - (c - off - MOUNT.keep_out) ** 2)  # where the trough comes this close
    along = far - MOUNT.min_wall - MOUNT.lead - MOUNT.slot_l / 2
    on_y_wall = Pos(along, off, p.cap_h) * Rot(180, 0, 0)
    on_x_wall = Pos(off, along, p.cap_h) * Rot(0, 0, -90) * Rot(180, 0, 0)
    return [on_y_wall, on_x_wall]


def concave_corner(p: BendParams = BendParams()) -> Part:
    """Inside corner where two walls meet. The walls are the planes x = 0 and y = 0; the room is +x, +y.

    A cap: the cable is underneath it, and what shows is a smooth top and a skirt on the room
    side. z = 0 is the open underside and the cap's top is at cap_h. The edges that show are
    rounded; the edges against the walls are left square, to keep the flats that are taped.
    """
    if p.trough_mouth < p.cable_d + 0.2:
        raise ValueError("drop_in too small: the cable cannot pass the lip into the trough")
    c, leg = p.concave_centre, p.concave_leg
    foot = Rectangle(leg, leg, align=MIN) - Pos(c, c) * Circle(p.fence_r)
    foot -= Polygon((0, 0), (p.apex_relief, 0), (0, p.apex_relief), align=None)
    room_side = [v for v in foot.vertices() if min(v.X, v.Y) > p.apex_relief + 1]
    part = extrude(fillet(room_side, p.edge_r), p.cap_h)
    showing = [e for e in part.edges().group_by(Axis.Z)[-1] if min(e.center().X, e.center().Y) > p.apex_relief + 1]
    part = fillet(showing, p.edge_r)
    part -= Pos(c, c, p.top_h) * Rot(180, 0, 0) * swept(void(p, p.trough_r), 360)
    for at in concave_sockets(p):
        part -= at * socket(MOUNT.guide_depth)
    return part
