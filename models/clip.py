"""Straight snap-in clip for one round cable.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. The defaults assume a nominal 6.0 mm cable. Nobody has
fitted a printed one to the real cable yet, so treat every number here as a starting guess.

Mounting: adhesive only, foam mounting tape or hot glue on the flat back, stuck to the wall just
above the baseboard. The back is as wide as the ring so it stays hidden behind the cable, and
gets its area from length along the cable. The cable axis sits one ring radius off the wall.

Coordinates (millimetres):
    y = 0   back face, the flat that is stuck to the wall
    +y      away from the wall; the cable snaps in from this side
    z       along the cable; also the print direction

Print orientation: as modelled, the C profile flat on the bed. Layers then run around the snap
arms, so the arms bend within a layer rather than peeling layers apart.
"""

from dataclasses import dataclass
from math import sqrt

from build123d import (
    Box,
    BuildSketch,
    Circle,
    Locations,
    Mode,
    Part,
    Pos,
    Rectangle,
    extrude,
    fillet,
)

MARK_W, MARK_DEPTH, MARK_LEN, MARK_PITCH = 1.2, 0.8, 1.5, 2.4


@dataclass(frozen=True)
class ClipParams:
    cable_d: float = 6.0  # cable outer diameter, as measured
    clearance: float = 0.2  # radial gap between cable and bore
    wall: float = 1.2  # snap arm thickness; three 0.4 mm perimeters
    opening: float = 4.6  # mouth width the cable is pushed through
    length: float = 12.0  # extent along the cable; adhesive area grows this way, out of sight
    base_w: float | None = None  # flat back width; None = ring width, the most the cable hides
    base_t: float = 1.2  # thickness of the flat back
    lip_r: float = 0.4  # rounding on the mouth, a lead-in for the cable
    marks: int = 0  # notches in the back at the top end, to tell sizes apart after printing

    def __post_init__(self) -> None:
        if not 0 < self.opening < self.cable_d:
            raise ValueError("opening must be narrower than the cable or nothing holds it in")
        if self.wall < 0.8:
            raise ValueError("wall under 0.8 mm is less than two 0.4 mm perimeters")
        if self.lip_r >= self.wall / 2:
            raise ValueError("lip_r must be under half the wall or the lip rounds away to nothing")
        if self.marks and (self.marks - 1) * MARK_PITCH + MARK_W > self.back_w - 1:
            raise ValueError("too many marks to fit across the back")

    @property
    def bore_r(self) -> float:
        return self.cable_d / 2 + self.clearance

    @property
    def outer_r(self) -> float:
        return self.bore_r + self.wall

    @property
    def back_w(self) -> float:
        """Width of the flat back. With length, this is the footprint for tape or glue."""
        return 2 * self.outer_r if self.base_w is None else self.base_w

    @property
    def centre_y(self) -> float:
        """Height of the cable axis above the back face."""
        return self.outer_r


def make(p: ClipParams = ClipParams()) -> Part:
    cy = p.centre_y
    with BuildSketch() as profile:
        with Locations((0, cy)):
            Circle(p.outer_r)
        with Locations((0, p.base_t / 2)):
            Rectangle(p.back_w, p.base_t)
        with Locations((0, cy)):
            Circle(p.bore_r, mode=Mode.SUBTRACT)
        # Mouth: a slot from the cable axis out through the front of the ring.
        with Locations((0, cy + p.outer_r)):
            Rectangle(p.opening, 2 * p.outer_r, mode=Mode.SUBTRACT)
        # The four corners the slot leaves on the ring. The bore corners are the lowest of them.
        bore_corner_y = cy + sqrt(p.bore_r**2 - (p.opening / 2) ** 2)
        lips = [v for v in profile.vertices() if v.Y > bore_corner_y - 1e-6]
        fillet(lips, p.lip_r)
    part = extrude(profile.sketch, p.length)
    # Size marks: hidden by the tape once installed, readable while the clips are loose.
    for i in range(p.marks):
        x = (i - (p.marks - 1) / 2) * MARK_PITCH
        part -= Pos(x, 0, p.length) * Box(MARK_W, 2 * MARK_DEPTH, 2 * MARK_LEN)
    return part
