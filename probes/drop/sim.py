"""Drop probe: MuJoCo model of the hammer stand-in against the hammer saddle's collision shapes.

Units: the CAD side is millimetres, MuJoCo is SI. Every length goes through MM = 1e-3 once, when the
XML is written; masses are kg, g = 9.81 m/s^2; results are converted back to mm for the tables.

The saddle's collision shapes are convex hulls built from the `Saddle` parameters (not CoACD): per arm
one body (the sloped prism, slot chamfer included) and one lip (box, lip chamfer included), plus the
wall and the board plane. `geometry_check.py` compares them with the real build123d solid.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field, replace
from math import atan2, cos, degrees, radians, sin, tan
from pathlib import Path

import mujoco
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from models.hammer_saddle import DEFAULT, Saddle, top_z  # noqa: E402
from models.pegblock import RACK, holes  # noqa: E402

MM = 1e-3
G = 9.81
# the hammer stand-in (ALL ASSUMED, from the shared brief)
HEAD = (120.0, 28.0, 28.0)  # x, y, z
HEAD_M = 0.454
HANDLE_D, HANDLE_L, HANDLE_M = 30.0, 300.0, 0.25


def saddle_pieces(p: Saddle = DEFAULT, r=RACK) -> dict[str, np.ndarray]:
    """Convex vertex sets (mm) of the saddle as it hangs: arms (sloped prism), lips, wall. Sharp edges
    (the model's `edge_r` = 0.8 mm roundings are left out); the slot's chamfer and the lip's are in."""
    t = radians(p.tilt)
    ya, yb = r.rear, r.rear + p.arm_len
    yl = yb + p.lip_l
    zb = r.bottom
    c, k = p.chamfer, p.lip_chamfer
    lip_top = top_z(p, yb, r) + p.lip_h
    out: dict[str, np.ndarray] = {}
    for name, s in (("armL", -1), ("armR", 1)):
        xi, xo = p.slot / 2, p.half
        v = []
        for y in (ya, yb):
            zt = top_z(p, y, r)
            v += [(xi, y, zb), (xo, y, zb), (xo, y, zt), (xi + c, y, zt), (xi, y, zt - c / cos(t))]
        out[name] = np.array([(s * x, y, z) for x, y, z in v])
        v = []
        for y in (yb, yl):
            v += [(xi, y, zb), (xo, y, zb), (xo, y, lip_top), (xi + k, y, lip_top), (xi, y, lip_top - k)]
        out["lip" + name[-1]] = np.array([(s * x, y, z) for x, y, z in v])
    reach = max(holes(p.pegs, r)[-1] + r.boss / 2, p.half + 2 * r.edge_r)
    y0 = r.face + r.stand
    out["wall"] = np.array([(sx * reach, y, z) for sx in (-1, 1) for y in (y0, ya) for z in (zb, r.shelf)])
    return out


def _fmt(a: np.ndarray) -> str:
    return " ".join(f"{x * MM:.7f}" for x in np.asarray(a).ravel())


@dataclass(frozen=True)
class Params:
    tilt: float = 8.0  # deg
    mu: float = 0.3
    solref: tuple[float, float] = (0.005, 1.0)  # (timeconst s, dampratio)
    solimp: tuple[float, float, float] = (0.9, 0.95, 0.001)
    dt: float = 1e-4
    arm_len: float = 45.0
    lip_h: float = 4.0
    extra: dict = field(default_factory=dict)


def build_xml(prm: Params) -> str:
    p = replace(DEFAULT, tilt=prm.tilt, arm_len=prm.arm_len, lip_h=prm.lip_h)
    pcs = saddle_pieces(p)
    assets = "\n".join(f'<mesh name="{n}" vertex="{_fmt(v)}"/>' for n, v in pcs.items())
    geoms = "\n".join(f'<geom name="{n}" type="mesh" mesh="{n}" rgba="0.55 0.6 0.7 1"/>' for n in pcs)
    post = " ".join(f'<geom name="post{i}" type="box" pos="{x * MM} {7.85 * MM} {(-22 + 7.15) / 2 * MM}" '
                    f'size="{4.3 * MM} {7.85 * MM} {(7.15 + 22) / 2 * MM}" rgba="0.5 0.5 0.5 1"/>'
                    for i, x in enumerate((-12.7, 12.7)))
    hx, hy, hz = (h / 2 * MM for h in HEAD)
    rho = HANDLE_D / 2 * MM
    return f"""<mujoco>
<compiler inertiafromgeom="true"/>
<option timestep="{prm.dt}" gravity="0 0 -{G}" cone="elliptic" impratio="10" integrator="implicitfast">
  <flag multiccd="enable"/>
</option>
<default><geom friction="{prm.mu} 0.005 0.0001" solref="{prm.solref[0]} {prm.solref[1]}"
  solimp="{prm.solimp[0]} {prm.solimp[1]} {prm.solimp[2]}" condim="3"/></default>
<asset>{assets}</asset>
<worldbody>
  <camera name="side" pos="0.55 0.045 0.0" xyaxes="0 1 0 0 0 1" fovy="30"/>
  <camera name="three" pos="0.17 -0.12 0.15" xyaxes="0.55 0.83 0 -0.30 0.20 0.93" fovy="30"/>
  <light pos="0.2 0.2 0.5" dir="-0.3 -0.4 -1" diffuse="0.9 0.9 0.9"/>
  <geom name="board" type="box" pos="0 {-5 * MM} {-100 * MM}" size="{0.3} {5 * MM} {0.3}" rgba="0.8 0.75 0.6 1"/>
  {geoms}
  {post}
  <body name="hammer" pos="0 0.04 0.1">
    <freejoint name="hj"/>
    <geom name="head" type="box" size="{hx} {hy} {hz}" mass="{HEAD_M}" rgba="0.85 0.3 0.2 1"/>
    <geom name="handle" type="cylinder" fromto="0 0 {-hz} 0 0 {-hz - HANDLE_L * MM}" size="{rho}"
      mass="{HANDLE_M}" rgba="0.8 0.65 0.3 1"/>
  </body>
</worldbody>
</mujoco>"""


class Sim:
    def __init__(self, prm: Params):
        self.prm = prm
        self.m = mujoco.MjModel.from_xml_string(build_xml(prm))
        self.d = mujoco.MjData(self.m)
        self.hb = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_BODY, "hammer")
        self.hgeoms = {mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in ("head", "handle")}
        self.head_only = {mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_GEOM, "head")}
        self.sgeoms = [i for i in range(self.m.ngeom) if i not in self.hgeoms and self.m.geom_bodyid[i] == 0
                       and self.m.geom_type[i] == mujoco.mjtGeom.mjGEOM_MESH]
        self.mass = self.m.body_subtreemass[self.hb]
        self.p = replace(DEFAULT, tilt=prm.tilt, arm_len=prm.arm_len, lip_h=prm.lip_h)

    # ---- placement -------------------------------------------------------------------------
    def place(self, x: float, y: float, yaw: float = 0.0, roll: float = 0.0, gap: float = 1.0) -> None:
        """Put the hammer (head centre x, y in mm; yaw about z, roll about y in degrees, about the head
        centre) so the head's closest point is `gap` mm from the saddle, then zero velocity."""
        a, b = radians(roll), radians(yaw)
        Ry = np.array([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])
        Rz = np.array([[cos(b), -sin(b), 0], [sin(b), cos(b), 0], [0, 0, 1]])
        q = np.zeros(4)
        mujoco.mju_mat2Quat(q, (Rz @ Ry).ravel())
        d, m = self.d, self.m
        mujoco.mj_resetData(m, d)
        d.qpos[:] = [x * MM, y * MM, 0.2, *q]
        z = 0.2
        for _ in range(6):
            d.qpos[2] = z
            mujoco.mj_forward(m, d)
            dist = self._min_dist()
            z -= dist - gap * MM
        d.qpos[2] = z
        d.qvel[:] = 0
        mujoco.mj_forward(m, d)

    def place_pivot(self, x_off: float, y: float, yaw: float, roll: float, up: float) -> None:
        """Pose the hammer so its handle axis crosses the arm-top level at (x_off, y) and the head
        centre is `up` mm along the (rolled) axis above that point; yaw turns the head about the vertical
        through the pivot and roll tilts the whole hammer about y at the pivot (degrees)."""
        a, b = radians(roll), radians(yaw)
        Ry = np.array([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])
        Rz = np.array([[cos(b), -sin(b), 0], [sin(b), cos(b), 0], [0, 0, 1]])
        R = Rz @ Ry
        P = np.array([x_off, y, top_z(self.p, y)])
        c = P + R @ np.array([0, 0, up])
        q = np.zeros(4)
        mujoco.mju_mat2Quat(q, R.ravel())
        mujoco.mj_resetData(self.m, self.d)
        self.d.qpos[:] = [*(c * MM), *q]
        mujoco.mj_forward(self.m, self.d)

    def init_penetration(self) -> float:
        """Deepest hammer-saddle overlap (mm) in the current pose, 0 if none."""
        return max([-self.d.contact[i].dist / MM for i in range(self.d.ncon)
                    if (self.d.contact[i].geom1 in self.hgeoms) != (self.d.contact[i].geom2 in self.hgeoms)] + [0.0])

    def _min_dist(self) -> float:
        best = 1.0
        fromto = np.zeros(6)
        for h in self.head_only:  # the handle hangs 4 mm from the arms' sides all the way down: not a clearance
            for s in self.sgeoms:
                best = min(best, mujoco.mj_geomDistance(self.m, self.d, h, s, 1.0, fromto))
        return best

    # ---- running ---------------------------------------------------------------------------
    def pose(self) -> dict:
        d = self.d
        R = d.xmat[self.hb].reshape(3, 3)
        dn = -R[:, 2]  # handle direction (down)
        return dict(x=d.xpos[self.hb][0] / MM, y=d.xpos[self.hb][1] / MM, z=d.xpos[self.hb][2] / MM,
                    yaw=degrees(atan2(R[1, 0], R[0, 0])), pitch=degrees(atan2(dn[1], -dn[2])),
                    roll=degrees(atan2(dn[0], -dn[2])))

    def contact_load(self) -> tuple[float, float, float]:
        """(norm of the net contact force vector on the saddle, sum of normal forces, deepest penetration mm)."""
        m, d = self.m, self.d
        net = np.zeros(3)
        sn = 0.0
        pen = 0.0
        f6 = np.zeros(6)
        for i in range(d.ncon):
            c = d.contact[i]
            g1, g2 = c.geom1, c.geom2
            if (g1 in self.hgeoms) == (g2 in self.hgeoms):
                continue
            mujoco.mj_contactForce(m, d, i, f6)
            net += c.frame.reshape(3, 3).T @ f6[:3] * (1 if g1 in self.hgeoms else -1)
            sn += f6[0]
            pen = max(pen, -c.dist)
        return float(np.linalg.norm(net)), sn, pen / MM

    def run(self, T: float, log_dt: float = 0.002, stop_rest: bool = True, fall_z: float = -450.0) -> dict:
        """Step for T seconds. Returns the log (arrays) and summary numbers."""
        m, d = self.m, self.d
        n = int(round(T / self.prm.dt))
        every = max(1, int(round(log_dt / self.prm.dt)))
        t0 = d.time
        log = []
        peak_net = peak_sn = max_pen = 0.0
        t_peak = 0.0
        quiet = 0
        imp = 0.0
        t_first = None
        for i in range(n):
            mujoco.mj_step(m, d)
            net, sn, pen = self.contact_load()
            if net > peak_net:
                peak_net, t_peak = net, d.time - t0
            peak_sn = max(peak_sn, sn)
            if net > 0 and t_first is None:
                t_first = d.time
            if t_first is not None and d.time - t_first < 0.02:
                imp += net * self.prm.dt
            max_pen = max(max_pen, pen)
            if i % every == 0:
                ps = self.pose()
                log.append((d.time - t0, ps["x"], ps["y"], ps["z"], ps["yaw"], ps["pitch"], ps["roll"], net))
                v = np.linalg.norm(d.qvel[:3]) + 0.1 * np.linalg.norm(d.qvel[3:6])
                quiet = quiet + 1 if v < 1e-3 else 0
                if stop_rest and quiet * log_dt > 0.3:
                    break
                if ps["z"] < fall_z:
                    break
        log = np.array(log)
        return dict(log=log, peak_net=peak_net, peak_sum_normal=peak_sn, max_pen=max_pen, t_peak=t_peak,
                    ymax_front=float(log[:, 2].max() + HEAD[1] / 2), at_rest=quiet * log_dt > 0.3, impulse50=imp,
                    t_end=float(log[-1, 0]))

    def snapshot(self):
        return self.d.qpos.copy(), self.d.qvel.copy()

    def restore(self, snap) -> None:
        self.d.qpos[:], self.d.qvel[:] = snap
        mujoco.mj_forward(self.m, self.d)

    def knock(self, J: float, angle_deg: float) -> None:
        """Impulse J (N s) at the handle's end, directed `angle_deg` above horizontal toward +y (out of
        the saddle); applied as one step's force."""
        d = self.d
        R = d.xmat[self.hb].reshape(3, 3)
        end = d.xpos[self.hb] + R @ np.array([0, 0, -(HEAD[2] / 2 + HANDLE_L) * MM])
        a = radians(angle_deg)
        F = np.array([0, cos(a), sin(a)]) * J / self.prm.dt
        com = d.xipos[self.hb]
        d.xfrc_applied[self.hb, :3] = F
        d.xfrc_applied[self.hb, 3:] = np.cross(end - com, F)
        mujoco.mj_step(self.m, d)
        d.xfrc_applied[:] = 0


def final_state(sim: Sim) -> dict:
    """Pose plus which saddle pieces the head touches and the gap from the handle to the wall (mm)."""
    m, d = sim.m, sim.d
    touched = set()
    for i in range(d.ncon):
        c = d.contact[i]
        for a, b in ((c.geom1, c.geom2), (c.geom2, c.geom1)):
            if a in sim.hgeoms and b not in sim.hgeoms:
                touched.add((mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, a), mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, b)))
    wall = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "wall")
    h = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "handle")
    ft = np.zeros(6)
    gap = mujoco.mj_geomDistance(m, d, h, wall, 0.2, ft) / MM
    return dict(pose=sim.pose(), touched=sorted(touched), wall_gap=gap,
                head_on_L=any(a == "head" and b in ("armL", "lipL") for a, b in touched),
                head_on_R=any(a == "head" and b in ("armR", "lipR") for a, b in touched),
                on_lip=any(a == "head" and b in ("lipL", "lipR") for a, b in touched))


def classify(sim: Sim, res: dict, y0: float) -> str:
    """Outcome at the end of the run. out = the head touches nothing of the saddle (fell off);
    flipped = on the saddle but turned over (|pitch| > 90); perched on lip = head resting on a lip top;
    displaced = on the arms but its centre moved > 10 mm forward; slid back to wall = the handle touches
    the wall and the head moved back > 3 mm; stays = otherwise."""
    fs = final_state(sim)
    ps = fs["pose"]
    if ps["z"] < -300 or not fs["touched"]:
        return "out"
    if abs(ps["pitch"]) > 90:
        return "flipped"
    if fs["on_lip"]:
        return "perched on lip"
    if ps["y"] - y0 > 10:
        return "displaced"
    if fs["wall_gap"] < 0.5 and ps["y"] - y0 < -3:
        return "slid back to wall"
    return "stays"
