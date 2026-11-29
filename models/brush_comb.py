"""Two combs of keyhole slots for brushes that hang bristles-down above a sink: `brush-comb` for bottle
brushes and `pipe-brush-comb` for twisted-wire pipe cleaners. Each is `screwdriver_comb.Comb` with other
numbers, on a wider wall; this file holds the numbers and nothing else. Read screwdriver_comb.py for the
geometry.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. Nobody has printed either or measured a brush.

How a brush goes in and out. As for a screwdriver: the brush's shaft (or the pipe brush's wire) is carried
in from the shelf's front edge along the channel, then lowered over the through-hole, and the handle's end
(or the loop at the end of the wire) settles in the funnel while the bristles hang below. Lift and draw
forward to take it out. The channel is wider than the shaft and narrower than the handle end, so the brush
cannot drop through. Every surface is open to the air and the holes pass right through, so nothing holds
water; the funnels drain down the shaft.

Assumed, not measured, all in the two `Comb` presets below.
  brush-comb: 3 keyholes 66 mm apart; shaft up to 12 (channel 14, hole 17, rim 27); handle end at least
    32 across; the hole centre 36.5 mm out from the wall (`clear` 64), so a 60 mm bristle head hangs
    clear of the wall with 6.5 mm to spare and heads on neighbouring holes (66 apart) do not touch.
    Seven holes wide, the most that fits under the shelf's 169 mm.
  pipe-brush-comb: 6 keyholes 28 mm apart; wire up to 3 (channel 4.5, hole 6.5, rim 14); loop at least 16
    across; bristles up to 25 across, the hole centre 17 mm out (`clear` 26). Six holes wide. The 4.5 mm
    channel is the one gap under 3 mm in the family's pieces; the printed channel may need opening up.

Printing. As screwdriver_comb: upright as it hangs, on the bed face, no supports, a solid slab from the bed
to the shelf, funnels opening upward. PETG, partly spray-painted: the outside edges are rounded, as the
family's. It is a heavy slab in filament, not hollowed. It hides no screw head: it ends at the shelf.

Which way the load bends it. Each brush's weight acts on the funnel's rim, 36 or 17 mm out from the wall,
pulling the shelf's front down and the back wall's top away from the board; the keys take that as an
upward-and-outward pull. A wet brush weighs more than a dry one. Nothing computed says how strong this is.
"""

from build123d import Part

from . import screwdriver_comb as comb
from .pegblock import RACK, printed as _printed

BRUSH = comb.Comb(keyholes=3, pitch=66.0, shaft=12.0, channel=14.0, hole=17.0, rim=27.0, handle=32.0, clear=64.0)
BRUSH_PEGS = 7  # the most pads the shelf's 169 mm covers
PIPE = comb.Comb(keyholes=6, pitch=28.0, shaft=3.0, channel=4.5, hole=6.5, rim=14.0, handle=16.0, clear=26.0)
PIPE_PEGS = 6  # seven pads would reach 83.2 mm from the middle, past the shelf's 82


def make(rounded: bool = True) -> Part:
    return comb.make(BRUSH, RACK, rounded, BRUSH_PEGS)


def make_pipe(rounded: bool = True) -> Part:
    return comb.make(PIPE, RACK, rounded, PIPE_PEGS)


def printed() -> Part:
    """On z = 0, as it prints."""
    return _printed(make())


def printed_pipe() -> Part:
    return _printed(make_pipe())
