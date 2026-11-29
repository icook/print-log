"""A vertical toast rack for spare 3D-printer build plates: the thin spring-steel PEI sheets.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. A low floor slab on the bed carries thin vertical fins,
one behind the other and parallel to the board, with a narrow slot between each pair. The rearmost
fin is the keyed back wall itself; `slots` more fins stand in front of it, all the same height.
A sheet stands on its edge in a slot, parallel to the board, so three sheets take up
about `depth` = 20 mm out from the board.

How a sheet goes in and out. The slots are open at the top and at both ends in x. Lower a sheet
into a slot from above, or slide it in from the side along the floor. The top edge of every fin is
chamfered on both faces, which makes each slot a funnel mouth wider than the sheet, and the fins'
vertical end edges are chamfered, which steers a sheet slid in from the side. Gravity holds a sheet
down on the floor and leans it against a fin; nothing latches it. Lift it out the way it came in.

One rack is narrow: it spans two holes, its width that of two pads (`holes(2)`, `r.boss`). Two of
them are meant to be hung some way apart along the board, so that one wide sheet is carried between
them, each end of its lower edge in the same slot of each rack. Nothing in the model ties two racks
together: the spacing is the user's, measured from the sheet.

Assumed dimensions (nobody has measured the sheets or the printed rack): a sheet up to 2 mm thick
(a bare textured sheet is thinner), a slot 3.5 mm wide, 3 slots, fins 2.4 mm thick and 30 mm tall
above the floor's top, a floor 3 mm thick. The sheet's size is not a parameter of the model. For
scale, a 257 mm sheet (assumed, not measured; the printer is a Bambu H2C whose plate may be larger)
standing in a 30 mm deep slot with 1.5 mm of play (slot minus sheet) can lean about 3 degrees
(`lean_deg`: atan(1.5 / 30) = 2.86, computed). That lean is across the slot; a sheet is not
held along its length by anything but its own stiffness and the two racks.

Hidden screws. The fins rise above the shelf (z = -8) to hold a sheet upright, up to z = 11.
The screws' heads are at z = 0, so the fins hide them from the driver: the rack cannot be
tightened or loosened on the board with it hanging.

How it prints. Upright as it hangs, on the bed face at `r.bottom`: the floor on the bed, the fins
standing on it, the slots open upward. No supports and no overhang: every chamfer faces up or
stands vertical. The fins are 2.4 mm thick, so their top chamfers (0.8 mm) leave a 0.8 mm flat
that a slicer may print as a single thin line. The pieces are not rounded: only `keyed`'s own
pad and bed rounding follows `rounded`; the fins and floor keep sharp edges and chamfers.

Which way the load bends it. A sheet's weight is down, through the floor, into the keys. A
sheet leaning in its slot pushes a fin sideways in y, and the fins are thin cantilevers standing
on the floor; the rearmost is the keyed wall, the others are held only by the floor. Nothing
computed says how much they bend; a wide sheet belongs in two racks.
"""

from dataclasses import dataclass
from math import atan, degrees

from build123d import Axis, Part, Pos, chamfer

from .pegblock import RACK, UNDER, holes, keyed, wall
from .pegblock import printed as _on_bed
from .plier_rack import BURY, Rack, _block

PEGS = 2  # holes the rack spans: one narrow rack


@dataclass(frozen=True)
class PlateRack:
    slots: int = 3  # sheets it holds (assumed)
    slot_w: float = 3.5  # each slot's width (assumed)
    sheet_t: float = 2.0  # thickest sheet it is meant for (assumed; bare textured sheet is thinner)
    fin_t: float = 2.4  # every fin's thickness, back wall included (assumed; the back wall needs `r.plate_t`)
    fin_h: float = 30.0  # fin height above the floor's top: the slot's depth (assumed)
    floor_t: float = 3.0  # floor thickness, from the bed (assumed)
    mouth: float = 0.8  # chamfer on every fin's top edges and vertical end edges (assumed)

    def __post_init__(self) -> None:
        if self.slots < 1:
            raise ValueError("at least one slot")
        if self.slot_w <= self.sheet_t:
            raise ValueError(f"a {self.sheet_t} mm sheet does not go in a {self.slot_w} mm slot")
        if self.fin_t < RACK.plate_t:
            raise ValueError(f"the back wall is a fin, and must be {RACK.plate_t} mm thick at least")
        if self.mouth * 2 >= self.fin_t:
            raise ValueError("the chamfers on both faces would leave a fin with no flat top")
        if self.fin_h < 10 or self.floor_t < 1.2:
            raise ValueError("fins under 10 mm or a floor under 1.2 mm do not stand a sheet up")

    @property
    def lean_deg(self) -> float:
        """The most a sheet can lean in its slot, across it: its play over the slot's depth."""
        return degrees(atan((self.slot_w - self.sheet_t) / self.fin_h))

    @property
    def depth(self) -> float:
        """From the back wall's rear face to the last fin's front."""
        return self.fin_t + self.slots * (self.slot_w + self.fin_t)

    def slot_y(self, i: int, r: Rack = RACK) -> tuple[float, float]:
        """y of slot i's rear and front faces, counting from 0 at the slot against the back wall."""
        y0 = r.face + r.stand + self.fin_t + i * (self.slot_w + self.fin_t)
        return y0, y0 + self.slot_w


DEFAULT = PlateRack()


def _eased(piece: Part, p: PlateRack) -> Part:
    """The piece's top edges and vertical edges cut back `mouth`."""
    top = piece.faces().sort_by(Axis.Z)[-1].edges()
    return chamfer(piece.edges().filter_by(Axis.Z) + top, p.mouth)


def make(p: PlateRack = DEFAULT, r: Rack = RACK, rounded: bool = True) -> Part:
    """The rack as it hangs."""
    xs = holes(PEGS, r)
    x0, x1 = xs[0] - r.boss / 2, xs[-1] + r.boss / 2
    z_floor = r.bottom + p.floor_t
    z_top = z_floor + p.fin_h
    y0 = r.face + r.stand
    front = y0 + p.depth
    body = _eased(wall(x0, x1, z_top, r, p.fin_t), p)
    body += _block(x0, x1, y0 + p.fin_t - BURY, front, r.bottom - UNDER, z_floor)
    for i in range(p.slots):
        fy = p.slot_y(i, r)[1]
        body += _eased(_block(x0, x1, fy, fy + p.fin_t, z_floor - BURY, z_top), p)
    return keyed(body, PEGS, r, rounded)


def printed() -> Part:
    return _on_bed(make())
