"""Plier holder for a pegboard: one column of holes, a ring one handle hangs through, and two side
walls below it that keep the hanging handle from swinging.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nothing of this shape has been printed. The pegs, the ring
and the walls are sized from one measurement and assumptions, each marked below.

Coordinates are the holder as it hangs: x across the board, y out from the board with the board's
face at y = 0, z up with the hook's hole at z = 0. The hook and peg are at y < 0.

    plate    stands against the board, from `above` the hook's hole down to `bottom`; below the
             lower peg it opens into an upside-down U, two legs that carry the walls
    hook     goes through the upper hole and turns up behind the board
    peg      a short straight peg one hole down, that stops the holder swinging or lifting
    magnet   a pocket in the plate's back between them, for a disc that holds the plate to the steel
    ring     a closed loop round the top of the slot, `ring` deep at its front, its front leaning
             out at `lean`; the pliers hang by their crotch on it, one handle in the slot
    walls    below the ring the front is open; the two side walls, as thick as the ring's, carry on
             down to `bottom`, their front edges falling straight back to the plate's face `land`
             above the foot: below the ring they only guide

The handle bears on the ring's lower inside edge and its other handle on the ring's top outside
edge, and it hangs as low as it can until its tip meets the board. Computed with a side-view model
of three assumed pliers (flush cutters 85 mm of handle from the pivot, needle-nose 115, Cobra 165;
16 to 20 mm wide, 12 to 14 thick): walls to z = -95 hold the needle-nose's tip to about 4 mm of
sideways swing and the Cobra's to about 6, against about 6 mm of room before a neighbour; the
flush cutters' short handles end inside the ring. Shorter walls cost a few mm of swing for 1 cm3 or
less of filament.

Width: `pitch` less `gap`, so a holder in the next column clears it by `gap`. The slot, `slot_w`
across, takes the widest handle, 18 mm (measured), and 0.7 mm each side; `opening`, front to back, lets a handle in
leaning out from the wall.

Pegs. A coupon peg 6.2 mm wide went into the holes of both boards and a 6.4 mm one did not
(measured): `fit`, kept as the pegs' sizing. The holes are 6.32 mm on one board and 6.48 on the
other (measured, calipers): `hole` is the smaller. The spacing is 25.4 mm: 254 mm over ten holes on
a steel rule, so within about 0.05 mm (measured). Each hole has a rim pressed back
round it, so it is a short tube `depth` long, 3 mm from the board's face to the back of the rim
(measured). The lower peg is `peg_d` at its root, 0.4 under `fit`, and 4.5 mm long.

The hook: a straight shank through the tube, then a quarter bend of `hook_r` up behind the board,
ending in a dome. It goes on tilted bottom out, pushed straight in, then turned down about the
bend's centre. A curved hook turns through a tube only if its bend's inside clears the back of the
rim, so the hook is thinner than the peg and its bend as large as the room behind the board allows:
the board's face is 15.5 mm from the wall (measured, `clear_behind`) and the hook reaches `behind`
13.7 mm. `hook_d` 5.4 on an 8 mm bend leaves 0.23 mm as it goes on in the 6.32 mm holes and 0.31
in the 6.48 (computed, `goes_on`; 0.18 in a 6.2 hole). 5.8 jams in a 6.2 hole and has
0.03 mm in a 6.32: too close to count on. Everything above the bend centre swings toward the board as the hook turns, so
the plate stops `above` 7 mm over the hole; 8 jams.

The lower peg tapers `peg_taper` each side from its root and ends in a ball tangent to the taper,
so it swings into its hole easily. Loaded, the tools' weight tips the holder so the hook pulls out
and this peg pushes in, wedging the steel against its root rounding. Crush ribs (`rib`, off by
default) can stand proud of `fit` on its root, on the diagonals; file them back if they bind.
Each peg's root is rounded by `root_r`, the whole difference between `fit`
and `peg_d`, so the steel bears on the rounding just as the plate comes home. A real gusset cannot
be added: all of a peg's root has to pass through its hole.

Print orientation: on its side, one side wall's outside face on the bed, x up. The pry that broke
the downloaded holder this replaces bends the plate and the ring in the y-z plane, which is then
the plane of the layers, and the hook prints with its layers along its curve: the strongest way
for both (the stress study's numbers across the layers are under a third of the peaks). Upright
was the other choice and does not work: it stands on two leg ends 5 mm deep, with the ring and
walls 60 mm forward of them. On its side the plate and the bed-side leg lie on the bed and it needs
supports (tree, on the build plate and on the model): in the channel under the upper wall, and
under the ring's and the plate's rounded bed-side edges if the slicer asks. The channel is open at its front and bottom, so they come out. Keep
supports out of the magnet pocket: its top bridges 3 mm.

Print with enough wall loops (six at a 0.4 mm nozzle) that the hook, peg, ring and corner come out
solid; the stress study treats the part as solid. The magnet is glued in; its pocket is 0.2 mm over its diameter and
0.1 mm over its thickness, so it sits just under the plate's back.

Every edge is rounded. The large roundings: the plate's outline (`plate_r`), the slot's front
(`slot_r`), the corner where the ring meets the plate (`corner_r`), the U's top, the pegs' domed
ends and their roots (`root_r`). Every other edge is rounded by `edge_r`, which also leads a handle
into the slot. The plate, the ring and each wall are rounded on their own and joined where the joint
does not show (see `body`).

Earlier drafts had a funnel, the slot's top 1 mm wider each side, and walls thinning to 0.8 mm below
the ring. Both went to let every edge be rounded: OpenCascade would not round the funnel's loft, and
the thin walls' tapering faces left no joint to hide. The full-thickness walls add about 3 cm3 of
plastic and are far stiffer.
"""

from dataclasses import dataclass
from math import cos, degrees, pi, radians, sin, sqrt, tan

import numpy as np
from build123d import (Axis, Box, CenterArc, Circle, Cylinder, Face, GeomType, Line, Part, Plane, Polygon, Pos,
                       Rectangle, RectangleRounded, Rot, Sphere, ThreePointArc, Wire, extrude, fillet, revolve)

BACK = -30.0  # far behind the board: where the loop's outlines start, cut off at the plate
BURY = 2.0  # the ring's and walls' back ends start this far inside the plate, so their roundings are hidden


@dataclass(frozen=True)
class Holder:
    pitch: float = 25.4  # hole spacing: 254 mm over ten holes (measured)
    gap: float = 2.0  # to a holder in the next column
    plate_t: float = 5.0
    above: float = 7.0  # plate above the hook's hole: 8 digs into the board as the hook turns in
    plate_r: float = 3.0  # rounding of the plate's outline, seen from the front
    fit: float = 6.2  # widest coupon peg that went into both boards (measured)
    hole: float = 6.32  # the smaller board's holes, 6.32 mm; the other's are 6.48 (measured, calipers)
    peg_d: float = 5.8
    hook_d: float = 5.4  # thinner than the peg: a thicker hook will not bend through the hole's rim
    hook_r: float = 8.0  # radius of the hook's centre line, where it turns up behind the rim
    clear_behind: float = 15.5  # the board's face to the wall behind it, least of both boards (measured)
    peg_len: float = 4.5  # the lower peg, root to the end of its domed tip
    peg_taper: float = 5.0  # degrees each side: the lower peg narrows toward its tip
    rib: float = 0.0  # crush ribs on the lower peg stand this far proud of `fit` each side; 0 for none
    depth: float = 3.0  # through a hole: the board's face to the back of the rim round it (measured)
    slot_w: float = 19.4  # across: the widest handle, 18 mm (measured), and play; the walls' 2 mm floor caps it
    opening: float = 47.75  # front to back at the top, from the plate's face to the ring's inside
    lean: float = 35.0  # the ring's front leans out this far from upright
    drop: float = 8.0  # top of the ring, below the hook's hole
    ring: float = 12.0  # depth of the closed ring at its front
    slot_r: float = 7.5  # rounding of the slot's front corners; under slot_w / 2 leaves a flat
    corner_r: float = 14.0  # where the ring's top meets the plate: up to 1 mm under the plate's top
    bottom: float = -95.0  # foot of the walls and of the U's legs
    land: float = 4.0  # the walls' front edge meets the plate's face this far above the foot
    u_gap: float = 3.0  # the U's opening begins this far under the lower peg
    u_w: float = 16.0  # the U's opening across: narrower than the slot, so its legs stay thick
    edge_r: float = 0.8  # every edge not rounded by something larger
    magnet_d: float = 10.2  # pocket for a 10 x 3 mm disc magnet (assumed)
    magnet_t: float = 3.1

    def __post_init__(self) -> None:
        if self.wall_t < 2:
            raise ValueError("the slot leaves the ring's wall under 2 mm")
        if self.slot_r >= self.slot_w / 2:
            raise ValueError("the slot's front rounding must leave a flat across its front")
        if self.corner_r > self.drop + self.above - 1:
            raise ValueError("the corner rounding runs past the plate's top")
        if self.u_top > self.ring_bottom or self.u_top - self.u_w < self.bottom + self.land + 5:
            raise ValueError("the U's opening must start below the ring and above where the walls end")
        if self.root_r < 0 or self.hook_d > self.peg_d or self.behind > self.clear_behind - 1:
            raise ValueError("the pegs are wider than fits, or the hook reaches within 1 mm of the wall")
        if self.magnet_d / 2 + 1 > self.pitch / 2 - self.peg_d / 2 or self.magnet_t > self.plate_t - 1.5:
            raise ValueError("the magnet pocket runs into a peg or leaves under 1.5 mm of plate in front of it")

    @property
    def width(self) -> float:
        return self.pitch - self.gap

    @property
    def wall_t(self) -> float:
        """The ring's wall, at the sides."""
        return (self.width - self.slot_w) / 2

    @property
    def root_r(self) -> float:
        return self.fit - self.peg_d

    @property
    def top(self) -> float:
        return self.above

    @property
    def shelf(self) -> float:
        """Top of the ring."""
        return -self.drop

    @property
    def ring_bottom(self) -> float:
        return self.shelf - self.ring

    @property
    def u_top(self) -> float:
        return -self.pitch - self.peg_d / 2 - self.u_gap

    def inside(self, z: float) -> float:
        """The ring's inside face at height z, from the board: it leans out going up."""
        return self.plate_t + self.opening + (z - self.shelf) * tan(radians(self.lean))

    @property
    def reach(self) -> float:
        """Front of the ring at its top, from the board."""
        return self.inside(self.shelf) + self.wall_t / cos(radians(self.lean))

    @property
    def behind(self) -> float:
        """How far the hook reaches behind the board's face."""
        return self.depth + self.hook_r + self.hook_d / 2

    @property
    def dome(self) -> tuple[float, float, float]:
        """The lower peg's tip: a ball tangent to its taper. Returns where the taper ends (from the
        root), the ball's centre, and its radius."""
        a, r0 = radians(self.peg_taper), self.peg_d / 2
        centre = (self.peg_len - r0 * cos(a)) / (1 - sin(a))
        rho = (r0 - centre * tan(a)) * cos(a)
        return centre + rho * sin(a), centre, rho

    def peg_outline(self, n: int = 40) -> np.ndarray:
        """The lower peg's side, as (distance from the root, radius) from root to tip."""
        end, centre, rho = self.dome
        a = np.linspace(0, end, n)
        cone = np.column_stack([a, self.peg_d / 2 - a * tan(radians(self.peg_taper))])
        t = np.linspace(np.arcsin(min(1.0, (end - centre) / rho)), pi / 2, n)
        return np.vstack([cone, np.column_stack([centre + rho * np.sin(t), rho * np.cos(t)])])

    def goes_on(self, hole: float | None = None) -> float:
        """The least room, in mm, between the holder and the steel as it is hung on; negative jams.

        Seen in section down the middle (x = 0), where the hook and peg are widest. The board is
        `depth` thick with holes `hole` wide (default `hole`, the smaller board's): the rim makes each hole a short tube.
        The pegs' root rounding is left out: it is meant to bear on the hole's front edge as the
        plate comes home.
        The motion: tilted bottom out, the holder is pushed straight in until the hook's bend
        centre is `off` in front of the back of the rim; it turns down about that centre to
        hanging, then is pushed home. The best tilt and stand-off are taken, as a hand finds them.
        The hook can turn in the hole only near its back, and everything above the bend centre
        swings toward the board as it turns, which is what caps the plate's top (`above`).
        """
        hole = self.hole if hole is None else hole
        steel = [(-self.depth, 0, hole / 2, 200), (-self.depth, 0, -self.pitch + hole / 2, -hole / 2),
                 (-self.depth, 0, -400, -self.pitch - hole / 2)]

        def room(pts, r):
            gap = np.full(len(pts), np.inf)
            for y0, y1, z0, z1 in steel:
                dy = np.maximum(np.maximum(y0 - pts[:, 0], pts[:, 0] - y1), 0)
                dz = np.maximum(np.maximum(z0 - pts[:, 1], pts[:, 1] - z1), 0)
                gap = np.minimum(gap, np.hypot(dy, dz))
            return (gap - r).min()

        a = np.linspace(-pi / 2, -pi, 60)
        hook = np.vstack([np.column_stack([np.linspace(0, -self.depth, 30), np.zeros(30)]),
                          np.column_stack([-self.depth + self.hook_r * np.cos(a), self.hook_r + self.hook_r * np.sin(a)])])
        side = self.peg_outline()  # its two sides in the section; the crush ribs are meant to crush, so left out
        peg = np.vstack([np.column_stack([-side[:, 0], side[:, 1] - self.pitch]),
                         np.column_stack([-side[:, 0], -side[:, 1] - self.pitch])])
        plate = np.column_stack([np.zeros(60), np.linspace(self.bottom, self.above, 60)])  # its back face
        centre = np.array([-self.depth, self.hook_r])

        def at(pose):  # least room in one pose. The plate touches the face at home: only digging in counts
            dig = pose(plate)[:, 0].min()
            return min(room(pose(hook), self.hook_d / 2), room(pose(peg), 0.0), dig if dig < -1e-9 else np.inf)

        def turned(th, off):
            m = np.array([[cos(th), -sin(th)], [sin(th), cos(th)]])
            return lambda p: (p - centre) @ m.T + centre + [off, 0]

        def worst(off):
            tilts = np.radians(np.arange(0, 91, 3))
            swing = np.minimum.accumulate([at(turned(th, off)) for th in tilts])  # turning down from each tilt
            push = [min(at(lambda p, s=s, th=th: turned(th, off)(p) + [s, 0]) for s in np.linspace(0, 12, 25))
                    for th in tilts]  # in from the front at each tilt
            home = min(at(lambda p, o=o: p + [o, 0]) for o in np.linspace(off, 0, 16))
            return min(home, max(np.minimum(swing, push)))

        return max(worst(off) for off in np.linspace(0, self.depth, 13))

    @property
    def up(self) -> tuple[float, float, float]:
        """Up on the printer, in the holder's own axes: it prints on its side."""
        return (1.0, 0.0, 0.0)


HOLDER = Holder()


def _outline(h: Holder, z: float, t: float) -> Face:
    """The ring seen from above at height z, grown by t all round its slot: a strip from behind the
    board with its two front corners rounded."""
    half, r = h.slot_w / 2 + t, h.slot_r + t
    front = h.inside(z) + t / cos(radians(h.lean))
    return Face(Wire([
        Line((-half, BACK, z), (half, BACK, z)), Line((half, BACK, z), (half, front - r, z)),
        CenterArc((half - r, front - r, z), r, 0, 90), Line((half - r, front, z), (r - half, front, z)),
        CenterArc((r - half, front - r, z), r, 90, 90), Line((-half, front - r, z), (-half, BACK, z)),
    ]))


def _sharp(part: Part, angle: float = 10.0) -> list:
    """Edges where two faces meet at more than `angle` degrees: the ones to round. Seams where two
    faces already meet tangent (a rounding's own edges) are left out: OpenCascade refuses them."""
    faces = part.faces()
    out = []
    for e in part.edges():
        p = e.position_at(0.5)
        touching = [f for f in faces if any(e.is_same(g) for g in f.edges())]
        if len(touching) == 2 and degrees(touching[0].normal_at(p).get_angle(touching[1].normal_at(p))) > angle:
            out.append(e)
    return out


def _rounded(part: Part, r: float) -> Part:
    return fillet(_sharp(part), r)


def _front(h: Holder) -> Face:
    """The plate's outline seen from the front: a rounded rectangle."""
    return Plane.XZ * Pos(0, (h.top + h.bottom) / 2) * RectangleRounded(h.width, h.top - h.bottom, h.plate_r)


def _plate(h: Holder) -> Part:
    r = h.u_w / 2  # the U: a round top, so the plate over it has no corner to crack from
    u = Pos(0, h.u_top - r) * Circle(r) + Pos(0, (h.u_top - r + h.bottom - 5) / 2) * RectangleRounded(
        h.u_w, h.u_top - r - h.bottom + 5, 0.5)
    return extrude(_front(h), h.plate_t, dir=(0, 1, 0)) - extrude(Plane.XZ * u, 20, both=True)


def _corner(h: Holder) -> Part:
    """Where the ring's top meets the plate, seen from the side: a quarter round of `corner_r`
    filling the corner, on each side wall, its back end buried in the plate."""
    y0, z0, c = h.plate_t, h.shelf, h.corner_r
    mid = (y0 + c - c / sqrt(2), z0 + c - c / sqrt(2))
    side = Face(Wire([Line((y0 - BURY, z0 - 1), (y0 + c, z0 - 1)), Line((y0 + c, z0 - 1), (y0 + c, z0)),
                      ThreePointArc((y0 + c, z0), mid, (y0, z0 + c)), Line((y0, z0 + c), (y0 - BURY, z0 + c)),
                      Line((y0 - BURY, z0 + c), (y0 - BURY, z0 - 1))]))
    return sum((extrude(Plane.YZ.offset(x) * side, h.wall_t) for x in (h.slot_w / 2, -h.width / 2)), Part())


def _ring(h: Holder) -> Part:
    """The closed ring, with the corner, its back end buried in the plate."""
    leaned = (0.0, sin(radians(h.lean)), cos(radians(h.lean)))
    rise = lambda face, dz: extrude(face, dz / cos(radians(h.lean)), dir=leaned)  # noqa: E731  sheared prism
    zf = h.ring_bottom
    part = rise(_outline(h, zf, h.wall_t), h.shelf - zf) - rise(_outline(h, zf - 1, 0), h.shelf + 2 - zf)
    part = (part & Pos(0, 60 + h.plate_t - BURY, 0) * Box(60, 120, 400)) + _corner(h)
    return part & extrude(_front(h), 100, both=True)


def _wall(h: Holder, side: int) -> Part:
    """One side wall below the ring (side +1 or -1), its back end buried in the plate. Its front edge
    falls straight from the ring's front tip to the plate's face, `land` above the foot."""
    zf = h.ring_bottom
    tip = h.inside(zf) + h.wall_t / cos(radians(h.lean))
    land = h.bottom + h.land
    plan = _outline(h, zf + 2, h.wall_t) & Pos(side * (h.slot_w + h.wall_t) / 2, 60 + h.plate_t - BURY,
                                               zf + 2) * Rectangle(h.wall_t, 120)
    # in plan the wall's front meets the slot's side at a sharp angle, too sharp to round in 3D
    front = max((v for v in plan.vertices() if abs(abs(v.X) - h.slot_w / 2) < 1e-6), key=lambda v: v.Y)
    part = extrude(fillet(front, h.edge_r), zf + 2 - land, dir=(0, 0, -1))
    cut = Polygon((tip, zf), (h.plate_t, land), (h.plate_t, land - 5), (200, land - 5), (200, zf), align=None)
    return part - extrude(Plane.YZ * cut, h.width, both=True)


def body(h: Holder = HOLDER, rounded: bool = True) -> Part:
    """Plate, ring and walls: everything in front of the board, every edge rounded by `edge_r`.

    OpenCascade cannot round every edge of the whole body at once: the slot's sides run tangent
    into the ring's, and an edge ending where faces meet tangent will not fillet. So the plate, the
    ring and each wall are rounded on their own and then joined where the joint is hidden: the
    ring's and walls' back ends are buried `BURY` in the plate, and the ring and walls meet with
    their outsides flush, overlapping by more than two roundings. `rounded=False` leaves them sharp."""
    pieces = [_plate(h), _ring(h), _wall(h, 1), _wall(h, -1)]
    if rounded:
        pieces = [_rounded(p, h.edge_r) for p in pieces]
    part = pieces[0] + pieces[1:]
    return part - Pos(0, h.magnet_t / 2 - 0.01, -h.pitch / 2) * Rot(90, 0, 0) * Cylinder(h.magnet_d / 2,
                                                                                          h.magnet_t + 0.02)


def _lower_peg(h: Holder) -> Part:
    """The lower peg on its own, root at the origin, pointing along +x: a taper ending in a ball."""
    end, centre, rho = h.dome
    r_end = h.peg_d / 2 - end * tan(radians(h.peg_taper))
    t = (np.arcsin(min(1.0, (end - centre) / rho)) + pi / 2) / 2
    side = Wire([Line((0, 0), (0, h.peg_d / 2)), Line((0, h.peg_d / 2), (end, r_end)),
                 ThreePointArc((end, r_end), (centre + rho * sin(t), rho * cos(t)), (centre + rho, 0)),
                 Line((centre + rho, 0), (0, 0))])
    return revolve(Face(side), Axis.X, 360)


def _ribs(h: Holder) -> Part:
    """Four crush ribs along the lower peg's root, on the diagonals so none is on the print's top or
    bottom, each `rib` proud of `fit`, ending in a ball that leads the hole's edge on."""
    rr, length = 0.5, min(h.dome[0], h.depth) - 0.5
    rib = Pos(length / 2, 0, 0) * Rot(0, 90, 0) * Cylinder(rr, length) + Pos(length, 0, 0) * Sphere(rr)
    out = h.fit / 2 + h.rib - rr
    return Part() + [Rot(a, 0, 0) * Pos(0, out, 0) * rib for a in (45, 135, 225, 315)]


def make(h: Holder = HOLDER, rounded: bool = True) -> Part:
    """The holder as it hangs. `rounded=False` leaves the body's edges sharp and the pegs' roots
    square, for the stress study: the 0.8 mm roundings would need a mesh too fine to solve."""
    bend = revolve(Pos(0, -h.depth, 0) * (Plane.XZ * Circle(h.hook_d / 2)),
                   Axis((0, -h.depth, h.hook_r), (-1, 0, 0)), 90)
    tip = Pos(0, -h.depth - h.hook_r, h.hook_r) * Sphere(h.hook_d / 2)  # a domed end
    shank = Pos(0, -h.depth / 2, 0) * Rot(90, 0, 0) * Cylinder(h.hook_d / 2, h.depth)
    lower = Pos(0, 0, -h.pitch) * Rot(0, 0, -90) * _lower_peg(h)
    part = body(h, rounded) + shank + bend + tip + lower
    if rounded and h.root_r > 0:
        edges = part.edges().filter_by(GeomType.CIRCLE).filter_by(
            lambda e: abs(e.center().Y) < 1e-6 and min(abs(e.radius - h.peg_d / 2), abs(e.radius - h.hook_d / 2)) < 1e-6)
        part = fillet(edges, h.root_r)
    if h.rib > 0:
        part += Pos(0, 0, -h.pitch) * Rot(0, 0, -90) * _ribs(h)
    return part


def printed(h: Holder = HOLDER) -> Part:
    """The holder on its side, the -x wall's outside face on the bed, as it prints."""
    part = Rot(0, -90, 0) * make(h)
    return Pos(0, 0, -part.bounding_box().min.Z) * part
