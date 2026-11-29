"""Overhang (additive-manufacturing) filter in the build direction z, after Langelaar's layer-by-layer idea.

A voxel only keeps its density if the voxel below it or one of its four side neighbours below it is solid
(a shift of one voxel per layer = 45 degrees along x and y; the same rule check.overhang measures).
    xi_0 = rho_0 (the bed);  Xi_k = min(1, (sum over the 5 supports of xi_{k-1}^P)^(1/P));  xi_k = rho_k * Xi_k
P = 40 makes the p-norm a smooth maximum. Forward and exact adjoint, written out by hand (no autograd here).
"""

import numpy as np

P = 40.0
EPS = 1e-30


def _shift(a, dx, dy):
    """b[i, j] = a[i - dx, j - dy] with zero fill (no wrap)."""
    b = np.zeros_like(a)
    sx = slice(max(dx, 0), a.shape[0] + min(dx, 0))
    tx = slice(max(-dx, 0), a.shape[0] + min(-dx, 0))
    sy = slice(max(dy, 0), a.shape[1] + min(dy, 0))
    ty = slice(max(-dy, 0), a.shape[1] + min(-dy, 0))
    b[sx, sy] = a[tx, ty]
    return b


OFFS = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]


def forward(rho):
    xi = np.zeros_like(rho)
    Xi = np.ones_like(rho)
    S = np.zeros_like(rho)
    xi[:, :, 0] = rho[:, :, 0]
    for k in range(1, rho.shape[2]):
        pw = xi[:, :, k - 1] ** P
        s = sum(_shift(pw, dx, dy) for dx, dy in OFFS)
        S[:, :, k] = s
        Xi[:, :, k] = np.minimum(1.0, (s + EPS) ** (1 / P))
        xi[:, :, k] = rho[:, :, k] * Xi[:, :, k]
    return xi, (Xi, S)


def adjoint(rho, xi, cache, g):
    """d c / d rho given g = d c / d xi."""
    Xi, S = cache
    lam = g.copy()
    out = np.zeros_like(rho)
    for k in range(rho.shape[2] - 1, 0, -1):
        lk = lam[:, :, k]
        out[:, :, k] = lk * Xi[:, :, k]
        live = Xi[:, :, k] < 1.0
        w = np.where(live, lk * rho[:, :, k] * (1 / P) * (S[:, :, k] + EPS) ** (1 / P - 1), 0.0)
        acc = sum(_shift(w, -dx, -dy) for dx, dy in OFFS)  # sum_off w(j - off) with the sign of the offset flipped
        lam[:, :, k - 1] += P * xi[:, :, k - 1] ** (P - 1) * acc
    out[:, :, 0] = lam[:, :, 0]
    return out


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    rho = rng.random((9, 8, 6)) * 0.9 + 0.1
    rho[:, :, 0] = 1.0
    w = rng.random(rho.shape)
    f = lambda r: float((w * forward(r)[0]).sum())  # noqa: E731
    xi, cache = forward(rho)
    gr = adjoint(rho, xi, cache, w)
    for _ in range(5):
        idx = tuple(rng.integers(0, s) for s in rho.shape)
        d = np.zeros_like(rho)
        d[idx] = 1e-6
        fd = (f(rho + d) - f(rho - d)) / 2e-6
        print(idx, round(fd, 6), round(gr[idx], 6))
