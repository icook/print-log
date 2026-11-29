import pytest
from build123d import Pos

from geometry import TOL, overhangs, overlap, seats
from models.caliper_cradle import CALIPER, PEGS, Caliper, make, make_bumper, printed, printed_bumper, slope_z
from models.pegblock import RACK

P, R = CALIPER, RACK
Y0 = P.stand_off  # the beam's back, and the bumper's face


def box(x0, x1, y0, y1, z0, z1):
    from models.plier_rack import _block
    return _block(x0, x1, y0, y1, z0, z1)


def rest_z():
    """Where a flat jaw underside sits: on the highest point of the slope under it, its front edge."""
    return slope_z(P, Y0 + P.jaw_t, R)


def jaws(dz=0.0):
    """Stand-in boxes for the two jaws as they hang: (outside, inside), beam centre at -shift."""
    c, z = P.beam_x, rest_z() + dz
    out = box(c + P.beam_w / 2, c + P.beam_w / 2 + P.outside, Y0, Y0 + P.jaw_t, z, z + P.jaw_h)
    ins = box(c - P.beam_w / 2 - P.inside, c - P.beam_w / 2, Y0, Y0 + P.jaw_t, z, z + P.jaw_h)
    return out, ins


@pytest.fixture(scope="module")
def cradle():
    return make()


@pytest.fixture(scope="module")
def bumper():
    return make_bumper()


def test_cradle_is_one_valid_solid_with_its_bounding_box(cradle):
    assert len(cradle.solids()) == 1 and cradle.is_valid
    b = cradle.bounding_box()
    assert (b.min.X, b.max.X, b.min.Y, b.max.Y, b.min.Z, b.max.Z) == pytest.approx(
        (-32.4, 32.4, R.face, R.rear + P.prong_l, R.bottom, R.shelf), abs=0.05)  # tips top out at the shelf


def test_cradle_seats_on_three_holes(cradle):
    assert seats(cradle, PEGS, R)
    assert printed().bounding_box().min.Z == pytest.approx(0, abs=TOL)


def test_cradle_prints_over_no_air():
    assert overhangs(make(rounded=False), R) == []


def test_housing_and_beam_hang_through_the_gap_touching_nothing(cradle):
    c, top = P.beam_x, rest_z()
    housing = box(c - P.housing_w / 2, c + P.housing_w / 2, Y0, Y0 + P.housing_t, top - 80, top - 1)
    beam = box(c - P.beam_w / 2, c + P.beam_w / 2, Y0, Y0 + P.beam_t, top - P.length, top)
    assert overlap(cradle, housing) < TOL and overlap(cradle, beam) < TOL
    assert P.clear_in == pytest.approx(0.75) and P.clear_out == pytest.approx(3.25)
    assert overlap(cradle, Pos(-(P.clear_in + 0.1), 0, 0) * housing) > 1  # but 0.85 mm toward the inside prong fouls it


def test_each_jaw_rests_on_its_prong_without_going_into_it(cradle):
    for jaw in jaws():
        assert overlap(cradle, jaw) < TOL
        assert overlap(cradle, Pos(0, 0, -0.1) * jaw) > TOL  # it touches, or is within 0.1 mm above


def test_jaws_are_behind_the_tips(cradle):
    tip_y = R.rear + P.prong_l - P.tip_l
    for jaw in jaws():
        assert jaw.bounding_box().max.Y < tip_y
        assert overlap(cradle, Pos(0, tip_y - Y0 - P.jaw_t + 0.5, 0) * jaw) > TOL  # slid forward 0.5 mm onto a tip: stopped
        assert overlap(cradle, Pos(0, 0, 0) * jaw) < TOL


def test_inside_jaw_bearing_is_what_the_docstring_states(cradle):
    assert P.inside_bearing == pytest.approx(3.25)
    ins = jaws()[1]
    prong = box(-P.gap / 2 - P.prong_w, -P.gap / 2, R.rear, R.rear + P.prong_l, R.bottom, rest_z())  # flat top at the jaw
    lowered = Pos(0, 0, -0.5) * ins  # sunk 0.5 mm into the prong: the shared width is the bearing
    shared = overlap(prong, lowered)
    assert shared / (P.jaw_t * 0.5) == pytest.approx(P.inside_bearing, abs=0.05)
    out = jaws()[0]
    assert overlap(box(P.gap / 2, P.gap / 2 + P.prong_w, R.rear, R.rear + P.prong_l, R.bottom, rest_z()), Pos(0, 0, -0.5) * out) / (P.jaw_t * 0.5) == pytest.approx(P.prong_w, abs=0.05)


def test_bumper_is_one_valid_solid_at_the_shared_stand_off_and_seats(bumper):
    assert len(bumper.solids()) == 1 and bumper.is_valid
    b = bumper.bounding_box()
    assert b.max.Y == pytest.approx(P.stand_off, abs=TOL) and b.min.Y == pytest.approx(R.face, abs=TOL)
    assert b.min.Z == pytest.approx(R.bottom, abs=TOL)
    assert seats(bumper, 1, R)
    beam = box(P.beam_x - P.beam_w / 2, P.beam_x + P.beam_w / 2, Y0, Y0 + P.beam_t, -30, -5)
    assert overlap(bumper, beam) < TOL and overlap(bumper, Pos(0, -0.05, 0) * beam) > TOL
    assert printed_bumper().bounding_box().min.Z == pytest.approx(0, abs=TOL)


def test_bumper_prints_over_no_air():
    assert overhangs(make_bumper(rounded=False), R) == []


def test_parameters_that_cannot_work_are_refused():
    with pytest.raises(ValueError):
        Caliper(shift=0.0)  # centred: the inside jaw bears only 2 mm
    with pytest.raises(ValueError):
        Caliper(shift=3.0)  # the housing would touch a prong
    with pytest.raises(ValueError):
        make(Caliper(stand_off=21.0))  # no pad in front of the wall
