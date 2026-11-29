"""A tray for two pump soap bottles above a sink: a flat deck with a low fence round it, so the bottles
stand on a deck of their own and not on the sink's ribbed ledge.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nobody has printed it or measured a bottle or the sink.

How a bottle goes in and out. Stand it on the deck inside the fence, from above; lift it out. The fence
keeps it from being nudged off the front or the sides, 12 mm high: it is a curb, not a cage. The back is
the keyed wall, raised to the same height. Nothing latches.

Drainage. They get wet, so nothing holds water. Vertical slots (5 mm wide, 12 mm apart) are cut right
through the deck from front to back, and stop 6 mm short of the fence and the wall so the deck is one
piece. At each front corner the fence is cut away to deck level, a 14 mm opening in both the front and
the side walls, so water along the fence runs out and does not pool against it. A slot is far narrower
than the smallest bottle base considered (a 30 mm disc), so it cannot fall or tip into one.

Assumed, not measured, all fields below: each bottle up to 88 wide by 62 deep, two side by side; the deck
70 mm front to back inside the fence; the fence 2.4 mm thick and 12 mm tall; the deck as wide as the wall
plus 12 mm each side (`wing`), so two 88 mm bottles fit with a little to spare. Seven holes wide.

Printing. Upright as it hangs, on the bed face at `r.bottom`, no supports: the deck is a solid slab from
the bed to the shelf, as screwdriver_comb's is, the slots are upright cuts, and the fence stands on the
deck, so nothing is printed over air. PETG, to be partly spray-painted: the outside edges are rounded.
It is heavy in filament and has not been hollowed.

Hidden screws. The back wall and the fence rise 12 mm above the shelf, to z = 4, and the wall is in
front of the screws' heads (z = 0), so the heads are hidden: the holder cannot be tightened on the board
while it hangs.

Which way the load bends it. The bottles' weight is down on the deck, a lever 70 mm out from the board:
it pulls the deck's front down and the wall's top away from the board, which the keys take as an
upward-and-outward pull at the top. A full bottle weighs more than an empty one. Nothing computed says how
strong this is.
"""

from dataclasses import dataclass

from build123d import Box, Part, Pos

from .pegblock import RACK, UNDER, holes, keyed, printed as _printed, wall
from .plier_rack import BURY, Rack, _block, _rounded

SIDE = 2.0  # the back wall is this much wider than the deck each side, so the deck's sides meet it on its flat face
PEGS = 7  # holes the wall spans: the pads cover 152 + 14 mm of the 190 mm width


@dataclass(frozen=True)
class SoapShelf:
    pegs: int = PEGS  # pegboard holes the wall spans
    deck_depth: float = 70.0  # clear deck, wall's front to the fence's inner face (assumed)
    wing: float = 12.0  # the deck and wall are this much wider than the pads' coverage each side (assumed)
    fence_h: float = 12.0  # the fence's height above the deck top (assumed)
    fence_t: float = 2.4  # the fence's thickness (assumed)
    notch: float = 14.0  # each front corner is cut away this far along both walls (assumed)
    slot_w: float = 5.0  # drain slots' width (assumed)
    slot_pitch: float = 12.0  # slot centre to slot centre (assumed)
    slot_margin: float = 6.0  # slots stop this far from the fence and the wall (assumed)
    bottles: int = 2  # bottles side by side
    bottle_w: float = 88.0  # widest bottle base (assumed)
    bottle_d: float = 62.0  # deepest bottle base (assumed)
    smallest_base: float = 30.0  # the smallest bottle base considered: a disc (assumed)

    def __post_init__(self) -> None:
        if self.pegs < 2 or self.wing < 0:
            raise ValueError("at least two holes, and a deck no narrower than the pads' coverage")
        if self.fence_t < 1.6 or self.fence_h < 6:
            raise ValueError("a fence under 1.6 mm thick or 6 mm tall is not a fence")
        if self.slot_w < 3 or self.slot_w > self.smallest_base / 3:
            raise ValueError(f"a {self.slot_w} mm slot: under 3 mm will not print, over a third of the smallest base lets it tip")
        if self.slot_pitch - self.slot_w < 6:
            raise ValueError("under 6 mm of solid between slots")
        if self.slot_margin < 3 or self.notch < 3 or 2 * self.notch >= self.deck_depth:
            raise ValueError("slots must stop 3 mm short of the fence; the corner notch needs 3 mm and half the deck at most")
        if self.deck_depth < self.bottle_d:
            raise ValueError(f"a {self.bottle_d} mm deep bottle does not fit a {self.deck_depth} mm deck")
        if self.clear_w < self.bottles * self.bottle_w:
            raise ValueError(f"{self.bottles} bottles of {self.bottle_w} mm need that much inside the fence; there is {self.clear_w:.1f}")
        if self.notch >= self.outer_w / 2 - self.fence_t:
            raise ValueError("the notches would cut the front fence away")

    @property
    def outer_w(self) -> float:
        """Width of the wall, the deck and the fence, outside to outside."""
        return (self.pegs - 1) * RACK.pitch + RACK.boss + 2 * self.wing

    @property
    def clear_w(self) -> float:
        """The deck's width inside the side walls."""
        return self.outer_w - 2 * self.fence_t

    @property
    def spare_w(self) -> float:
        """Room left sideways when every bottle is as wide as assumed."""
        return self.clear_w - self.bottles * self.bottle_w

    @property
    def spare_d(self) -> float:
        return self.deck_depth - self.bottle_d

    @property
    def top(self) -> float:
        """Top of the fence and the wall."""
        return RACK.shelf + self.fence_h


DEFAULT = SoapShelf()


def y_inner(p: SoapShelf = DEFAULT, r: Rack = RACK) -> float:
    """The fence's inner face at the front."""
    return r.rear + p.deck_depth


def y_front(p: SoapShelf = DEFAULT, r: Rack = RACK) -> float:
    return y_inner(p, r) + p.fence_t


def slot_xs(p: SoapShelf = DEFAULT) -> tuple[float, ...]:
    """x of each slot's centre, centred on x = 0, as many as fit within the margins."""
    room = p.clear_w - 2 * p.slot_margin - p.slot_w
    n = int(room // p.slot_pitch) + 1
    return tuple(i * p.slot_pitch - (n - 1) * p.slot_pitch / 2 for i in range(n))


def slot_ys(p: SoapShelf = DEFAULT, r: Rack = RACK) -> tuple[float, float]:
    """Front and back ends of every slot."""
    return r.rear + p.slot_margin, y_inner(p, r) - p.slot_margin


def make(p: SoapShelf = DEFAULT, r: Rack = RACK, rounded: bool = True) -> Part:
    """The holder as it hangs."""
    smooth = lambda piece: _rounded(piece, r.edge_r) if rounded else piece  # noqa: E731
    half = p.outer_w / 2
    back = smooth(wall(-half - SIDE, half + SIDE, z1=p.top, r=r))
    deck = smooth(_block(-half, half, r.rear - BURY, y_front(p, r), r.bottom - UNDER, r.shelf))
    y0, y1 = slot_ys(p, r)
    for x in slot_xs(p):
        deck -= Pos(x, (y0 + y1) / 2, (r.bottom + r.shelf) / 2) * Box(p.slot_w, y1 - y0, r.shelf - r.bottom + 2 * UNDER + 2)
    z0 = r.shelf - BURY  # the fence stands in the deck, so its rounded foot is hidden
    ends = y_front(p, r) - p.notch  # the side walls stop here, a notch short of the front
    right = smooth(_block(half - p.fence_t, half, r.rear - BURY, ends, z0, p.top))
    left = smooth(_block(-half, -half + p.fence_t, r.rear - BURY, ends, z0, p.top))
    front = smooth(_block(-half + p.notch, half - p.notch, y_inner(p, r), y_front(p, r), z0, p.top))
    fence = right + left + front
    return keyed(back + deck + fence, p.pegs, r, rounded)


def printed() -> Part:
    """On z = 0, as it prints."""
    return _printed(make())
