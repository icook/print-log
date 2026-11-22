"""Demo plate for issue #65: three sizes of the minimal clip and one bird clip, in a row.

One file to open in the slicer, already laid out in print orientation. Left to right: clips for a
5.6, 6.0 and 6.4 mm cable carrying one, two and three notches in the back, then the bird clip
(6.0 mm, no notches). In the slicer it arrives as one object; split it to objects to drop a part.
"""

from build123d import Compound, Part, Pos

from . import bird_clip, clip
from .clip import ClipParams

SIZES = (5.6, 6.0, 6.4)  # cable diameters to try until the caliper reading is in
SQUEEZE = 1.4  # how much narrower the mouth is than the cable
GAP = 8.0  # between neighbours on the plate


def parts() -> list[Part]:
    ladder = [
        clip.make(ClipParams(cable_d=d, opening=d - SQUEEZE, marks=i))
        for i, d in enumerate(SIZES, start=1)
    ]
    return ladder + [bird_clip.make()]


def make() -> Compound:
    placed, cursor = [], 0.0
    for part in parts():
        box = part.bounding_box()
        placed.append(Pos(cursor - box.min.X, 0, 0) * part)
        cursor += box.size.X + GAP
    return Compound(children=placed)
