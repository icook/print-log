"""Plier rack for a pegboard: screw posts that stay on the board, and rows of loops that slide onto
them. Each post is held by one machine screw that expands a printed anchor in a hole.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. The loops' depth and lean are those of the first holder
(plier_holder.py), which was printed and liked; the anchors, the posts, the screws' fit and the
key between a post and a block are new and unproven. Print in this order: an anchor set and two
`plier-rack-post`, to try the screws and the holes; then `plier-rack-loops-1`, to try the key;
then the wider blocks. Printed so far: `plier-rack-anchors`, `plier-rack-anchors-wider` and one
post. The widest of the first set (1 groove) stayed loose on the board with its screw right in.
The widest of the second (3 notches) went nearly snug, then stopped hard with a little play left.
Both are reported; nothing is measured yet. `plier-rack-anchors-thicker` is the set to try next,
in the same post.

Coordinates are the rack as it hangs: x across the board, y out from the board with the board's
face at y = 0, z up with the screws' axis at z = 0.

    post     over one hole, from the bed to above the loops, with a screw through it 8 mm above the
             loops' top; on its face below the screw, a key
    anchor   a separate print, one in each post: it goes through the board's hole and the screw
             spreads it behind the rim
    block    `loops` slots side by side in one leaning ring `ring` high, each for one handle, with
             a back wall of its own; the pliers hang by their crotch on the front, as on the first
             holder, handles front to back. Behind the back wall, a pad with a keyway over every
             hole the block spans
    funnel   the back of each slot leans in toward the bed by `funnel`, mirroring the leaning
             front, so a handle dropped in near the board is steered clear of it (`flat_back`
             names loops left without it, to compare)

The loops stand in front of the posts, not between them. Between them, the slots shared what the
holes' spacing left (21.2 mm each across four holes); in front, a slot is as wide as is wanted:
`grip` and `play`, 23.4 mm for the 18 mm handle (measured). The play is chosen so that a slot and
a wall together are one hole spacing, which puts a wall, or an end wall, in front of every hole: a
block has one keyway more than it has loops, and a post behind a wall takes that wall's load
straight back. The price is reach: the front is 71.4 mm from the board, 17.5 mm more.

It also costs stiffness, and `ring` is 14 mm, not the first holder's 12, to buy it back. Between
the posts, the posts held the first 16 mm of the end walls; in front, every wall is a bar its
whole 50 mm length, held at the back wall only, and almost all of the rack's movement under a
push is those bars bending (computed: in front of a post the back wall drops under 0.05 mm
while the loops' front drops 1.0 to 1.8). A thicker back wall does nearly nothing; a bar's
stiffness goes as the cube of its height. See studies/plier_rack.py for the figures.

The key. A dovetail on the post's face, from the bed to the loops' top: seen from above it is
`key_neck` wide at the face and widens away from it (`key_flank`), so a block cannot pull off
forward or shift sideways; seen from the front it widens toward the bed (`key_taper`, 5 degrees a
side), so a block slid on from above wedges down under its own weight and the tools', and lifts
off again by hand. The keyways are `key_fit` (0.15 mm, assumed) wider at each flank with the
block's bottom level with the posts'. Because of the wedge the room need not be right: a block
printed exactly as drawn seats `key_drop` (2.0 mm) lower, 0.66 mm for each 0.05 mm of room, so
the height it seats at shows how the room printed. A tight one stands proud; nothing is forced.
A block is held down by friction and weight alone: an upward knock lifts it off. Nothing
computed says how strong this joint is (the stress study joins the pieces solid), and the lips
beside a keyway, `key_lip` wide, are the part of it to watch.

`make` is the same rack in one piece, the loops and their two end pads joined solid to a post on
the first and last hole: the strongest way to print a size that has been settled, and the shape
the stress study solves. `block` and `post` are the separate pieces. A block needs a post on its first and last
hole at least; one on every hole puts a screw behind every wall.

Why screws. The hook of the first two holders must turn in through a hole that is a 3 mm deep
tube, so it has 3.2 mm of slack (measured), and the snap peg of the second fitted one board's
6.32 mm holes better than the other's 6.48 mm (measured). A screw takes up any slack, and nothing
can be reached behind the board, so each screw brings its own nut: the anchor.

The anchor. A block with a pilot hole the screw cuts its thread in; two prongs, one above the
screw and one below, with a slot between; two lugs that stop on the board's face; a neck through
the hole; and behind the rim a 45 degree ramp up to a barb. Relaxed, the barbs are 6.1 mm across
and pass the smaller hole. The slot is narrower than the screw by twice `spread`, so the screw's
end pushes each prong out 0.7 mm behind the board, and the barbs then overlap the back of the rim
by 0.59 mm in the smaller holes and 0.51 mm in the larger (computed from the measured holes). It
sits in a bore in the back of the post, flat-sided so it cannot turn, and can slide `travel`
toward the screw's head. To mount: push an anchor into a post from the back, hold the post to the
board with the anchor in its hole, and drive the screw. The driver's push seats the lugs on the
board, the screw's end spreads the prongs, and once the head is down further turns draw the
anchor forward until its ramps bear on the rim's back edge. Snug, not tight: the thread is
plastic. A post on one screw can turn about it until a block is on two of them. Backing the
screw out lets the prongs spring in again, and the post comes off with its anchor. The screw's
head stays in the open above a block, so a post can be tightened with the block on.

What makes it tight (computed from the measured holes; the rim's 3.0 mm is "about"). Spread, the
default's neck stands 0.20 mm clear of the smaller hole's wall and 0.28 of the larger
(`Mount.wedge`), so nothing grips until the screw has drawn the anchor 0.56 to 0.64 mm toward its
head (`Mount.draw`) and the ramps bear on the rim's back edge. Three things follow. An anchor
with a screw through it and no post for the head to pull against is loose, by design. A wider
barb alone tightens nothing: the ramp starts where the neck ends whatever it climbs to, so the 1
groove anchor needs the same draw as the default. And the draw is all there is: a rim shallower
than measured, a hole broken out wider at the back, or a screw thinner than the standard's each
use some of the 1.5 mm `travel`. `taper` and `spread` are what change it. A neck that thickens
toward its end presses into the hole's wall at the back of the rim as it spreads, so the anchor
is tight in the hole before anything draws it: `WIDER` is three steps of that.

Why the widest of those still stopped short (inferred from the two reports, not measured). By the
figures above the 3 notch anchor presses 0.46 mm into the smaller hole's wall and should have
gone hard before the screw's head was down. It did not, so something is not as drawn. Which is
not known. The rim is a tube pressed back round each hole, 3 mm deep (measured, plier_holder.py),
and the figures take it for a plain cylinder of the measured width all the way back. A pressed
rim need not be one: it can open toward its back edge, and then the hole is narrowest nearer the
face. A taper puts the neck's thickness at its end, 3 mm behind the face, so a hole that grips
nearer the face meets the neck where it is still thin: 1.25 mm behind the face the 3 notch
anchor, spread, stands 0.11 mm clear of the smaller hole's wall and 0.19 of the larger
(computed), and the screw must draw it forward up a shallow taper to close that, which a steel
edge biting into the plastic lengthens. A grip 1 to 1.5 mm behind the face also accounts for the
first set: its 1 groove anchor would need 2.1 to 2.6 mm of draw there and the post allows 1.5.
The other candidates are a screw under 3.5 mm across its threads, which spreads the prongs less
than drawn, and a hole wider than measured. `THICKER` is two steps that help in each case: the
same barbs,
spread and nose as 3 notches, with the neck thick from the lugs back (`neck_d` 5.0 and 5.5 for
4.6, 0.1 mm a side under the smaller hole at their thickest). 1.25 mm behind the face they press
0.06 and 0.26 mm into the smaller hole's wall, and stand 0.02 clear of and 0.18 into the larger
(computed), and 3 mm behind it 0.57 and 0.65 mm into the smaller, for the 3 notch anchor's 0.46.
The mark the hole leaves round a used anchor's neck shows where it grips: its distance from the
lugs is the figure to measure.

The prongs (computed, studies/plier_rack.py, elements of 0.5 mm halved to 0.25 with no figure
moving more than a twentieth). Spread 0.7 mm, a 10 mm prong is stretched 2.4 % where its neck
meets the lugs and 2.0 % at its root, against an assumed 2.5 % that PETG springs back from. It
pushes back with 3.3 N. Those are read where the screw first bears, 0.3 mm behind the neck's end.
An earlier reading took the movement averaged over the whole land, further out, and gave 1.9 %,
1.5 % and 2.6 N: about a quarter low. `Mount.strain` was fitted to that earlier reading, so it
too reads low (1.8 % for the default), and it sees neither the slot's width nor `taper`. It
still ranks screw lengths, since shorter prongs are stretched more, and refuses a mount whose
prongs would pass the limit by its own count. It does not clear the wider or the thicker
anchors. The wider, by the
study (root, then neck): 1 notch 2.5 and 2.7 %, 2 notches 2.7 and 3.0 %, 3 notches 3.2 and
3.3 %, pushing back with 3.7, 4.3 and 4.9 N. All three are past the assumed limit, on purpose: they
are trial pieces, and whether a prong takes a set is one of the things the trial records. More
spread loads the root, because the slot is narrower and the prong deeper there; more taper loads
the neck. Squeezed to pass the smaller hole, their prongs are stretched 1.0, 1.5 and 2.0 % the
other way, for a moment. The study spreads a prong in free air. In a hole its neck meets the wall
first and bends about that, which this solver, having no contact, does not show. The thicker
anchors: 3.4 % at the root and 1.2 % at the neck, then 3.6 and 0.8 %, pushing back with 5.3 and
5.5 N. A thick neck stretches little, with less of a step down from the prong in front of
it, and sends the bending to the root, the highest of any anchor yet.

The screws. 6-32 flat head machine screws from an electrician's kit (read off its label: slotted,
in 19.05, 25.4, 31.75, 38.1, 50.8 and 76.2 mm). A flat head is countersunk and its length is
overall, so each post's face has an 82 degree countersink and the head's top lies flush with it.
The thread's 3.5 mm, the head's 7.1 mm and the 82 degrees are the standard's, not measured: a
smaller head sits a little below flush. `screw_len` moves the post's face, and the loops with it:
15.7 mm in front of the board where the length allows, nearer for a short screw (shorter prongs),
further out for a long one so its end stays 1 mm off the wall 15.5 mm behind the board's face
(measured). Lengths from 19.9 to 45.9 mm build: of the kit's, 25.4 (the default), 31.75 and 38.1.

Every piece prints upright, as it hangs, on its bottom, with no supports. Why: every wall is then
vertical or leans at most `lean` (35 degrees) from upright; the layers lie flat, so a tool's
weight bends the loops' walls along their layers, not across them, and pulls a key along its
layers too; a key and its keyway are the same way up on the bed, so whatever the printer does to
one it does to the other; and the only things printed over air are, in a post, the 4.9 mm flat
roof of the bore and the tops of the 3.8 mm screw hole and its countersink. A block prints over
no air at all. Every edge is rounded 0.8 mm but the keys' and those on the bed, which are cut
back 0.4 mm at 45 degrees; a key is as much narrower on the bed and a keyway as much wider, since
the first layer spreads. An anchor prints lying on one of its flats, its prongs side by side, so
the layers run along the prongs and bending does not peel them apart. `anchors` is eight of them
on a thin sprue to snip off: two of each of `VARIANTS`, marked with 0 to 3 grooves on the block's
top. `anchors_wider` is six: two of each of `WIDER`, marked with 1 to 3 notches through the
block's upper edge. `anchors_thicker` is two, one of each of `THICKER`, with 1 and 2 notches
through both edges: two sets had left eight anchors untried.

The loops' walls, 2.0 and 2.4 mm, are thinner than three perimeters from each side (0.4 mm
nozzle), so they print solid at any infill. Only the posts and the pads have an inside to fill.

Clearances assumed: `key_fit` 0.15 mm at each flank of a key and `key_tip` 0.2 mm at its front;
`fit` 0.15 mm each side between the anchor and its bore; 0.11 mm each side between the relaxed
barbs and the smaller hole (the wider anchors' barbs are 0.34 to 0.64 mm a side wider than that
hole and go in with the prongs pinched together, which the slot has room for); the pilot 0.4 mm
under the screw's threads; the rim 3.0 mm deep (measured "about"), with the neck 0.4 mm longer.
"""

from dataclasses import dataclass, replace
from math import cos, radians, sin, tan

from build123d import (Axis, Box, CenterArc, Cylinder, Face, Line, Part, Plane, Polygon, Pos, Rot, Wire, chamfer, extrude,
                      loft, revolve)

from .plier_holder import _rounded, _sharp  # noqa: F401  rounding every sharp edge; _sharp is for the tests

BACK = -30.0  # far behind the board: where the loops' outlines start, cut off behind the back wall
BURY = 1.0  # pieces rounded on their own are sunk this far into their neighbours, so the roundings are hidden


@dataclass(frozen=True)
class Mount:
    """One screw and the anchor it expands, and the hole in the board they go through."""

    screw_d: float = 3.5  # 6-32 (read off the kit's label), across the threads (the standard's; not measured)
    screw_len: float = 25.4  # overall, a flat head's length: the kit has 19.05, 25.4, 31.75, 38.1, 50.8 and 76.2
    screw_lead: float = 1.0  # the screw's blunt end narrows over this length (assumed)
    head_d: float = 7.1  # a flat head, countersunk: the widest the standard allows for 6-32 (not measured)
    head_angle: float = 82.0  # across the head's cone (the standard's)
    pilot_d: float = 3.1  # the screw cuts its own thread in a hole this wide (assumed)
    clear_d: float = 3.8  # the screw passes freely through the rack's front
    hole: float = 6.32  # the smaller board's holes; the other's are `hole_max` (measured, calipers)
    hole_max: float = 6.48
    rim: float = 3.0  # through a hole: the board's face to the back of the rim round it (measured, "about")
    clear_behind: float = 15.5  # the board's face to the wall behind it, least of both boards (measured)
    barb_d: float = 6.1  # across the two barbs, relaxed
    spread: float = 0.7  # each prong is pushed out this far at its end by the screw
    neck_d: float = 4.6  # across the prongs where they pass through the hole, at the lugs
    taper: float = 0.0  # each prong's neck grows this much thicker from the lugs to its end: spread, it wedges in the hole
    prong_d: float = 6.0  # across the prongs in front of the board
    nose_d: float = 4.8
    flat: float = 4.6  # across the two flats: they stop it turning, and one of them is on the bed
    lug: float = 8.0  # across the two lugs that stop on the board's face
    lug_t: float = 1.0
    thread: float = 4.0  # length of the unsplit block the screw threads into
    travel: float = 1.5  # the anchor can be drawn this far toward the screw's head before its block bottoms
    slack: float = 0.4  # the neck is this much longer than the rim is deep
    land: float = 1.5  # length of the barb at full width
    nose: float = 1.2
    seat_t: float = 3.6  # the post's front wall, between its face and the anchor's bore; the head is sunk in it
    seat_want: float = 15.7  # the post's face stands this far in front of the board when the screw's length allows
    fit: float = 0.15  # room round the anchor in its bore, each side
    post_wall: float = 1.85  # plastic beside the bore
    neck_r: float = 0.4  # rounding where the neck meets the lugs; it sits in the hole's mouth
    relief: float = 0.1  # room between the screw and the spread prongs, away from where it bears
    past: float = 0.5  # the screw's full width comes at least this far past where it begins to bear
    # Stretch at the prong's neck = strain_k * spread / prong_len ** 2. Computed: fitted within 5 % to the
    # prong study at lengths of 7.5, 8.5, 10 and 12.75 mm, elements halved at the first and third. That was
    # the study's earlier reading, about a quarter low, and blind to the slot and `taper`: see "The prongs".
    strain_k: float = 2.6
    strain_max: float = 0.025  # what a prong may be stretched and still spring back (assumed, PETG)

    def __post_init__(self) -> None:
        if self.prong_in < 2:
            raise ValueError(f"a {self.screw_len} mm screw is too short: under 2 mm of prong in front of the board")
        if self.seat > 2 * self.seat_want:
            raise ValueError(f"a {self.screw_len} mm screw is too long: its head would stand {self.seat:.1f} mm off the board")
        if self.strain > self.strain_max:
            raise ValueError(f"the prongs are {self.prong_len:.1f} mm long and would be stretched {self.strain:.1%} "
                             f"at their roots: use a longer screw or less spread")
        if self.squeeze > self.slot / 2 - 0.15 or self.neck_d + 2 * self.taper > self.hole - 0.2:
            raise ValueError("the barbs must pass the smaller hole, squeezed together if they are wider, and the neck "
                             "must pass it as it is")
        if self.ramp < 0.3 or self.catch(self.hole_max) < 0.3:
            raise ValueError("the barbs must stand 0.3 mm out from the neck and catch 0.3 mm behind the larger hole")
        if self.draw(self.hole_max) > self.travel - 0.5:
            raise ValueError("the block would bottom in its bore before the ramps reach the back of the larger hole's rim")
        if self.slot < 1.2 or self.neck_d / 2 - (self.screw_d / 2 + self.relief - self.spread) < 0.6:
            raise ValueError("the slot is too narrow to print, or the neck's wall is under 0.6 mm")
        if self.seat_t - self.sink < 1.2:
            raise ValueError("under 1.2 mm of the post's front wall is left behind the head's countersink")
        if self.behind > self.clear_behind - 1:
            raise ValueError("the anchor or the screw reaches within 1 mm of the wall behind the board")

    @property
    def reach_min(self) -> float:
        """The screw's tip must come at least this far behind the board's face: past the ramp by its
        own blunt end and `past`, so the prongs are fully spread before the head seats."""
        return self.rim + self.slack + self.ramp + self.screw_lead + self.past

    @property
    def sink(self) -> float:
        """Depth of the countersink: the head's cone from its rim down to the screw's hole."""
        return (self.head_d - self.clear_d) / 2 / tan(radians(self.head_angle / 2))

    @property
    def seat(self) -> float:
        """The post's face, where the top of the screw's head lies flush, in front of the board's
        face. `seat_want` unless the screw is so long that its tip would touch the wall, or so short
        that it would not spread the prongs."""
        return min(max(self.seat_want, self.screw_len - (self.clear_behind - 1)), self.screw_len - self.reach_min)

    @property
    def reach(self) -> float:
        """How far the screw's tip comes behind the board's face."""
        return self.screw_len - self.seat

    @property
    def bore(self) -> float:
        """Depth of the bore in the rack's back that the anchor sits in."""
        return self.seat - self.seat_t

    @property
    def prong_in(self) -> float:
        """Length of the prongs between the lugs and the block."""
        return self.bore - self.travel - self.thread - self.lug_t

    @property
    def root(self) -> float:
        """Where the prongs begin, in front of the board's face, with the lugs on the face."""
        return self.lug_t + self.prong_in

    @property
    def neck(self) -> float:
        return self.rim + self.slack

    @property
    def ramp(self) -> float:
        """Length of the 45 degree ramp from the neck's end up to the barb."""
        return (self.barb_d - self.neck_d) / 2 - self.taper

    @property
    def squeeze(self) -> float:
        """How far each prong must be pressed in for the barbs to pass the smaller hole: none if
        they are narrower than it. The slot between the prongs is the room there is."""
        return max(0.0, (self.barb_d - self.hole) / 2)

    @property
    def prong_len(self) -> float:
        """From the prongs' root to where the screw bears on them."""
        return self.root + self.neck

    @property
    def tail(self) -> float:
        """How far the anchor reaches behind the board's face with its lugs on the face."""
        return self.neck + self.ramp + self.land + self.nose

    @property
    def behind(self) -> float:
        return max(self.tail, self.reach)

    @property
    def slot(self) -> float:
        """Between the prongs: the screw is this much wider by twice the spread."""
        return self.screw_d - 2 * self.spread

    @property
    def strain(self) -> float:
        return self.strain_k * self.spread / self.prong_len**2

    def catch(self, hole: float | None = None) -> float:
        """How far each spread barb overlaps the back of the rim."""
        return (self.barb_d - (self.hole if hole is None else hole)) / 2 + self.spread

    def wedge(self, hole: float | None = None) -> float:
        """How far each spread prong would stand into the hole's wall at the back of the rim, with
        the lugs on the board's face. Negative: it stands that far clear, and the anchor must be
        drawn forward (`draw`) before anything bears. Positive: spreading alone jams the neck in
        the hole, and the prong or the board gives by that much."""
        return self.neck_at(self.rim) + self.bend(-self.rim) - (self.hole if hole is None else hole) / 2

    def draw(self, hole: float | None = None) -> float:
        """How far the screw must draw the spread anchor toward its head before the anchor bears
        on the back edge of the rim: along what is left of the neck, then up the 45 degree ramp."""
        gap = -self.wedge(hole)
        if gap <= 0:
            return 0.0
        rise = self.neck_at(self.neck) + self.spread - self.neck_at(self.rim) - self.bend(-self.rim)
        return self.slack * gap / rise if gap <= rise else self.slack + gap - rise

    def neck_at(self, depth: float) -> float:
        """The relaxed neck's radius `depth` behind the lugs: it tapers from the rounding at the lugs
        to its end."""
        along = (depth - self.neck_r) / (self.neck - self.neck_r)
        return self.neck_d / 2 + self.taper * min(max(along, 0.0), 1.0)

    def bend(self, y: float) -> float:
        """How far a spread prong has moved out at y (from the board's face, negative behind it): an
        even bar held at its root and pushed at its end."""
        t = min(max((self.root - y) / self.prong_len, 0.0), 1.0)
        return self.spread * t * t * (3 - t) / 2

    @property
    def bore_w(self) -> float:
        return self.flat + 2 * self.fit

    @property
    def bore_h(self) -> float:
        """The bore is taller than the lugs by the room they need to spread."""
        return self.lug + 2 * (self.spread + self.fit)

    @property
    def post_w(self) -> float:
        return self.bore_w + 2 * self.post_wall


MOUNT = Mount()


def _turned(profile: list[tuple[float, float]]) -> Part:
    """A profile of (y, radius) points turned about the y axis."""
    return revolve(Polygon(*[(r, y) for y, r in profile], align=None), Axis.Y, 360)


def _across_x(y0: float, y1: float, z0: float, z1: float, width: float) -> Part:
    return Pos(0, (y0 + y1) / 2, (z0 + z1) / 2) * Box(width, abs(y1 - y0), abs(z1 - z0))


def anchor(m: Mount = MOUNT, marks: int = 0, notches: int = 0, under: int = 0) -> Part:
    """The anchor as it sits in the board, its lugs on the board's face (y = 0), the prongs above
    and below the screw. `marks` grooves along the block's side tell one variant of the first trial
    set from another; `notches` across its upper edge, one of the second; the third has as many
    again across its lower edge, `under`."""
    front = m.root + m.thread
    n, bar = m.neck, m.barb_d / 2
    q = m.neck_r  # the neck meets the lugs' back in a quarter round: bending stretches the prong there too
    round_ = [(-q + q * cos(radians(a)), m.neck_d / 2 + q - q * sin(radians(a))) for a in range(0, 91, 15)]
    outside = [(m.root, 0), (m.root, m.prong_d / 2), (0, m.prong_d / 2), *round_, (-n, m.neck_d / 2 + m.taper),
               (-n - m.ramp, bar), (-n - m.ramp - m.land, bar), (-m.tail, m.nose_d / 2), (-m.tail, 0)]
    part = _turned(outside) & _across_x(-m.tail - 1, front + 1, -10, 10, m.flat)
    part += _across_x(0, m.lug_t, -m.lug / 2, m.lug / 2, m.flat)  # lugs
    part += _across_x(m.root, front, -m.lug / 2, m.lug / 2, m.flat)  # block

    # The slot between the prongs, its root a half round: bending stretches the prongs there.
    half = m.slot / 2
    part -= _across_x(-m.tail - 1, m.root - half, -half, half, 20)
    part -= Pos(0, m.root - half, 0) * Rot(0, 90, 0) * Cylinder(half, 20)

    # The screw's way through. In the block it is the pilot. Along the prongs it is wide enough to
    # clear the threads once the prongs are spread, and no wider: it follows the curve a spread
    # prong takes. The screw therefore bears only at the end, on the slot's own faces.
    screw = m.screw_d / 2 + m.relief
    inside = [(front + 1, 0), (front + 1, screw), (front, screw), (front - 0.4, m.pilot_d / 2), (m.root, m.pilot_d / 2)]
    steps = 12
    for i in range(1, steps + 1):
        y = m.root - 0.5 - (m.prong_len - 0.5) * (i - 1) / (steps - 1)
        inside.append((y, screw - m.bend(y)))
    inside += [(-n - 0.3, half - 0.2), (-n - 0.3, 0)]
    part -= _turned(inside)

    for i in range(marks):  # grooves on the side away from the bed, clear of the pilot
        side = 1 if i % 2 == 0 else -1
        z = side * (m.pilot_d / 2 + 0.9 + 1.2 * (i // 2))
        part -= Pos(m.flat / 2, (m.root + front) / 2, z) * Box(0.8, m.thread + 1, 0.6)
    for edge, count in ((1, notches), (-1, under)):  # short cuts through an edge of the same side, clear of the pilot
        for i in range(count):
            y = (m.root + front) / 2 + 1.2 * (i - (count - 1) / 2)
            part -= Pos(m.flat / 2, y, edge * (m.lug / 2 - 0.7)) * Box(0.8, 0.6, 1.42)
    return part


def _on_bed(part: Part) -> Part:
    return Pos(0, 0, -part.bounding_box().min.Z) * part


def anchor_printed(m: Mount = MOUNT, marks: int = 0, notches: int = 0, under: int = 0) -> Part:
    """The anchor lying on one flat, as it prints."""
    return _on_bed(Rot(0, -90, 0) * anchor(m, marks, notches, under))


# The anchors of the trial set: what differs from MOUNT, and how many grooves mark it.
VARIANTS = (
    ({}, 0),
    ({"barb_d": 6.4}, 1),
    ({"spread": 0.5}, 2),
    ({"barb_d": 5.8}, 3),
)


# The second trial set, after the widest of the first (1 groove) stayed loose on the board with its
# screw right in: what differs from MOUNT, and how many notches mark it. Each is wider at the barbs,
# spread further and tapered more than the one before, and all three more than any of the first set.
# They fit the post as printed: nothing that meets the post differs. Their barbs are wider than the
# hole and go in with the prongs squeezed together; their noses are longer to lead them in.
WIDER = (
    ({"barb_d": 7.0, "spread": 0.75, "taper": 0.3, "nose": 1.8}, 1),
    ({"barb_d": 7.3, "spread": 0.8, "taper": 0.45, "nose": 1.8}, 2),
    ({"barb_d": 7.6, "spread": 0.85, "taper": 0.6, "nose": 1.8}, 3),
)


# The third trial set, after the widest of the second (3 notches) went nearly snug and then stopped
# hard with a little play left (reported). Its barbs, spread and nose are kept. What grows is the
# neck where it leaves the lugs: the thick part of the 3 notch anchor's neck is 3 mm behind the
# board's face, and a hole that grips nearer the face never reaches it. One of each: a notch in
# both edges, and two in both.
THICKER = (
    ({"barb_d": 7.6, "spread": 0.85, "neck_d": 5.0, "taper": 0.5, "nose": 1.8}, 1),
    ({"barb_d": 7.6, "spread": 0.85, "neck_d": 5.5, "taper": 0.3, "nose": 1.8}, 2),
)


def anchors(m: Mount = MOUNT, each: int = 2, pitch: float = 12.0, variants=VARIANTS, mark: str = "grooves") -> Part:
    """Every variant, `each` of each, lying in a row and joined by a thin sprue so that the row is
    one solid in one file; snip them off. In the order of `variants` along +x, marked with grooves
    (the first set, 0 to 3), with notches in the upper edge (the second, 1 to 3) or with notches in
    both edges (the third, 1 and 2)."""
    marked = {"grooves": lambda v, n: anchor_printed(v, n), "notches": lambda v, n: anchor_printed(v, notches=n),
              "both edges": lambda v, n: anchor_printed(v, notches=n, under=n)}[mark]
    row = None
    count = 0
    for changes, marks in variants:
        v = replace(m, **changes)
        one = marked(v, marks)  # along y, its block toward +y
        for _ in range(each):
            placed = Pos(count * pitch, -(v.root + v.thread), 0) * one  # the blocks' ends in one line
            row = placed if row is None else row + placed
            count += 1
    # The sprue is two layers on the bed. It is built through the bed and cut off there: joined
    # with its underside exactly on the anchors', OpenCascade returns a solid that is not valid.
    sprue = Pos((count - 1) * pitch / 2, 0.45, 0) * Box((count - 1) * pitch + 4, 1.5, 0.8)
    return (row + sprue) & Pos((count - 1) * pitch / 2, 0, 50) * Box(count * pitch + 40, 200, 100)


def anchors_wider(m: Mount = MOUNT, each: int = 2, pitch: float = 12.0) -> Part:
    """The second trial set: two of each of WIDER on a sprue, marked 1 to 3 notches."""
    return anchors(m, each, pitch, WIDER, "notches")


def anchors_thicker(m: Mount = MOUNT, each: int = 1, pitch: float = 12.0) -> Part:
    """The third trial set: one of each of THICKER on a sprue, marked with 1 and 2 notches in both edges."""
    return anchors(m, each, pitch, THICKER, "both edges")


@dataclass(frozen=True)
class Rack:
    mount: Mount = MOUNT
    pitch: float = 25.4  # hole spacing: 254 mm over ten holes (measured)
    pegs: int = 4  # holes in a row that the block has a keyway over; a post goes on the first and the last
    loops: int = 3
    grip: float = 18.0  # the widest handle to fit (measured)
    play: float = 5.4  # a slot is this much wider than that: with it a slot and a wall are one `pitch`, a wall over each hole
    wall: float = 2.0  # between two loops
    rim_t: float = 2.4  # the loops' outer wall, at the sides and across the front
    plate_t: float = 2.4  # the loops' back wall
    ring: float = 14.0  # height of the loops
    lean: float = 35.0  # the loops' front leans out this far from upright
    opening: float = 47.75  # front to back at the top, from the back wall's face to the front's inside
    slot_r: float = 7.5  # rounding of each slot's front corners
    funnel: float = 3.0  # the slot's back leans in by this much from top to bottom; 0 for none
    flat_back: tuple[int, ...] = ()  # loops, counted from 0 at -x, left without that lean
    rise: float = 8.0  # the screws' holes are this far above the loops' top
    cap: float = 2.3  # plastic above the anchor's bore
    key_d: float = 2.4  # a post's key stands this far out of its face
    key_neck: float = 3.2  # the key's width at the face, at its top
    key_flank: float = 30.0  # each side widens away from the face at this angle: the undercut that holds a block on
    key_taper: float = 5.0  # and widens toward the bed at this angle: the wedge a block's weight seats it on
    key_fit: float = 0.15  # room at each flank with the block's bottom level with the post's (assumed: holes print small)
    key_tip: float = 0.2  # room between the key's front and the keyway's floor
    key_lip: float = 2.5  # plastic beside a keyway at its widest
    edge_r: float = 0.8  # every edge not rounded by something larger, but the keys' and those on the bed
    bed_c: float = 0.4  # the edges on the bed are cut at 45 degrees
    overhang: float = 45.0  # steepest lean from upright that prints without support (assumed)

    def __post_init__(self) -> None:
        if self.pegs < 1 or self.loops < 1 or any(not 0 <= i < self.loops for i in self.flat_back):
            raise ValueError("at least one peg and one loop, and `flat_back` must name loops that exist")
        if self.play < 2:
            raise ValueError(f"a slot needs 2 mm of play round the {self.grip} mm handle")
        if self.slot_r >= self.slot_w / 2 or self.lean > self.overhang:
            raise ValueError("the slot's front rounding must leave a flat, and the front must not lean past what prints")
        if self.funnel > 6 or self.rise < self.mount.bore_h / 2 + 1:
            raise ValueError("the back's lean or the height of the screws is out of range")
        if self.span > self.width - self.rim_t:
            raise ValueError(f"{self.pegs} holes are {self.span:.1f} mm from first to last: the end ones are outside "
                             f"the {self.width:.1f} mm of {self.loops} loops")
        if self.key_w(self.bottom) + 2 * self.key_under > self.mount.post_w or self.key_neck < 2 or self.plate_t < 1.2:
            raise ValueError("the key is wider than its post at the bed, its neck is under 2 mm, or the back wall "
                             "behind the keyways is under 1.2 mm")

    @property
    def span(self) -> float:
        """Between the first and the last hole."""
        return (self.pegs - 1) * self.pitch

    @property
    def keys(self) -> tuple[float, ...]:
        """Where the holes are, across the block: a keyway over each."""
        return tuple(i * self.pitch - self.span / 2 for i in range(self.pegs))

    @property
    def ends(self) -> tuple[float, ...]:
        """The holes that take a post when the rack is one piece: the first and the last."""
        return tuple(sorted({self.keys[0], self.keys[-1]}))

    @property
    def slot_w(self) -> float:
        return self.grip + self.play

    @property
    def inner(self) -> float:
        """What the slots and the walls between them take up."""
        return self.loops * self.slot_w + (self.loops - 1) * self.wall

    @property
    def width(self) -> float:
        return self.inner + 2 * self.rim_t

    @property
    def back_w(self) -> float:
        """Across the back: the loops, or the pads on the end holes where those reach further."""
        return max(self.width, self.span + self.boss)

    def slot_x(self, i: int) -> tuple[float, float]:
        """The two sides of slot i."""
        x0 = -self.inner / 2 + i * (self.slot_w + self.wall)
        return x0, x0 + self.slot_w

    @property
    def shelf(self) -> float:
        """Top of the loops. z = 0 is the height of the screws."""
        return -self.rise

    @property
    def bottom(self) -> float:
        return self.shelf - self.ring

    @property
    def top(self) -> float:
        """Top of the posts."""
        return self.mount.bore_h / 2 + self.cap

    @property
    def face(self) -> float:
        """The posts' faces, from the board: a block's pads bear on them."""
        return self.mount.seat

    @property
    def stand(self) -> float:
        """The loops' back wall stands this far off the posts' faces: the depth of a keyway."""
        return self.key_d + self.key_tip

    @property
    def rear(self) -> float:
        """The back of the slots at their top, from the board."""
        return self.face + self.stand + self.plate_t

    def inside(self, z: float) -> float:
        """The loops' front, its inside face at height z, from the board: it leans out going up."""
        return self.rear + self.opening + (z - self.shelf) * tan(radians(self.lean))

    def back(self, z: float, i: int = 0) -> float:
        """The back of slot i at height z, from the board."""
        if i in self.flat_back or not self.funnel:
            return self.rear
        return self.rear + self.funnel * min(max((self.shelf - self.edge_r - z) / (self.ring - self.edge_r), 0), 1)

    @property
    def reach(self) -> float:
        """Front of the loops at their top, from the board."""
        return self.inside(self.shelf) + self.rim_t / cos(radians(self.lean))

    def key_w(self, z: float) -> float:
        """A key's width at the post's face, at height z: it widens toward the bed."""
        return self.key_neck + 2 * (self.shelf - z) * tan(radians(self.key_taper))

    @property
    def key_under(self) -> float:
        """How far each flank of a key undercuts, from the face to its front."""
        return self.key_d * tan(radians(self.key_flank))

    @property
    def key_grow(self) -> float:
        """A keyway is wider than its key by this at each side: `key_fit` square to the flank."""
        return self.key_fit / cos(radians(self.key_flank))

    @property
    def key_drop(self) -> float:
        """A block whose keyways print `key_fit` tight seats level with its posts. One printed exactly
        as drawn slides this much further down before the wedge takes up the room."""
        return self.key_grow / tan(radians(self.key_taper))

    @property
    def boss(self) -> float:
        """Width of the pad behind the back wall that a keyway is cut in."""
        return self.key_w(self.bottom) + 2 * (self.stand * tan(radians(self.key_flank)) + self.key_grow + self.key_lip)

    @property
    def up(self) -> tuple[float, float, float]:
        """Up on the printer, in the rack's own axes: every piece prints as it hangs."""
        return (0.0, 0.0, 1.0)


RACK = Rack()
PAIR = Rack(loops=2, pegs=3, flat_back=(1,))  # two loops across three holes: one with the leaning back, one without
ONE = Rack(loops=1, pegs=2)  # one loop across two holes: the least to print

PAD = 0.4  # a pad's front is this far behind the back wall's, so the two faces do not coincide
UNDER = 2.0  # pieces are built this far through the bed and cut off there, so no rounding lands on it


def _strip(x0: float, x1: float, front: float, r: float, z: float) -> Face:
    """A strip from behind the board to `front`, its two front corners rounded, seen from above at z."""
    return Face(Wire([
        Line((x0, BACK, z), (x1, BACK, z)), Line((x1, BACK, z), (x1, front - r, z)),
        CenterArc((x1 - r, front - r, z), r, 0, 90), Line((x1 - r, front, z), (x0 + r, front, z)),
        CenterArc((x0 + r, front - r, z), r, 90, 90), Line((x0, front - r, z), (x0, BACK, z)),
    ]))


def _block(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> Part:
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def _from(y: float) -> Part:
    """Everything further from the board than y."""
    return _block(-500, 500, y, y + 500, -500, 500)


def _ring(r: Rack) -> Part:
    """The loops with their back wall: one leaning prism with a slot through it for each."""
    leaned = (0.0, sin(radians(r.lean)), cos(radians(r.lean)))
    lift = lambda face, dz: extrude(face, dz / cos(radians(r.lean)), dir=leaned)  # noqa: E731  sheared prism
    z0 = r.bottom - UNDER
    half = r.width / 2
    part = lift(_strip(-half, half, r.inside(z0) + r.rim_t / cos(radians(r.lean)), r.slot_r + r.rim_t, z0), r.shelf - z0)
    part &= _from(r.face + r.stand)
    for i in range(r.loops):
        x0, x1 = r.slot_x(i)
        part -= lift(_strip(x0, x1, r.inside(z0 - 1), r.slot_r, z0 - 1), r.shelf + 2 - z0) & _from(r.rear)
    return part


def _wedge(r: Rack, i: int) -> Part:
    """The leaning back of slot i: a wedge on the back wall's face, thickest at the bottom, its ends
    sunk in the walls. It ends where the rounding of the back wall's top edge begins."""
    x0, x1 = r.slot_x(i)
    z0, z1 = r.bottom - UNDER, r.shelf - r.edge_r
    thick = r.funnel * (z1 - z0) / (z1 - r.bottom)
    side = Polygon((r.rear - BURY, z0), (r.rear + thick, z0), (r.rear, z1), (r.rear - BURY, z1), align=None)
    return extrude(Pos(x0 - BURY, 0, 0) * (Plane.YZ * side), x1 - x0 + 2 * BURY, dir=(1, 0, 0))


def _pad(r: Rack, x: float, width: float, back: float) -> Part:
    """What joins the back wall to a post's face at x, from `back` to nearly through the wall: where
    a pad reaches past the loops' side it is its own wall, the same thickness behind the keyway."""
    return _block(x - width / 2, x + width / 2, back, r.rear - PAD, r.bottom - UNDER, r.shelf)


def _post(r: Rack, x: float) -> Part:
    """The block a screw goes through, from the bed to above the loops, over the hole at x."""
    w = r.mount.post_w / 2
    return _block(x - w, x + w, 0, r.face, r.bottom - UNDER, r.top)


def _key(r: Rack, x: float, grow: float, deep: float, back: float, z1: float, foot: float = 0.0) -> Part:
    """A key on the post's face at x, from the bed up to z1, or with `grow` and a greater depth the
    keyway cut for it: a dovetail seen from above, wider toward the bed. It starts at `back`, behind
    the face. Over its first `|foot|` above the bed it is that much narrower (a key) or wider (a
    keyway), as the other edges on the bed are cut back: the first layer spreads."""
    under = deep * tan(radians(r.key_flank))

    def outline(z: float, more: float = 0.0):
        n = r.key_w(z) / 2 + grow + more
        return Pos(0, 0, z) * Polygon((x - n, back), (x + n, back), (x + n, r.face), (x + n + under, r.face + deep),
                                      (x - n - under, r.face + deep), (x - n, r.face), align=None)

    if not foot:
        return loft([outline(r.bottom), outline(z1)], ruled=True)
    return (loft([outline(r.bottom, foot), outline(r.bottom + abs(foot))], ruled=True)
            + loft([outline(r.bottom + abs(foot)), outline(z1)], ruled=True))


def _bores(r: Rack, xs: tuple[float, ...]) -> Part:
    """What is cut from each post: the anchor's bore from the back, the screw's hole on from it, and
    the countersink for its head in the post's face."""
    m = r.mount
    cut = None
    for x in xs:
        one = _block(x - m.bore_w / 2, x + m.bore_w / 2, -1, m.bore, -m.bore_h / 2, m.bore_h / 2)
        one += Pos(x, m.seat / 2, 0) * Rot(90, 0, 0) * Cylinder(m.clear_d / 2, m.seat + 2)
        # The countersink, carried 1 mm out past the post's face at the same slope.
        slope = tan(radians(m.head_angle / 2))
        one += Pos(x, 0, 0) * _turned([(m.seat - m.sink, 0), (m.seat - m.sink, m.clear_d / 2),
                                       (m.seat + 1, m.head_d / 2 + slope), (m.seat + 1, 0)])
        cut = one if cut is None else cut + one
    return cut


def _bed(part: Part, r: Rack) -> Part:
    """Cut off flat at the bed."""
    return part & _block(-500, 500, -50, 500, r.bottom, r.bottom + 1000)


def _eased(part: Part, r: Rack, rounded: bool) -> Part:
    """The edges on the bed cut back at 45 degrees, so the first layer's spread stays inside the outline."""
    if not (rounded and r.bed_c):
        return part
    on_bed = lambda e: abs(e.bounding_box().max.Z - r.bottom) < 1e-6 and abs(e.bounding_box().min.Z - r.bottom) < 1e-6  # noqa: E731
    return chamfer([e for e in part.edges() if on_bed(e)], r.bed_c)


def _loops(r: Rack, rounded: bool) -> Part:
    part = _rounded(_ring(r), r.edge_r) if rounded else _ring(r)
    for i in range(r.loops):
        if r.funnel and i not in r.flat_back:
            part += _wedge(r, i)
    return part


def block(r: Rack = RACK, rounded: bool = True) -> Part:
    """A row of loops on its own, with a keyway over every hole it spans: it slides down onto the
    keys of posts already on the board, and lifts off them again."""
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    part = _loops(r, rounded)
    for x in r.keys:
        part += smooth(_pad(r, x, r.boss, r.face))
    part = _eased(_bed(part, r), r, rounded)
    for x in r.keys:  # through the pad from the bed to its top, and no further into the wall than the pad
        way = _key(r, x, r.key_grow, r.stand, r.face - 1, r.shelf + 1, r.bed_c if rounded else 0.0)
        part -= way + Pos(0, 0, -1) * way  # and on through the bed
    return part


def post(r: Rack = RACK, rounded: bool = True) -> Part:
    """One screw's mount, the hole it goes over at x = 0: the post, its bore, and a key on its face
    below the screw for a block of loops to slide onto."""
    part = _rounded(_post(r, 0.0), r.edge_r) if rounded else _post(r, 0.0)
    part = _eased(_bed(part, r) - _bores(r, (0.0,)), r, rounded)
    return part + _key(r, 0.0, 0.0, r.key_d, r.face - BURY, r.shelf, -r.bed_c if rounded else 0.0)


def make(r: Rack = RACK, rounded: bool = True) -> Part:
    """The rack in one piece, as it hangs and as it prints: the loops joined solid to a post on the
    first and the last hole, where the keys would be. `rounded=False` leaves every edge sharp, for
    the stress study and for checking what overhangs."""
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    part = _loops(r, rounded)
    for x in r.ends:  # a block's own pad, begun a little behind the post's face so that the two are one
        part += smooth(_post(r, x)) + smooth(_pad(r, x, r.boss, r.face - BURY))
    part = _bed(part, r) - _bores(r, r.ends)
    return _eased(part, r, rounded)


def printed(r: Rack = RACK) -> Part:
    return _on_bed(make(r))


def printed_post() -> Part:
    return _on_bed(post())


def printed_loops3() -> Part:
    return _on_bed(block(RACK))


def printed_loops2() -> Part:
    return _on_bed(block(PAIR))


def printed_loops1() -> Part:
    return _on_bed(block(ONE))
