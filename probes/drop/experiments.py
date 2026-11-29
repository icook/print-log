"""Run experiments a-d and the contact-stiffness check; write CSVs to build/probes/drop/."""
import csv
import sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from sim import DEFAULT, RACK, Params, Sim, classify, final_state, tan, radians

OUT = Path(__file__).resolve().parents[2] / "build" / "probes" / "drop"
OUT.mkdir(parents=True, exist_ok=True)
Y_MID = RACK.rear + DEFAULT.arm_len / 2  # 43.2: head centre at mid-arm
Y_LIP = RACK.rear + DEFAULT.arm_len - 10.0  # 55.7: head centre 10 mm behind the lip's back face
Y_FACE = RACK.rear + DEFAULT.arm_len - 10.0 - 14.0  # 41.7: head's front face 10 mm behind the lip's back face
T = 5.0


def row_from(sim, res, y0, **kw):
    fs = final_state(sim)
    ps = fs["pose"]
    return dict(**kw, result=classify(sim, res, y0), y_final=round(ps["y"], 2), dy=round(ps["y"] - y0, 2),
                z_final=round(ps["z"], 2), x_final=round(ps["x"], 2), yaw=round(ps["yaw"], 1),
                pitch=round(ps["pitch"], 1), roll=round(ps["roll"], 1), wall_gap=round(fs["wall_gap"], 1),
                on_L=fs["head_on_L"], on_R=fs["head_on_R"], on_lip=fs["on_lip"], peak_net_N=round(res["peak_net"], 1),
                peak_sum_normal_N=round(res["peak_sum_normal"], 1), max_pen_mm=round(res["max_pen"], 3),
                y_front_max=round(res["ymax_front"], 1), crossed_lip=bool(res["ymax_front"] > RACK.rear + sim.p.arm_len + sim.p.lip_l), settled=res["at_rest"], t_end=round(res["t_end"], 2))


def save_log(name, res):
    np.savetxt(OUT / f"log_{name}.csv", res["log"], delimiter=",", header="t,x,y,z,yaw,pitch,roll,net_force_N", fmt="%.4f")


def job_a(a):
    mu, tilt = a
    s = Sim(Params(tilt=tilt, mu=mu)); s.place(0, Y_MID, gap=1.0)
    r = s.run(T)
    save_log(f"a_mu{mu}_tilt{tilt}", r)
    return row_from(s, r, Y_MID, exp="a", mu=mu, tilt=tilt, tan_tilt=round(tan(radians(tilt)), 3))


def job_b(a):
    h, pos, mu = a
    y0 = {"mid": Y_MID, "lip": Y_LIP, "face": Y_FACE}[pos]
    s = Sim(Params(mu=mu)); s.place(0, y0, gap=h)
    r = s.run(T)
    save_log(f"b_{pos}_h{h}_mu{mu}", r)
    return row_from(s, r, y0, exp="b", pos=pos, drop_mm=h, mu=mu, v_impact_m_s=round((2 * 9.81 * h / 1000) ** 0.5, 2))


# (yaw, roll, x_off) with the handle's axis crossing the arm-top level at x_off; the head's bottom centre is
# 30 mm above that level. The handle (30 across) has 4 mm each side in the 38 mm slot, so an offset of 5 mm
# overlaps the arm: that case is run handle-first instead (see job_c2).
C_CASES = [(0, 0, 0), (0, 0, 3), (15, 0, 0), (15, 0, 3), (-15, 0, 3), (0, 15, 0), (0, -15, 0), (0, 15, 1.5),
           (0, 15, 3), (15, 15, 0), (15, 15, 1.5), (-15, -15, 0)]
UP = 30.0 + 14.0  # head centre above the pivot along the axis: bottom centre 30 mm up


def job_c(a):
    yaw, roll, xo = a
    s = Sim(Params()); s.place_pivot(xo, Y_MID, yaw, roll, UP)
    pen0 = s.init_penetration()
    gap0 = s._min_dist() / 1e-3
    if pen0 > 0.05:
        return dict(exp="c", yaw0=yaw, roll0=roll, x0=xo, start="overlaps arm", init_pen_mm=round(pen0, 2), in_slot=False, aligned=False)
    r = s.run(T)
    save_log(f"c_yaw{yaw}_roll{roll}_x{xo}", r)
    row = row_from(s, r, Y_MID, exp="c", yaw0=yaw, roll0=roll, x0=xo, start="free", init_pen_mm=0, head_gap0_mm=round(gap0, 1))
    row["in_slot"] = bool(row["on_L"] and row["on_R"] and abs(row["roll"]) < 3 and row["result"] in ("stays", "slid back to wall"))
    row["aligned"] = bool(abs(row["yaw"]) < 3)
    return row


def job_c2(a):
    """Handle first: the handle's end disc 1 mm above the arm-top level, x_off 5 mm, released."""
    yaw, xo = a
    s = Sim(Params()); s.place_pivot(xo, Y_MID, yaw, 0.0, 1.0 + 300.0 + 14.0)
    pen0 = s.init_penetration()
    r = s.run(T)
    save_log(f"c2_yaw{yaw}_x{xo}", r)
    row = row_from(s, r, Y_MID, exp="c2", yaw0=yaw, roll0=0, x0=xo, start="handle end 1 mm above arms", init_pen_mm=round(pen0, 2))
    row["in_slot"] = bool(row["on_L"] and row["on_R"] and abs(row["roll"]) < 3 and row["result"] in ("stays", "slid back to wall"))
    row["aligned"] = bool(abs(row["yaw"]) < 3)
    return row


KNOCK_J = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.7, 1.0, 1.5, 2.0, 3.0]


def job_d(a):
    mu, tilt, ang, J, lip = a
    s = Sim(Params(tilt=tilt, mu=mu, lip_h=lip)); s.place(0, Y_MID, gap=1.0)
    s.run(3.0)
    y0 = s.pose()["y"]
    s.knock(J, ang)
    r = s.run(2.5, stop_rest=True)
    if J in (0.15, 0.4, 1.0) and (mu, tilt, ang, lip) == (0.3, 8.0, 45, 4.0):
        save_log(f"d_J{J}", r)
    row = row_from(s, r, y0, exp="d", mu=mu, tilt=tilt, lip_h=lip, angle_deg=ang, J_Ns=J, v0_m_s=round(J / s.mass, 2))
    return row


def job_s(a):
    tc, dt, _ = a
    s = Sim(Params(solref=(tc, 1.0), dt=dt)); s.place(0, Y_MID, gap=30.0)
    r = s.run(2.0, stop_rest=False)
    save_log(f"s_tc{tc}_dt{dt}", r)
    return row_from(s, r, Y_MID, exp="stiff", timeconst_s=tc, dt=dt) | dict(impulse_20ms_Ns=round(r["impulse50"], 3))


def write(name, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    print(f"\n== {name} ({len(rows)} rows)")
    for r in rows:
        print(" ".join(f"{k}={v}" for k, v in r.items()))


if __name__ == "__main__":
    which = sys.argv[1:] or ["a", "b", "c", "d", "s"]
    with Pool(4) as pool:
        if "a" in which:
            write("a_setdown.csv", pool.map(job_a, [(mu, t) for t in (5.0, 8.0, 10.0) for mu in (0.1, 0.15, 0.2, 0.25, 0.3, 0.45, 0.6)]))
        if "b" in which:
            write("b_drop.csv", pool.map(job_b, [(h, p, mu) for mu in (0.3, 0.15, 0.6) for p in ("mid", "face", "lip") for h in (10, 30, 60, 100)]))
        if "c" in which:
            write("c_sloppy.csv", pool.map(job_c, C_CASES) + pool.map(job_c2, [(0, 5), (15, 5), (-15, 5), (0, -5)]))
        if "d" in which:
            KJ = [J for J in KNOCK_J if J <= 1.0]
            jobs = [(0.3, 8.0, ang, J, 4.0) for ang in (30, 45, 60) for J in KJ]
            jobs += [(mu, t, 45, J, 4.0) for mu, t in ((0.3, 5.0), (0.3, 10.0), (0.15, 8.0), (0.6, 8.0)) for J in KJ]
            jobs += [(0.3, 8.0, 45, J, lip) for lip in (2.0, 6.0, 8.0) for J in KJ]
            write("d_knock.csv", pool.map(job_d, jobs))
        if "s" in which:
            write("stiffness.csv", pool.map(job_s, [(0.02, 2e-4, 0), (0.01, 1e-4, 0), (0.005, 1e-4, 0), (0.005, 5e-5, 0), (0.002, 5e-5, 0), (0.001, 2.5e-5, 0)]))
