import pytest
from build123d import Pos

from geometry import TOL, overhangs, overlap, seats
from models.clamp_bar import DEFAULT as P
from models.clamp_bar import ClampBar, make, printed
from models.pegblock import RACK, holes
from models.plier_rack import _block

R = RACK
STOP_Y = R.rear + P.room  # the stop's inner face


@pytest.fixture(scope="module")
def part():
    return make()


def jaw(i: int):
    """A stand-in for the i-th clamp's fixed jaw: a box 15 mm along the rail, straddling it, standing on its top."""
    y = R.rear + i * P.jaw
    return _block(-20, 20, y, y + P.jaw, R.shelf, R.shelf + 30)


def test_one_valid_solid_of_the_stated_size(part):
    assert len(part.solids()) == 1 and part.is_valid
    box = part.bounding_box()
    assert (box.min.Y, box.max.Y) == pytest.approx((R.face, R.rear + P.rail_len), abs=TOL)  # 15.7 to 130.7
    assert (box.min.Z, box.max.Z) == pytest.approx((R.bottom, R.shelf + P.stop_h), abs=TOL)  # -22 to 0
    assert box.max.X == pytest.approx(holes(2, R)[1] + R.boss / 2, abs=0.05)  # the wall's end, 19.7
    assert box.min.X == pytest.approx(-box.max.X, abs=TOL)
    assert 20e3 < part.volume < 26e3  # about 23.7 cm3


def test_seats_on_the_posts_and_prints_on_the_bed(part):
    assert seats(part, 2, R)
    assert printed().bounding_box().min.Z == pytest.approx(0, abs=TOL)


def test_prints_over_no_air():
    assert overhangs(make(rounded=False), R) == []


def test_six_jaws_fit_between_the_wall_and_the_stop(part):
    for i in range(6):
        assert overlap(part, jaw(i)) < TOL
    assert jaw(5).bounding_box().max.Y <= STOP_Y + TOL


def test_a_seventh_does_not(part):
    assert overlap(part, jaw(6)) > 1.0  # it runs into the stop
    assert overlap(make(rounded=False), jaw(6)) > 1.0


def test_the_stop_stands_stop_h_above_the_rails_top(part):
    stop = part & _block(-10, 10, STOP_Y, STOP_Y + P.stop_len, -30, 50)
    assert stop.bounding_box().max.Z == pytest.approx(R.shelf + P.stop_h, abs=TOL)
    # its inner face is upright: a slab hugging it holds the stop's whole height
    slab = part & _block(-3, 3, STOP_Y + 0.2, STOP_Y + 0.4, R.shelf + 0.5, 50)
    assert slab.volume == pytest.approx(0.2 * 6 * (P.stop_h - 0.5), rel=0.05)


def test_the_rails_top_is_level_from_the_wall_to_the_stop(part):
    tops = []
    for y in (R.rear + 3, (R.rear + STOP_Y) / 2, STOP_Y - 3):
        cut = part & _block(-1, 1, y, y + 1, -30, 50)
        tops.append(cut.bounding_box().max.Z)
    assert tops == pytest.approx([R.shelf] * 3, abs=TOL)


def test_the_top_long_edges_are_rounded_and_the_sharp_build_is_not():
    corner = _block(P.rail_w / 2 - 0.3, P.rail_w / 2, 60, 70, R.shelf - 0.3, R.shelf)  # the sharp corner's volume
    assert overlap(make(rounded=False), corner) == pytest.approx(corner.volume, abs=TOL)
    assert overlap(make(), corner) < 0.5 * corner.volume


def test_gussets_reach_the_walls_ends_and_stay_under_the_jaws(part):
    x_end = holes(2, R)[1] + R.boss / 2
    for sign in (1, -1):  # one on each side
        near = part & _block(*sorted((sign * (x_end - 1), sign * (x_end - 3))), R.rear, R.rear + 3, R.bottom, R.shelf)
        assert near.volume > 5.0  # the gusset is at the wall's end
        far = part & _block(*sorted((sign * (P.rail_w / 2 + 2), sign * x_end)), R.rear + P.gusset_len + 1, R.rear + 40, R.bottom, R.shelf)
        assert far.volume < TOL  # beyond its reach along the rail there is nothing beside the rail
    assert overlap(part, Pos(0, 0, 0) * _block(-30, 30, R.rear, R.rear + P.room, R.shelf + 0.01, R.shelf + 20)) < TOL


@pytest.mark.parametrize("bad", [dict(jaws=7), dict(rail_w=4), dict(top_r=6), dict(gusset_len=200), dict(pegs=0)])
def test_nonsense_parameters_are_refused(bad):
    with pytest.raises(ValueError):
        ClampBar(**bad)
