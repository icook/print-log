"""The plier rack under a hand's pry and the pliers' weight, and one prong of its anchor pushed out.

    pry down   a hand pushes down on the top of the middle loop's front
    pry in     a hand pushes the middle loop's front toward the board
    pliers     the tools' weight on the top of every loop's front, `TOOLS` on each
    one end    the same push down, on the front of the loop at the -x end only

The loads are those of studies/plier_holder.py, and every one is assumed, so the rack can be
ranked against the first holder: a 50 N push on one loop is the same push on a loop of the same
depth and lean. What holds it differs. The first holder hung on a hook and bore on its lower peg
105 mm below; the rack is held where the two screws' heads sit on its posts and bears on the board
along the bottom edge of its posts' backs, 22 mm below the screws. Each countersink is held rigid,
as if the head were glued in it. That hold is harder than a screw's, so the number at its edge
climbs with finer elements and is not a finding; nor is the number along the foot, the edge of the
other hold. The shape solved is `make`, the rack in one piece: the key between a post and a block
is contact, which this solver does not have, so nothing here says what that joint carries.

Where it gives (computed, 1.5 mm elements). Under the push down on the middle loop the front moves
2.0 mm, and 2.2 mm pushed at one end, about twice the rack that stood between its posts (1.1 mm)
and the first holder (1.06 mm). The posts and the back wall are not what moves: in front of a post
the back wall drops under 0.05 mm while the loops' front drops 1.0 to 1.8. The walls between the
loops are bars 50 mm long held at the back wall only, and they bend. Their stress is what `ring`
was raised from 12 to 14 mm for: 20.4 MPa pushed at one end, against the first holder's 19.2 and
the old rack's 19.8, and 12.2 MPa pushed in the middle. Tried and dropped: a back wall 5.6 mm
thick for 2.4 (movement 2.96 to 2.41 mm, at ring 12: the wall behind was never the soft part); a
wedge outside each end wall from its pad (the pad's corner fell from 24 to 15 MPa and the wall
where the wedge ended rose from 20 to 23-27: the peak moves, it does not go). A ring of 16 gives
1.75 mm and 16.6 MPa for a third more plastic in the block; a bar's stiffness is the cube of its
height, so that is the parameter to turn if a printed rack feels soft.

Halving the elements (computed, 1.5 mm to 0.75 mm, all four cases). Settled: the movement (2.03
to 2.04 mm, and 2.21 to 2.23 at one end), the walls (12.2 to 12.5 MPa, and 20.4 to 20.6) and the
loops' front (12.1 to 12.2, and 12.3 to 12.6). Not settled: the inside corner where an end wall's
outer side meets the front of its pad, at the loops' top, sharp in the model and in the print.
Pushed at one end it reads 23.8 then 28.2 MPa, 10.6 then 15.7 across the layers, and climbs;
under the tools' own weight, 8.9 then 10.5. That corner is the place to watch on a printed rack,
and a rounding in it, not a wedge beside it, is the change to make if one cracks there.

`prong_study` is the anchor held by its block, one prong pushed out at its end where the screw
bears. It gives the prong's stiffness and how hard its root and its neck are stretched per mm of
spread. The strain is geometry and holds in any plastic; the force scales with the modulus, which
is assumed.

The shapes solved have no 0.8 mm roundings: see the first study.
"""

from dataclasses import replace

import numpy as np

from fea import Case, Rest, Study
from models.plier_rack import MOUNT, RACK, Mount, Rack, anchor, make

from .materials import PETG
from .plier_holder import PUSH, TOOLS

# The back bears on the board along its bottom edge: a strip this high. The solver holds it both
# ways, so it can report pull, which a board cannot give. Under the pushes down it reports none
# (computed, 138 N all pressing). Under the push in it reports 15 N of pull at an arm of half a
# millimetre, under 0.01 N m against the 0.7 N m or so that the push applies: it is not a hold.
# A 3 mm strip was one, on the rack that stood between its posts: its upper half pulled 157 N.
FOOT = 1.0
SPREAD = 10.0  # N on one prong; the result is read per mm of movement, so the figure does not matter


def study(r: Rack = RACK, **changes) -> Study:
    r = replace(r, **changes)
    m = r.mount
    edge = 1e-6
    off_axis = lambda x: np.hypot(np.abs(x[0]) - r.span / 2, x[2])  # noqa: E731  from the nearer screw's axis
    cone = lambda x: m.clear_d / 2 + (x[1] - m.seat + m.sink) * np.tan(np.radians(m.head_angle / 2))  # noqa: E731
    seats = lambda x: ((x[1] > m.seat - m.sink) & (x[1] < m.seat + edge)  # noqa: E731  the countersinks
                       & (np.abs(off_axis(x) - cone(x)) < 0.1))
    foot = lambda x: (np.abs(x[1]) < edge) & (x[2] < r.bottom + FOOT)  # noqa: E731
    on_board = Rest(foot, axis=1, push=1)

    def in_loop(i):
        x0, x1 = r.slot_x(i)
        flat0, flat1 = x0 + r.slot_r, x1 - r.slot_r  # the flat across the loop's front
        return lambda x: (x[0] > flat0) & (x[0] < flat1)

    lip_top = lambda x: (x[2] > r.shelf - edge) & (x[1] > r.inside(r.shelf) - 0.1)  # noqa: E731
    lip_front = lambda x: (x[1] > r.inside(x[2]) + r.rim_t - 0.1) & (x[2] > r.bottom + 0.1)  # noqa: E731
    middle, end = in_loop(r.loops // 2), in_loop(0)
    every = lambda x: np.any([in_loop(i)(x) for i in range(r.loops)], axis=0)  # noqa: E731

    post = lambda x: x[1] < r.face - 0.5  # noqa: E731
    near_foot = lambda x: (x[1] < 3.0) & (x[2] <= r.bottom + FOOT + 2)  # noqa: E731
    behind = lambda x: x[1] < r.rear + r.funnel + 0.1  # noqa: E731  the back wall and what is behind it
    watch = (
        ("loops' front", lambda x: x[1] > r.inside(x[2]) - r.slot_r),
        ("walls between and beside the loops", lambda x: ~behind(x) & (x[1] < r.inside(x[2]) - r.slot_r)),
        ("back wall and the pads on the posts' faces", lambda x: ~post(x) & behind(x)),
        ("posts, away from the seats and the foot", lambda x: post(x) & (off_axis(x) > m.head_d / 2 + 1.5) & ~near_foot(x)),
        ("round the seats (the hold's edge)", lambda x: post(x) & (off_axis(x) <= m.head_d / 2 + 1.5)),
        ("along the foot (the rest's edge)", near_foot),
    )
    cases = (
        Case("pry down", (0.0, 0.0, -PUSH), lambda x: lip_top(x) & middle(x), held=seats, rests=(on_board,)),
        Case("pry in", (0.0, -PUSH, 0.0), lambda x: lip_front(x) & middle(x), held=seats, rests=(on_board,)),
        Case("pliers", (0.0, 0.0, -TOOLS * r.loops), lambda x: lip_top(x) & every(x), held=seats, rests=(on_board,)),
        Case("one end", (0.0, 0.0, -PUSH), lambda x: lip_top(x) & end(x), held=seats, rests=(on_board,)),
    )
    return Study(part=lambda: make(r, rounded=False), material=PETG, size=1.5, cases=cases, watch=watch, up=r.up)


def land(m: Mount):
    """The upper prong's inside face where the screw bears on it."""
    return lambda x: (np.abs(x[2] - m.slot / 2) < 1e-6) & (x[1] < -m.neck - 0.3 + 1e-6)


def prong_root(m: Mount):
    return lambda x: (x[2] > 0) & (x[1] > m.root - 3.0) & (x[1] < m.root + 0.3)


def prong_study(m: Mount = MOUNT, **changes) -> Study:
    m = replace(m, **changes)
    block = lambda x: x[1] > m.root + 1.0  # noqa: E731
    cases = (Case("spread", (0.0, 0.0, SPREAD), land(m), held=block),)
    watch = (("prong root", prong_root(m)), ("prong along the neck", lambda x: (x[2] > 0) & (x[1] < 0.5) & (x[1] > -m.neck)))
    return Study(part=lambda: anchor(m), material=PETG, size=0.5, cases=cases, watch=watch, up=(1.0, 0.0, 0.0))


STUDY = study()
