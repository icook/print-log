"""The plier holder under a hand's pry, the pliers' weight, and a knock on a thin wall.

    pry down   a hand pushes down on the ring's top front: the push that snapped the downloaded
               holder this replaces, as it was pushed home with its lower pegs not yet in. Hook
               held, the lower peg's tip against the steel
    pry in     a hand pushes the ring's front toward the board; same supports
    pliers     the tools' weight on the ring's top front, the holder seated: hook held, the foot of
               the U's legs against the board
    knock      a handle pushes one wall sideways halfway down, as it would coming out crooked;
               hook held, peg tip against the steel

Every load is assumed. 50 N is a firm push with a thumb, about the weight of 5 kg; 10 N of pliers is
about three times the heaviest of them, water-pump pliers of 346 g, 12.2 oz (measured); 5 N on a
wall is a deliberate shove, not a brush. The model is linear, so twice the push
is twice the stress, everywhere. The magnet's pull is left out: it only helps.

The hook is held round its shank where it passes through the hole's rim, 3 mm deep (measured). That hold is rigid, so
the number at the hook's root climbs with finer elements and is not a finding: see README.

The shape solved has the printed part's large roundings (the slot's front, the corner under the
ring, the plate's outline, the U) but not its 0.8 mm ones on every other edge, nor the pegs' root
rounding: those would need elements far under 1.5 mm, and they can only lower the peaks at the
edges they round.
"""

from dataclasses import replace
from math import cos, radians

import numpy as np

from fea import Case, Rest, Study
from models.plier_holder import HOLDER, Holder, make

from .materials import PETG

PUSH = 50.0  # N; assumed
TOOLS = 10.0  # N; assumed, about 3x the heaviest tool (3.4 N, measured)
KNOCK = 5.0  # N; assumed


def study(h: Holder = HOLDER, **changes) -> Study:
    h = replace(h, **changes)
    edge = 1e-6
    in_rim = lambda x: (x[1] < -edge) & (x[1] > -h.depth)  # noqa: E731
    hook = lambda x: in_rim(x) & (x[2] > -h.pitch / 2)  # noqa: E731
    tip = lambda x: (x[1] < -h.peg_len + 0.5) & (x[2] < -h.pitch / 2)  # noqa: E731  the dome's last 0.5 mm
    on_tip = Rest(tip, axis=1, push=1)

    lip_top = lambda x: (x[2] > h.shelf - edge) & (x[1] > h.inside(h.shelf) - 0.1)  # noqa: E731
    outward = h.wall_t / cos(radians(h.lean))
    flat = h.slot_w / 2 - h.slot_r  # half the flat across the ring's front
    lip_front = lambda x: ((x[1] > h.inside(x[2]) + outward - 0.1) & (np.abs(x[0]) < flat)  # noqa: E731
                           & (x[2] > h.ring_bottom))
    foot = lambda x: (np.abs(x[1]) < edge) & (x[2] < h.bottom + 5)  # noqa: E731
    mid = (h.ring_bottom + h.bottom) / 2
    wall_face = lambda x: ((x[0] < -h.width / 2 + 0.05) & (np.abs(x[2] - mid) < 5)  # noqa: E731
                           & (x[1] > h.plate_t + 5))

    in_plate = lambda x: (x[1] > -0.1) & (x[1] < h.plate_t + 0.1)  # noqa: E731
    near_shelf = lambda x: np.abs(x[2] - h.shelf) < h.corner_r + 2  # noqa: E731
    at_root = lambda x, d: (np.abs(x[0]) < d / 2 + 1) & (np.abs(x[1]) < 0.6)  # noqa: E731
    watch = (
        ("front of the plate where the ring begins",
         lambda x: near_shelf(x) & (x[1] > h.plate_t - 0.1) & (x[1] < h.plate_t + h.corner_r + 0.1)),
        ("hook root", lambda x: at_root(x, h.hook_d) & (np.abs(x[2]) < h.hook_d / 2 + 1)),
        ("lower peg root", lambda x: at_root(x, h.peg_d) & (np.abs(x[2] + h.pitch) < h.peg_d / 2 + 1)),
        ("ring", lambda x: (x[2] > h.ring_bottom - 0.1) & (x[1] > h.plate_t + h.corner_r + 0.1)),
        ("walls below the ring", lambda x: (x[2] < h.ring_bottom - 0.1) & (x[1] > h.plate_t + 0.1)),
        ("plate over the U", lambda x: in_plate(x) & (x[2] > h.u_top - 1) & (x[2] < -h.pitch - h.peg_d / 2 - 0.5)),
        ("legs of the U", lambda x: in_plate(x) & (x[2] < h.u_top - 1)),
        ("plate round the magnet", lambda x: in_plate(x) & (np.hypot(x[0], x[2] + h.pitch / 2) < h.magnet_d / 2 + 2)),
    )
    cases = (
        Case("pry down", (0.0, 0.0, -PUSH), lip_top, held=hook, rests=(on_tip,)),
        Case("pry in", (0.0, -PUSH, 0.0), lip_front, held=hook, rests=(on_tip,)),
        Case("pliers", (0.0, 0.0, -TOOLS), lip_top, held=hook, rests=(Rest(foot, axis=1, push=1),)),
        Case("knock", (KNOCK, 0.0, 0.0), wall_face, held=hook, rests=(on_tip,)),
    )
    return Study(part=lambda: make(h, rounded=False), material=PETG, size=1.5, cases=cases, watch=watch, up=h.up)


STUDY = study()
