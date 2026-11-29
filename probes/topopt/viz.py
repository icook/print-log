"""Isosurface STL + PNG views + density slices for each optimised result, and the baseline.

    PYTHONPATH=.:probes/topopt uv run --with scikit-image python probes/topopt/viz.py
"""

import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skimage.measure import marching_cubes

import core as C
import opt
import render
import voxel as V


def surface(field: np.ndarray):
    f = np.pad(field, 1)
    verts, faces, _, _ = marching_cubes(f, 0.5, spacing=(V.H,) * 3)
    verts = verts - V.H + np.array([V.X0, V.Y0, V.Z0])  # undo the pad, place on the model axes
    return verts, faces


def write_stl(path, verts, faces):
    tri = verts[faces]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    with open(path, "wb") as fh:
        fh.write(b"topopt probe isosurface".ljust(80, b" "))
        fh.write(struct.pack("<I", len(faces)))
        for a, b in zip(n, tri):
            fh.write(struct.pack("<12fH", *a, *b.reshape(-1), 0))


def slices(field_occ: np.ndarray, rho: np.ndarray, path, caption):
    """Side view (y z) cuts at several x through the arm, and a plan cut at three heights. Grey = density."""
    scale = 8
    panels = []
    for xi in [V.NX // 2 + 20, V.NX // 2 + 24, V.NX // 2 + 28]:  # x = 20.5, 24.5, 28.5
        a = rho[xi].T[::-1]  # (z, y) with z up
        panels.append((a, f"cut x = {V.X0 + xi + 0.5:.1f}"))
    for zi in [3, 9, 15]:
        a = rho[:, :, zi].T[::-1]
        panels.append((a, f"cut z = {V.Z0 + zi + 0.5:.1f}"))
    font = ImageFont.load_default(size=14)
    imgs = []
    for a, t in panels:
        im = Image.fromarray((255 - 200 * a).astype(np.uint8)).resize((a.shape[1] * scale, a.shape[0] * scale), Image.NEAREST).convert("RGB")
        ImageDraw.Draw(im).text((4, 4), t, fill=(180, 0, 0), font=font)
        imgs.append(im)
    w = max(i.width for i in imgs)
    h = sum(i.height for i in imgs[:3]) + 10
    h2 = sum(i.height for i in imgs[3:]) + 10
    page = Image.new("RGB", (2 * w + 30, max(h, h2) + 30), (255, 255, 255))
    y = 10
    for i in imgs[:3]:
        page.paste(i, (10, y))
        y += i.height + 5
    y = 10
    for i in imgs[3:]:
        page.paste(i, (w + 20, y))
        y += i.height + 5
    ImageDraw.Draw(page).text((10, page.height - 20), caption, fill=(40, 40, 40), font=font)
    page.save(path)


def main():
    out = V.OUT
    d = V.load("base")
    prob_cache = {}
    targets = [("baseline", d["saddle"], d["saddle"].astype(float))]
    for f in sorted(out.glob("opt-*.npz")):
        z = np.load(f)
        o = z["occ"]
        targets.append((f.stem[4:], o, o.astype(float)))  # binary shape; density field below for the slices
    for tag, occ, rho in targets:
        v, fc = surface(occ.astype(float))
        write_stl(out / f"iso-{tag}.stl", v, fc)
        page = render.sheet(v, fc, f"{tag}: isosurface of the thresholded shape, {int(occ.sum())} voxels")
        page.save(out / f"iso-{tag}.png")
        # density slices: blend the optimiser's own density (before threshold) for opt results
        f = out / f"opt-{tag}.npz"
        field = rho
        if f.exists():
            z = np.load(f)
            field = np.where(z["design"], z["rb"], 0.0) + np.where(z["design"], 0, occ)
        slices(occ, field, out / f"slice-{tag}.png", f"{tag}: density (dark = solid), 1 voxel = 8 px = 1 mm")
        print("wrote", tag)


if __name__ == "__main__":
    main()
