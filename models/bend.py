"""Bend guides: three parts that carry one round cable through a 90 degree turn.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nothing here has been printed or tried on the cable, and
the idea the three share is itself unproven.

The idea: none of these is a snap clip. A stiff cable held in an arc pushes toward the inside of
the bend at the middle of the arc. So each guide is a cove on the inside of the bend with a lip
that curls over the cable, and the cable's own push seats it under the lip. Nothing flexes, so the
cove does not care whether the cable is 5.6 or 6.4 mm. At the two ends of the arc the push is the
other way, outward, so each guide wants a straight clip a few centimetres away on either side.

    turn             The cable stays on one wall and turns in the plane of that wall, as at the
                     foot and the top corners of a door frame. Flat back, stuck to the wall.
    concave_corner   The cable passes from one wall to the next through an inside corner of the
                     room. Two flats, one stuck to each wall, on the outside of the bend. The
                     cable pulls toward the room, so here the tape carries the load.
    convex_corner    The cable wraps a wall corner that sticks out into the room. Two flats on
                     the inside of the bend. The cable presses the guide onto the corner.

Cat6 wants a bend no tighter than four cable diameters, so the cable cannot follow a corner
closely: it cuts across a concave corner and stands off a convex one.

Section coordinates, used by every helper below (millimetres):
    r   distance from the bend axis; the inside of the bend is toward smaller r
    h   along the bend axis, from the face the part is printed on

Print orientation: all three as modelled, z up. The turn prints on its back; the two corners
print on their underside, the way they sit on the wall. The lip is the only overhang and stops at
45 degrees, so none needs supports.
"""

from dataclasses import dataclass
from math import cos, radians, sin, sqrt

from build123d import Align, Axis, Circle, Part, Plane, Polygon, Pos, Rectangle, Sketch, extrude, revolve

MIN = (Align.MIN, Align.MIN)
MAX = (Align.MAX, Align.MAX)
FAR = 200.0  # larger than any part here; used for half-planes


@dataclass(frozen=True)
class BendParams:
    cable_d: float = 6.0  # cable outer diameter, as measured
    clearance: float = 0.2  # radial gap between cable and cove
    bend_r: float = 25.0  # inside radius of the bend, measured to the cable's surface
    base_t: float = 1.2  # material under the cable; equals the straight clip's wall so runs line up
    wall: float = 1.6  # fence thickness on the inside of the bend (turn and concave corner)
    lip_wrap: float = 45.0  # degrees the lip curls over the cable; 45 is the support-free limit
    lip_t: float = 1.0  # lip thickness at its tip
    standoff: float = 4.4  # cable axis off the wall on the straight runs: the clip's centre_y
    drop_in: float = 1.0  # concave corner: extra trough width, so the cable drops in past the lip
    end_t: float = 2.0  # concave corner: thickness left against the wall at the two cut ends
    apex_t: float = 4.0  # convex corner: material between the wall corner and the cove
    apex_relief: float = 2.0  # both corners: cut-back at the wall corner, for caulk, mud or bead

    def __post_init__(self) -> None:
        if self.bend_r < 4 * self.cable_d:
            raise ValueError("bend_r under four cable diameters is too tight for Cat6")
        if not 0 < self.lip_wrap <= 45:
            raise ValueError("lip_wrap over 45 degrees needs supports; 0 or less holds nothing")
        if self.trough_mouth < self.cable_d + 0.2:
            raise ValueError("drop_in too small: the cable cannot pass the lip into the trough")
        if self.apex_t - self.apex_relief < 1.2:
            raise ValueError("apex_relief leaves under 1.2 mm of the convex corner's apex")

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
    def concave_leg(self) -> float:
        """Concave corner: length along each wall."""
        c = self.concave_centre
        return c - sqrt(self.trough_r**2 - (c - self.end_t) ** 2)

    @property
    def convex_leg(self) -> float:
        """Convex corner: length along each wall, and how far the bend axis sits inside the wall."""
        return (self.centre_r - self.bore_r - self.apex_t) / sqrt(2)


def _void(p: BendParams, r_out: float) -> Sketch:
    """What is cut from a solid section to leave the cove and its lip, out as far as r_out."""
    above = p.top_h + 1
    cove = Pos(p.centre_r, p.centre_h) * Circle(p.bore_r)
    beside = Pos(p.centre_r, p.base_t) * Rectangle(r_out - p.centre_r, above, align=MIN)
    over = Pos(p.tip_r, p.centre_h) * Rectangle(r_out - p.tip_r, above, align=MIN)
    return cove + beside + over


def _swept(section: Sketch, arc: float) -> Part:
    """Sweep a section, drawn as (r, h), around the z axis."""
    return revolve(Plane.XZ * section, Axis.Z, arc)


def turn(p: BendParams = BendParams()) -> Part:
    """Quarter turn on one wall. The back, on z = 0, is stuck to the wall; the bend axis is z."""
    r_out = p.centre_r + p.bore_r  # the back reaches as far as the cable hides it
    block = Pos(p.fence_r, 0) * Rectangle(r_out - p.fence_r, p.top_h, align=MIN)
    return _swept(block - _void(p, r_out), 90)


def concave_corner(p: BendParams = BendParams()) -> Part:
    """Inside corner of a room. The walls are the planes x = 0 and y = 0; the room is +x, +y."""
    c, leg = p.concave_centre, p.concave_leg
    foot = Rectangle(leg, leg, align=MIN) - Pos(c, c) * Circle(p.fence_r)
    foot -= Polygon((0, 0), (p.apex_relief, 0), (0, p.apex_relief), align=None)
    return extrude(foot, p.top_h) - Pos(c, c, 0) * _swept(_void(p, p.trough_r), 360)


def convex_corner(p: BendParams = BendParams()) -> Part:
    """Wall corner that sticks out. The wall fills x < 0, y < 0; its corner is the z axis."""
    d = p.convex_leg
    axis = Pos(-d, -d)
    foot = (axis * Circle(p.centre_r)) & (axis * Rectangle(FAR, FAR, align=MIN))
    foot -= Rectangle(FAR, FAR, align=MAX)
    foot -= Circle(p.apex_relief)
    return extrude(foot, p.top_h) - Pos(-d, -d, 0) * _swept(_void(p, p.centre_r + FAR), 360)
