"""Parts tray for a pegboard: printer nozzles, SD cards, microSD cards and USB-A drives, in a
wedge that stands out from the back wall with its top face tilted forward and down, so everything
in it faces the eye.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nobody has measured a card, a plug or a nozzle: every
dimension below is assumed.

How things go in and out. The top face is tilted `tilt` (18 degrees, assumed; 15 to 20 allowed)
from level, highest at the wall and lowest at the front. Each pocket is cut square to that face,
so it leans back from upright by the same angle: a card or a drive dropped in sinks into it and
rests on the pocket's floor, and gravity holds it against the pocket's back wall; it comes out
with a thumb and finger on its top end, which stands proud of the face. From the front, rows are:
nozzles (a raised label ahead of each: 0.2, 0.4, 0.6, 0.8), then microSD (4 slots), USB-A drives
(3 slots), SD cards (2 slots, the deepest, at the back). The tallest items are in the back rows
so nothing hides anything. A slot's mouth has a small chamfer, so a card finds it.

The nozzle pocket is for a generic M6-thread nozzle with a 7 mm hex (assumed): a hexagonal
counterbore the hex sits in, with a round hole below it for the threaded end. The Bambu H2C's own
nozzles are part of its hotend and will not fit this pocket.

Dimensions assumed, all fields of `Tray`: the tilt, the front height, the nozzle hex (7.4 across
flats, 3 deep) and the hole under it (6.4 across, 8 deeper); an SD card 24 x 2.1 in a slot
24.6 x 2.6, 16 deep; a microSD card 11 x 1.0 in a slot 11.5 x 1.4, 8 deep; a USB-A plug 12 x 4.5
in a slot 12.5 x 5.0, 13 deep; 3 mm of solid between neighbouring pockets (the chamfer takes 0.4
of it at a slot's mouth); at least 2 mm of solid under every pocket's floor and behind the
deepest one.

How it prints. Upright as it hangs, standing on the bed with the wedge's flat front down to the
bed, and with no supports. The wedge grows up from its footprint. The pockets open upward and
lean back 18 degrees: the one wall of a pocket that has solid above it (its back wall) leans out
18 degrees from upright, well inside the 45 limit. The raised labels stand 0.6 mm proud of a face
tilted 18 degrees: their front sides lean out 18 degrees, and print without support. The chamfers
at a slot's mouth all face upward.

Does it hide the screws' heads? Yes. The wedge stands out from the whole back wall, 66.8 mm wide
with the default three holes, and its top is above the screws' axis (z = 0) at the wall: with the
default sizes the top is at z = +1 against the wall (sharp edges) and falls to z = -11.5 at the front, so
anything of it above z = -5 hides the heads. Fix the holders on the posts before fitting
anything, and unscrew nothing with the tray on. (`front_h` is as low as the nozzle pocket's
2 mm floor allows; the 16 mm deep SD slots lean back 5 mm into the wedge, which sets its depth.)

Load. A tray full of cards weighs little. The load hangs off the keys and pulls the wedge's
front down and out, bending the keys about the board; nothing was computed.

The body is the wedge alone: it covers the whole back wall's place (every hole's pad and keyway)
from the bed up, so no separate `pegblock.wall` is added. `labels=False` leaves the text off.
"""

from dataclasses import dataclass
from math import cos, radians, sin, sqrt, tan
from typing import NamedTuple

from build123d import Align, Box, Cylinder, Face, Part, Plane, Pos, Rectangle, RegularPolygon, Text, Wire, extrude

from .pegblock import RACK, UNDER, holes, keyed, printed as _printed
from .plier_rack import Rack, _rounded

MIN = Align.MIN
CENTER = Align.CENTER


class Pocket(NamedTuple):
    """One pocket: its kind, x of its centre, s (along the tilted face from the front edge) of its
    centre, how deep it goes (square to the face), and its size across x and along s."""

    kind: str  # "nozzle", "micro", "usb" or "sd"
    x: float
    s: float
    depth: float
    w: float  # across the board
    t: float  # along the face, front to back


@dataclass(frozen=True)
class Tray:
    pegs: int = 3  # holes the tray spans (assumed; the pads and 1 mm to spare need 66.8 mm)
    tilt: float = 18.0  # the top face falls this far forward and down from level (assumed; 15 to 20)
    front_h: float = 10.5  # the wedge's front edge, from the bed (assumed; set by the nozzle pocket's floor)
    nozzles: tuple[str, ...] = ("0.2", "0.4", "0.6", "0.8")  # one pocket and label each, left to right as seen
    nozzle_pitch: float = 14.0  # between nozzle pockets' centres (assumed)
    hex_af: float = 7.4  # the hex counterbore, across flats: a 7 mm hex plus 0.4 (assumed)
    hex_depth: float = 3.0  # its depth (assumed)
    bore_d: float = 6.4  # the round hole under it, for an M6 thread (assumed)
    bore_depth: float = 8.0  # its depth below the hex's floor (assumed)
    sd_card: tuple[float, float] = (24.0, 2.1)  # width x thickness (assumed)
    sd_slot: tuple[float, float] = (24.6, 2.6)  # (assumed)
    sd_depth: float = 16.0  # (assumed)
    sd_count: int = 2
    micro_card: tuple[float, float] = (11.0, 1.0)  # (assumed)
    micro_slot: tuple[float, float] = (11.5, 1.4)  # (assumed)
    micro_depth: float = 8.0  # (assumed)
    micro_count: int = 4
    usb_card: tuple[float, float] = (12.0, 4.5)  # a USB-A plug (assumed)
    usb_slot: tuple[float, float] = (12.5, 5.0)  # (assumed)
    usb_depth: float = 13.0  # (assumed)
    usb_count: int = 3
    gap: float = 3.0  # solid between neighbouring pockets along the face (assumed)
    floor_t: float = 2.0  # solid under every pocket's floor, straight down to the bed (assumed)
    back_t: float = 2.0  # solid behind the deepest pocket, before the back wall (assumed)
    side_t: float = 3.0  # solid at the sides of the widest row (assumed)
    chamfer: float = 0.4  # round a slot's mouth, 45 degrees (assumed)
    text_size: float = 5.8  # Text font_size: gives digits 4.25 mm tall
    text_raise: float = 0.6  # the letters stand this far out of the face
    text_gap: float = 2.0  # between a label and its pocket, along the face (assumed)
    edge_t: float = 1.5  # between the front edge and the labels, along the face (assumed)
    labels: bool = True

    def __post_init__(self) -> None:
        if not 15 <= self.tilt <= 20:
            raise ValueError(f"the face tilts {self.tilt} degrees; 15 to 20 is what the tray is designed for")
        if self.front_h < 6:
            raise ValueError(f"the front edge is {self.front_h} mm tall; at least 6")
        for name in ("sd", "micro", "usb"):
            card, slot = getattr(self, f"{name}_card"), getattr(self, f"{name}_slot")
            if slot[0] <= card[0] or slot[1] <= card[1]:
                raise ValueError(f"the {name} slot {slot} is not larger than the {name} card {card}")
        if self.hex_af <= self.bore_d or self.bore_d < 4:
            raise ValueError("the hex must be wider than the round hole under it, and the hole at least 4 mm")
        if self.gap < 2 or self.floor_t < 2 or self.back_t < 2:
            raise ValueError("at least 2 mm of solid between pockets, under floors and behind the deepest one")
        if self.chamfer * 2 > self.gap - 1:
            raise ValueError("the slots' chamfers would leave under 1 mm between neighbours at the mouth")
        if self.pegs < 1 or min(self.sd_count, self.micro_count, self.usb_count) < 1 or not self.nozzles:
            raise ValueError("at least one peg, one pocket of each kind and one nozzle")
        low = self.floor_clearance()
        if low < self.floor_t:
            raise ValueError(f"the lowest pocket floor is {low:.2f} mm above the bed; {self.floor_t} needed: raise front_h")

    # ---- layout ---------------------------------------------------------------------------------

    @property
    def label_h(self) -> float:
        """Height of a label's digits, from the font size (measured on build123d's default font)."""
        return self.text_size * 4.2456 / 5.8

    def pockets(self) -> tuple[Pocket, ...]:
        """Every pocket, nozzles at the front then microSD, USB, SD at the back. x is centred on 0;
        the nozzles run so that the first is at the viewer's left."""
        out: list[Pocket] = []
        row = lambda n, i, pitch: (i - (n - 1) / 2) * pitch  # noqa: E731
        s = self.edge_t + self.label_h + self.text_gap
        n = len(self.nozzles)
        for i in range(n):
            out.append(Pocket("nozzle", -row(n, i, self.nozzle_pitch), s + self.hex_af / 2,
                              self.hex_depth + self.bore_depth, self.hex_af * 2 / sqrt(3), self.hex_af))
        s += self.hex_af + self.gap
        for kind, slot, depth, count in (("micro", self.micro_slot, self.micro_depth, self.micro_count),
                                         ("usb", self.usb_slot, self.usb_depth, self.usb_count),
                                         ("sd", self.sd_slot, self.sd_depth, self.sd_count)):
            for i in range(count):
                out.append(Pocket(kind, row(count, i, slot[0] + self.gap), s + slot[1] / 2, depth, slot[0], slot[1]))
            s += slot[1] + self.gap
        return tuple(out)

    def depth_y(self) -> float:
        """How far the wedge stands out from the wall (in y): to clear the pocket that reaches back
        furthest, counting its lean, with `back_t` behind it."""
        c, sn = cos(radians(self.tilt)), sin(radians(self.tilt))
        return max((p.s + p.t / 2) * c + p.depth * sn for p in self.pockets()) + self.back_t

    def width(self, r: Rack = RACK) -> float:
        """x extent of the wedge: over every pad with 1 mm to spare, and `side_t` beyond the widest row."""
        row = max(max(p.x + p.w / 2 for p in self.pockets()), 0)
        return max((self.pegs - 1) * r.pitch + r.boss + 2, 2 * (row + self.side_t))

    def floor_clearance(self) -> float:
        """Height above the bed of the lowest point of any pocket's floor (the floor's front edge)."""
        sn, cs = sin(radians(self.tilt)), cos(radians(self.tilt))
        return min(self.front_h + (p.s - p.t / 2) * sn - p.depth * cs for p in self.pockets())


DEFAULT = Tray()


# ---- frames -----------------------------------------------------------------------------------


def face_plane(p: Tray, x: float, s: float, r: Rack = RACK, lift: float = 0.0) -> Plane:
    """The tilted face at x and s (along the face from the front edge): z out of the face, local
    x toward the viewer's right (world -x), local y toward the back and up. `lift` moves it out
    along the normal."""
    t = radians(p.tilt)
    y_front = r.face + r.stand + p.depth_y()
    origin = (x + 0.0, y_front - s * cos(t), r.bottom + p.front_h + s * sin(t))
    return Plane(origin=origin, x_dir=(-1, 0, 0), z_dir=(0, sin(t), cos(t))).offset(lift)


def top_at_back(p: Tray, r: Rack = RACK) -> float:
    """z of the wedge's highest point, at the wall."""
    return r.bottom + p.front_h + p.depth_y() * tan(radians(p.tilt))


# ---- shapes -----------------------------------------------------------------------------------


def _wedge(p: Tray, r: Rack) -> Part:
    """The wedge: from the wall's back face (y = r.face + r.stand) to the front, from `UNDER` the bed
    up to the tilted top."""
    y0 = r.face + r.stand
    y1 = y0 + p.depth_y()
    zb = r.bottom - UNDER
    zf = r.bottom + p.front_h
    w = p.width(r)
    pts = [(-w / 2, y0, zb), (-w / 2, y1, zb), (-w / 2, y1, zf), (-w / 2, y0, top_at_back(p, r))]
    return extrude(Face(Wire.make_polygon(pts, close=True)), amount=w, dir=(1, 0, 0))


def cutter(p: Tray, k: Pocket) -> Part:
    """The void of pocket `k` in its own frame: origin on the face at its centre, z out of the face."""
    if k.kind == "nozzle":
        hexa = Pos(0, 0, -p.hex_depth) * extrude(RegularPolygon(radius=k.w / 2, side_count=6), amount=p.hex_depth + 1)
        bore = Pos(0, 0, -k.depth) * Cylinder(p.bore_d / 2, k.depth - p.hex_depth + 0.5, align=(CENTER, CENTER, MIN))
        return hexa + bore
    c = p.chamfer
    slot = Pos(0, 0, -k.depth) * Box(k.w, k.t, k.depth + 1, align=(CENTER, CENTER, MIN))
    mouth = Pos(0, 0, -c) * extrude(Rectangle(k.w, k.t), amount=c + 1, taper=-45)
    return slot + mouth


def label(p: Tray, text: str) -> Part:
    """A label in its own frame (z out of the face): sunk 0.2 into the face so it fuses, `text_raise`
    standing out of it."""
    sink = 0.2
    return extrude(Pos(0, 0, -sink) * Text(text, font_size=p.text_size), amount=p.text_raise + sink)


def make(p: Tray = DEFAULT, r: Rack = RACK, rounded: bool = True) -> Part:
    """The tray as it hangs."""
    body = _wedge(p, r)
    body = _rounded(body, r.edge_r) if rounded else body
    for k in p.pockets():
        body -= face_plane(p, k.x, k.s, r) * cutter(p, k)
    if p.labels:
        n = [k for k in p.pockets() if k.kind == "nozzle"]
        for k, text in zip(n, p.nozzles):
            at = k.s - k.t / 2 - p.text_gap - p.label_h / 2
            body += face_plane(p, k.x, at, r) * label(p, text)
    return keyed(body, p.pegs, r, rounded)


def printed() -> Part:
    """The tray resting on z = 0, as it prints."""
    return _printed(make())
