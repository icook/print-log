"""A plain bar held at one end with a weight on the other: the check that the pipeline is right.

This is not a part to print. A bar this simple has a textbook answer, so it shows whether the
mesher, the solver and the plot agree with it before they are trusted on a hook.

The bar is 60 x 8 x 6 mm, about the arm of the hook printed for the FastTrack rail, with 10 N (a
1 kg tool) pushing down on the free end. Beam theory gives:

    drop at the free end   F L^3 / (3 E I)          = 2.5 mm, with I = width x depth^3 / 12
    tension along the top  6 F (L - x) / (w d^2)    = 12.5 MPa at the held end, 0 at the free end

The solver matches both along the bar. At the held end it reports more than 12.5 MPa, and more
again with smaller elements: the bar is held perfectly rigidly there, which no real support does,
and the corner of a perfectly rigid hold has no finite answer. `--halve` shows it climbing.
"""

from dataclasses import dataclass, replace

from build123d import Align, Box

from fea import Case, Study

from .materials import PETG


@dataclass(frozen=True)
class Bar:
    length: float = 60.0
    width: float = 8.0
    depth: float = 6.0
    force: float = 10.0  # N, down on the free end


def make(bar: Bar = Bar()):
    """Along +X from the held end at x = 0, centred on Y and Z."""
    return Box(bar.length, bar.width, bar.depth, align=(Align.MIN, Align.CENTER, Align.CENTER))


def study(bar: Bar = Bar(), **changes) -> Study:
    bar = replace(bar, **changes)
    tip = Case(
        name="tip load",
        force=(0.0, 0.0, -bar.force),
        on=lambda x: x[0] > bar.length - 1e-6,
        held=lambda x: x[0] < 1e-6,
    )
    return Study(part=lambda: make(bar), material=PETG, size=2.0, cases=(tip,))


STUDY = study()
