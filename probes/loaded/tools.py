"""Tool stand-ins for the loaded-holder probe. ALL DIMENSIONS AND MASSES ASSUMED: nobody has measured a tool.

Local frame of every tool: x along the head (across the board), y front-to-back of the head (centred
on the handle), z up with z = 0 the SEAT PLANE: the flat underside of a hammer head, or the line where
a mallet's round head is tangent to that plane. The handle hangs down from there (-z). The head's
back face is at y = -depth/2.
"""

from dataclasses import dataclass

from build123d import (
    Align, BuildPart, BuildSketch, Box, Cone, Cylinder, Ellipse, Locations, Part, Plane, Pos, Rectangle, Rot, Sphere, loft,
)


@dataclass(frozen=True)
class Tool:
    name: str
    head: Part
    handle: Part
    head_kg: float  # assumed
    handle_kg: float  # assumed
    depth: float  # head's y extent (assumed)
    neck_w: float  # handle's x width where it leaves the head (assumed)
    kind: str  # "flat" (seats on its underside plane) or "round" (a cylinder across the arms)
    head_r: float | None = None

    @property
    def solids(self) -> Part:
        return self.head + self.handle

    @property
    def kg(self) -> float:
        return self.head_kg + self.handle_kg

    def com(self) -> tuple[float, float, float]:
        """Centre of mass in the local frame, from the assumed masses and each solid's own centroid (computed)."""
        h, k = self.head.center(), self.handle_body().center()
        w = self.head_kg + self.handle_kg
        return tuple((self.head_kg * a + self.handle_kg * b) / w for a, b in zip(h, k))  # type: ignore[return-value]

    def handle_body(self) -> Part:
        """The handle without the 8 mm stub inside the head, for its centroid and visible length."""
        return self.handle & Pos(0, 0, -400) * Box(200, 200, 400, align=(Align.CENTER, Align.CENTER, Align.MIN))


def _handle(w_top: float, t_top: float, w_mid: float, t_mid: float, w_end: float, t_end: float, length: float) -> Part:
    """An oval handle from z = +8 (inside the head) to z = -length: wide at the neck, slimmer in the grip, a little fuller at the butt."""
    with BuildPart() as p:
        for z, w, t in ((8, w_top, t_top), (0, w_top, t_top), (-length / 2, w_mid, t_mid), (-length, w_end, t_end)):
            with BuildSketch(Plane.XY.offset(z)):
                Ellipse(w / 2, t / 2)
        loft()
    return p.part


def claw_hammer() -> Tool:
    """16 oz claw hammer, still bounded by the brief's head box 120 x 28 x 28 and a 30 mm neck, masses 0.454 + 0.25 kg."""
    D = H = 28.0
    with BuildPart() as p:
        p.part = Pos(0, 0, H / 2) * Box(60, D, H)  # eye block, x -30..30: flat underside under both arms
        p.part += Pos(45, 0, H / 2) * Rot(0, 90, 0) * Cylinder(H / 2, 30)  # striking end, x 30..60, a round bar
        with BuildPart() as claw:  # claw end, x -30..-60: tapers to 6 x 12 at the tip, underside kept flat
            with BuildSketch(Plane.YZ.offset(-30)):
                with Locations((0, H / 2)):
                    Rectangle(D, H)
            with BuildSketch(Plane.YZ.offset(-60)):
                with Locations((0, 6)):
                    Rectangle(6, 12)
            loft()
        p.part += claw.part
    head = p.part
    return Tool("claw hammer", head, _handle(30, 24, 26, 22, 32, 26, 300), 0.454, 0.25, D, 30.0, "flat")


def ball_peen() -> Tool:
    """A smaller hammer: head 100 x 24 x 24, handle 26 wide at the neck, 280 long. Masses 0.25 + 0.15 kg (assumed)."""
    D = H = 24.0
    with BuildPart() as p:
        p.part = Pos(0, 0, H / 2) * Box(64, D, H)  # x -32..32
        p.part += Pos(41, 0, H / 2) * Rot(0, 90, 0) * Cylinder(H / 2, 18)  # face end, x 32..50
        p.part += Pos(-41, 0, H / 2) * Rot(0, -90, 0) * Cone(12, 6, 18)  # peen end, x -32..-50, rounded below
        p.part += Pos(-44, 0, H / 2) * Sphere(6)
    head = p.part
    return Tool("ball-peen hammer", head, _handle(26, 20, 24, 19, 28, 22, 280), 0.25, 0.15, D, 26.0, "flat")


def rubber_mallet() -> Tool:
    """Cylindrical rubber head 60 across x 90 long (axis along x), handle 34 wide at the neck, 300 long. 0.40 + 0.20 kg (assumed)."""
    R = 30.0
    head = Pos(0, 0, R) * Rot(0, 90, 0) * Cylinder(R, 90)
    return Tool("rubber mallet", head, _handle(34, 28, 30, 26, 36, 30, 300), 0.40, 0.20, 2 * R, 34.0, "round", R)


TOOLS = {"claw": claw_hammer, "ballpeen": ball_peen, "mallet": rubber_mallet}

if __name__ == "__main__":
    for k, f in TOOLS.items():
        t = f()
        bb = t.head.bounding_box()
        hb = t.handle.bounding_box()
        print(k, f"head {bb.size.X:.1f}x{bb.size.Y:.1f}x{bb.size.Z:.1f} z {bb.min.Z:.2f}..{bb.max.Z:.2f};",
              f"handle x {hb.size.X:.1f} y {hb.size.Y:.1f} z {hb.min.Z:.1f}..{hb.max.Z:.1f};",
              f"vol head {t.head.volume:.0f} handle {t.handle.volume:.0f}; valid {t.head.is_valid} {t.handle.is_valid};",
              "com", tuple(round(v, 1) for v in t.com()))
