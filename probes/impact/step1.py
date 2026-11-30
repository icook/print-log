"""Step 1: the hammer's weight on the saddle, repo linear solver (glued keyways).

Run from the repository root:  PYTHONPATH=. uv run python probes/impact/step1.py [size_mm]
Writes build/probes/impact/step1-{size}.json and the PNGs.  Nothing here edits studies/ or fea.py.
"""

import json
import sys
from pathlib import Path

import numpy as np

import fea
from fea import Case, Material, Study
from models import hammer_saddle as hs
from models.pegblock import RACK, holes

OUT = Path(__file__).resolve().parents[2] / "build" / "probes" / "impact"
R = RACK
SADDLE = hs.DEFAULT
PLA = Material("PLA (assumed)", modulus=3500.0, poisson=0.36)  # ASSUMED, typical printed PLA; not in studies/materials.py
WEIGHT = 6.9  # N, assumed hammer
HEAD = 28.0  # mm, assumed head depth, along y
SLOPE_END = R.rear + SADDLE.arm_len  # y where the slope meets the lip's back face
PADS = holes(2, R)  # x of the two keyways
PAD_HALF = R.boss / 2
KEY_TOP = R.face + R.stand  # y = 18.3, the keyway floor

# Where the 28 mm patch sits along y: against the wall, and against the lip (the worst lever).
POSITIONS = {"back": (R.rear, R.rear + HEAD), "front": (SLOPE_END - HEAD, SLOPE_END)}


def arm_top(y0: float, y1: float):
    """The flat top of each arm, between y0 and y1 (chamfers, rounds and the lip are not on the slope plane)."""
    return lambda x: ((np.abs(x[2] - (R.shelf + (x[1] - R.rear) * np.tan(np.radians(SADDLE.tilt)))) < 1e-3)
                      & (x[1] > y0 - 1e-6) & (x[1] < y1 + 1e-6) & (np.abs(x[0]) > SADDLE.slot / 2))


def in_pad(x):
    return np.any([np.abs(x[0] - c) < PAD_HALF for c in PADS], axis=0)


def keyways(x):
    """The faces of the keyways: inside a pad, between the post's face and the wall; not the bed face, the pad's
    top (the shelf) or its back face on the post. Midpoints of facets are tested, so the exclusions are by z."""
    return (np.array([np.abs(x[0] - c) < PAD_HALF - 0.3 for c in PADS]).any(axis=0)
            & (x[1] > R.face + 1e-3) & (x[1] < KEY_TOP + 1e-3) & (x[2] > R.bottom + 0.5) & (x[2] < R.shelf - 1e-3))


def study(size: float, position: str) -> Study:
    y0, y1 = POSITIONS[position]
    case = Case(f"{position}", (0.0, 0.0, -WEIGHT), arm_top(y0, y1), held=keyways)
    near_arm = lambda x: (np.abs(x[0]) > SADDLE.slot / 2 - 1e-6) & (x[1] < R.rear + 5.0) & (x[1] > R.rear - 2.0)  # noqa: E731
    watch = (
        ("arm roots at the wall", lambda x: near_arm(x) & (np.abs(x[0]) > PADS[1] + PAD_HALF - 1e-6)),
        ("wall between the pads", lambda x: (np.abs(x[0]) < PADS[1] - PAD_HALF) & (x[1] < R.rear + 0.1)),
        ("wall behind the keyways", lambda x: in_pad(x) & (x[1] > KEY_TOP + 0.05) & (x[1] < R.rear + 0.1)),
        ("pads round the keyways (the hold's edge)", lambda x: in_pad(x) & (x[1] < KEY_TOP + 0.05)),
        ("arms, away from the wall", lambda x: (np.abs(x[0]) > SADDLE.slot / 2 - 1e-6) & (x[1] > R.rear + 5.0)),
    )
    return Study(part=lambda: hs.make(SADDLE, R, rounded=False), material=PLA, size=size, cases=(case,), watch=watch, up=(0, 0, 1))


def main(size: float = 2.0) -> dict:
    out = {"size": size}
    for pos in POSITIONS:
        st = study(size, pos)
        res = fea.solve("hammer-saddle", st, st.cases[0])
        print(res.summary())
        # delta_st: vertical movement of the loaded surface, averaged over the vertices of the patch
        on = st.cases[0].on
        picked = on(res.points.T)
        uz = -res.moved[picked, 2]
        out[pos] = {
            "unknowns": res.unknowns,
            "area": res.area,
            "delta_st_mean": float(uz.mean()),
            "delta_st_max": float(uz.max()),
            "n_patch_points": int(picked.sum()),
            "reaction": res.reaction.tolist(),
            "travel": res.travel[0],
            "places": {n: [res.worst(w)[0], res.worst(w, (0, 0, 1))[0]] for n, w in st.watch},
            "anywhere": [res.worst()[0], res.worst(None, (0, 0, 1))[0]],
        }
        print("  delta_st mean %.4f mm, max %.4f mm over %d patch vertices" % (uz.mean(), uz.max(), picked.sum()))
        print(" ", fea.draw(res, OUT / f"step1-{size}"))
        # the held faces: how many vertices and what area, to check the selection
        grid, _, _ = fea.assembled(st.part, st.material, size)
        f = grid.facets_satisfying(keyways, boundaries_only=True)
        print("  held keyway facets:", len(f))
    (OUT / f"step1-{size}.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 2.0)
