"""A pegboard cradle for a 150 mm digital caliper, and the bumper that stops its beam swinging.

Holds one caliper hanging flat against the board, display facing the room, beam vertical, jaws
at the top. It is carried only by the undersides of its jaws: the long outside jaws stick out to
one side of the beam (+x, which is the left as you face the board) and the short inside jaws to
the other (-x). The cradle is two prongs sticking out from the back wall with a gap between
them; the beam and the slider with its display hang down through the gap touching nothing, and
one prong sits under the jaws on each side. The display, the thumb wheel and the depth rod are
never touched. The second piece, `caliper-bumper`, is a small pad on one hole, mounted lower
down the board, whose flat face stands as far from the board as the back of the beam
(`Caliper.stand_off`, one number shared by both pieces), so the beam rests against it.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. This holder depends on the real caliper more than most:
it is carried by two jaw undersides a few millimetres wide, and every number of that caliper
below is ASSUMED. Nobody has measured it.

In and out. Lower the caliper from the front with the jaws above the prongs, the beam between
them, and let go: the jaw undersides land on the prong tops, the prongs' 5 degree slope runs
down toward the wall so the caliper settles back, and each prong's small upturned tip is in
front of the jaw so a knock forward finds the tip. Lift it straight up and off. The beam's lower
end rests against the bumper; without the bumper it swings.

Assumed (all `Caliper` fields): beam 16 wide, 3.5 thick; slider and display housing 40 wide and
16 thick, flush with the beam's back; jaws 3.5 thick (front to back) and 10 tall; outside jaw
reaches 40 past the beam's edge, inside jaw 16; the prongs' gap 44. With the beam centred in
the gap the inside jaw would reach 2 mm past the prong's inner face: too little. So the beam
hangs `shift` = 1.25 mm toward its inside jaw, and the inside jaw overlaps its prong by
16 + 8 + 1.25 - 22 = 3.25 mm (computed: `inside_bearing`). That leaves the housing 0.75 mm
clear of that prong and 3.25 mm of the other. `__post_init__` refuses less than 3 mm of
bearing, or a housing that does not clear. The outside jaw lies across the whole 8 mm of its
prong. The jaw's bearing is a 3.25 mm strip: it is the small number to measure first.

Prints upright as it hangs, on the bed, no supports: each prong is a solid bar from the bed to
its sloped top with its tip, the back wall is the keyed wall of `pegblock`, and the bumper is a
pad of the wall's own thickness plus a little, all vertical faces. The caliper's weight is
carried 1.8 to 5.3 mm out from the wall's front, near the prongs' roots, and bends them down and
pulls the keys' tops away from the posts; three holes share it. The cradle does not hide the
screws' heads (its highest point, the tips, is at the shelf, 8 mm below the screws' axis, and the
wall ends there), but a hanging caliper does hide the three screws behind its jaws and beam.
The bumper's pad is a rounded rectangle on its front; it reaches no higher than the wall.
"""

from dataclasses import dataclass
from math import radians, tan

from build123d import Face, Part, Pos, Vector, Wire, extrude, fillet

from .pegblock import RACK, UNDER, holes, keyed, wall, printed as _bed_part
from .plier_rack import BURY, Rack, _block, _rounded


@dataclass(frozen=True)
class Caliper:
    beam_w: float = 16.0  # the beam, across (assumed)
    beam_t: float = 3.5  # the beam, front to back (assumed)
    housing_w: float = 40.0  # slider and display housing, across the beam (assumed)
    housing_t: float = 16.0  # the same, front to back; its back flush with the beam's back (assumed)
    outside: float = 40.0  # the outside jaw reaches this far past the beam's edge, to +x (assumed)
    inside: float = 16.0  # the inside jaw reaches this far past the beam's other edge, to -x (assumed)
    jaw_t: float = 3.5  # jaws, front to back (assumed)
    jaw_h: float = 10.0  # jaws, along the beam (assumed, only the stand-in boxes use it)
    length: float = 150.0  # beam length that hangs below the jaws, for the stand-in boxes (assumed)
    gap: float = 44.0  # between the prongs: the housing must hang through it (chosen)
    shift: float = 1.25  # the beam hangs this far off the gap's centre toward its inside jaw (chosen)
    prong_w: float = 8.0  # each prong, across (brief)
    prong_l: float = 18.0  # from the wall's front to the tip's front (brief)
    tip_h: float = 3.0  # the upturned tip above the slope's front end (brief)
    tip_l: float = 3.0  # the tip, front to back (chosen)
    slope: float = 5.0  # each prong's top falls this many degrees toward the wall (brief)
    stand_off: float = 22.5  # from the board to the beam's back and the bumper's face (chosen; shared)
    min_bearing: float = 3.0  # the inside jaw must lie this far over its prong
    pad_w: float = 20.0  # the bumper's face, across (brief)
    pad_h: float = 12.0  # and tall (brief)
    pad_r: float = 3.0  # corner radius of the face (chosen)

    def __post_init__(self) -> None:
        if min(self.beam_w, self.beam_t, self.housing_w, self.housing_t, self.jaw_t, self.jaw_h, self.prong_w,
               self.prong_l, self.tip_h, self.tip_l, self.pad_w, self.pad_h) <= 0:
            raise ValueError("every size is positive")
        if self.inside_bearing < self.min_bearing - 1e-9:
            raise ValueError(f"the inside jaw lies only {self.inside_bearing:.2f} mm over its prong: need {self.min_bearing}")
        if self.inside_bearing > self.prong_w:
            raise ValueError("the inside jaw would reach past its prong's outer edge")
        if min(self.clear_in, self.clear_out) < 0.5:
            raise ValueError(f"the housing clears a prong by {min(self.clear_in, self.clear_out):.2f} mm: under 0.5")
        if not 0 < self.slope <= 15 or self.tip_l >= self.prong_l or self.pad_r * 2 >= min(self.pad_w, self.pad_h):
            raise ValueError("slope, tip or corner radius out of range")

    @property
    def beam_x(self) -> float:
        """The beam's centre line: toward the inside jaw, which is -x."""
        return -self.shift

    @property
    def inside_bearing(self) -> float:
        """How far the inside jaw lies over its prong, from the prong's inner face: computed."""
        return self.inside + self.beam_w / 2 + self.shift - self.gap / 2

    @property
    def clear_in(self) -> float:
        """Housing to the inside-jaw prong, across."""
        return self.gap / 2 - (self.housing_w / 2 + self.shift)

    @property
    def clear_out(self) -> float:
        """Housing to the outside-jaw prong, across."""
        return self.gap / 2 - (self.housing_w / 2 - self.shift)


CALIPER = Caliper()
PEGS = 3


def _front(p: Caliper, r: Rack = RACK) -> float:
    return r.rear + p.prong_l


def slope_z(p: Caliper, y: float, r: Rack = RACK) -> float:
    """Height of a prong's sloped top at y: its front end, under the tip, is at the shelf less the tip's height."""
    return r.shelf - p.tip_h - (_front(p, r) - p.tip_l - y) * tan(radians(p.slope))


def _check(p: Caliper, r: Rack) -> None:
    if p.stand_off < r.rear + 1.0:
        raise ValueError(f"the stand-off is {p.stand_off}: the bumper needs 1 mm in front of the wall at {r.rear}")
    if p.stand_off + p.jaw_t > _front(p, r) - p.tip_l:
        raise ValueError("the jaws would reach the tips")
    if p.stand_off + p.housing_t > _front(p, r) + 10:
        raise ValueError("the housing is far forward of the prongs")


def _prong(p: Caliper, x0: float, r: Rack) -> Part:
    """A prong from x0 to x0 + prong_w: a bar from UNDER the bed to its sloped top and tip, its back end
    sunk BURY into the wall."""
    yb, yf, ys = r.rear - BURY, _front(p, r), _front(p, r) - p.tip_l
    z0, zh = r.bottom - UNDER, r.shelf - p.tip_h
    pts = [(yb, z0), (yf, z0), (yf, zh + p.tip_h), (ys, zh + p.tip_h), (ys, zh), (yb, slope_z(p, yb, r))]
    face = Face(Wire.make_polygon([Vector(x0, y, z) for y, z in pts], close=True))
    return Part(extrude(face, p.prong_w, dir=(1, 0, 0)))


def _smooth(piece: Part, r: Rack, rounded: bool) -> Part:
    return _rounded(piece, r.edge_r) if rounded else piece


def cradle(p: Caliper = CALIPER, r: Rack = RACK, rounded: bool = True) -> Part:
    p0 = p.gap / 2
    reach = max(PEGS // 2 * r.pitch + r.boss / 2, p0 + p.prong_w)
    back = wall(-reach, reach, r=r)
    body = _smooth(back, r, rounded)
    for x0 in (p0, -p0 - p.prong_w):
        body += _smooth(_prong(p, x0, r), r, rounded)
    return body


def make(p: Caliper = CALIPER, r: Rack = RACK, rounded: bool = True) -> Part:
    """The cradle as it hangs: the wall over three holes and two prongs."""
    _check(p, r)
    return keyed(cradle(p, r, rounded), PEGS, r, rounded)


def make_bumper(p: Caliper = CALIPER, r: Rack = RACK, rounded: bool = True) -> Part:
    """The bumper as it hangs: a wall over one hole and a pad whose face is `p.stand_off` from the board."""
    _check(p, r)
    reach = max(r.boss, p.pad_w) / 2 + 3.0  # a margin of wall at each side of the pad, so their sides are not one face
    back = _smooth(wall(-reach, reach, r=r), r, rounded)
    y0 = r.rear - BURY
    z0 = r.bottom - UNDER
    pad = _block(-p.pad_w / 2, p.pad_w / 2, y0, p.stand_off, z0, r.bottom + p.pad_h)
    if rounded:  # the face's two top corners are rounded; its bottom corners are on the bed, square there
        top = pad.edges().filter_by(lambda e: abs(e.tangent_at(0.5).Y) > 0.99).filter_by(lambda e: e.center().Z > r.bottom)
        pad = fillet(top, p.pad_r)
    return keyed(back + _smooth(pad, r, rounded), 1, r, rounded)


def printed() -> Part:
    return _bed_part(make())


def printed_bumper() -> Part:
    return _bed_part(make_bumper())
