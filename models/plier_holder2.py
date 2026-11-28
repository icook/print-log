"""Plier holder for a pegboard, second draft: the body prints without supports and the lower peg
snaps into its hole, so the holder stays against the board without the magnet.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. The first draft (plier_holder.py) has been printed once,
in PLA: its hook goes on and it hangs, standing off the board at the top. That is all that is
measured about the shape. The hook here is that hook, unchanged. Everything else that is new - the
snap peg, the one-walled body, the slot's closed back corner - has not been printed.

Coordinates are the holder as it hangs: x across the board, y out from the board with the board's
face at y = 0, z up with the hook's hole at z = 0. The hook and the snap peg are at y < 0.

    plate    stands against the board from `above` the hook's hole to just under the snap peg;
             below that only one leg carries on down to `bottom`, on the side that prints on the bed
    hook     goes through the upper hole and turns up behind the board
    snap     two sprung prongs one hole down, each with a barb that catches behind the hole's rim
    magnet   an optional pocket in the plate's back between them
    ring     a closed loop round the top of the slot, `ring` deep at its front, its front leaning
             out at `lean`; the pliers hang by their crotch on it, one handle in the slot
    haunch   a wedge closing the slot's back corner on the side away from the bed, so the ring's
             upper side wall has something to print on
    wall     one side wall below the ring, on the bed side, as a guide for the hanging handle

Why the first draft stood off the board (computed by hand, not measured). Its hook must turn in
through a hole that is a 3 mm tube, so its bend cannot also bear on the back of the tube when the
plate is home: the hook can be pulled 3.0 mm out before the bend catches the rim. The tools' weight
tips the holder top out about its foot until it does, and the lower peg, a plain taper, slides out
of its hole about 2.2 mm as it goes. A hook cannot fix this. Holding the lower peg in does: with
the plate held to the board there, the tools' weight only pushes the foot harder onto the board.

The snap. Two prongs, one above the other, with a slot between them. Each is `prong_d` across, the
6.2 mm that went into both boards (measured, on a solid peg). Behind the board each prong's outside
steps out by `barb` up a ramp at `catch` degrees from the peg's axis; pushed in, the prongs squeeze
together to pass the hole and spring out behind the rim. The ramp starts just inside the back of
the rim, so the rim's edge sits part way up it, `seat` up it in the smaller holes: the prongs stay
slightly squeezed and pull the plate onto the board with no play. If a rim is deeper or the print
comes out fat the edge sits further up the ramp; the ramp is `barb` long for that. The prongs stand
in a pocket `pocket_depth` into the plate's back so they are long enough to bend: 3.5 mm in the
plate and 3.2 mm behind it to the barb. The snap is a detent, not a lock: a hard pull on the
bottom of the holder takes it off, and a hard enough pry or knock pops it, after which the hook
catches as it did on the first draft and the holder pushes back on.

What is computed about the snap (studies/plier_holder2.py, `snap_study`), none of it tried:

    - each prong is a spring of 15.8 N per mm at its barb in PETG (modulus assumed, 2000 MPa)
    - its root is stretched 6.7 % per mm the barb moves. That is geometry, the same in any
      plastic: 2.3 % as the barb passes a 6.32 mm hole, 1.8 % through a 6.48, 0.7 % and 0.1 % held
      home. PLA is usually said to crack somewhere past 2 % and PETG to take 4 or more (typical
      published figures, assumed): the PETG part should pass, a PLA draft may whiten or crack at
      the prongs' roots the first time it goes on. If it does, `barb` is the number to lower
    - pulling the snap straight out takes about 20 N from a 6.32 mm hole and 15 N from a 6.48
      (from the stiffness, the 45 degree ramp and friction assumed at 0.3). Keeping the plate flat
      under 10 N of tools at the ring's front takes about 8 N there (the tools 54 mm out from the
      board, the snap 70 mm above the foot), under the heaviest tool measured, 3.4 N, about 2.6 N
    - how long a prong held at 0.7 % keeps its spring is not known; if it relaxes, the rim's edge
      is still on the ramp, and the holder can then move out only as far as the prongs have set

The snap's axis is `(hole - hook_d) / 2` above the lower hole's centre: the hook hangs on the
bottom of its hole, and the prongs then sit in the middle of theirs, carrying none of the weight.

Hanging it on is as before: tilted bottom out, the hook pushed in and turned down, then the bottom
pushed home, which now takes a firm push as the barbs pass. `hang` computes the room: 0.31 mm for
the hook in a 6.32 mm hole and 0.36 in a 6.48 (the first draft: 0.23 and 0.31, with the hook kept
in the middle of its hole; here it may ride anywhere in it). On that path a prong bends 0.67 mm at
most, twice the 0.34 it must, because the hook is then held high in its hole and the prongs are
off centre in theirs; a hand that lets the hook settle bends them less.

Print orientation: on its side, x up, the side wall's outside face on the bed. The pry that broke
the downloaded holder this replaces bends the plate and ring in the y-z plane, which is then the
plane of the layers; the hook's layers run along its curve and the prongs' along their length, the
strong way for all three. Everything in front of the board prints without supports:

    - the first draft's upper side wall, a roof 19 mm above the bed, is gone, and with it the
      upper leg of the U. One wall guides the handle. In a row of holders the next one's wall is
      4 mm beyond where this one's was
    - the ring's upper side wall is a bridge, `span` long at most, from the haunch to the slot's
      front corner. The haunch and both front corners rise at `overhang` or less from upright
    - the plate's corners are cut at 45 degrees and the pockets are teardrops, pointed upward
    - the corner where the ring meets the plate is solid across the haunch, not a plate on each wall
    - the 0.8 mm rounding of the edges on the bed is left: one layer overhangs the last by 0.24 mm

The hook and the prongs cannot print without something under them. They must lie along the layers
to be strong, they are in the middle of the plate's width, 9 mm above the bed, and nothing may
stand behind the board's face but what passes through a 6.3 mm hole. Moving them to the plate's
edge would let them lie on the bed, and was rejected: the plate would then bear on the board on
one side of the pegs only, 2 mm from them, and a sideways knock would pry on the pegs with about
six times the leverage. So: supports on, tree, "on build plate only", threshold 30 degrees,
"don't support bridges" on. That puts a small tree under the hook and one under the prongs and
nothing else; "on build plate only" also keeps supports out of the pockets, which must stay clear.

Print with enough wall loops (six at a 0.4 mm nozzle) that the hook, prongs, ring and corner come
out solid; the stress study treats the part as solid.

What it costs against the first draft: the slot is closed behind a line from the bed-side wall at
the plate to `haunch_reach` out at the other wall, so at full width it is 24 mm front to back at
the ring's top and 16 at its bottom, where it was 48 and 39; one guide wall; the foot is off
centre; flat cut corners where the first draft had large rounds; and the 24 mm bridge may sag a
few tenths into the slot. Under the same assumed 50 N push down on the ring's front the sharp-edged
model's peak in the ring is 24.6 MPa against the first draft's 19.2, at the slot's front corner,
which is now a cut and not a 7.5 mm round (computed; the figure climbs to 26.8 with finer elements,
so it is a sharp corner's and the printed corner's 0.8 mm rounding will lower it), and the front
moves 1.35 mm against 1.06. The other three loads come out level or lower.
Every edge is still rounded by `edge_r`, piece by piece as before (see `body`).
"""

from dataclasses import dataclass
from math import cos, degrees, pi, radians, sin, sqrt, tan

import numpy as np
from build123d import (Axis, Circle, Cylinder, Face, GeomType, Line, Part, Plane, Polygon, Pos, RectangleRounded, Rot,
                       Sphere, ThreePointArc, Wire, extrude, fillet, revolve)

BACK = -30.0  # far behind the board: where the loop's outlines start, cut off at the plate
FOOT = 0.5  # the haunch's face starts this far inside the plate
BURY = 2.0  # the ring's and wall's back ends start this far inside the plate, so their roundings are hidden


@dataclass(frozen=True)
class Holder:
    pitch: float = 25.4  # hole spacing: 254 mm over ten holes (measured)
    gap: float = 2.0  # to a holder in the next column
    plate_t: float = 5.0
    above: float = 7.0  # plate above the hook's hole: more leaves the hook less room as it turns in
    cut: float = 2.5  # the plate's corners, seen from the front, are cut off at 45 degrees this far in
    fit: float = 6.2  # widest coupon peg that went into both boards (measured)
    hole: float = 6.32  # the smaller board's holes, 6.32 mm; the other's are 6.48 (measured, calipers)
    hook_d: float = 5.4  # thinner than the hole: a thicker hook will not turn through the hole's rim
    hook_r: float = 8.0  # radius of the hook's centre line, where it turns up behind the rim
    clear_behind: float = 15.5  # the board's face to the wall behind it, least of both boards (measured)
    depth: float = 3.0  # through a hole: the board's face to the back of the rim round it (measured)
    slot_w: float = 19.4  # across: the widest handle, 18 mm (measured), and play
    opening: float = 47.75  # front to back at the top, from the plate's face to the ring's inside
    lean: float = 35.0  # the ring's front leans out this far from upright
    drop: float = 8.0  # top of the ring, below the hook's hole
    ring: float = 12.0  # depth of the closed ring at its front
    slot_k: float = 4.4  # the slot's front corners are cut off at 45 degrees in plan this far in
    overhang: float = 45.0  # steepest a face may lean out from upright as it prints, without support
    bridge: float = 25.0  # longest flat span to print in the air between two supports (assumed)
    corner_r: float = 11.0  # where the ring's top meets the plate: it must end under the plate's cut corners
    bottom: float = -95.0  # foot of the wall and of the leg
    land: float = 4.0  # the wall's front edge meets the plate's face this far above the foot
    u_gap: float = 3.0  # the plate ends this far under the snap's pocket
    leg_w: float = 3.7  # the leg, across
    leg_r: float = 8.0  # rounding where the leg meets the plate's lower edge
    edge_r: float = 0.8  # every edge not cut or rounded by something larger
    magnet_d: float = 10.2  # pocket for a 10 x 3 mm disc magnet (assumed)
    magnet_t: float = 3.1
    prong_d: float = 6.2  # across the two prongs: `fit`
    prong_t: float = 1.5  # each prong, from the slot between them to its outside
    barb: float = 0.4  # each barb stands this far proud of the prong
    catch: float = 45.0  # the barb's back, degrees from the peg's axis: steeper holds harder
    seat: float = 0.1  # how far each prong stays squeezed when home in the smaller holes
    crest: float = 0.3  # flat on top of the barb
    lead: float = 30.0  # the barb's front, degrees from the peg's axis
    nose: float = 2.4  # half the snap's height at its tip
    pocket_d: float = 7.8  # round the prongs, into the plate's back
    pocket_depth: float = 3.5
    snap_r: float = 0.5  # rounding at the prongs' roots

    def __post_init__(self) -> None:
        if self.wall_t < 2:
            raise ValueError("the slot leaves the ring's wall under 2 mm")
        if self.slot_k >= self.slot_w / 2:
            raise ValueError("the slot's front corner cuts must leave a flat across its front")
        if self.corner_r > self.drop + self.above - self.cut - 0.5:
            raise ValueError("the corner rounding runs up into the plate's cut corners")
        if not 0 < self.span(self.shelf) <= self.bridge:
            raise ValueError("the ring's upper side wall would bridge further than `bridge`, or not at all")
        if self.u_top > self.ring_bottom or self.u_top - self.leg_r < self.bottom + self.land + 5:
            raise ValueError("the plate must end below the ring and well above the foot")
        if self.root_r < 0 or self.behind > self.clear_behind - 1 or self.tip_a > self.clear_behind - 1:
            raise ValueError("the hook is wider than fits, or it or the snap reaches within 1 mm of the wall")
        if self.prong_d > self.fit or self.nose >= self.prong_d / 2 or self.catch_a <= 0:
            raise ValueError("the prongs are wider than fits, or the barb starts in front of the board")
        if self.snap_slot / 2 < self.squeeze() + 0.5 or self.nose <= self.snap_slot / 2 + 0.6:
            raise ValueError("the prongs cannot squeeze past the hole, or end in a feather edge")
        if self.pocket_depth > self.plate_t - 1.5 or self.pocket_d < self.prong_d + 2 * self.snap_r + 0.4:
            raise ValueError("the snap's pocket leaves under 1.5 mm of plate, or no room round the prongs")
        clear = min(self.pitch / 2 - self.fit / 2, self.pitch / 2 - (self.hole - self.hook_d) / 2 - self.pocket_d / 2)
        if self.magnet_d / 2 + 1 > clear or self.magnet_t > self.plate_t - 1.5:
            raise ValueError("the magnet pocket runs into a peg or leaves under 1.5 mm of plate in front of it")

    @property
    def width(self) -> float:
        return self.pitch - self.gap

    @property
    def wall_t(self) -> float:
        """The ring's wall, at the sides."""
        return (self.width - self.slot_w) / 2

    @property
    def front_t(self) -> float:
        """The ring's front wall, measured level: `wall_t` thick square to its lean."""
        return self.wall_t / cos(radians(self.lean))

    @property
    def outer_k(self) -> float:
        """The cut across the ring's outside front corners that leaves `wall_t` of wall, measured
        square to the leaning face, outside the slot's own corner cut."""
        c = cos(radians(self.lean))
        return self.front_t + self.wall_t + self.slot_k - self.wall_t * sqrt(1 + c * c) / c

    @property
    def root_r(self) -> float:
        """Rounding at the hook's root: it brings the root to `fit` just as the plate comes home."""
        return (self.fit - self.hook_d) / 2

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
    def snap_z(self) -> float:
        """Height of the snap's axis: in the middle of its hole when the hook rests on the bottom of its own."""
        return -self.pitch + (self.hole - self.hook_d) / 2

    @property
    def u_top(self) -> float:
        """Lower edge of the plate, beside the leg."""
        return self.snap_z - self.pocket_d / 2 - self.u_gap

    def inside(self, z: float) -> float:
        """The ring's inside face at height z, from the board: it leans out going up."""
        return self.plate_t + self.opening + (z - self.shelf) * tan(radians(self.lean))

    @property
    def haunch_reach(self) -> float:
        """How far from the board the haunch reaches, where it meets the ring's upper side wall."""
        return self.plate_t - FOOT + self.slot_w * tan(radians(self.overhang))

    def span(self, z: float) -> float:
        """How far the ring's upper side wall bridges at height z: from the haunch to the slot's front cut."""
        return self.inside(z) - self.slot_k - self.haunch_reach

    @property
    def behind(self) -> float:
        """How far the hook reaches behind the board's face."""
        return self.depth + self.hook_r + self.hook_d / 2

    @property
    def snap_slot(self) -> float:
        """The slot between the prongs."""
        return self.prong_d - 2 * self.prong_t

    @property
    def catch_a(self) -> float:
        """Where the barb's ramp starts, behind the board's face: so that the smaller hole's rim sits `seat` up it."""
        return self.depth - (self.hole / 2 - self.prong_d / 2 + self.seat) / tan(radians(self.catch))

    @property
    def crest_a(self) -> float:
        return self.catch_a + self.barb / tan(radians(self.catch))

    @property
    def lead_a(self) -> float:
        return self.crest_a + self.crest

    @property
    def tip_a(self) -> float:
        """How far the snap reaches behind the board's face."""
        return self.lead_a + (self.prong_d / 2 + self.barb - self.nose) / tan(radians(self.lead))

    def squeeze(self, hole: float | None = None) -> float:
        """How far each prong bends in as its barb passes through a hole, mm."""
        return self.prong_d / 2 + self.barb - (self.hole if hole is None else hole) / 2

    def seated(self, hole: float | None = None) -> float:
        """How far each prong stays bent in when home (negative: the plate can pull out that far
        times 1 / tan(catch) before the rim's back edge meets the ramp)."""
        hole = self.hole if hole is None else hole
        return (self.depth - self.catch_a) * tan(radians(self.catch)) - (hole / 2 - self.prong_d / 2)

    def prong_outline(self) -> np.ndarray:
        """One prong's outside in the section down the middle, as (distance behind the board's
        face, height above the snap's axis), from the plate's back to the tip."""
        r = self.prong_d / 2
        return np.array([(0, r), (self.catch_a, r), (self.crest_a, r + self.barb), (self.lead_a, r + self.barb),
                         (self.tip_a, self.nose), (self.tip_a, self.snap_slot / 2)])

    def hang(self, hole: float | None = None, n: int = 13) -> tuple[float, float]:
        """Hanging the holder on: the least room, in mm, between the hook and the steel (negative
        jams), and the most each prong has to bend in on the way, in mm at its barb.

        Seen in section down the middle (x = 0), where the hook and prongs are widest. The board is
        `depth` thick with holes `hole` wide (default `hole`, the smaller board's): the rim makes
        each hole a short tube. The hook's root rounding is left out: it is meant to bear on the
        hole's front edge as the plate comes home.
        The motion: tilted bottom out, the holder is pushed straight in until the hook's bend
        centre is `off` in front of the back of the rim; it turns down about that centre to
        hanging, then is pushed home. The best tilt and stand-off are taken, and the best height of
        the hook in its hole, as a hand finds them.
        The hook and the plate are rigid. A prong bends: where a point of it would be inside the
        steel, it must bend in by that much there, which as a bend at the barb is that much over
        the share of the barb's movement that point has (a cantilever from the pocket's floor).
        The first number is the largest least-room over the paths; the second is the bend on that path.
        """
        hole = self.hole if hole is None else hole
        r = self.prong_d / 2
        a = np.linspace(-pi / 2, -pi, 60)
        hook = np.vstack([np.column_stack([np.linspace(0, -self.depth, 30), np.zeros(30)]),
                          np.column_stack([-self.depth + self.hook_r * np.cos(a), self.hook_r + self.hook_r * np.sin(a)])])
        plate = np.column_stack([np.zeros(60), np.linspace(self.bottom, self.above, 60)])  # its back face
        corners = self.prong_outline()
        side = np.vstack([np.linspace(p, q, 12, endpoint=False) for p, q in zip(corners, corners[1:])] + [corners[-1:]])
        length = self.pocket_depth + self.crest_a  # root to barb
        xi = (side[:, 0] + self.pocket_depth) / length
        share = np.where(xi < 1, (3 * xi**2 - xi**3) / 2, 1 + 1.5 * (xi - 1))  # of the barb's movement
        prongs = [(np.column_stack([-side[:, 0], self.snap_z + s * side[:, 1]]), s) for s in (1, -1)]
        centre = np.array([-self.depth, self.hook_r])

        def worst(sag):  # sag: how far the hook's axis is below its hole's; hanging, it rests on the bottom
            tops = (hole / 2 + sag, -self.pitch + hole / 2 + sag)  # top edge of each hole
            steel = [(tops[0], 200.0), (tops[1], tops[0] - hole), (-400.0, tops[1] - hole)]

            def at(pose):  # (hook's least room, the prongs' bend) in one pose
                p = pose(hook)
                dy = np.maximum(np.maximum(-self.depth - p[:, 0], p[:, 0]), 0)
                gap = np.full(len(p), np.inf)
                for z0, z1 in steel:
                    gap = np.minimum(gap, np.hypot(dy, np.maximum(np.maximum(z0 - p[:, 1], p[:, 1] - z1), 0)))
                dig = pose(plate)[:, 0].min()  # the plate touches the face at home: only digging in counts
                room = min((gap - self.hook_d / 2).min(), dig if dig < -1e-9 else np.inf)
                bend = 0.0
                for pts, s in prongs:
                    p = pose(pts)
                    in_board = (p[:, 0] > -self.depth) & (p[:, 0] < 0)
                    edge = tops[1] if s > 0 else tops[1] - hole
                    need = np.where(in_board, s * (p[:, 1] - edge), 0.0)
                    bend = max(bend, float((need / share).max()))
                return room, bend

            def turned(th, off):
                m = np.array([[cos(th), -sin(th)], [sin(th), cos(th)]])
                return lambda p: (p - centre) @ m.T + centre + [off, 0]

            best = (-np.inf, np.inf)
            tilts = np.radians(np.arange(0, 91, 3))
            for off in np.linspace(0, self.depth, n):
                swing = [at(turned(th, off)) for th in tilts]
                home = [at(lambda p, o=o: p + [o, 0]) for o in np.linspace(off, 0, 16)]
                for i, th in enumerate(tilts):  # in from the front at this tilt, then down, then home
                    push = [at(lambda p, s=s: turned(th, off)(p) + [s, 0]) for s in np.linspace(0, 12, 25)]
                    path = push + swing[:i + 1] + home
                    got = (min(p[0] for p in path), max(p[1] for p in path))
                    if got[0] > best[0]:
                        best = got
            return best

        found = [worst(sag) for sag in np.linspace(0, (hole - self.hook_d) / 2, 4)]
        return max(found, key=lambda f: f[0])

    @property
    def up(self) -> tuple[float, float, float]:
        """Up on the printer, in the holder's own axes: it prints on its side."""
        return (1.0, 0.0, 0.0)


HOLDER = Holder()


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


def _cut_corners(h: Holder, low: float) -> list[tuple[float, float]]:
    """A rectangle the plate's width from `low` to the plate's top, its corners cut, as (x, z)."""
    half, c = h.width / 2, h.cut
    return [(-half, low + c), (-half + c, low), (half - c, low), (half, low + c),
            (half, h.top - c), (half - c, h.top), (-half + c, h.top), (-half, h.top - c)]


def _block(h: Holder) -> Face:
    """The plate above its lower edge, seen from the front."""
    return Plane.XZ * Polygon(*_cut_corners(h, h.u_top), align=None)


def _front(h: Holder) -> Face:
    """The plate's outline seen from the front: the block, and one leg down the bed side."""
    half = h.width / 2
    pts = [(-half, h.bottom), (-half + h.leg_w, h.bottom), (-half + h.leg_w, h.u_top)] + _cut_corners(h, h.u_top)[2:]
    face = Polygon(*pts, align=None)
    inside = min(face.vertices(), key=lambda v: abs(v.X + half - h.leg_w) + abs(v.Y - h.u_top))
    return Plane.XZ * fillet(inside, h.leg_r)


def _plate(h: Holder) -> Part:
    return extrude(_front(h), h.plate_t, dir=(0, 1, 0))


def _across(pts: list[tuple[float, float]], x0: float, x1: float) -> Part:
    """A side view, as (y, z) points, made solid from x0 to x1."""
    return extrude(Plane.YZ.offset(x0) * Polygon(*pts, align=None), x1 - x0, dir=(1, 0, 0))


def _corner_side(h: Holder, low: float, back: float) -> Face:
    """Seen from the side: everything from `low` up to the ring's top, and above it the quarter
    round of `corner_r` that fills the corner between the ring's top and the plate. It starts
    `back` from the board, inside the plate."""
    y0, z0, c = h.plate_t, h.shelf, h.corner_r
    mid = (y0 + c - c / sqrt(2), z0 + c - c / sqrt(2))
    pts = [(back, low), (80, low), (80, z0), (y0 + c, z0)]
    lines = [Line(p, q) for p, q in zip(pts, pts[1:])]
    return Face(Wire(lines + [ThreePointArc((y0 + c, z0), mid, (y0, z0 + c)), Line((y0, z0 + c), (back, z0 + c)),
                              Line((back, z0 + c), (back, low))]))


def _haunch(h: Holder) -> Part:
    """The haunch. In plan a wedge: from the bed-side wall, just inside the plate's face, out to
    `haunch_reach` at the other wall, so its face rises at `overhang` as it prints. Seen from the
    side it is the ring's height, with the corner's quarter round above it: across the haunch the
    corner is solid. Its back is buried deep in the plate, its far side in the ring's wall."""
    half, s, back = h.width / 2, h.slot_w / 2, h.plate_t - 2 * BURY
    foot = h.plate_t - FOOT
    reach = foot + (half + s) * tan(radians(h.overhang))  # where the wedge's face leaves the far side
    plan = Polygon((-s, back), (half, back), (half, reach), (-s, foot), align=None)
    zf = h.ring_bottom
    wedge = extrude(Pos(0, 0, zf) * plan, h.shelf + h.corner_r + 1 - zf, dir=(0, 0, 1))
    side = extrude(Plane.YZ.offset(-half) * _corner_side(h, zf, back), h.width, dir=(1, 0, 0))
    return wedge & side & extrude(_block(h), 100, both=True)


def _plan(h: Holder, z: float, t: float) -> Face:
    """The ring seen from above at height z: its slot (t = 0) or its outside (t = `wall_t`), a
    strip from behind the board with its two front corners cut."""
    half = h.slot_w / 2 + t
    front = h.inside(z) + (h.front_t if t else 0)
    k = h.outer_k if t else h.slot_k
    return Pos(0, 0, z) * Polygon((-half, BACK), (-half, front - k), (-half + k, front), (half - k, front),
                                  (half, front - k), (half, BACK), align=None)


def _ring(h: Holder) -> Part:
    """The closed ring, its back end buried in the plate, with the corner's quarter round standing
    on its bed-side wall."""
    leaned = (0.0, sin(radians(h.lean)), cos(radians(h.lean)))
    rise = lambda face, dz: extrude(face, dz / cos(radians(h.lean)), dir=leaned)  # noqa: E731  sheared prism
    zf, half, back = h.ring_bottom, h.width / 2, h.plate_t - BURY
    loop = rise(_plan(h, zf, h.wall_t), h.shelf - zf) - rise(_plan(h, zf - 1, 0), h.shelf + 2 - zf)
    behind = _across([(-40, -200), (back, -200), (back, 200), (-40, 200)], -40, 40)
    corner = extrude(Plane.YZ.offset(-half) * _corner_side(h, h.shelf - 1, back), h.wall_t, dir=(1, 0, 0))
    corner &= _across([(back, -200), (h.plate_t + h.corner_r, -200), (h.plate_t + h.corner_r, 200), (back, 200)], -40, 40)
    return (loop - behind + corner) & extrude(_block(h), 100, both=True)


def _wall(h: Holder) -> Part:
    """The side wall below the ring, on the bed side, its back end buried in the plate. Its front
    edge falls straight from the ring's front, where that meets the bed, to the plate's face
    `land` above the foot; its top runs 2 mm up into the ring."""
    zf, low, y0 = h.ring_bottom, h.bottom + h.land, h.plate_t
    tip = h.inside(zf) + h.front_t - h.outer_k
    top = y0 + (tip - y0) * (zf + 2 - low) / (zf - low)
    half = h.width / 2
    return _across([(y0 - BURY, zf + 2), (top, zf + 2), (y0, low), (y0 - BURY, low)], -half, -half + h.wall_t)


def _teardrop(h: Holder, r: float) -> Face:
    """A circle with a point on its upper side as it prints (+x), its sides at `overhang`: a round
    hole on its side that needs no support. Seen from the front."""
    a = radians(90 - h.overhang)
    return Plane.XZ * (Circle(r) + Polygon((r * cos(a), r * sin(a)), (r / cos(a), 0), (r * cos(a), -r * sin(a)),
                                           align=None))


def _pockets(h: Holder) -> Part:
    """The magnet's pocket and the snap's, cut into the plate's back."""
    magnet = extrude(Pos(0, -0.01, -h.pitch / 2) * _teardrop(h, h.magnet_d / 2), h.magnet_t + 0.01, dir=(0, 1, 0))
    snap = extrude(Pos(0, -0.01, h.snap_z) * _teardrop(h, h.pocket_d / 2), h.pocket_depth + 0.01, dir=(0, 1, 0))
    return magnet + snap


def body(h: Holder = HOLDER, rounded: bool = True) -> Part:
    """Plate, ring and wall: everything in front of the board, every edge rounded by `edge_r`.

    OpenCascade cannot round every edge of the whole body at once, so the plate, the ring and the
    wall are rounded on their own and then joined where the joint is hidden: the ring's and wall's
    back ends are buried `BURY` in the plate, and the ring and wall meet with their outsides
    flush, overlapping by more than two roundings. The pockets are cut afterwards and stay sharp.
    `rounded=False` leaves every edge sharp."""
    pieces = [_plate(h), _ring(h), _haunch(h), _wall(h)]
    if rounded:
        pieces = [_rounded(p, h.edge_r) for p in pieces]
    return pieces[0] + pieces[1:] - _pockets(h)


def _hook(h: Holder) -> Part:
    bend = revolve(Pos(0, -h.depth, 0) * (Plane.XZ * Circle(h.hook_d / 2)),
                   Axis((0, -h.depth, h.hook_r), (-1, 0, 0)), 90)
    tip = Pos(0, -h.depth - h.hook_r, h.hook_r) * Sphere(h.hook_d / 2)  # a domed end
    shank = Pos(0, -(h.depth - 1) / 2, 0) * Rot(90, 0, 0) * Cylinder(h.hook_d / 2, h.depth + 1)  # 1 mm into the plate
    return shank + bend + tip


def _prong(h: Holder, side: int) -> Part:
    """One prong (side +1 the upper, -1 the lower) before the slot is cut: a round bar from inside
    the plate, whose outside steps out up the catch, runs along the crest and falls away down the
    lead to the nose. Each step is the same circle moved over, not a wider one: a wider circle's
    ends would bind in the hole long before its middle did."""
    r, z = h.prong_d / 2, h.snap_z
    disc = lambda a, dz: Pos(0, -a, z + side * dz) * (Plane.XZ * Circle(r))  # noqa: E731

    def run(a0, dz0, a1, dz1):  # the bar from a0 behind the board's face to a1, moving over from dz0 to dz1
        d = np.array([0.0, -(a1 - a0), side * (dz1 - dz0)])
        return extrude(disc(a0, dz0), float(np.linalg.norm(d)), dir=tuple(d / np.linalg.norm(d)))

    bar = (run(-h.pocket_depth - 1, 0, h.catch_a, 0) + run(h.catch_a, 0, h.crest_a, h.barb)
           + run(h.crest_a, h.barb, h.lead_a, h.barb) + run(h.lead_a, h.barb, h.tip_a, h.nose - r))
    keep = [(-40, 0), (40, 0), (40, side * 40), (-40, side * 40)]
    return bar & _across([(y, z + dz) for y, dz in keep], -20, 20)


def _snap(h: Holder, rounded: bool = True) -> Part:
    """The two prongs standing on the floor of their pocket, with the slot between them. Their
    roots are rounded by `snap_r`, outside and in the slot, where bending pulls hardest."""
    r, z, d = h.prong_d / 2, h.snap_z, h.pocket_depth
    q = h.snap_r if rounded else 0.0
    part = _prong(h, 1) + _prong(h, -1)
    length = d + h.tip_a + 2
    slot = Pos(d - length / 2, z) * (RectangleRounded(length, h.snap_slot, q) if q else
                                     Polygon((-length / 2, -h.snap_slot / 2), (length / 2, -h.snap_slot / 2),
                                             (length / 2, h.snap_slot / 2), (-length / 2, h.snap_slot / 2), align=None))
    if q:  # a collar round the root, hollowed to a quarter round
        mid = (r + q - q / sqrt(2), d - q + q / sqrt(2))
        side = Face(Wire([Line((r - 0.2, d), (r + q, d)), ThreePointArc((r + q, d), mid, (r, d - q)),
                          Line((r, d - q), (r - 0.2, d - q)), Line((r - 0.2, d - q), (r - 0.2, d))]))
        part += Pos(0, 0, z) * revolve(Plane.XY * side, Axis.Y, 360)
    reach = (r + q + h.pocket_d / 2) / 2  # the slot is cut only within the pocket
    core = Pos(0, d - length / 2, z) * Rot(90, 0, 0) * Cylinder(reach, length)
    return part - (extrude(Plane.YZ * slot, 20, both=True) & core)


def _with_pegs(part: Part, h: Holder, rounded: bool) -> Part:
    part = part + _hook(h) + _snap(h, rounded)
    if rounded and h.root_r > 0:
        edges = part.edges().filter_by(GeomType.CIRCLE).filter_by(
            lambda e: abs(e.center().Y) < 1e-6 and abs(e.center().Z) < 1e-6 and abs(e.radius - h.hook_d / 2) < 1e-6)
        part = fillet(edges, h.root_r)
    return part


def make(h: Holder = HOLDER, rounded: bool = True) -> Part:
    """The holder as it hangs. `rounded=False` leaves the body's edges sharp and the pegs' roots
    square, for the stress study and for checking what overhangs: the 0.8 mm roundings would need
    a mesh too fine to solve."""
    return _with_pegs(body(h, rounded), h, rounded)


def coupon(h: Holder = HOLDER, rounded: bool = True) -> Part:
    """The top of the plate with the hook and the snap and nothing else: a short print that shows
    whether the snap goes in, holds and comes out, before the whole holder is printed."""
    block = extrude(_block(h), h.plate_t, dir=(0, 1, 0))
    if rounded:
        block = _rounded(block, h.edge_r)
    return _with_pegs(block - _pockets(h), h, rounded)


def _on_bed(part: Part) -> Part:
    part = Rot(0, -90, 0) * part
    return Pos(0, 0, -part.bounding_box().min.Z) * part


def printed(h: Holder = HOLDER) -> Part:
    """The holder on its side, the wall's outside face on the bed, as it prints."""
    return _on_bed(make(h))


def printed_coupon(h: Holder = HOLDER) -> Part:
    return _on_bed(coupon(h))
