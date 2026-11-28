"""The solver against beam theory, on bars simple enough to have a textbook answer."""

import numpy as np
import pytest

import fea
from fea import Case, Rest, Study, draw, solve
from studies import cantilever
from studies.materials import PETG

BAR = cantilever.Bar()
STIFFNESS = PETG.modulus * BAR.width * BAR.depth**3 / 12  # E I


@pytest.fixture(scope="module")
def tip_load():
    study = cantilever.STUDY
    return solve("cantilever", study, study.cases[0])


def test_free_end_drops_as_far_as_beam_theory_says(tip_load):
    theory = BAR.force * BAR.length**3 / (3 * STIFFNESS)
    assert tip_load.travel[0] == pytest.approx(theory, rel=0.02)


def test_the_iterative_solver_used_on_large_meshes_gives_the_same_answer(tip_load, monkeypatch):
    monkeypatch.setattr(fea, "DIRECT_UP_TO", 0)
    study = cantilever.STUDY
    iterative = solve("cantilever", study, study.cases[0])
    assert iterative.travel[0] == pytest.approx(tip_load.travel[0], rel=1e-5)


def test_supports_push_back_exactly_what_was_applied(tip_load):
    assert tip_load.reaction == pytest.approx([0, 0, BAR.force], abs=1e-6)
    assert tip_load.area == pytest.approx(BAR.width * BAR.depth)


def test_tension_along_the_top_matches_beam_theory_away_from_the_hold(tip_load):
    i = tip_load.near((BAR.length / 2, 0, BAR.depth / 2))
    x = tip_load.points[i, 0]
    theory = 6 * BAR.force * (BAR.length - x) / (BAR.width * BAR.depth**2)
    assert tip_load.tension[i] == pytest.approx(theory, rel=0.03)


def test_peak_is_at_the_held_end_on_the_stretched_side(tip_load):
    _, at = tip_load.peak
    assert at[0] < 1 and at[2] > 0


def test_a_propped_end_carries_three_eighths_of_an_even_load():
    weight = 16.0
    case = Case(
        name="even load, far end propped",
        force=(0.0, 0.0, -weight),
        on=lambda x: x[2] > BAR.depth / 2 - 1e-6,
        held=lambda x: x[0] < 1e-6,
        rests=(Rest(lambda x: x[0] > BAR.length - 1e-6, axis=2, push=+1),),
    )
    study = Study(part=cantilever.make, material=PETG, size=2.0, cases=(case,))
    result = solve("propped", study, case)
    carried, pulling = result.rests[0]
    assert carried == pytest.approx(3 * weight / 8, rel=0.05)
    assert pulling < 0.05 * carried
    assert result.reaction[2] == pytest.approx(weight, abs=1e-6)


def test_sheet_is_coloured_and_named_for_the_case(tip_load, tmp_path):
    from PIL import Image

    path = draw(tip_load, tmp_path)
    assert path.name == "cantilever-tip-load.png"
    pixels = np.asarray(Image.open(path)).astype(int)
    blue = (pixels[..., 2] - pixels[..., 0] > 60).mean()
    assert blue > 0.03
