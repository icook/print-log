"""Bird on a wire: the straight clip with a small bird silhouette perched above the cable.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED, and not yet judged on the wall. White on a white wall,
the bird reads only by the shadow its relief casts.

The bird is a flat slab against the wall, standing up from the clip's back. The cable runs in
front of its feet, so it looks perched. Installed, +x is up and the bird faces along +z.

Print orientation: same as the clip, C profile flat on the bed, which stands the bird on its tail.
The outline is drawn so that this needs no supports: going up the print (+z) its upper edge never
rises faster than 45 degrees, and its lower edge only ever retreats. The eye is a 1.3 mm
horizontal hole, small enough to bridge.
"""

from dataclasses import dataclass, field

from build123d import BuildSketch, Circle, Locations, Mode, Part, Plane, Polygon, extrude

from . import clip
from .clip import ClipParams

# (u, v): u along the cable from the tail tip, v up from the slab's lower edge. Millimetres at
# scale 1. Upper edge tail to beak, then lower edge back to the tail.
OUTLINE = [
    (0.0, 2.6),  # tail tip, upper corner; the tail's end sits flat on the bed
    (3.0, 3.6),
    (6.0, 5.4),
    (9.0, 7.0),  # back
    (11.5, 8.0),  # nape
    (13.5, 9.8),
    (15.5, 10.6),  # crown
    (17.5, 10.2),
    (19.0, 9.0),  # forehead, top of the beak
    (22.0, 7.6),  # beak tip
    (19.2, 7.2),  # under the beak
    (18.5, 5.5),  # throat
    (17.5, 3.0),  # breast
    (15.5, 0.8),
    (14.0, 0.0),  # feet, hidden behind the cable
    (0.0, 0.0),
]
EYE = (16.6, 8.9)


@dataclass(frozen=True)
class BirdParams:
    clip: ClipParams = field(default_factory=ClipParams)
    relief: float = 2.4  # how far the bird stands off the wall; this is what casts the shadow
    scale: float = 1.0  # size of the bird; 1.0 is 22 mm long and about 10 mm tall
    eye_d: float = 1.3  # 0 for no eye

    @property
    def foot_x(self) -> float:
        """Where the slab starts, just inside the top of the ring and clear of the bore."""
        return self.clip.outer_r - self.clip.wall / 2


def make(p: BirdParams = BirdParams()) -> Part:
    x0, s = p.foot_x, p.scale
    # Plane.XZ: sketch x is model x, sketch y is model z, and its normal points along -y.
    with BuildSketch(Plane.XZ) as silhouette:
        Polygon(*[(x0 + v * s, u * s) for u, v in OUTLINE], align=None)
        if p.eye_d:
            with Locations((x0 + EYE[1] * s, EYE[0] * s)):
                Circle(p.eye_d / 2, mode=Mode.SUBTRACT)
    bird = extrude(silhouette.sketch, -p.relief)
    return clip.make(p.clip) + bird
