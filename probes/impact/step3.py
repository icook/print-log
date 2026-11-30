"""Step 3: the saddle and its two posts as separate bodies, contact in CalculiX.

Run from the repository root:  PYTHONPATH=. uv run python probes/impact/step3.py [--tie] [--nominal] [size]
  default   seated (see below), contact with friction 0.3 between keyways and keys and pad faces and post faces
  --tie     the same mesh with the contact pairs replaced by *TIE: glued, in the same pipeline
  --nominal the saddle where it is drawn (flank clearance 0.15 mm, tip 0.2 mm) instead of seated

Seated: a keyway prints `key_fit` wider than its key at the post's bottom and the key and keyway taper together,
so the saddle's weight takes it down `Rack.key_drop` (computed, ~2 mm) until the flanks touch. The default run puts
the saddle there, flanks exactly touching, rather than make the solver find 2 mm of free fall.

Output: build/probes/impact/step3-<mode>/ (inp, dat, frd, png) and a JSON of the numbers.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import gmsh
import numpy as np
from build123d import Pos, export_brep

from models import hammer_saddle as hs
from models import pegblock
from models.pegblock import RACK, holes

R = RACK
S = hs.DEFAULT
OUT = Path(__file__).resolve().parents[2] / "build" / "probes" / "impact"
ENV = Path(__file__).with_name("ccx-env.sh")

E, NU = 3500.0, 0.36  # PLA, ASSUMED, both bodies
WEIGHT = 6.9
HEAD = 28.0
MU = 0.3
PADS = holes(2, R)
PAD_HALF = R.boss / 2
KEY_TOP = R.face + R.stand  # keyway floor
KEY_TIP = R.face + R.key_d  # key's front
# gmsh tet10 node order -> ccx/Abaqus C3D10 (the last two mid-edge nodes are swapped)
G2C = [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]
# ccx C3D10 faces by corner index (0-based)
FACES = [(0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0)]
# gmsh mid-edge node for a corner pair
MID = {(0, 1): 4, (1, 2): 5, (0, 2): 6, (0, 3): 7, (2, 3): 8, (1, 3): 9}


def mesh_one(brep: Path, size: float, curve: int):
    """One brep meshed on its own with ten-node tets. Returns [(nodes (n,3), tets (m,10))], one per solid."""
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.occ.importShapes(str(brep))
        gmsh.model.occ.synchronize()
        gmsh.option.setNumber("Mesh.MeshSizeMax", size)
        gmsh.option.setNumber("Mesh.MeshSizeMin", size / 3)
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", curve)
        gmsh.option.setNumber("Mesh.ElementOrder", 2)
        gmsh.option.setNumber("Mesh.SecondOrderLinear", 1)  # straight mid-edge nodes: curved ones gave a nonpositive jacobian
        gmsh.model.mesh.generate(3)
        tags, coords, _ = gmsh.model.mesh.getNodes()
        xyz = dict(zip(tags.tolist(), coords.reshape(-1, 3)))
        bodies = []
        for _, v in gmsh.model.getEntities(3):
            types, _, nodes = gmsh.model.mesh.getElements(3, v)
            assert list(types) == [11], types
            conn = np.array(nodes[0], int).reshape(-1, 10)
            used = np.unique(conn)
            index = {t: i for i, t in enumerate(used.tolist())}
            bodies.append((np.array([xyz[t] for t in used.tolist()]), np.vectorize(index.get)(conn)))
        return bodies
    finally:
        gmsh.finalize()


def mesh_bodies(size: float, drop: float, post_size: float):
    """The saddle (shifted down by `drop`) and the two posts, each meshed on its own: the saddle at `size`, the
    posts coarser, since only their keys and faces matter. Returns the saddle, then the posts."""
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "saddle.brep", Path(tmp) / "posts.brep"
        export_brep(Pos(0, 0, -drop) * hs.make(S, R, rounded=False), a)
        export_brep(pegblock.posts(2, R), b)
        saddle = mesh_one(a, size, 8)
        posts = mesh_one(b, post_size, 6)
    assert len(saddle) == 1 and len(posts) == 2
    return saddle + posts


def boundary_faces(nodes: np.ndarray, tets: np.ndarray):
    """Faces used by exactly one tet: (element index, face number 1-4, corner ids (3,), centroid, outward unit normal)."""
    rows = []
    for fi, f in enumerate(FACES):
        c = tets[:, list(f)]
        rows.append(np.column_stack([np.sort(c, axis=1), np.arange(len(tets)), np.full(len(tets), fi)]))
    allf = np.vstack(rows)
    _, inv, cnt = np.unique(allf[:, :3], axis=0, return_inverse=True, return_counts=True)
    once = allf[cnt[inv.ravel()] == 1]
    el, fi = once[:, 3], once[:, 4]
    out = []
    for e, f in zip(el, fi):
        out.append((e, f))
    el, fi = np.array([o[0] for o in out]), np.array([o[1] for o in out])
    corners = np.stack([tets[el, [FACES[f][k] for f in fi]] for k in range(3)], axis=1) if False else None
    c = np.array([[tets[e, FACES[f][k]] for k in range(3)] for e, f in zip(el, fi)])
    p = nodes[c]
    cen = p.mean(axis=1)
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    area = np.linalg.norm(n, axis=1) / 2
    n = n / np.linalg.norm(n, axis=1)[:, None]
    # orient outward: away from the tet's fourth corner
    opp = np.array([nodes[tets[e, ({0, 1, 2, 3} - set(FACES[f])).pop()]] for e, f in zip(el, fi)])
    flip = np.einsum("ij,ij->i", n, opp - cen) > 0
    n[flip] *= -1
    return el, fi, c, cen, n, area


def write_inp(path: Path, bodies, drop: float, tie: bool, nlgeom: bool):
    (sn, st), *posts = bodies
    pn = np.vstack([b[0] for b in posts])
    # posts are one volume each; keep them as separate bodies with their own node and element numbers
    allnodes, alltets, offsets = [], [], [0]
    for n, t in [(sn, st)] + posts:
        alltets.append(t + offsets[-1])
        allnodes.append(n)
        offsets.append(offsets[-1] + len(n))
    nodes = np.vstack(allnodes)
    tets = np.vstack(alltets)
    tet_off = np.cumsum([0] + [len(t) for t in alltets])  # first element index of each body
    info = {}
    L = ["*HEADING", "hammer saddle on two posts", "*NODE"]
    L += [f"{i + 1}, {x:.6f}, {y:.6f}, {z:.6f}" for i, (x, y, z) in enumerate(nodes)]
    L.append("*ELEMENT, TYPE=C3D10, ELSET=ALL")
    for i, t in enumerate(tets):
        L.append(f"{i + 1}, " + ", ".join(str(t[g] + 1) for g in G2C))
    for b in range(3):
        L.append(f"*ELSET, ELSET=BODY{b}, GENERATE")
        L.append(f"{tet_off[b] + 1}, {tet_off[b + 1]}, 1")
    L += ["*MATERIAL, NAME=PLA", "*ELASTIC", f"{E}, {NU}", "*SOLID SECTION, ELSET=ALL, MATERIAL=PLA"]

    surf = {}

    def face_surface(name, el, fi, body_off):
        L.append(f"*SURFACE, NAME={name}, TYPE=ELEMENT")
        for e, f in zip(el, fi):
            L.append(f"{e + body_off + 1}, S{f + 1}")

    # classify faces body by body
    sel = {}
    sz = lambda c: c[:, 2] + drop  # saddle z in the unshifted frame  # noqa: E731
    el, fi, c, cen, nrm, area = boundary_faces(sn, st)
    np.save(path.with_name('surface.npy'), c)
    z0 = cen[:, 2] + drop
    in_pad = [np.abs(cen[:, 0] - x) < PAD_HALF - 1.0 for x in PADS]
    side = np.abs(nrm[:, 2]) < 0.5
    keyway = side & (cen[:, 1] > R.face + 1e-3) & (cen[:, 1] < KEY_TOP + 1e-3)
    padface = (np.abs(cen[:, 1] - R.face) < 1e-6) & (nrm[:, 1] < -0.99)
    for i in range(2):
        sel[f"SADDLE{i}"] = (el[in_pad[i] & (keyway | padface)], fi[in_pad[i] & (keyway | padface)], 0)
    # load faces: arm tops on the slope plane, in the head's patch at the lip
    on_slope = np.abs(z0 - (R.shelf + (cen[:, 1] - R.rear) * np.tan(np.radians(S.tilt)))) < 1e-3
    y1 = R.rear + S.arm_len
    load = on_slope & (cen[:, 1] > y1 - HEAD - 1e-6) & (cen[:, 1] < y1 + 1e-6) & (np.abs(cen[:, 0]) > S.slot / 2) & (nrm[:, 2] > 0.9)
    info["load_area"] = float(area[load].sum())
    load_faces = (el[load], fi[load], c[load], area[load])
    np.save(path.with_name('loadnodes.npy'), np.unique(c[load].ravel()))
    info["saddle_set_area"] = {f"SADDLE{i}": float(area[in_pad[i] & (keyway | padface)].sum()) for i in range(2)}
    keyway_nodes = {}
    for i in range(2):
        m = in_pad[i] & (keyway | padface)
        keyway_nodes[i] = np.unique(c[m].ravel())

    # posts
    pos_off = 1
    for i, (pn_, pt_) in enumerate(posts):
        el, fi, c_, cen, nrm, area = boundary_faces(pn_, pt_)
        near = np.abs(cen[:, 0] - PADS[np.argmin([abs(pn_[:, 0].mean() - x) for x in PADS])]) < 5.0
        m = (near & (cen[:, 1] > R.face - 1e-3) & (cen[:, 1] < KEY_TIP + 1e-3) & (np.abs(nrm[:, 2]) < 0.5)
             & (cen[:, 2] < R.shelf - 1e-3))
        # the post's face itself (y = face) is part of the same set
        m &= pn_[c_][:, :, 2].max(axis=1) < R.shelf - drop - 0.1  # the seated saddle's keyway ends 2 mm under the key's top
        sel[f"POST{i}"] = (el[m], fi[m], tet_off[pos_off + i])
        info.setdefault("post_set_area", {})[f"POST{i}"] = float(area[m].sum())
        np.save(path.with_name(f"slave{i}.npy"), np.unique(c_[m].ravel()) + offsets[pos_off + i])
        back = np.flatnonzero(np.abs(pn_[:, 1]) < 1e-6) + offsets[pos_off + i] + 1
        info.setdefault("fixed", []).append(back.tolist())

    for name, (el, fi, off) in sel.items():
        face_surface(name, el, fi, off)
    # which post goes with which saddle pad
    pair = {}
    for i in range(2):
        pxs = [posts[j][0][:, 0].mean() for j in range(2)]
        j = int(np.argmin([abs(pxs[j] - PADS[i]) for j in range(2)]))
        pair[i] = j
    info["pair"] = pair

    for i in range(2):
        j = pair[i]
        if tie:
            L += [f"*TIE, NAME=TIE{i}, POSITION TOLERANCE=0.05", f"POST{j}, SADDLE{i}"]
        else:
            L += [f"*CONTACT PAIR, INTERACTION=I{i}, TYPE=SURFACE TO SURFACE, ADJUST=0.0", f"POST{j}, SADDLE{i}"]
            L += [f"*SURFACE INTERACTION, NAME=I{i}", "*SURFACE BEHAVIOR, PRESSURE-OVERCLOSURE=LINEAR", f"{KN:g}, , ", "*FRICTION", f"{MU}, {KF:g}"]

    L.append("*NSET, NSET=FIXED")
    fx = sorted(sum(info["fixed"], []))
    for k in range(0, len(fx), 10):
        L.append(", ".join(map(str, fx[k : k + 10])))
    L += ["*BOUNDARY", "FIXED, 1, 3"]
    L.append(f"*STEP, INC=300{', NLGEOM' if nlgeom else ''}")
    L.append("*STATIC")
    L.append("1.0, 1.0, 1e-5, 1.0")
    # consistent nodal loads on the arm tops: a third of the face's load on each mid-edge node, none on the corners
    el, fi, cc, ar = load_faces
    pressure = WEIGHT / ar.sum()
    f = {}
    for e, fa, a in zip(el, fi, ar):
        t = tets[e] if False else None
    # the mid-edge nodes of a face: look them up from the element's gmsh-order connectivity
    L.append("*CLOAD")
    for e, fa, a in zip(el, fi, ar):
        t = st[e]
        corners = [FACES[fa][k] for k in range(3)]
        for u, v in ((0, 1), (1, 2), (0, 2)):
            ca, cb = sorted((corners[u], corners[v]))
            node = t[MID[(ca, cb)]]
            f[node] = f.get(node, 0.0) + pressure * a / 3
    for node, val in f.items():
        L.append(f"{node + 1}, 3, {-val:.8g}")
    L += ["*NODE FILE", "U, RF", "*EL FILE", "S"]
    if not tie:
        L += ["*CONTACT FILE", "CDIS, CSTR"]
    L += ["*NODE PRINT, NSET=FIXED", "RF", "*END STEP"]
    path.write_text("\n".join(L) + "\n")
    info["nodes"], info["tets"] = len(nodes), len(tets)
    info["offsets"] = offsets
    info["tet_off"] = tet_off.tolist()
    return info


KN = 1e4  # contact stiffness, N/mm3: ASSUMED penalty; deepest overlap seen 3 um against 350 um of travel, never varied
KF = 1e3  # friction stick stiffness


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    size = float(args[0]) if args else 2.0
    tie = "--tie" in flags
    nominal = "--nominal" in flags
    drop = 0.0 if nominal else R.key_drop
    mode = ("tie" if tie else "contact") + ("-nominal" if nominal else "")
    mode += "" if size == 2.0 else f"-s{size:g}"
    work = OUT / f"step3-{mode}"
    work.mkdir(parents=True, exist_ok=True)
    bodies = mesh_bodies(size, drop, float(args[1]) if len(args) > 1 else 3.5)
    print("bodies:", [(len(n), len(t)) for n, t in bodies], "drop", drop)
    info = write_inp(work / "job.inp", bodies, drop, tie, "--nlgeom" in flags)
    (work / "info.json").write_text(json.dumps({k: v for k, v in info.items() if k != "fixed"}, indent=1))
    print({k: v for k, v in info.items() if k != "fixed"})


if __name__ == "__main__":
    main()
