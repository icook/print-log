"""Rank the hammer saddle's design variants by the drop energy they take in (studies/hammer_saddle.py).

Run from the repository root (one solve per process; the host is shared, check `free -g` first):

    PYTHONPATH=.:tests uv run python probes/resilience/rank.py run "fillet 4" 1.5 [front|back|both]
    PYTHONPATH=.:tests uv run python probes/resilience/rank.py geometry
    PYTHONPATH=.:tests uv run python probes/resilience/rank.py table [coarse_size fine_size]

`run` writes build/hammer-saddle/<variant>-<size>.json (peaks, where, movement, per case) and the
stress picture build/hammer-saddle/<variant>-<size>-<case>.png. Nothing here changes fea.py: the mesh
function is swapped for one that also sizes the elements from the fillets' curvature in proportion to
the global size (fea.mesh holds it at 20 elements per circle at every size, so a fillet would be meshed
the same at both sizes and a settling test of it would test nothing).
"""

import json
import sys
import tempfile
import time
from pathlib import Path

import gmsh
import numpy as np
from build123d import export_brep
from skfem import Mesh

import fea
from models.hammer_saddle import DEFAULT, Saddle, make
from models.pegblock import RACK as R
from studies import hammer_saddle as hs

OUT = Path(__file__).resolve().parents[2] / "build" / "hammer-saddle"
CURV = 24  # elements per full circle at 1.5 mm; scales as 1.5 / size so a finer run meshes the fillets finer too
FLOOR = 8  # the smallest element is size / FLOOR, as fea.mesh


def mesh(part, size: float) -> Mesh:
    """fea.mesh, with the curvature setting scaled by 1.5 / size."""
    with tempfile.TemporaryDirectory() as tmp:
        brep, msh = Path(tmp) / "part.brep", Path(tmp) / "part.msh"
        export_brep(part, brep)
        gmsh.initialize()
        try:
            gmsh.option.setNumber("General.Terminal", 0)
            gmsh.model.occ.importShapes(str(brep))
            gmsh.model.occ.synchronize()
            gmsh.option.setNumber("Mesh.MeshSizeMax", size)
            gmsh.option.setNumber("Mesh.MeshSizeMin", size / FLOOR)
            gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", CURV * 1.5 / size)
            gmsh.option.setNumber("Mesh.ElementOrder", 2)
            gmsh.model.mesh.generate(3)
            gmsh.write(str(msh))
        finally:
            gmsh.finalize()
        return Mesh.load(str(msh))


fea.mesh = mesh


def slug(name: str) -> str:
    return "".join(c if c.isalnum() or c in ".-" else "_" for c in name)


def run(name: str, size: float, which: str = "both") -> None:
    p = hs._apply(DEFAULT, hs.VARIANTS[name])
    study = hs.study(**hs.VARIANTS[name])
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"variant": name, "size": size, "fields": hs.VARIANTS[name], "cases": {}}
    for case in study.cases:
        if which != "both" and case.name != which:
            continue
        t0 = time.time()
        res = fea.solve(slug(f"{name}-{size}"), study, case, size)
        d = hs.patch_movement(res)
        places = {}
        for pname, where in study.watch:
            (tens, at), (acr, at2) = res.worst(where), res.worst(where, hs.UP)
            places[pname] = {"tension": tens, "at": at.tolist(), "across": acr, "across_at": at2.tolist()}
        out["cases"][case.name] = {
            "unknowns": res.unknowns, "d": d, "seconds": time.time() - t0, "places": places,
            "anywhere": [res.worst()[0], res.worst(None, hs.UP)[0]], "area": res.area,
            "reaction": res.reaction.tolist(), "travel": res.travel[0],
        }
        print(f"{name} {size} {case.name}: {res.unknowns} unknowns, d {d:.4f} mm, {time.time() - t0:.0f} s", flush=True)
        for pname, v in places.items():
            print(f"   {pname:30s} tension {v['tension']:.3f}  across {v['across']:.3f}  at {np.round(v['at'], 1)}", flush=True)
        fea.draw(res, OUT)
        fea.assembled.cache_clear()
    (OUT / f"{slug(name)}-{size}.json").write_text(json.dumps(out, indent=1))


def sliced(part) -> tuple[float, float]:
    """ASSUMED filament model: skin = min(V, area * 1.0 mm); sliced = skin + 0.15 * (V - skin). cm3, cm3."""
    v = part.volume
    skin = min(v, part.area * 1.0)
    return v / 1000, (skin + 0.15 * (v - skin)) / 1000


def geometry() -> None:
    from geometry import overhangs, seats

    rows = {}
    for name, kw in hs.VARIANTS.items():
        p = hs._apply(DEFAULT, kw)
        m = make(p)
        b = m.bounding_box()
        solid, slc = sliced(m)
        extra = (3.5, 2.3) if p.pegs > DEFAULT.pegs else (0.0, 0.0)  # ASSUMED, per extra post: solid, sliced cm3
        rows[name] = {
            "solid": solid, "sliced": slc, "extra_solid": extra[0], "extra_sliced": extra[1],
            "bbox": [round(b.max.X - b.min.X, 1), round(b.max.Y - b.min.Y, 1), round(b.max.Z - b.min.Z, 1)],
            "valid": bool(m.is_valid and len(m.solids()) == 1), "seats": bool(seats(m, p.pegs, R)),
            "overhang_faces": len(overhangs(make(p, rounded=False), R)),
        }
        print(name, rows[name], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "geometry.json").write_text(json.dumps(rows, indent=1))


def load(name: str, size: float, case: str = "front"):
    f = OUT / f"{slug(name)}-{size}.json"
    return json.loads(f.read_text())["cases"].get(case) if f.exists() else None


def evaluate(c: dict) -> dict:
    """Per ranked place the capacity at both strengths, the governing place, and the smaller h."""
    out = {}
    for pname in list(c["places"])[: hs.RANKED]:
        v = c["places"][pname]
        a = hs.drop_capacity(hs.WEIGHT, c["d"], v["tension"], hs.STRENGTH_PLANE)
        b = hs.drop_capacity(hs.WEIGHT, c["d"], v["across"], hs.STRENGTH_ACROSS)
        out[pname] = {"plane": a, "across": b, "h": min(a["h"], b["h"]), "which": "plane" if a["h"] <= b["h"] else "across"}
    return out


def table(coarse: float = 1.5, fine: float = 1.0) -> None:
    geo = json.loads((OUT / "geometry.json").read_text())
    print(f"front head, PETG (assumed), W {hs.WEIGHT} N; strengths {hs.STRENGTH_PLANE}/{hs.STRENGTH_ACROSS} MPa (ASSUMED)")
    for name in hs.VARIANTS:
        cf, cc = load(name, fine), load(name, coarse)
        if not cf:
            continue
        ef, ec = evaluate(cf), evaluate(cc) if cc else None
        gov = min(ef, key=lambda k: ef[k]["h"])
        g = geo[name]
        cd = f" (coarse {cc['d']:.4f})" if cc else " (no coarse run)"
        print(f"\n{name}: solid {g['solid']:.2f} cm3, sliced {g['sliced']:.2f}, d {cf['d']:.4f} mm{cd}")
        for pname, e in ef.items():
            v = cf["places"][pname]
            move = ""
            if cc:
                w = cc["places"][pname]
                move = f"  moved {100 * (v['tension'] / w['tension'] - 1):+.0f}% / {100 * (v['across'] / w['across'] - 1):+.0f}%"
            print(f"   {pname:28s} s {v['tension']:.3f}/{v['across']:.3f}  n {e['plane']['n']:.1f}/{e['across']['n']:.1f}"
                  f"  h {e['h']:.2f} ({e['which']}){move}{'  <== governs' if pname == gov else ''}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "run":
        run(sys.argv[2], float(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else "both")
    elif cmd == "geometry":
        geometry()
    elif cmd == "table":
        table(*[float(a) for a in sys.argv[2:4]])
