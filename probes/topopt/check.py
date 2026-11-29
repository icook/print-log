"""Printability measures on a binary voxel shape (z up, printed upright, bed = layer 0)."""

import numpy as np
from scipy.ndimage import label


def overhang(occ: np.ndarray) -> dict:
    """45 degree rule on a 1 mm grid: a voxel is supported when the voxel straight below it, or one of its four
    side neighbours below it (a shift of one voxel per layer = 45 degrees along x or y), is solid. Layer 0 sits
    on the bed. Reports the voxels that break the rule (mm2 of their bottom faces over air) and all down-facing
    area (voxel bottom faces with air below, above the bed)."""
    below = np.zeros_like(occ)
    below[:, :, 1:] = occ[:, :, :-1]
    sup = below.copy()
    for ax in (0, 1):
        for s in (1, -1):
            sup |= np.roll(below, s, axis=ax)
    down = occ & ~below
    down[:, :, 0] = False  # the bed
    bad = occ & ~sup
    bad[:, :, 0] = False
    return dict(down_mm2=int(down.sum()), bad_mm2=int(bad.sum()), bad_voxels=bad)


def thin(occ: np.ndarray) -> dict:
    """Material in members thinner than 2 voxels (2 mm) in every direction: what a morphological opening with a
    2x2x2 cube removes (a voxel survives if some placement of the cube lies wholly in the solid and covers it)."""
    e = occ.copy()
    for ax in range(3):
        sl_a = [slice(None)] * 3
        sl_b = [slice(None)] * 3
        sl_a[ax], sl_b[ax] = slice(0, -1), slice(1, None)
        t = np.zeros_like(e)
        t[tuple(sl_a)] = e[tuple(sl_a)] & e[tuple(sl_b)]  # cube placed with its low corner at v needs v and v+1
        e = t
    o = e.copy()
    for ax in range(3):
        sl_a = [slice(None)] * 3
        sl_b = [slice(None)] * 3
        sl_a[ax], sl_b[ax] = slice(0, -1), slice(1, None)
        t = o.copy()
        t[tuple(sl_b)] |= o[tuple(sl_a)]  # covers v and v+1
        o = t
    lost = occ & ~o
    return dict(lost=int(lost.sum()), frac=float(lost.sum() / occ.sum()))


def pieces(occ: np.ndarray) -> int:
    return int(label(occ)[1])
