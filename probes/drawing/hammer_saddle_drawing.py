"""Two A4 sheets for the hammer saddle, generated from models.hammer_saddle and pegblock.RACK.

    uv run python probes/drawing/hammer_saddle_drawing.py

Sheet 1: third-angle front / top / right, hidden lines dashed, isometric, dimensions, legend, title block.
Sheet 2: a 1:1 template to print on paper and lay against the real hammer.
Outputs in build/probes/drawing/. Run from the repository root.
"""

import sys
from datetime import date
from math import radians, tan
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build123d import (Compound, DimensionLine, Edge, Plane, PageSize, Pos, Rectangle, TechnicalDrawing, Wire,  # noqa: E402
                       trace)

from drawing import Dim, Sheet, View, draft, linear, text  # noqa: E402
from models import hammer_saddle as hs  # noqa: E402
from models.pegblock import RACK, holes  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "build" / "probes" / "drawing"
P, R = hs.DEFAULT, RACK
DATE = date(2026, 11, 29)

# --- the numbers, all from the model --------------------------------------------------------------------
solid = hs.make(P, R, rounded=False)  # sharp edges: the 0.8 mm roundings would draw as dozens of tangent lines
bb = solid.bounding_box()
XS = holes(P.pegs, R)
Y_ARM_END = R.rear + P.arm_len  # lip starts
Y_FRONT = Y_ARM_END + P.lip_l  # front of the lips
Z_ARM_END = hs.top_z(P, Y_ARM_END, R)  # arm top where the lip begins
Z_TOP = Z_ARM_END + P.lip_h
assert abs(bb.max.Z - Z_TOP) < 1e-6 and abs(bb.max.Y - Y_FRONT) < 1e-6 and abs(bb.min.Y - R.face) < 1e-6
W2 = bb.max.X  # half the overall width (the wall's ends)

# --- views, third angle: top above the front, right to the right of the front ------------------------------
FRONT = View("front", (0, 100, 0), (0, 0, 1), lambda p: (p[0], p[2]), (-75, -8))
TOP = View("top", (0, 0, 100), (0, -1, 0), lambda p: (p[0], -p[1]), (-75, 90))
RIGHT = View("right", (100, 0, 0), (0, 0, 1), lambda p: (p[1], p[2]), (-22, -8))
VIEWS = {v.name: v for v in (FRONT, TOP, RIGHT)}

# --- the named dimensions: (name, view, point a, point b, where the line goes, tag) ------------------------
q = (0.0, 0.0)
DIMS = [
    Dim("overall width", "front", (-W2, 0, R.bottom), (W2, 0, R.bottom), R.bottom - 8),
    Dim("overall height", "front", (-W2, 0, R.bottom), (-W2, 0, Z_TOP), -W2 - 8),
    Dim("bed to screw axis", "front", (W2, 0, R.bottom), (W2, 0, 0), W2 + 8),
    Dim("slot width", "top", (-P.slot / 2, Y_FRONT, 0), (P.slot / 2, Y_FRONT, 0), -Y_FRONT - 7, "A"),
    Dim("arm width", "top", (P.slot / 2, Y_FRONT, 0), (P.half, Y_FRONT, 0), -Y_FRONT - 7, "A"),
    Dim("arm length", "top", (P.half, R.rear, 0), (P.half, Y_ARM_END, 0), P.half + 7, "A"),
    Dim("lip length", "top", (P.half, Y_ARM_END, 0), (P.half, Y_FRONT, 0), P.half + 7, "A"),
    Dim("overall depth", "right", (0, R.face, R.bottom), (0, Y_FRONT, R.bottom), R.bottom - 8),
    Dim("lip height", "right", (0, Y_FRONT, Z_ARM_END), (0, Y_FRONT, Z_TOP), Y_FRONT + 8, "A"),
]
for x in XS:  # keyway positions from the centreline, and the pitch between neighbours (measured on the board)
    if abs(x) > 1e-9:
        DIMS.append(Dim(f"keyway x={x:+.1f}", "top", (0, R.face, 0), (x, R.face, 0), -R.face + 6))
for x0, x1 in zip(XS, XS[1:]):
    DIMS.append(Dim("hole pitch", "top", (x0, R.face, 0), (x1, R.face, 0), -R.face + 13, "M"))


def sheet1() -> Sheet:
    s, dr = Sheet(), draft()
    td = TechnicalDrawing(designed_by="fab / build123d", design_date=DATE, page_size=PageSize.A4,
                          title="HAMMER SADDLE", sub_title="PROTOTYPE",
                          drawing_number="HS-1", sheet_number=1, drawing_scale=1, nominal_text_size=6, line_width=0.3)
    s.add("frame", td)
    for v in VIEWS.values():
        vis, hid = v.project(solid)
        v.check(solid, vis)
        s.add("visible", *vis)
        s.add("hidden", *hid)
    # isometric, visible edges only, from front-right-above, centred at (88, 50)
    vis, _ = solid.project_to_viewport((100, 130, 90), (0, 0, 1), look_at=(0, 0, 0))
    c = Compound(vis).bounding_box().center()
    s.add("visible", *[Pos(88 - c.X, 52 - c.Y, 0) * e for e in vis])
    s.add("text", text("ISOMETRIC (visible edges)", 2.4, (88, 20), "c"))
    # centre lines: screw axis in front and right, the board's centreline and the keyways in front and top
    axis = lambda a, b: Edge.make_line(a, b)  # noqa: E731
    f, t, r = FRONT, TOP, RIGHT
    ex = 5
    s.add("center", axis((*f.paper((-W2 - ex, 0, 0)), 0), (*f.paper((W2 + ex, 0, 0)), 0)))
    s.add("center", axis((*r.paper((0, R.face - ex, 0)), 0), (*r.paper((0, Y_FRONT + ex, 0)), 0)))
    for x in XS:
        s.add("center", axis((*f.paper((x, 0, R.bottom - 3)), 0), (*f.paper((x, 0, 5)), 0)))
        s.add("center", axis((*t.paper((x, R.face - 3, 0)), 0), (*t.paper((x, R.rear + 6, 0)), 0)))
    s.add("center", axis((*t.paper((0, R.face - 4, 0)), 0), (*t.paper((0, Y_FRONT + 4, 0)), 0)))
    s.add("text", text("SCREW AXIS z=0", 2.0, (f.paper((W2 + ex + 1, 0, 0))[0], f.paper((0, 0, 0))[1] + 1.8), "l"))
    # dimensions
    for d in DIMS:
        e, _ = linear(d, VIEWS, dr)
        s.add("dims", *e)
    # the tilt: arm top vs the level, measured at the lip end where the slope is in the open
    vx, vy = r.paper((0, Y_ARM_END, Z_ARM_END))
    level, rad = 42.0, 40.0
    s.add("thin", axis((vx, vy, 0), (vx - level, vy, 0)))
    arc = Edge.make_circle(rad, Plane(origin=(vx, vy, 0)), 180.0, 180.0 + P.tilt)
    s.add("thin", arc)
    s.add("text", text(f"{P.tilt:.1f}\N{DEGREE SIGN}A tilt", 2.4, (vx - rad - 2, vy + 3.2), "c"))
    # view names, in the left margin of each view (the right one over its view)
    s.add("text", text("TOP VIEW", 2.8, (-130, t.paper((0, R.face, 0))[1] - 6), "l"))
    s.add("text", text("FRONT VIEW", 2.8, (-130, f.paper((0, 0, Z_TOP))[1] + 2), "l"))
    s.add("text", text("RIGHT VIEW", 2.8, (r.paper((35, 0, 0))[0], r.paper((0, 0, Z_TOP))[1] + 7), "c"))
    # legend and notes, bottom left
    lines = [
        ("PROTOTYPE - NOT DIMENSIONALLY VALIDATED", 3.4),
        ("LEGEND", 2.6),
        ("A   assumed tool dimension: nobody has measured a hammer", 2.2),
        ("M   measured on the pegboard (hole pitch)", 2.2),
        ("no mark: computed from Saddle and pegblock.RACK, regenerates with the model", 2.2),
        ("dashed: hidden edges     chain: centre lines, screw axis (z=0)", 2.2),
        ("THIRD-ANGLE PROJECTION: top above front, right view to the right of front", 2.2),
        ("0.8 mm edge rounding and 0.4 mm bed chamfer not drawn (rounded=False)", 2.2),
        ("x across board, y out from board (face y=0), z up, screw axis z=0", 2.2),
        ("UNITS mm.  SCALE 1:1 (A4 landscape)", 2.2),
        ("PRINTS upright as it hangs, bed face (z=-22) on the plate, no supports;", 2.2),
        ("arm tops slope up away from the wall, slot has no floor", 2.2),
    ]
    y = -48
    for i, (ln, sz) in enumerate(lines):
        s.add("text", text(ln, sz, (-133, y - i * 3.5)))
    return s


def sheet2() -> Sheet:
    s = Sheet()
    t = View("top", (0, 0, 100), (0, -1, 0), lambda p: (p[0], -p[1]), (0, 62))  # board face y=0 at paper y=62
    vis, _ = t.project(solid)
    s.add("visible", *vis)
    neck, head_w, head_d, handle_d = P.neck, 120.0, 28.0, 30.0  # neck is Saddle's; head and handle are the shared stand-in
    y_head0 = R.rear  # the head slid back against the wall's front face
    ln = lambda a, b: Edge.make_line((*t.paper((a[0], a[1], 0)), 0), (*t.paper((b[0], b[1], 0)), 0))  # noqa: E731
    # assumed neck: two lines the width of the neck, the length of the arms, centred in the slot
    for sx in (-1, 1):
        s.add("note", ln((sx * neck / 2, R.rear), (sx * neck / 2, Y_FRONT + 12)))
    # stand-in head footprint: lies across both arms, against the wall
    hx = head_w / 2
    s.add("note", ln((-hx, y_head0), (hx, y_head0)), ln((-hx, y_head0 + head_d), (hx, y_head0 + head_d)),
          ln((-hx, y_head0), (-hx, y_head0 + head_d)), ln((hx, y_head0), (hx, y_head0 + head_d)))
    # handle stand-in, a circle under the head's middle (dashed)
    cx, cy = t.paper((0, y_head0 + head_d / 2, 0))
    s.add("hidden", Edge.make_circle(handle_d / 2, Plane(origin=(cx, cy, 0))))
    s.add("center", ln((0, R.face - 6), (0, Y_FRONT + 14)))
    for x in XS:
        s.add("center", ln((x, R.face - 5), (x, R.rear + 8)))
    dr = draft(2.4)
    for d in (Dim("neck", "top", (-neck / 2, Y_FRONT + 12, 0), (neck / 2, Y_FRONT + 12, 0), -(Y_FRONT + 12) - 6, "A"),
              Dim("head", "top", (-hx, y_head0 + head_d, 0), (hx, y_head0 + head_d, 0), -(y_head0 + head_d) - 7, "A"),
              Dim("head depth", "top", (hx, y_head0, 0), (hx, y_head0 + head_d, 0), hx + 7, "A")):
        e, _ = linear(d, {"top": t}, dr)
        s.add("dims", *e)
    ny = t.paper((0, Y_FRONT + 9, 0))[1]
    s.add("text", text("neck 34A: 2 mm play each side in the 38A slot", 2.4, (t.paper((neck / 2 + 2, 0, 0))[0], ny), "l"))
    hy = t.paper((0, y_head0, 0))[1]
    s.add("text", text("STAND-IN HEAD (red box) 120 x 28 A", 2.4, (-36, hy + 12), "r"))
    s.add("text", text("across both arms, slid back to the wall", 2.4, (-36, hy + 8.5), "r"))
    s.add("text", text("handle stand-in", 2.4, (-hx + 3, cy + 2), "l"))
    s.add("text", text("dia 30A, dashed", 2.4, (-hx + 3, cy - 2), "l"))
    # scale bar, 50 mm, 5 mm tall, alternate 10 mm blocks filled
    bx, by = -25.0, -62.0
    s.add("visible", Wire.make_polygon([(bx, by), (bx + 50, by), (bx + 50, by + 5), (bx, by + 5)], close=True))
    for i in range(5):
        if i % 2 == 0:
            s.add("dims", Pos(bx + 5 + 10 * i, by + 2.5, 0) * Rectangle(10, 5))
        s.add("visible", Edge.make_line((bx + 10 * (i + 1), by, 0), (bx + 10 * (i + 1), by + 7, 0)))
    for i in range(6):
        s.add("text", text(str(10 * i), 2.4, (bx + 10 * i, by + 9.5), "c"))
    s.add("text", text("mm", 2.4, (bx + 54, by + 2.5), "l"))
    s.add("text", text("SCALE BAR: this must measure 50 mm on the printout. If not, print at 100% / actual size.", 2.6,
                       (0, by - 6), "c"))
    # title strip
    heads = [
        ("HAMMER SADDLE: 1:1 TEMPLATE, sheet 2 of 2   PROTOTYPE - NOT DIMENSIONALLY VALIDATED", 3.2, 88),
        ("Top view as hung: board at the top, open front at the bottom (the board face is 15.7 above the saddle's back).", 2.4, 80),
        ("Black: saddle. Red: assumed neck lines and assumed stand-in head. Dashed: handle. Units mm. Date 2026-11-29.", 2.4, 76),
        ("Print flat on paper at 100%, check the bar, lay the hammer on it. It does not say the hammer fits.", 2.4, 72),
    ]
    for h, sz, y in heads:
        s.add("text", text(h, sz, (-140, y), "l"))
    return s


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    sheet1().write(OUT / "hammer-saddle-sheet1")
    sheet2().write(OUT / "hammer-saddle-sheet2")
    print("wrote", sorted(p.name for p in OUT.iterdir()))
