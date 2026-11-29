"""The hammer saddle under the hammer's weight, and how much drop energy each design variant takes in
before its worst point reaches an assumed strength.

    ONE   6.9 N down (0.704 kg hammer, ASSUMED, unweighed) split evenly over the two arms' flat tops,
          28 mm along the slope (ASSUMED head depth), at the `front` of the arms (against the lip) or
          the `back` (against the wall). The front is the worse: it has the longer lever on the wall.

The saddle is held where it keys onto the posts: every face of each keyway, as if glued to the posts,
the same hold as `tape_rail` and the earlier probe. A real mount slides and tips on the keys (a
contact run, probes/impact/step3.py, showed it moves about 6 times more and has 1.5 to 2 times the
peaks near the keyways), so the numbers here RANK designs; they are not what a print sees. The model
solved is `make` without its 0.8 mm roundings (sharp), in the repo's assumed PETG (modulus 2000, the
spool is Inland PETG+). The layers stack in z, as the saddle prints, upright.

Places watched (see `_places`), none of them the edge of the glued hold, where the number is a
support's edge and means nothing:

    outer root   where each arm's outer side meets the wall, with any fillet there
    inner root   where each arm's slot side meets the wall
    wall front   the wall's front face over the keyways, at least 1.8 mm from the glued faces
    arms         the arms away from the wall

and one place that is NOT a finding and is not used for a ranking: `hold's edge`.

The peaks at a sharp inside corner climb as the elements shrink (a singularity): the sharp baseline
has no settled peak. A filleted corner does settle once its elements are small against its radius,
which the driver (probes/resilience/rank.py) makes sure of by sizing the mesh from the fillet's
curvature as well as from the global size.

The measure, `drop_capacity`, and the strengths below are ASSUMED; see their docstrings.
"""

from dataclasses import replace

import numpy as np

from fea import Case, Result, Study
from models.hammer_saddle import DEFAULT, Saddle, make
from models.pegblock import RACK, Rack, holes

from .materials import PETG

WEIGHT = 6.9  # N, the hammer (0.704 kg, ASSUMED)
HEAD = 28.0  # mm, how far along the slope the head's underside rests (ASSUMED)
STRENGTH_PLANE = 45.0  # MPa, ASSUMED: pull along the layers (in the layer plane) of printed PETG+
STRENGTH_ACROSS = 25.0  # MPa, ASSUMED: pull across the layers (z), where they bond
CLEAR = 1.8  # mm, the watched wall front stays this far from the glued keyway faces
EDGE = 1e-6
UP = (0.0, 0.0, 1.0)  # the printer's up, in model axes: the layers stack in z
SIZE = 1.5  # mm, the registered study's elements (coarse; the driver goes finer)


def drop_capacity(weight: float, d: float, s: float, strength: float) -> dict[str, float]:
    """How much a linear part takes in before a place reaches `strength`, from one static solve.

    weight: total load of the solve, N. d: mean movement of the load patch under it, mm (down).
    s: the peak stress at the watched place under it, MPa. strength: what that stress is ranked
    against, MPa (ASSUMED, not measured).

    Assumes a linear part (stress and movement both scale with the load), a rigid hammer falling
    straight onto the patch through height h with no losses, no rebound, no air drag, no damping, no
    creep, and the static peak taken as the stress at the point (a stress at a sharp corner is not).
    It does not include the mount's own give (the glued keyways are rigid here), which makes the real
    part take MORE energy but at a higher peak per load. It is an upper bound on how severe a drop of
    height h is (every joule lands in the part) and so h is a LOWER bound on the height that
    reaches the strength.

    n  the load multiple that reaches the strength: strength / s
    U  energy stored at that point: 0.5 * weight * d * n**2, N mm (= mJ)
    h  drop height that delivers it: the hammer's fall plus its sinking through n * d: U / weight - d * n,
       floored at 0. n below 2 is zero: a load laid on gently already peaks at 2 n.
    """
    n = strength / s
    u = 0.5 * weight * d * n * n
    return {"n": n, "U": u, "h": max(u / weight - d * n, 0.0)}


# What the registry and the driver vary, by name. Every one leaves `Saddle`'s other fields at their default.
VARIANTS: dict[str, dict] = {
    "baseline": {},
    "as printed (0.4 root r)": {"root_r": 0.4, "root_r_in": 0.4},
    "inner fillet 1.5": {"root_r_in": 1.5},
    "fillet 2": {"root_r": 2.0, "root_r_in": 1.5},
    "fillet 4": {"root_r": 4.0, "root_r_in": 1.5},
    "fillet 6": {"root_r": 6.0, "root_r_in": 1.5},
    "fillet 6 outer only": {"root_r": 6.0},
    "wall 3.5": {"wall_t": 3.5},
    "wall 5": {"wall_t": 5.0},
    "3 pegs": {"pegs": 3},
    "taper 16": {"root_w": 16.0},
    "taper 13": {"root_w": 13.0},
    "wall 5 + fillet 4": {"wall_t": 5.0, "root_r": 4.0, "root_r_in": 1.5},
    "3 pegs + wall 3.5": {"pegs": 3, "wall_t": 3.5},
    "3 pegs + fillet 4": {"pegs": 3, "root_r": 4.0, "root_r_in": 1.5},
    "3 pegs + wall 3.5 + fillet 4": {"pegs": 3, "wall_t": 3.5, "root_r": 4.0, "root_r_in": 1.5},
    "3 pegs + taper 13": {"pegs": 3, "root_w": 13.0},
    "3 pegs + wall 3.5 + inner fillet 1.5": {"pegs": 3, "wall_t": 3.5, "root_r_in": 1.5},
}


def _apply(p: Saddle, changes: dict) -> Saddle:
    """`p` with fields changed by keyword; a field whose default is None takes a float."""
    cast = lambda k, v: float(v) if getattr(p, k) is None else type(getattr(p, k))(v)  # noqa: E731
    return replace(p, **{k: cast(k, v) for k, v in changes.items()})


def arm_top(p: Saddle, r: Rack, y0: float, y1: float):
    """The flat top of each arm, from y0 to y1 mm along the plan (the chamfers, the lip and the rounds are
    not on the slope plane)."""
    t = np.tan(np.radians(p.tilt))
    f = p.front(r)
    return lambda x: ((np.abs(x[2] - (r.shelf + (x[1] - f) * t)) < 1e-3) & (x[1] > y0 - EDGE) & (x[1] < y1 + EDGE)
                      & (np.abs(x[0]) > p.slot / 2))


def keyways(p: Saddle, r: Rack):
    """The glued faces: each keyway's flanks and floor, from the bed to the shelf, not the bed or the pad's top."""
    xs, half, floor = holes(p.pegs, r), r.boss / 2, r.face + r.stand
    return lambda x: (np.any([np.abs(x[0] - c) < half - 0.3 for c in xs], axis=0)
                      & (x[1] > r.face + 1e-3) & (x[1] < floor + 1e-3) & (x[2] > r.bottom + 0.5) & (x[2] < r.shelf - 1e-3))


def _places(p: Saddle, r: Rack) -> tuple[tuple[str, object], ...]:
    xs, half, f = holes(p.pegs, r), r.boss / 2, p.front(r)
    floor = r.face + r.stand
    band = lambda x: (x[1] > f - 1.0) & (x[1] < f + max(p.root_r, p.root_r_in) + 4.0)  # noqa: E731
    mid = p.slot / 2 + p.arm_w / 2  # the arm's centre line: splits its root into outer and inner halves
    in_pad = lambda x: np.any([np.abs(x[0] - c) < half for c in xs], axis=0)  # noqa: E731
    return (
        ("outer root", lambda x: band(x) & (np.abs(x[0]) >= mid)),
        ("inner root", lambda x: band(x) & (np.abs(x[0]) < mid) & (np.abs(x[0]) > p.slot / 2 - 3)),
        ("wall front over the keyways", lambda x: in_pad(x) & (x[1] > max(f - 0.6, floor + CLEAR)) & (x[1] < f + 0.1)),
        ("arms", lambda x: (np.abs(x[0]) > p.slot / 2 - EDGE) & (x[1] > f + max(p.root_r, p.root_r_in) + 5.0)),
        ("hold's edge (not a finding)", lambda x: in_pad(x) & (x[1] < floor + 0.05)),
    )


RANKED = 4  # the first four places set the ranking; the last is the glued hold's edge


def study(p: Saddle = DEFAULT, r: Rack = RACK, **changes) -> Study:
    """The saddle under the hammer's weight at the front and at the back. `changes` are `Saddle` fields."""
    p = _apply(p, changes)
    f = p.front(r)
    end = f + p.arm_len  # where the slope meets the lip
    held = keyways(p, r)
    cases = (
        Case("front", (0.0, 0.0, -WEIGHT), arm_top(p, r, end - HEAD, end), held=held),
        Case("back", (0.0, 0.0, -WEIGHT), arm_top(p, r, f, f + HEAD), held=held),
    )
    return Study(part=lambda: make(p, r, rounded=False), material=PETG, size=SIZE, cases=cases, watch=_places(p, r), up=UP)


def patch_movement(result: Result) -> float:
    """Movement down of the load patch, mm, weighted by area as the load is: the work the load does is
    this times the weight. Triangles of the surface whose centre is on the patch, each at the mean of its corners."""
    tri = result.surface
    corners = result.points[tri]  # (m, 3, 3)
    centre = corners.mean(axis=1)
    area = 0.5 * np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
    picked = result.case.on(centre.T)
    down = -result.moved[tri][:, :, 2].mean(axis=1)
    return float((area[picked] * down[picked]).sum() / area[picked].sum())
