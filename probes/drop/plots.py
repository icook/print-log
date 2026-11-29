"""Plots and summary tables from the CSVs and logs in build/probes/drop/."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["axes.titlesize"] = 8
OUT = Path(__file__).resolve().parents[2] / "build" / "probes" / "drop"
LIP_FRONT = 20.7 + 45 + 5


def L(name):
    return np.loadtxt(OUT / f"log_{name}.csv", delimiter=",", skiprows=1)


def panel(ax, runs, col, ylabel, xmax=None):
    for lab, name in runs:
        a = L(name); ax.plot(a[:, 0], a[:, col], label=lab)
    ax.set_xlabel("time (s)"); ax.set_ylabel(ylabel); ax.grid(alpha=0.3); ax.legend(fontsize=7)
    if xmax: ax.set_xlim(0, xmax)


fig, ax = plt.subplots(2, 4, figsize=(18, 8))
a_runs = [(f"mu {mu}, tilt {t}", f"a_mu{mu}_tilt{t}") for mu, t in ((0.15, 8.0), (0.3, 8.0), (0.3, 5.0), (0.3, 10.0))]
panel(ax[0, 0], a_runs, 2, "head centre y (mm)"); ax[0, 0].set_title("a. set-down: head y (wall front y=20.7, handle hits at y~35.7)")
panel(ax[1, 0], a_runs, 5, "handle lean, pitch (deg)"); ax[1, 0].set_title("a. set-down: handle lean (+ = lower end out)")
b_runs = [(f"{h} mm", f"b_mid_h{h}_mu0.3") for h in (10, 30, 60, 100)]
panel(ax[0, 1], b_runs, 3, "head centre z (mm)", 1.0); ax[0, 1].set_title("b. drop at mid-arm: head z")
panel(ax[1, 1], b_runs, 2, "head centre y (mm)", 1.0); ax[1, 1].set_title("b. drop at mid-arm: head y")
bl = [(f"{h} mm", f"b_lip_h{h}_mu0.3") for h in (10, 30, 60, 100)]
panel(ax[0, 2], bl, 2, "head centre y (mm)", 1.0); ax[0, 2].set_title("b. head centre 10 mm inside the lip (front over lip top)")
panel(ax[1, 2], bl, 3, "head centre z (mm)", 1.0); ax[1, 2].set_title("b. same: head z (perched on the lip)")
k_runs = [(f"J = {J} N s", f"d_J{J}") for J in (0.15, 0.4, 1.0)]
panel(ax[0, 3], k_runs, 2, "head centre y (mm)"); ax[0, 3].axhline(LIP_FRONT, color="k", ls=":", lw=1); ax[0, 3].set_title("d. knock at 45 deg: head y (dotted: lip's front face)")
ax[0, 3].set_ylim(0, 150)
panel(ax[1, 3], [("yaw 15, x 0", "c_yaw15_roll0_x0"), ("yaw -15, x 3", "c_yaw-15_roll0_x3"), ("roll 15, x 1.5", "c_yaw0_roll15_x1.5"),
                 ("handle-first x 5", "c2_yaw0_x5"), ("handle-first x 5 yaw 15", "c2_yaw15_x5")], 4, "head yaw (deg)")
ax[1, 3].set_title("c. sloppy placement: yaw vs time")
fig.tight_layout(); fig.savefig(OUT / "head_vs_time.png", dpi=90); plt.close(fig)

# stiffness
rows = list(csv.DictReader(open(OUT / "stiffness.csv")))
tc = np.array([float(r["timeconst_s"]) for r in rows]); pk = np.array([float(r["peak_net_N"]) for r in rows])
pen = np.array([float(r["max_pen_mm"]) for r in rows])
fig, ax = plt.subplots(1, 2, figsize=(10, 4))
ax[0].loglog(tc * 1e3, pk, "o-"); ax[0].set_xlabel("solref time constant (ms)"); ax[0].set_ylabel("peak net contact force (N)")
ax[0].set_title("30 mm drop, mu 0.3: peak force vs contact softness"); ax[0].grid(alpha=0.3, which="both")
ax[1].loglog(tc * 1e3, pen, "o-"); ax[1].set_xlabel("solref time constant (ms)"); ax[1].set_ylabel("deepest penetration (mm)"); ax[1].grid(alpha=0.3, which="both")
ax[1].set_title("same runs: penetration")
fig.tight_layout(); fig.savefig(OUT / "stiffness.png", dpi=90); plt.close(fig)

# knock thresholds: first J whose run crossed the lip front, and first J where the head ended off the saddle
rows = list(csv.DictReader(open(OUT / "d_knock.csv")))
cfg = {}
for r in rows:
    cfg.setdefault((r["mu"], r["tilt"], r["lip_h"], r["angle_deg"]), []).append(r)
out = []
print("knock thresholds (N s): first J where the head front passed the lip's front face / first J where it ended off the saddle")
for k, rs in cfg.items():
    rs.sort(key=lambda r: float(r["J_Ns"]))
    cross = next((r["J_Ns"] for r in rs if r["crossed_lip"] == "True"), ">1.0")
    gone = next((r["J_Ns"] for r in rs if r["result"] == "out"), ">1.0")
    seq = " ".join(f"{r['J_Ns']}:{r['result'][:4]}" for r in rs)
    out.append(dict(mu=k[0], tilt=k[1], lip_h=k[2], angle_deg=k[3], first_cross=cross, first_off_saddle=gone, sequence=seq))
    print(f"mu {k[0]} tilt {k[1]} lip {k[2]} angle {k[3]}: cross {cross}, off {gone}   [{seq}]")
with open(OUT / "d_thresholds.csv", "w", newline="") as f:
    w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
