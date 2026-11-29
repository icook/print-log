"""Seat a tool stand-in in a saddle geometrically (no physics) and measure it with booleans.

A pose here is a rigid placement of the tool; "slid back as far as it goes" is found by moving the
tool down the arms' slope (y rising from the wall, z following `hammer_saddle.top_z`) until the first
boolean overlap with the saddle or the posts, then bisecting to 0.05 mm. Nothing is dynamic: friction,
the handle's weight and rolling are not in it. The screws' heads are not modelled (posts only).
"""

import json
from dataclasses import asdict, dataclass, field
from math import cos, radians, sin
from pathlib import Path

from build123d import Align, Box, Compound, Location, Part, Pos, Rot

from models import hammer_saddle as hs
from models import pegblock
from models.pegblock import RACK, holes

from .tools import TOOLS, Tool

OUT = Path(__file__).resolve().parents[2] / "build" / "probes" / "loaded"
TOL = 0.01  # mm3: an overlap below this is touching
STEP, FINE = 2.0, 0.02  # mm: scan step, bisection tolerance

SADDLES = {"hammer-saddle": hs.DEFAULT, "mallet-saddle": hs.MALLET}


def box(x0, x1, y0, y1, z0, z1) -> Part:
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


@dataclass
class Setup:
    name: str
    p: hs.Saddle
    saddle: Part
    posts: Part
    arm_l: Part
    arm_r: Part
    wall: Part
    lips: Part


def setup(name: str) -> Setup:
    p = SADDLES[name]
    r = RACK
    s = hs.make(p)
    lip_y = r.rear + p.arm_len
    big = 400
    return Setup(
        name, p, s, pegblock.posts(p.pegs),
        s & box(-big, -0.1, r.rear, lip_y + p.lip_l + 1, -big, big),
        s & box(0.1, big, r.rear, lip_y + p.lip_l + 1, -big, big),
        s & box(-big, big, r.face + r.stand - 1, r.rear, -big, big),
        s & box(-big, big, lip_y, lip_y + p.lip_l + 1, -big, big),
    )


def board(pegs: int, x_extent: float = 150.0, z0: float = -340.0, z1: float = 76.0, t: float = 1.5, d: float = 6.4) -> Part:
    """A patch of pegboard, ASSUMED 1.5 mm steel, face at y = 0 (the plate is y = -t..0), 6.4 mm holes on a 25.4 grid
    that contains the saddle's holes. Holes at x = holes(pegs) + k*25.4, z = k*25.4."""
    from build123d import BuildPart, BuildSketch, Circle, Locations, Plane, Rectangle, extrude, Mode

    pitch = RACK.pitch
    x_off = holes(pegs)[0] % pitch
    xs = [x_off + k * pitch for k in range(-8, 9) if abs(x_off + k * pitch) < x_extent - 5]
    zs = [k * pitch for k in range(-14, 4) if z0 + 5 < k * pitch < z1 - 5]
    with BuildPart() as b:
        with BuildSketch(Plane.XZ):  # XZ normal is -y: extrude positive goes to -y
            with Locations((0, (z0 + z1) / 2)):
                Rectangle(2 * x_extent, z1 - z0)
            with Locations(*[(x, z) for x in xs for z in zs]):
                Circle(d / 2, mode=Mode.SUBTRACT)
        extrude(amount=t)
    return b.part


def overlap(a: Part, b: Part) -> float:
    v = (a & b)
    return 0.0 if v is None else sum(s.volume for s in v.solids()) if v.solids() else 0.0


def total_overlap(tool: Part, st: Setup) -> float:
    return overlap(tool, st.saddle) + overlap(tool, st.posts)


def flat_pose(y_o: float, p: hs.Saddle) -> Location:
    """Local origin on the slope at y_o, local x along the board, local z along the slope's normal."""
    return Pos(0, y_o, hs.top_z(p, y_o)) * Rot(p.tilt, 0, 0)


def scoop_pose(p: hs.Saddle, t: Tool) -> Location:
    """A round head concentric with the saddle's scoop, handle hanging plumb (a round head may turn about its axis)."""
    mid = p.arm_len / 2
    axis = Pos(0, RACK.rear, RACK.shelf) * Rot(p.tilt, 0, 0) * Pos(0, mid, p.head_r - p.scoop_d)
    ay, az = axis.position.Y, axis.position.Z
    return Pos(0, ay, az - t.head_r)


def slide_back(t: Tool, st: Setup) -> tuple[float, str]:
    """The smallest y_o (origin on the slope) with no overlap, scanning back from the lip. Returns (y_o, why it stopped)."""
    p, r = st.p, RACK
    lip_y = r.rear + p.arm_len
    start = lip_y - (t.depth / 2 / cos(radians(p.tilt)) + 0.5 if t.kind == "flat" else 15.0)
    y = start
    if total_overlap(flat_pose(y, p) * t.solids, st) > TOL:
        return float("nan"), "overlaps at the front already"
    free = y
    while True:
        y -= STEP
        if y < r.face - 20:
            return free, "no stop found"
        if total_overlap(flat_pose(y, p) * t.solids, st) > TOL:
            break
        free = y
    lo, hi = y, free  # lo collides, hi is free
    while hi - lo > FINE:
        mid = (lo + hi) / 2
        if total_overlap(flat_pose(mid, p) * t.solids, st) > TOL:
            lo = mid
        else:
            hi = mid
    return hi, "first overlap"


def measure(t: Tool, st: Setup, loc: Location, plate: Part) -> dict:
    """Numbers for one placed tool. Each is computed (booleans, distances) from ASSUMED tool dimensions."""
    head, handle = loc * t.head, loc * t.handle
    p = st.p
    d: dict = {}
    d["overlap_mm3"] = {
        "head_saddle": overlap(head, st.saddle), "handle_saddle": overlap(handle, st.saddle),
        "head_posts": overlap(head, st.posts), "handle_posts": overlap(handle, st.posts),
        "tool_plate": overlap(head + handle, plate),
    }
    d["slot_x_play_each_side_mm"] = (p.slot - t.neck_w) / 2
    d["handle_to_arm_l_mm"] = handle.distance_to(st.arm_l)
    d["handle_to_arm_r_mm"] = handle.distance_to(st.arm_r)
    d["head_to_wall_face_mm"] = head.distance_to(st.wall)
    d["head_to_posts_mm"] = head.distance_to(st.posts)
    d["head_to_lip_mm"] = head.distance_to(st.lips)
    hb, tb = head.bounding_box(), (head + handle).bounding_box()
    d["head_y_range_mm"] = (round(hb.min.Y, 2), round(hb.max.Y, 2))
    d["head_z_range_mm"] = (round(hb.min.Z, 2), round(hb.max.Z, 2))
    d["tool_max_y_mm"] = round(tb.max.Y, 2)  # how far it sticks out from the board face (y = 0)
    d["tool_min_z_mm"] = round(tb.min.Z, 2)
    c = loc * Pos(*t.com())
    d["com_world_mm"] = tuple(round(v, 1) for v in (c.position.X, c.position.Y, c.position.Z))
    return d


def run_pairing(tool_key: str, saddle_name: str, st: Setup, plate: Part) -> tuple[dict, Location | None]:
    t = TOOLS[tool_key]()
    res: dict = {"tool": t.name, "saddle": saddle_name, "mass_kg_assumed": t.kg}
    if t.kind == "round" and st.p.head_r is not None:
        loc = scoop_pose(st.p, t)
        res["pose"] = "round head concentric with the scoop (head_r = scoop radius), handle plumb"
        res["stopped_by"] = "the scoop (seated, no slide computed)"
    else:
        y_o, why = slide_back(t, st)
        res["stopped_by_scan"] = why
        if y_o != y_o:
            res["pose"] = "none"
            return res, None
        loc = flat_pose(y_o, st.p)
        res["pose"] = "head on the arm tops, slid back to the first overlap" if t.kind == "flat" else \
            "round head tangent to the flat arm tops, slid back to the first overlap (no scoop to seat it)"
        res["y_origin_mm"] = round(y_o, 2)
        res["handle_lean_from_vertical_deg"] = st.p.tilt
    res.update(measure(t, st, loc, plate))
    return res, loc


PAIRINGS = [
    ("claw", "hammer-saddle"), ("ballpeen", "hammer-saddle"), ("mallet", "hammer-saddle"),
    ("mallet", "mallet-saddle"), ("claw", "mallet-saddle"), ("ballpeen", "mallet-saddle"),
]

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    out = {}
    cache = {}
    for tk, sn in PAIRINGS:
        if sn not in cache:
            st = setup(sn)
            cache[sn] = (st, board(st.p.pegs))
        st, plate = cache[sn]
        res, _ = run_pairing(tk, sn, st, plate)
        out[f"{tk}@{sn}"] = res
        print(json.dumps(res, indent=1), flush=True)
    (OUT / "results.json").write_text(json.dumps(out, indent=1))
