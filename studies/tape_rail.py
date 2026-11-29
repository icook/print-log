"""The tape-measure holder under the tape's weight on its ledge, on its bar, and dragged off by its clip.

    ledge   10 N down on the ledge's top, between the bar's front and the lip: the tape sitting on it
    hang    10 N down on the bar's top over the free middle: the ledge missed and the clip carries it
    pull    10 N outward (+y) on the bar's back face, its top 5 mm, over the tongue's width: the tape
            dragged off by its clip

Every load is ASSUMED. 10 N is a 0.5 kg tape (assumed, unweighed) doubled for being dropped on.
The model is linear, so twice the load is twice the stress and the movement, everywhere. The
material is the repo's assumed PETG (studies/materials.py): there is no PLA there, and the stress
under a given force hardly depends on the modulus, while the movement is proportional to 1 / E.

The holder is held where it rests on the posts' keys: every surface the keyway cuts, the two
flanks and the floor of each pad's dovetail, as if glued to the keys, as the plier rack's study
holds its seats. A Rest holds one axis only, and the keyway's flanks lean 30 degrees in y and 5 in
z from the x axis, so no one-axis rest says what they do: the wedge and the friction on the flanks
carry the weight. The glued hold is stiffer than that, so the peaks at its edge climb with finer
elements and are not findings; the `pads` place stays 0.8 mm clear of it. The pads' bearing
faces on the posts are not held. The model solved is `make` without its 0.8 mm roundings.

`bar_study` is the bar-only holder (`printed_bar`), with the `hang` and `pull` cases only.
The layers stack in z, as it prints.
"""

from dataclasses import replace
from math import radians, tan

import numpy as np

from fea import Case, Study
from models.pegblock import RACK, Rack, holes
from models.tape_rail import DEFAULT, TapeRail, geometry, geometry_bar, make, make_bar

from .materials import PETG

LOAD = 10.0  # N; assumed (see above)
TOP = 5.0  # mm of the bar's back face, down from its top, that the clip pulls on (assumed)
NEAR = 0.8  # the pads' watched places stay this far from the held faces
EDGE = 1e-6


def _keyway(p: TapeRail, r: Rack):
    """Tests for the held faces, the pads' lips clear of them, and the wall over the pads' tops."""
    xs = holes(p.pegs, r)
    under = r.stand * tan(radians(r.key_flank))

    def measure(x):
        dx = np.min([np.abs(x[0] - c) for c in xs], axis=0)
        n = r.key_w(x[2]) / 2 + r.key_grow  # the dovetail's half width at the face, at height z
        return dx, n

    def held(x):
        dx, n = measure(x)
        flank = (x[1] > r.face + 1e-3) & (x[1] < r.face + r.stand - 1e-3) & (
            np.abs(dx - n - (x[1] - r.face) * tan(radians(r.key_flank))) < 0.02)
        floor = (np.abs(x[1] - (r.face + r.stand)) < EDGE) & (dx < n + under + 0.02)
        return (flank | floor) & (x[2] < r.shelf + EDGE)

    def lips(x):
        dx, n = measure(x)
        beside = dx > n + (x[1] - r.face) * tan(radians(r.key_flank)) + NEAR
        return (x[1] < r.face + r.stand + 0.1) & (x[2] < r.shelf - NEAR) & beside & (dx < r.boss / 2 + 0.01)

    def above(x):  # the wall's back just over the pads, where their top meets it
        dx, _ = measure(x)
        return (x[1] < r.face + r.stand + 0.5) & (x[2] > r.shelf - EDGE) & (x[2] < r.shelf + 3) & (dx < r.boss / 2 + 0.01)

    return held, lips, above


def study(p: TapeRail = DEFAULT, r: Rack = RACK, **changes) -> Study:
    p = replace(p, **{k: type(getattr(p, k))(v) for k, v in changes.items()})
    return _study(p, r, lambda: make(p, r, rounded=False), geometry(p, r), ("ledge", "hang", "pull"))


def bar_study(p: TapeRail = DEFAULT, r: Rack = RACK, **changes) -> Study:
    p = replace(p, **{k: type(getattr(p, k))(v) for k, v in changes.items()})
    return _study(p, r, lambda: make_bar(p, r, rounded=False), geometry_bar(p, r), ("hang", "pull"))


def _study(p: TapeRail, r: Rack, part, g: dict[str, float], cases: tuple[str, ...]) -> Study:
    held, lips, above = _keyway(p, r)
    inner = p.bar_w / 2
    outer = inner + p.join_w
    in_bar = lambda x: (x[1] > g["bar_back"] - EDGE) & (x[1] < g["bar_front"] + EDGE)  # noqa: E731

    top = lambda x: ((x[2] > g["bar_top"] - EDGE) & (np.abs(x[0]) < inner)  # noqa: E731  the bar's flat top,
                     & (x[1] > g["bar_back"] - EDGE))  # not the wall's, which is as high in the bar-only holder
    back = lambda x: ((np.abs(x[1] - g["bar_back"]) < EDGE) & (x[2] > g["bar_top"] - TOP)  # noqa: E731
                      & (np.abs(x[0]) < p.tongue_w / 2))
    ledge = lambda x: ((np.abs(x[2] - g["floor"]) < EDGE) & (x[1] > g["bar_front"] + EDGE)  # noqa: E731
                       & (x[1] < g["lip_back"] - EDGE))

    watch = (
        ("bar where it meets its end joins", lambda x: in_bar(x) & (np.abs(x[0]) > inner - 4) & (np.abs(x[0]) < outer + EDGE)),
        ("joins where they meet the wall", lambda x: (x[1] < r.rear + 3) & (x[1] > r.rear - EDGE)
         & (np.abs(x[0]) > inner - 1) & (np.abs(x[0]) < outer + 1)),
        ("pads round the keyways, away from the held faces", lips),
        ("wall's back just over the pads' tops", above),
    )
    watch += (("bar's free middle, clear of the joins", lambda x: in_bar(x) & (np.abs(x[0]) < inner - 4) & (x[2] > g["floor"] + 3)),)
    if "ledge" in cases:
        watch += (
            ("ledge's top, 6 mm or more in front of the bar", lambda x: (x[1] > g["bar_front"] + 6) & (np.abs(x[2] - g["floor"]) < EDGE)),
            ("slab where it meets the wall", lambda x: (x[1] > r.rear - EDGE) & (x[1] < r.rear + 5) & (x[2] < g["floor"] + EDGE)),
            ("bar's foot on the slab", lambda x: in_bar(x) & (x[2] < g["floor"] + 3) & (x[2] > g["floor"] - EDGE)),
        )
    every = {
        "ledge": Case("ledge", (0.0, 0.0, -LOAD), ledge, held=held),
        "hang": Case("hang", (0.0, 0.0, -LOAD), top, held=held),
        "pull": Case("pull", (0.0, LOAD, 0.0), back, held=held),
    }
    return Study(part=part, material=PETG, size=1.7, cases=tuple(every[c] for c in cases), watch=watch, up=r.up)

