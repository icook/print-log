"""Check the collision hulls against the real build123d saddle (sharp edges) and the slot / slope in MuJoCo."""
import sys
from dataclasses import replace
from math import atan2, degrees

import mujoco
import numpy as np
from build123d import Vector
from scipy.spatial import Delaunay

from sim import DEFAULT, RACK, MM, Params, Sim, saddle_pieces, top_z  # noqa: F401
from models.hammer_saddle import _arm as arm_solid

rng = np.random.default_rng(1)
for tilt in (5.0, 8.0, 10.0):
    p = replace(DEFAULT, tilt=tilt)
    real = arm_solid(p, RACK, 1, rounded=False)
    smooth = arm_solid(p, RACK, 1, rounded=True)
    pcs = saddle_pieces(p)
    hulls = [Delaunay(pcs[k]) for k in ("armR", "lipR")]
    lo = np.array([p.slot / 2 - 1, RACK.rear, RACK.bottom]); hi = np.array([p.half + 1, RACK.rear + p.arm_len + p.lip_l, 4.0])
    pts = lo + rng.random((6000, 3)) * (hi - lo)
    inh = np.zeros(len(pts), bool)
    for h in hulls:
        inh |= h.find_simplex(pts) >= 0
    inr = np.array([real.is_inside(Vector(*q)) for q in pts])
    ins = np.array([smooth.is_inside(Vector(*q)) for q in pts])
    box = np.prod(hi - lo)
    print(f"tilt {tilt}: real arm vol {real.volume:.0f}, rounded {smooth.volume:.0f} mm3; hull-only {np.sum(inh & ~inr) / len(pts) * box:.0f} mm3, "
          f"real-only {np.sum(inr & ~inh) / len(pts) * box:.0f} mm3, IoU {np.sum(inh & inr) / np.sum(inh | inr):.4f}, "
          f"vs rounded IoU {np.sum(inh & ins) / np.sum(inh | ins):.4f}")

# MuJoCo side: slot open, slope angle, lip height, via rays down onto the compiled model
for tilt in (5.0, 8.0, 10.0):
    s = Sim(Params(tilt=tilt)); m, d = s.m, s.d
    mujoco.mj_forward(m, d)
    def ray(x, y, ztop=0.1):
        gid = np.zeros(1, np.int32)
        dist = mujoco.mj_ray(m, d, np.array([x, y, ztop]) * np.array([MM, MM, 1.0]) if False else np.array([x * MM, y * MM, ztop]),
                             np.array([0, 0, -1.0]), None, 1, s.hb, gid)
        return (ztop - dist) / MM if dist >= 0 else None
    zs = [ray(26.0, y) for y in (30.0, 60.0)]
    ang = degrees(atan2(zs[1] - zs[0], 30.0))
    slot = [ray(x, y) for x in (-17.0, 0.0, 17.0) for y in (30.0, 60.0)]  # inside the slot, past the handle's reach
    print(f"tilt {tilt}: MuJoCo arm-top slope {ang:.2f} deg (z at y=30,60: {zs[0]:.2f}, {zs[1]:.2f}); lip top z {ray(26.0, 68.0):.2f} "
          f"(top_z+lip_h = {top_z(DEFAULT.__class__(tilt=tilt), RACK.rear + 45) + 4:.2f}); rays in the slot at x=-17,0,17 hit: {slot}")
