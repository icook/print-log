"""The second plier holder under the same four loads as the first, and one of its snap prongs squeezed.

    pry down   a hand pushes down on the ring's top front
    pry in     a hand pushes the ring's front toward the board
    pliers     the tools' weight on the ring's top front; the leg's foot against the board
    knock      a handle pushes the one wall sideways halfway down

The loads and the hold on the hook are those of studies/plier_holder.py, and every load is assumed,
so the two drafts can be ranked spot for spot. One support differs. The first draft's pries and
knock were taken with its lower peg's tip against the steel; this one is taken snapped in, the
plate's back bearing on the board on a patch under the snap's pocket, 5 mm lower. That
lengthens the lever a little, in this draft's favour, so read a small difference between the two
as none.

`snap_study` is one prong, standing in a disc of the plate, pushed in at its barb. It gives the
prong's stiffness and how hard its root is pulled per mm the barb moves. The strain is geometry
and holds for any material; the force scales with the modulus, which is assumed. See the model's
docstring for what was made of the numbers.

The shape solved has no 0.8 mm roundings (see the first study), but the prong's root rounding is
kept in `snap_study`, where it is the point.
"""

from dataclasses import replace

import numpy as np
from build123d import Cylinder, Pos, Rot

from fea import Case, Rest, Study
from models.plier_holder2 import HOLDER, Holder, _pockets, _snap, make

from .materials import PETG
from .plier_holder import KNOCK, PUSH, TOOLS

SQUEEZE = 10.0  # N on one barb; the result is read per mm of movement, so the figure does not matter


def study(h: Holder = HOLDER, **changes) -> Study:
    h = replace(h, **changes)
    edge = 1e-6
    half = h.width / 2
    hook = lambda x: (x[1] < -edge) & (x[1] > -h.depth) & (x[2] > -h.pitch / 2)  # noqa: E731
    under_snap = lambda x: ((np.abs(x[1]) < edge) & (x[2] > h.u_top - edge)  # noqa: E731  the plate's back,
                            & (x[2] < h.snap_z - h.pocket_d / 2)  # the patch under the pocket, as wide as it:
                            & (np.abs(x[0]) < h.pocket_d / 2))  # too narrow to hold the plate against twisting
    on_board = Rest(under_snap, axis=1, push=1)

    lip_top = lambda x: (x[2] > h.shelf - edge) & (x[1] > h.inside(h.shelf) - 0.1)  # noqa: E731
    flat = h.slot_w / 2 + h.wall_t - h.outer_k  # half the flat across the ring's front
    lip_front = lambda x: ((x[1] > h.inside(x[2]) + h.front_t - 0.1) & (np.abs(x[0]) < flat)  # noqa: E731
                           & (x[2] > h.ring_bottom))
    foot = lambda x: (np.abs(x[1]) < edge) & (x[2] < h.bottom + 5)  # noqa: E731
    mid = (h.ring_bottom + h.bottom) / 2
    wall_face = lambda x: (x[0] < -half + 0.05) & (np.abs(x[2] - mid) < 5) & (x[1] > h.plate_t + 5)  # noqa: E731

    in_plate = lambda x: (x[1] > -0.1) & (x[1] < h.plate_t + 0.1)  # noqa: E731
    at_root = lambda x, d: (np.abs(x[0]) < d / 2 + 1) & (np.abs(x[1]) < 0.6)  # noqa: E731
    in_haunch = lambda x: ((x[1] > h.plate_t + 0.1) & (x[0] > -h.slot_w / 2 + 0.1)  # noqa: E731
                           & (x[1] < h.plate_t + (x[0] + h.slot_w / 2) + 0.1))
    low = h.snap_z - h.pocket_d / 2 - 0.5
    watch = (
        ("front of the plate where the ring begins",
         lambda x: (np.abs(x[2] - h.shelf) < h.corner_r + 2) & (x[1] > h.plate_t - 0.1)
         & (x[1] < h.plate_t + h.corner_r + 0.1) & ~in_haunch(x)),
        ("hook root", lambda x: at_root(x, h.hook_d) & (np.abs(x[2]) < h.hook_d / 2 + 1)),
        ("haunch", lambda x: in_haunch(x) & (x[2] > h.ring_bottom - 0.1)),
        ("ring", lambda x: (x[2] > h.ring_bottom - 0.1) & (x[1] > h.plate_t + h.corner_r + 0.1) & ~in_haunch(x)),
        ("wall below the ring", lambda x: (x[2] < h.ring_bottom - 0.1) & (x[1] > h.plate_t + 0.1)),
        ("plate under the snap", lambda x: in_plate(x) & (x[2] > h.u_top - 0.1) & (x[2] < low)),
        ("leg", lambda x: in_plate(x) & (x[2] < h.u_top - 0.1)),
        ("plate round the magnet", lambda x: in_plate(x) & (np.hypot(x[0], x[2] + h.pitch / 2) < h.magnet_d / 2 + 2)),
    )
    cases = (
        Case("pry down", (0.0, 0.0, -PUSH), lip_top, held=hook, rests=(on_board,)),
        Case("pry in", (0.0, -PUSH, 0.0), lip_front, held=hook, rests=(on_board,)),
        Case("pliers", (0.0, 0.0, -TOOLS), lip_top, held=hook, rests=(Rest(foot, axis=1, push=1),)),
        Case("knock", (KNOCK, 0.0, 0.0), wall_face, held=hook, rests=(on_board,)),
    )
    return Study(part=lambda: make(h, rounded=False), material=PETG, size=1.5, cases=cases, watch=watch, up=h.up)


def barb_top(h: Holder):
    """The upper prong's barb: its ramp and crest."""
    return lambda x: (x[1] < -h.catch_a - 0.05) & (x[1] > -h.lead_a - 0.05) & (x[2] > h.snap_z + h.prong_d / 2 + 0.05)


def snap_study(h: Holder = HOLDER, **changes) -> Study:
    h = replace(h, **changes)
    r = h.prong_d / 2

    def part():
        disc = Pos(0, h.plate_t / 2, h.snap_z) * Rot(90, 0, 0) * Cylinder(h.pocket_d / 2 + 2, h.plate_t)
        return disc - _pockets(h) + _snap(h, rounded=True)

    front = lambda x: x[1] > h.plate_t - 1e-6  # noqa: E731
    root = lambda x: ((x[1] > -1.0) & (x[1] < h.pocket_depth + 0.1)  # noqa: E731
                      & (np.hypot(x[0], x[2] - h.snap_z) < r + h.snap_r + 0.3))
    cases = (Case("squeeze", (0.0, 0.0, -SQUEEZE), barb_top(h), held=front),)
    return Study(part=part, material=PETG, size=0.6, cases=cases, watch=(("prong root", root),), up=h.up)


STUDY = study()
