"""Assembly pictures and glTF for the loaded-holder probe.

Rendering reuses render.py's z-buffer (`rasterize`), view maths and outlines, and adds only the colouring:
one mesh per part, the part's index carried through `rasterize`'s per-point `values` so each pixel
knows which part it shows. Nothing is installed for this.

    uv run python -m probes.loaded.pictures            all six pairings (sheets + GLB)
"""

import sys
from pathlib import Path

import numpy as np
from build123d import Color, Compound
from build123d import export_gltf
from PIL import Image, ImageDraw, ImageFont

import render as R

from .seat import OUT, PAIRINGS, board, run_pairing, setup
from .tools import TOOLS

PALETTE = {  # name -> (rgb, build123d colour)
    "board": (np.array([150.0, 156.0, 164.0]), "gray"),
    "posts": (np.array([232.0, 150.0, 40.0]), "orange"),
    "saddle": (np.array([70.0, 130.0, 215.0]), "blue"),
    "head": (np.array([200.0, 60.0, 60.0]), "red"),
    "handle": (np.array([205.0, 165.0, 110.0]), "tan"),
}
HEX = {"board": "#969ca4", "posts": "#e89628", "saddle": "#4682d7", "head": "#c83c3c", "handle": "#cda56e"}


def placed_parts(tool_key: str, saddle_name: str):
    st = setup(saddle_name)
    res, loc = run_pairing(tool_key, saddle_name, st, board(st.p.pegs))
    t = TOOLS[tool_key]()
    parts = {"board": board(st.p.pegs), "posts": st.posts, "saddle": st.saddle, "head": loc * t.head, "handle": loc * t.handle}
    return parts, res


def shot(meshes: list[tuple[np.ndarray, np.ndarray]], names: list[str], view, centre, scale: float, size: int, ss: int = 2):
    """One view of several meshes with a shared z-buffer. centre is a model point, scale is pixels per mm."""
    px_size = size * ss
    vm = R.view_matrix(*view[:2])
    allp, allt, vals, off = [], [], [], 0
    for i, (p, t) in enumerate(meshes):
        allp.append(p)
        allt.append(t + off)
        vals.append(np.full(len(p), float(i)))
        off += len(p)
    pts, tri, val = np.concatenate(allp), np.concatenate(allt), np.concatenate(vals)
    cam = pts @ vm.T
    c = np.asarray(centre, float) @ vm.T
    px = np.empty_like(cam)
    px[:, 0] = px_size / 2 + (cam[:, 0] - c[0]) * scale * ss
    px[:, 1] = px_size / 2 - (cam[:, 1] - c[1]) * scale * ss
    px[:, 2] = cam[:, 2] * scale * ss
    depth, normal, blend = R.rasterize(px, tri, px_size, val)
    lit = (normal @ R.LIGHT).clip(0, 1)[..., None]
    ids = np.rint(blend).astype(int)
    base = np.zeros((px_size, px_size, 3))
    for i, n in enumerate(names):
        base[ids == i] = PALETTE[n][0]
    rgb = np.where(np.isfinite(depth)[..., None], (0.35 + 0.65 * lit) * base, R.BACKGROUND)
    edge = R.outlines(depth, normal)
    ident = np.where(np.isfinite(depth), ids, -1)
    for axis in (0, 1):  # a line where one part's pixels meet another's
        a = ident[:-1] if axis == 0 else ident[:, :-1]
        b = ident[1:] if axis == 0 else ident[:, 1:]
        m = (a != b) & (a >= 0) & (b >= 0)
        if axis == 0:
            edge[:-1] |= m
            edge[1:] |= m
        else:
            edge[:, :-1] |= m
            edge[:, 1:] |= m
    rgb[edge] = R.LINE
    return Image.fromarray(rgb.astype(np.uint8)).resize((size, size), Image.Resampling.LANCZOS)


def sheet(parts: dict, title: str, path: Path, tile: int = 640) -> None:
    names = list(parts)
    meshes = [R.mesh(parts[n], 0.05 if n == "board" else 0.02) for n in names]
    tb = (parts["head"] + parts["handle"]).bounding_box()
    sb = parts["saddle"].bounding_box()
    full_c = ((tb.min.X + tb.max.X) / 2, (tb.min.Y + tb.max.Y) / 2, (tb.min.Z + tb.max.Z) / 2)
    near_c = (0.0, (sb.max.Y + 15) / 2 + 5, (sb.min.Z + 70) / 2)  # saddle, the head and the first 60 mm of handle
    ext = max(tb.size.Z, 330)
    views = [
        ("side, whole tool (from +x; board at left)", ((1, 0, 0), (0, 0, 1)), full_c, (tile - 70) / ext),
        ("iso, close (from +x +y +z; board behind)", ((0.55, 0.8, 0.45), (0, 0, 1)), near_c, tile / 175),
        ("front, close (from +y toward the board)", ((0, 1, 0), (0, 0, 1)), near_c, tile / 175),
    ]
    font = ImageFont.load_default(size=15)
    page = Image.new("RGB", (3 * tile, tile + 60), R.BACKGROUND)
    d = ImageDraw.Draw(page)
    for i, (cap, v, c, s) in enumerate(views):
        page.paste(shot(meshes, names, v, c, s, tile), (i * tile, 0))
        d.text((i * tile + 10, 8), cap, fill=(60, 60, 60), font=font)
    x = 12
    for n in names:
        d.rectangle([x, tile + 14, x + 18, tile + 32], fill=tuple(int(v) for v in PALETTE[n][0]), outline=(25, 30, 40))
        d.text((x + 24, tile + 15), {"head": "tool head", "handle": "tool handle"}.get(n, n), fill=(60, 60, 60), font=font)
        x += 160
    d.text((12, tile + 38), title, fill=(60, 60, 60), font=font)
    page.save(path)


def glb(parts: dict, path: Path) -> None:
    kids = []
    for n, p in parts.items():
        s = p.moved(p.location) if False else p
        s.color = Color(PALETTE[n][1])
        s.label = n
        kids.append(s)
    export_gltf(Compound(children=kids, label="assembly"), path, binary=True, linear_deflection=0.05, angular_deflection=0.2)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    only = sys.argv[1:]
    for tk, sn in PAIRINGS:
        key = f"{tk}@{sn}"
        if only and key not in only:
            continue
        parts, res = placed_parts(tk, sn)
        title = f"{res['tool']} in {sn}: ASSUMED tool dimensions, geometric seating, no physics; board 1.5 mm steel assumed"
        sheet(parts, title, OUT / f"{tk}_{sn}.png")
        glb(parts, OUT / f"{tk}_{sn}.glb")
        print("done", key, flush=True)
