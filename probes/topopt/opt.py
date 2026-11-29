"""SIMP topology optimisation of the hammer saddle's arms on the 1 mm voxel grid.

    PYTHONPATH=.:probes/topopt uv run --with scikit-image python probes/topopt/opt.py A 0.6 0.4 0.25

Domain A: the two arms as built. Domain B: the arms plus an envelope outward to |x| = 35 mm (arm outer side is
29), up to the lips, down to the bed. Volume fraction is of the BASELINE ARMS' design voxels (the arms minus the
kept skin), so 0.6 means 0.6 x as much design material as the saddle has, wherever in the envelope it sits.
Objective: sum over the three load cases of compliance / the baseline solid saddle's compliance for that case.
"""

import json
import sys
import time

import numpy as np
from scipy.ndimage import convolve, label

import am as AM
import core as C
import voxel as V

R_FILTER = 2.5  # mm, cone radius of the density filter
CASE_NAMES = ["front6.9N", "back6.9N", "side5N"]


def kernel(r=R_FILTER):
    n = int(np.ceil(r))
    a = np.arange(-n, n + 1)
    d = np.sqrt(a[:, None, None] ** 2 + a[None, :, None] ** 2 + a[None, None, :] ** 2)
    return np.maximum(0.0, r - d)


class Problem:
    def __init__(self, domain: str, name: str = "base"):
        d = V.load(name)
        self.d = d
        arms = d["arms"]
        self.base_occ = d["saddle"]
        self.occ = d["saddle"] | (d["ext"] if domain == "B" else False)
        self.kept = d["wall"] | C.top_layers(arms) | d["lip"]
        self.design_A = arms & ~self.kept
        self.design = self.occ & ~self.kept
        self.nA = int(self.design_A.sum())
        self.fixed = C.keyway_nodes(d)
        self.Fs = C.load_vectors(self.occ, d)
        self.Fs_base = C.load_vectors(self.base_occ, d)
        self.fea = C.Fea(self.occ, self.fixed)
        self.pos = np.flatnonzero(self.design[self.occ])  # design elements' index among the active ones
        self.K = kernel()
        self.norm = convolve(self.occ.astype(float), self.K, mode="constant")
        # normalisers: the baseline solid saddle's compliance per case
        fb = C.Fea(self.base_occ, self.fixed)
        Es = np.full(int(self.base_occ.sum()), C.E0)
        ub = fb.solve(Es, [self.Fs_base[n] for n in CASE_NAMES])
        self.c0 = [float(fb.rhs(self.Fs_base[n]) @ u[fb.fr]) for n, u in zip(CASE_NAMES, ub)]

    def filtered(self, x):
        full = np.zeros(self.occ.shape)
        full[self.design] = x
        full[self.kept] = 1.0
        return convolve(full, self.K, mode="constant") / np.where(self.norm > 0, self.norm, 1)

    def filter_adjoint(self, g_full):
        return convolve(g_full / np.where(self.norm > 0, self.norm, 1), self.K, mode="constant")


def project(rt, beta, eta=0.5):
    t0, t1 = np.tanh(beta * eta), np.tanh(beta * (1 - eta))
    rb = (t0 + np.tanh(beta * (rt - eta))) / (t0 + t1)
    drb = beta * (1 - np.tanh(beta * (rt - eta)) ** 2) / (t0 + t1)
    return rb, drb


def run(prob: Problem, vf: float, iters=84, log=print, am=False):
    p_sched = lambda it: min(3.0, 1.0 + 0.5 * (it // 6))  # noqa: E731
    b_sched = lambda it: 1.0 if it < 30 else min(16.0, 2.0 ** (1 + (it - 30) // 12))  # noqa: E731
    target = vf * prob.nA
    x = np.full(int(prob.design.sum()), vf)
    hist = []
    Ndes = len(x)
    dmask = prob.design
    for it in range(iters):
        t = time.time()
        p, beta = p_sched(it), b_sched(it)
        rt = prob.filtered(x)
        rb, drb = project(rt, beta)
        if am:  # the overhang filter acts on the whole shape, kept voxels included
            rho_full = np.where(dmask, rb, prob.kept.astype(float))
            xi, cache = AM.forward(rho_full)
            rho_e = xi[prob.occ]
            Ee = C.EMIN + rho_e**p * (C.E0 - C.EMIN)
        else:
            rho_e = rb[prob.occ]  # per active element
            Ee = np.full(prob.fea.Ne, C.E0)
            Ee[prob.pos] = C.EMIN + rho_e[prob.pos] ** p * (C.E0 - C.EMIN)
        us = prob.fea.solve(Ee, [prob.Fs[n] for n in CASE_NAMES])
        dce = np.zeros(prob.fea.Ne)
        comps = []
        for u, c0 in zip(us, prob.c0):
            en = prob.fea.energies(u)  # u^T KE u at unit E
            comps.append(float((Ee * en).sum()) / c0)
            dce += en / c0
        dc_full = np.zeros(prob.occ.shape)
        if am:
            g = np.zeros(prob.occ.shape)
            g[prob.occ] = -p * rho_e ** (p - 1) * (C.E0 - C.EMIN) * dce
            dc_full[dmask] = (AM.adjoint(rho_full, xi, cache, g) * drb)[dmask]
        else:
            # dc/drho_tilde = -p rho^(p-1) (E0-Emin) * en/c0, chained through the projection
            dc_e = -p * rho_e[prob.pos] ** (p - 1) * (C.E0 - C.EMIN) * dce[prob.pos]
            dc_full[dmask] = dc_e * drb[dmask]
        dv_full = np.zeros(prob.occ.shape)
        dv_full[dmask] = drb[dmask]
        dc = prob.filter_adjoint(dc_full)[dmask]
        dv = prob.filter_adjoint(dv_full)[dmask]
        # optimality criteria with bisection on the volume of the projected density
        lo, hi = 1e-9, 1e9
        move = 0.2
        while (hi - lo) / (hi + lo) > 1e-4:
            mid = 0.5 * (hi + lo)
            xn = np.clip(x * np.sqrt(np.maximum(-dc, 0) / (np.maximum(dv, 1e-12) * mid)), np.maximum(x - move, 1e-3), np.minimum(x + move, 1.0))
            rbn, _ = project(prob.filtered(xn), beta)
            if rbn[dmask].sum() > target:
                lo = mid
            else:
                hi = mid
        change = float(np.abs(xn - x).max())
        x = xn
        vol = float(rbn[dmask].sum() / prob.nA)
        obj = float(sum(comps))
        hist.append(dict(it=it, p=p, beta=beta, obj=obj, comps=comps, vol=vol, change=change, grey=float(((rbn[dmask] > 0.05) & (rbn[dmask] < 0.95)).mean())))
        if it % 6 == 0 or it == iters - 1:
            log(f"  it {it:3d} p={p:.1f} beta={beta:4.1f} obj {obj:8.4f} comps {[round(c, 3) for c in comps]} vol {vol:.3f} grey {hist[-1]['grey']:.2f} {time.time() - t:.1f}s")
    rb, _ = project(prob.filtered(x), 16.0)
    if am:
        rho_full = np.where(dmask, rb, prob.kept.astype(float))
        rb = AM.forward(rho_full)[0]  # what survives the overhang filter, kept voxels too
    return x, rb, hist


def binarise(prob: Problem, rb, am=False):
    """Threshold at 0.5; keep the one piece that touches the supports; report what was dropped."""
    occ = (prob.occ & (rb > 0.5)) if am else (prob.kept | (prob.design & (rb > 0.5)))
    lab, n = label(occ)
    seed = np.unique(lab[prob.d["wall"]])
    seed = seed[seed > 0]
    keep = np.isin(lab, seed)
    dropped = int(occ.sum() - keep.sum())
    return keep, dropped


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    am = "--am" in sys.argv
    dom, vfs = args[0], [float(a) for a in args[1:]]
    prob = Problem(dom)
    print(f"domain {dom}: {prob.fea.Ne} elements, {int(prob.design.sum())} design, baseline design voxels {prob.nA}, c0 {prob.c0}")
    for vf in vfs:
        t = time.time()
        print(f"vf {vf}")
        x, rb, hist = run(prob, vf, am=am)
        occ, dropped = binarise(prob, rb, am)
        tag = f"{dom}{'am' if am else ''}-{int(round(vf * 100)):02d}"
        np.savez_compressed(V.OUT / f"opt-{tag}.npz", x=x, rb=rb, occ=occ, design=prob.design)
        (V.OUT / f"hist-{tag}.json").write_text(json.dumps(hist))
        print(f"  done in {time.time() - t:.0f}s; binary voxels {int(occ.sum())}, dropped as disconnected {dropped}")
