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
    wall_corner      The wall corner: an inside corner where two walls meet. The same strip, lying
                     flat with its plate down, so the cable rests on it and its fence faces the
                     room. A strip that follows the cable touches the walls only at its two
                     ends, so each end carries on along its wall as a rest: the plate under the
                     cable and a flat behind it, which is what is taped to the wall. The flat is
                     as thick as the baseline clip's plate, so the cable runs on at the same
                     distance from the wall. A rest has nothing over the cable. The cable pulls
                     away from the corner, so the tape carries the load. Fitting: lay the cable
                     in both rests, push the loop toward the corner and down past the lip, and
                     let it spring back under it.

The corner that sticks out at the top of a door casing is in outside_corner.py.

Cat6 wants a bend no tighter than four cable diameters, so the cable cannot follow a corner
closely: it cuts across it.

Section coordinates, used by every helper below (millimetres):
    r   distance from the bend axis; the inside of the bend is toward smaller r
    h   along the bend axis, from the face the part is printed on

Print orientation: both as modelled, z up, on the flat z = 0 face, which is the underside of the
plate. The lip is the only overhang and stops at 45 degrees, so neither needs supports.
"""

from dataclasses import dataclass
from math import cos, radians, sin

from build123d import Align, Axis, Box, Circle, Cylinder, Part, Plane, Pos, Rectangle, Rot, Sketch, extrude, revolve

MIN = (Align.MIN, Align.MIN)
FAR = 200.0  # larger than any part here; used for half-planes


@dataclass(frozen=True)
class BendParams:
    cable_d: float = 6.0  # cable outer diameter, as measured
    clearance: float = 0.025  # radial gap between cable and cove: the baseline clip's 6.05 mm bore
    bend_r: float = 25.0  # inside radius of the bend, measured to the cable's surface
    base_t: float = 1.5  # material under the cable: the baseline clip's plate
    wall: float = 1.6  # fence thickness on the inside of the bend
    lip_wrap: float = 45.0  # degrees the lip curls over the cable; 45 is the support-free limit
    lip_t: float = 1.0  # lip thickness at its tip
    standoff: float = 4.525  # cable axis off the wall on the straight runs, as the baseline clip holds it
    edge_r: float = 2.0  # rounding of the fence's shoulder
    flat_len: float = 18.0  # wall corner: length of the flat taped to each wall

    def __post_init__(self) -> None:
        if self.bend_r < 4 * self.cable_d:
            raise ValueError("bend_r under four cable diameters is too tight for Cat6")
        if not 0 < self.lip_wrap <= 45:
            raise ValueError("lip_wrap over 45 degrees needs supports; 0 or less holds nothing")
        if self.edge_r > self.tip_r - self.fence_r - 0.4:
            raise ValueError("edge_r too large: it would round the lip away")
        if self.back_t < 0.8:
            raise ValueError("standoff too small: under 0.8 mm between the cable and the wall is too thin to print")
        if self.flat_len < 2 * self.open_h:
            raise ValueError("flat_len too short: the flat's rolled end would take most of it")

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
    def open_h(self) -> float:
        """Height of the room the cable has under the lip's top."""
        return self.top_h - self.base_t

    @property
    def corner_axis(self) -> float:
        """Wall corner: distance of the bend axis from each wall."""
        return self.standoff + self.centre_r

    @property
    def back_t(self) -> float:
        """Wall corner: thickness of the flat between the cable and the wall."""
        return self.standoff - self.bore_r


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


def _rest(p: BendParams) -> Part:
    """Wall corner: what carries on from the turn's end on the plane y = 0, toward -y.

    The plate under the cable, a flat behind it out to the wall, and a cove between the two. The
    flat's far end rolls down to the plate, as the fence's ends do, and the top corner of its
    near end is rounded.
    """
    inner, outer, wall_r = p.centre_r - p.bore_r, p.centre_r + p.bore_r, p.corner_axis
    section = Pos(inner, 0) * Rectangle(wall_r - inner, p.base_t, align=MIN)
    section += Pos(outer, 0) * Rectangle(wall_r - outer, p.top_h, align=MIN)
    section += Pos(p.centre_r, 0) * Rectangle(wall_r - p.centre_r, p.centre_h, align=MIN)
    section -= Pos(p.centre_r, p.centre_h) * Circle(p.bore_r)
    e = p.edge_r
    corner = Pos(outer - 1, -e, p.top_h - e) * Box(wall_r - outer + 2, e, e, align=Align.MIN)
    corner -= Pos((outer + wall_r) / 2, -e, p.top_h - e) * Rot(0, 90, 0) * Cylinder(e, wall_r - outer + 4)
    return extrude(Plane.XZ * section, p.flat_len) - Pos(0, -p.flat_len, 0) * _nose(p, inner, wall_r) - corner


def wall_corner(p: BendParams = BendParams()) -> Part:
    """Inside corner where two walls meet. The walls are the planes x = 0 and y = 0; the room is +x, +y.

    z = 0 is the underside of the plate, toward the floor. The bend axis is upright, corner_axis
    from each wall. The part is its own mirror image across the corner's diagonal.
    """
    if p.corner_axis - p.tip_r < p.cable_d + 0.2:
        raise ValueError("standoff too small: the cable cannot pass the lip, the wall is in its way")
    rest = _rest(p)
    return Pos(p.corner_axis, p.corner_axis, 0) * Rot(0, 0, 180) * (turn(p) + rest + rest.mirror(SWAP_XY))
