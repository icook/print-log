"""Voxelise the hammer saddle (sharp-edged build123d model) onto a 1 mm grid and cut it into roles.

Grid: voxel (i, j, k) has its corner at (X0 + i, Y0 + j, Z0 + k) mm, 1.0 mm edge. X0 = -36 and Z0 = r.bottom
(-22) and Y0 = r.face (15.7), so the arms' inner side (x = 19), outer side (29), the wall's front (y = 20.7),
the arms' length (45), the lip (5) and the bed all fall on voxel faces. The pads (2.6 deep) and the wall (2.4
thick) do not: they come out as whole voxels by centre test (see README).

Roles (boolean arrays on the grid):
    wall   the back wall and pads as pegblock.keyed makes them (keyways cut): kept solid, not designed
    arms   the saddle's two arms (in front of the wall's front face y = 20.7): the design domain "A"
    ext    the optional envelope: the arm's outer column copied outward to |x| = EXT_X, y < the lip: "B" adds this
    top    the top 2 layers under every upward-facing face of the domain (>= 1.6 mm skin): kept solid
    lip    the front 5 mm of the arms (y >= 65.7): kept solid
    keyway void voxels of the keyways (the pad volume the cut removed); the faces they touch are the supports
"""

from pathlib import Path

import numpy as np

H = 1.0
X0, Y0, Z0 = -36.0, 15.7, -22.0
NX, NY, NZ = 72, 55, 26
EXT_X = 35.0
SKIN_TOP = 2  # layers kept under an upward face: 2 mm >= the 1.6 mm asked for
OUT = Path(__file__).resolve().parents[2] / "build" / "probes" / "topopt"


def centres():
    x = X0 + H * (np.arange(NX) + 0.5)
    y = Y0 + H * (np.arange(NY) + 0.5)
    z = Z0 + H * (np.arange(NZ) + 0.5)
    return x, y, z


def voxelise(part) -> np.ndarray:
    """Occupancy of a solid on the grid: rays along z through each column's centre (parity of crossings)."""
    verts, tris = part.tessellate(0.01, 0.1)
    v = np.array([(p.X, p.Y, p.Z) for p in verts])
    t = np.array(tris, int)
    xs, ys, zs = centres()
    qx, qy = xs + 1.234e-4, ys + 2.345e-4  # off the voxel faces so a ray never grazes an edge
    hits: dict[tuple[int, int], list[float]] = {}
    for a, b, c in v[t]:
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-12:  # a triangle standing on edge in the view along z
            continue
        lo = np.minimum(np.minimum(a, b), c)
        hi = np.maximum(np.maximum(a, b), c)
        ii = np.flatnonzero((qx >= lo[0]) & (qx <= hi[0]))
        jj = np.flatnonzero((qy >= lo[1]) & (qy <= hi[1]))
        if not len(ii) or not len(jj):
            continue
        px, py = np.meshgrid(qx[ii], qy[jj], indexing="ij")
        l1 = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) / den
        l2 = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) / den
        l3 = 1 - l1 - l2
        ok = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        for p, q in zip(*np.nonzero(ok)):
            hits.setdefault((ii[p], jj[q]), []).append(l1[p, q] * a[2] + l2[p, q] * b[2] + l3[p, q] * c[2])
    occ = np.zeros((NX, NY, NZ), bool)
    zc = Z0 + H * (np.arange(NZ) + 0.5)
    for (i, j), zl in hits.items():
        zl = np.sort(zl)
        occ[i, j] = (np.searchsorted(zl, zc) % 2) == 1
    return occ


def build(p=None, r=None) -> dict[str, np.ndarray]:
    from models import hammer_saddle as hs
    from models import pegblock as pb

    r, p = r or pb.RACK, p or hs.DEFAULT
    saddle = voxelise(hs.make(p, r, rounded=False))
    xs = pb.holes(p.pegs, r)
    reach = max(xs[-1] + r.boss / 2, p.half + 2 * r.edge_r)
    walled = voxelise(pb.keyed(pb.wall(-reach, reach, r=r), p.pegs, r, rounded=False))
    padfull = np.zeros_like(saddle)
    for x in xs:
        padfull |= voxelise(pb._pad(r, x, r.boss, r.face))
    x, y, z = centres()
    Y = y[None, :, None] * np.ones((NX, 1, NZ))
    arms = saddle & (Y > r.rear)  # y centre beyond the wall's front face
    wall = saddle & ~arms
    keyway = padfull & ~walled
    # the wall rasterised from the wall-only model: it must agree with the saddle's own wall voxels
    wall_only = walled & (Y <= r.rear)
    # envelope: copy the outermost arm column outward, but not into the lip
    lip_y = r.rear + p.arm_len
    Z = z[None, None, :] * np.ones((NX, NY, 1))
    lip = arms & (Y > lip_y) & (Z > hs.top_z(p, lip_y, r) - 1.6)  # the part standing proud of the arm's top, and 1.6 mm below it so it joins the top skin
    lip_all = arms & (Y > lip_y)
    ext = np.zeros_like(arms)
    ci = np.flatnonzero(x > 0)[np.flatnonzero(arms[x > 0].any(axis=(1, 2)))].max()  # outermost +x arm column
    for sgn in (1, -1):
        for i in range(NX):
            if (sgn * x[i] > p.half) and (sgn * x[i] < EXT_X):
                ext[i] = arms[ci if sgn > 0 else NX - 1 - ci] & (np.broadcast_to(y[:, None], (NY, NZ)) < lip_y)
    return dict(saddle=saddle, wall=wall, wall_only=wall_only, arms=arms, ext=ext, lip=lip, lip_all=lip_all, keyway=keyway)


def load(name: str = "base", p=None, r=None) -> dict[str, np.ndarray]:
    path = OUT / f"voxels-{name}.npz"
    if path.exists():
        return dict(np.load(path))
    OUT.mkdir(parents=True, exist_ok=True)
    d = build(p, r)
    np.savez_compressed(path, **d)
    return d


if __name__ == "__main__":
    d = load('base')
    for k, v in d.items():
        print(k, int(v.sum()), "voxels")
    print("saddle model volume 19762.9 mm3 vs voxels", int(d["saddle"].sum()))
    print("wall voxels vs wall-only agree:", int((d["wall"] ^ d["wall_only"]).sum()), "differ")
