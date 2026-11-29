"""Render one drop (60 mm, mid-arm, mu 0.3, tilt 8) offscreen with EGL: PNG strips and a GIF."""
import os
os.environ.setdefault("MUJOCO_GL", "egl")
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mujoco
import numpy as np
from PIL import Image

from sim import MM, Params, Sim

OUT = Path(__file__).resolve().parents[2] / "build" / "probes" / "drop"
s = Sim(Params()); s.place(0, 43.2, gap=60.0)
m, d = s.m, s.d
cams = {}
for name, pos, xy, fov in (("closeup", (0.35, 0.045, 0.03), "0 1 0 0 0 1", 30), ("oblique", (0.20, -0.10, 0.12), "0.45 0.89 0 -0.33 0.17 0.93", 32)):
    pass
# free cameras are simpler than editing the XML: mjvCamera aimed at a point
def cam(lookat, dist, az, el):
    c = mujoco.MjvCamera(); c.type = mujoco.mjtCamera.mjCAMERA_FREE
    c.lookat[:] = lookat; c.distance = dist; c.azimuth = az; c.elevation = el
    return c
views = {"side": cam([0, 0.045, 0.02], 0.32, 180, -2), "oblique": cam([0, 0.045, 0.01], 0.30, 215, -22)}
rend = mujoco.Renderer(m, 360, 300)
times = [0.0, 0.09, 0.11, 0.125, 0.16, 0.25, 0.45, 1.5]
frames = {k: [] for k in views}
gif = []
t_next = iter(times); tn = next(t_next)
gif_every = 0.01
n = int(2.0 / s.prm.dt)
for i in range(n + 1):
    t = d.time
    if tn is not None and t >= tn - 1e-9:
        for k, v in views.items():
            rend.update_scene(d, v); frames[k].append((t, rend.render().copy()))
        tn = next(t_next, None)
    if i % int(gif_every / s.prm.dt) == 0 and t < 0.8:
        rend.update_scene(d, views["side"]); gif.append(Image.fromarray(rend.render().copy()))
    mujoco.mj_step(m, d)
for k, fr in frames.items():
    fig, ax = plt.subplots(2, 4, figsize=(16, 7))
    for a, (t, im) in zip(ax.ravel(), fr):
        a.imshow(im); a.set_title(f"t = {t:.3f} s"); a.axis("off")
    fig.suptitle(f"hammer dropped 60 mm onto the saddle, mid-arm, mu 0.3, tilt 8 deg ({k} view; board on the left in side view)")
    fig.tight_layout(); fig.savefig(OUT / f"drop60_frames_{k}.png", dpi=80); plt.close(fig)
gif[0].save(OUT / "drop60_side.gif", save_all=True, append_images=gif[1:], duration=40, loop=0)
print("frames", len(gif))
