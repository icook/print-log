"""Read a CalculiX .frd (ASCII) of step 3 and report the numbers + one picture.

    PYTHONPATH=. uv run python probes/impact/post3.py build/probes/impact/step3-contact
"""

import json
import sys
from pathlib import Path

import numpy as np

import fea  # noqa: F401  (render helpers come from render.py)
import render
from models import hammer_saddle as hs
from models.pegblock import RACK, holes

R = RACK
PADS = holes(2, R)
PAD_HALF = R.boss / 2


def read_frd(path: Path):
    """{block name: (node ids, values (n, ncomp))} for the last increment of each name, plus node coordinates."""
    blocks, coords = {}, {}
    cur = None
    for line in path.read_text().splitlines():
        tag = line[:3]
        if tag == " -4":
            cur = [line[5:13].strip(), [], []]
        elif tag == " -3" and cur:
            if cur[1]:
                blocks[cur[0]] = (np.array(cur[1]), np.array(cur[2]))
            cur = None
        elif tag == " -1":
            if cur is not None:
                cur[1].append(int(line[3:13]))
                cur[2].append([float(line[13 + 12 * k : 25 + 12 * k]) for k in range((len(line) - 13) // 12)])
        elif tag == " -2" and cur is not None and cur[2]:
            cur[2][-1] += [float(line[13 + 12 * k : 25 + 12 * k]) for k in range((len(line) - 13) // 12)]
    return blocks


def read_nodes(inp: Path, n: int):
    xyz = np.zeros((n, 3))
    with inp.open() as f:
        f.readline(), f.readline(), f.readline()
        for i in range(n):
            xyz[i] = [float(v) for v in f.readline().split(",")[1:]]
    return xyz


def principal(s):
    t = np.zeros((len(s), 3, 3))
    t[:, 0, 0], t[:, 1, 1], t[:, 2, 2] = s[:, 0], s[:, 1], s[:, 2]
    t[:, 0, 1] = t[:, 1, 0] = s[:, 3]
    t[:, 1, 2] = t[:, 2, 1] = s[:, 4]
    t[:, 2, 0] = t[:, 0, 2] = s[:, 5]
    return np.linalg.eigvalsh(t)[:, -1], t


def main(work: Path) -> None:
    info = json.loads((work / "info.json").read_text())
    n_saddle = info["offsets"][1]
    xyz = read_nodes(work / "job.inp", info["nodes"])
    drop = 0.0 if "nominal" in work.name else R.key_drop
    blocks = read_frd(work / "job.frd")
    print("frd blocks:", {k: v[1].shape for k, v in blocks.items()})
    ids, u = blocks["DISP"]
    disp = np.zeros((info["nodes"], 3))
    disp[ids - 1] = u
    ids, s = blocks["STRESS"]
    ten, tensor = principal(s)
    tension = np.zeros(info["nodes"])
    tension[ids - 1] = ten
    sad = np.arange(n_saddle)
    p = xyz[sad].copy()
    p[:, 2] += drop  # back to the drawn frame
    sx = lambda m: np.flatnonzero(m(p.T))  # noqa: E731
    near = lambda c: np.abs(p[:, 0] - c) < PAD_HALF  # noqa: E731
    places = {
        "arm roots at the wall": lambda x: (np.abs(x[0]) > PADS[1] + PAD_HALF - 1e-6) & (x[1] < R.rear + 5.0) & (x[1] > R.rear - 2.0),
        "wall between the pads": lambda x: (np.abs(x[0]) < PADS[1] - PAD_HALF) & (x[1] < R.rear + 0.1),
        "wall behind the keyways": lambda x: ((np.abs(x[0] - PADS[0]) < PAD_HALF) | (np.abs(x[0] - PADS[1]) < PAD_HALF))
        & (x[1] > R.face + R.stand + 0.05) & (x[1] < R.rear + 0.1),
        "pads round the keyways (contact edge)": lambda x: ((np.abs(x[0] - PADS[0]) < PAD_HALF) | (np.abs(x[0] - PADS[1]) < PAD_HALF))
        & (x[1] < R.face + R.stand + 0.05),
        "arms, away from the wall": lambda x: (np.abs(x[0]) > hs.DEFAULT.slot / 2 - 1e-6) & (x[1] > R.rear + 5.0),
    }
    out = {}
    for name, m in places.items():
        idx = sx(m)
        i = idx[tension[idx].argmax()]
        # across the layers: tensor zz at that node set
        zz = tensor[:, 2, 2]
        zi = np.zeros(info["nodes"])
        zi[ids - 1] = zz
        j = idx[zi[idx].argmax()]
        out[name] = (float(tension[i]), float(zi[j]), p[i].round(1).tolist())
        print(f"  {name}: peak tension {tension[i]:.2f} MPa at {p[i].round(1)}; across the layers {zi[j]:.2f}")
    allt = tension[sad]
    print(f"  anywhere on the saddle: {allt.max():.2f} MPa at {p[allt.argmax()].round(1)}")
    # movement
    d = disp[sad]
    big = np.linalg.norm(d, axis=1)
    print(f"  largest saddle movement {big.max():.4f} mm at {p[big.argmax()].round(1)}")
    wall_front = sx(lambda x: (np.abs(x[1] - R.rear) < 1e-6) & (np.abs(x[0]) < 5) & (x[2] > R.bottom + 0.1))
    z = p[wall_front, 2]
    top, bot = wall_front[z > -9.5], wall_front[z < -20.5]
    print(f"  wall front face: top mean u = {d[top].mean(0).round(4)}, bottom mean u = {d[bot].mean(0).round(4)} mm")
    dz = p[top, 2].mean() - p[bot, 2].mean()
    rock = (d[top, 1].mean() - d[bot, 1].mean()) / dz
    print(f"  rocking: top of the wall moves forward by {d[top, 1].mean() - d[bot, 1].mean():.4f} mm relative to the foot over {dz:.1f} mm: {np.degrees(rock):.4f} deg")
    lip = sx(lambda x: (x[1] > R.rear + hs.DEFAULT.arm_len + hs.DEFAULT.lip_l - 1e-6) & (x[2] > 0))
    print(f"  lip front top: u = {d[lip].mean(0).round(4)} mm (n={len(lip)})")
    out["rock_deg"] = float(np.degrees(rock))
    load = np.load(work / "loadnodes.npy")
    out["delta_st_patch_mean"] = float(-d[load, 2].mean())
    print(f"  delta_st: movement down of the load patch, mean over its {len(load)} corner nodes {-d[load, 2].mean() * 1000:.1f} um (max {-d[load, 2].min() * 1000:.1f})")
    fids, f = blocks["FORC"]
    fixed = np.flatnonzero(np.abs(xyz[n_saddle:, 1]) < 1e-6) + n_saddle
    rf = np.zeros((info["nodes"], 3))
    rf[fids - 1] = f
    print(f"  reaction at the posts' backs (y = 0): {rf[fixed].sum(0).round(3)} N ({len(fixed)} nodes)")
    out["reaction"] = rf[fixed].sum(0).tolist()
    if "CONTACT" in blocks:
        cids, cv = blocks["CONTACT"]
        cont = np.zeros((info["nodes"], 6))
        cont[cids - 1] = cv
        slaves = np.unique(np.concatenate([np.load(work / "slave0.npy"), np.load(work / "slave1.npy")]))
        y, z = xyz[slaves, 1], xyz[slaves, 2]  # the slave side is the posts' keys and faces: their own frame
        zt = R.shelf - drop  # where the seated saddle's keyway ends
        zone = np.where(np.abs(y - R.face) < 1e-6, "pad face", np.where(np.abs(y - (R.face + R.key_d)) < 1e-6, "flanks", "flanks"))
        press = cont[slaves, 3]
        touching = press > 1e-3  # MPa
        print(f"  slave corner nodes {len(slaves)}; pressing (> 0.001 MPa) {touching.sum()}")
        zones = {}
        for name in ("pad face", "flanks"):
            m = zone == name
            band = lambda lo, hi: m & (z >= lo) & (z < hi)  # noqa: E731
            line = f"  {name}: {m.sum()} nodes, {(m & touching).sum()} pressing, mean pressure over the pressing {press[m & touching].mean() if (m & touching).any() else 0:.3f} MPa, max {press[m].max():.3f}"
            print(line)
            zones[name] = {"nodes": int(m.sum()), "pressing": int((m & touching).sum()), "max": float(press[m].max())}
            for lo, hi, lab in ((zt - 4, zt + 1, "top 4 mm of the key"), (zt - 10, zt - 4, "middle"), (R.bottom - 1, zt - 10, "bottom")):
                b = band(lo, hi)
                if b.any():
                    print(f"      {lab}: {b.sum()} nodes, {(b & touching).sum()} pressing, max {press[b].max():.3f} MPa")
        out["zones"] = zones
        out["friction_shear_max"] = float(np.abs(cont[slaves, 4:6]).max())
        out["slip_max"] = float(np.abs(cont[slaves, 1:3]).max())
        out["penetration_max"] = float(-cont[slaves, 0].min())
        print(f"  largest shear on a contact node {out['friction_shear_max']:.3f} MPa; largest slip {out['slip_max']:.4f} mm; deepest overlap {out['penetration_max']:.5f} mm")
        # opening: relative movement of each slave node along its zone's normal, to the nearest post surface node
        post_nodes = np.arange(n_saddle, info["nodes"])
        ptx = xyz[post_nodes]
        ptx = ptx[(ptx[:, 1] > R.face - 1e-6) & (ptx[:, 1] < R.face + R.key_d + 1e-6)]
        print("  (opening along the face normals is read from the pressing nodes: a slave node with no pressure is open or unloaded)")
        out["touching_fraction_top"] = None
        (work / "post.json").write_text(json.dumps(out, indent=1))
    picture(work, p, tension[sad], d, info)


def picture(work, p, tension, d, info):
    """Saddle surface coloured by tension (light = none, dark = the peak), movement exaggerated."""
    from PIL import ImageDraw, ImageFont

    tris = np.load(work / "surface.npy")  # corner node ids of the saddle's outside, saddle nodes first
    peak = float(tension.max())
    travel = float(np.linalg.norm(d, axis=1).max())
    span = np.ptp(p, axis=0).max()
    wanted = 0.1 * span / max(travel, 1e-9)
    steps = [m * 10.0**e for e in range(-1, 6) for m in (1, 2, 5)]
    times = max([s_ for s_ in steps if s_ <= wanted] or [1.0])
    shape = p + times * d
    caption = f"{work.name}: tension on the saddle, movement x{times:g}"
    page = render.sheet(shape, tris, caption, values=(tension / peak).clip(0, 1), mark=shape[tension.argmax()], extra=30)
    ImageDraw.Draw(page).text((12, page.height - 26), f"tension 0 to {peak:.2f} MPa (ring: the peak); largest movement {travel:.3f} mm",
                              fill=(60, 60, 60), font=ImageFont.load_default(size=15))
    path = work / "saddle.png"
    page.save(path)
    print("  picture", path)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
