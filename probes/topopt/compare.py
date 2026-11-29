"""The comparison table: baseline, cheap alternatives and every optimised shape, one grid, one solver.

    PYTHONPATH=.:probes/topopt uv run --with scikit-image python probes/topopt/compare.py
Writes build/probes/topopt/compare.json and prints a markdown table.
"""

import json
import sys
from pathlib import Path

import numpy as np

import check
import core as C
import opt
import voxel as V

CASES = opt.CASE_NAMES


def shape_rows(label, occ, fixed, Fs, modes, groups, extra=None):
    fea = C.Fea(occ, fixed)
    oh, th = check.overhang(occ), check.thin(occ)
    out = []
    for mode, f in modes:
        r, us, _ = C.evaluate(occ, fixed, Fs, mode, f, fea=fea)
        r.update(label=label, mode=mode, infill=f if mode != "solid" else 1.0, group=groups, solid_voxels=int(occ.sum()))
        r.update(down_mm2=oh["down_mm2"], bad_mm2=oh["bad_mm2"], thin_frac=th["frac"], pieces=check.pieces(occ))
        if extra:
            r.update(extra)
        out.append(r)
        print(f"{label:28s} {mode:6s} f={r['infill']:.2f} fil {r['filament_cm3']:6.2f} cm3  front {r['C_front6.9N']:.3f}  side {r['C_side5N']:.3f}", flush=True)
    return out


def variants():
    from models import hammer_saddle as hs
    from models import pegblock as pb
    from models.hammer_saddle import Saddle

    v = {
        "arms 8 mm wide": (Saddle(arm_w=8.0), pb.RACK),
        "arms 6 mm wide": (Saddle(arm_w=6.0, chamfer=3.0), pb.RACK),
        "tilt 5 deg (arms ~2.4 mm lower at front)": (Saddle(tilt=5.0), pb.RACK),
    }
    try:
        from dataclasses import replace

        v["holder 4 mm lower (Rack ring=10; key shorter too)"] = (hs.DEFAULT, replace(pb.RACK, ring=10.0))
    except Exception as e:  # noqa: BLE001
        print("ring variant skipped:", e)
    return v


def main():
    rows = []
    fixed_modes = [("solid", None), ("bend", 0.15), ("axial", 0.15)]
    d = V.load("base")
    fixed = C.keyway_nodes(d)
    occ = d["saddle"]
    Fs = C.load_vectors(occ, d)
    rows += shape_rows("baseline", occ, fixed, Fs, fixed_modes + [("bend", 0.10), ("axial", 0.10), ("bend", 0.05), ("axial", 0.05)], "base")
    for name, (p, r) in variants().items():
        key = "var-" + "".join(ch if ch.isalnum() else "_" for ch in name)[:24]
        dv = V.load(key, p, r)
        occ_v = dv["saddle"]
        fx_v = C.keyway_nodes(dv)
        Fv = C.load_vectors(occ_v, dv, half=p.half)
        rows += shape_rows(name, occ_v, fx_v, Fv, fixed_modes, "cheap")
    for f in sorted(V.OUT.glob("opt-*.npz")):
        tag = f.stem[4:]
        z = np.load(f)
        o = z["occ"]
        dom = tag[0]
        Fo = C.load_vectors(o, d)
        rows += shape_rows(f"optimised {tag}", o, fixed, Fo, fixed_modes, "opt", extra=dict(domain=dom))
    (V.OUT / "compare.json").write_text(json.dumps(rows, indent=1))
    return rows


if __name__ == "__main__":
    main()
