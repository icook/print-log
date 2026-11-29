import pytest
from build123d import Box, Cylinder, Pos

from geometry import TOL, overhangs, overlap, seats
from models import brush_comb as bc
from models.pegblock import RACK
from models.screwdriver_comb import SIDE, _y_front, _y_hole, keyhole_xs

TALL = 60.0
# name -> (preset, peg count, make, shaft stand-in, end stand-in, bristle head across, volume band in mm3)
CASES = {
    "brush": (bc.BRUSH, bc.BRUSH_PEGS, bc.make, 12.0, 32.0, 60.0, (110e3, 140e3)),
    "pipe": (bc.PIPE, bc.PIPE_PEGS, bc.make_pipe, 3.0, 16.0, 25.0, (62e3, 84e3)),
}


def vertical(d, x, y, z0=-40.0, z1=20.0):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)


@pytest.fixture(scope="module", params=list(CASES))
def case(request):
    p, pegs, make, shaft, end, head, band = CASES[request.param]
    return dict(p=p, pegs=pegs, part=make(), make=make, shaft=shaft, end=end, head=head, band=band,
                yh=_y_hole(p, RACK), yf=_y_front(p, RACK), xs=keyhole_xs(p))


def test_one_valid_solid_with_the_expected_box_and_volume(case):
    part, p = case["part"], case["p"]
    assert len(part.solids()) == 1 and part.is_valid
    b = part.bounding_box()
    half = p.width / 2 + SIDE
    assert (b.min.X, b.max.X) == pytest.approx((-half, half), abs=TOL)
    assert (b.min.Y, b.max.Y) == pytest.approx((RACK.face, case["yf"]), abs=TOL)
    assert (b.min.Z, b.max.Z) == pytest.approx((RACK.bottom, RACK.shelf), abs=TOL)
    assert case["band"][0] < part.volume < case["band"][1]


def test_seats_on_the_posts_with_every_pad_under_the_shelf(case):
    from models.pegblock import holes
    assert seats(case["part"], case["pegs"], RACK)
    assert holes(case["pegs"], RACK)[-1] + RACK.boss / 2 <= case["p"].width / 2


def test_prints_over_no_air(case):
    assert overhangs(case["make"](rounded=False), RACK) == []


def test_a_shaft_slides_in_along_the_channel_and_hangs_through_the_hole(case):
    yh, yf, p = case["yh"], case["yf"], case["p"]
    for x in case["xs"]:
        path = Pos(x, (yh + yf + 10) / 2, -15) * Box(case["shaft"], yf + 10 - yh, TALL)
        ends = vertical(case["shaft"], x, yh) + vertical(case["shaft"], x, yf + 10)
        assert overlap(case["part"], path + ends) < TOL


def test_the_handle_end_cannot_go_down_and_a_wider_channel_cannot_be_entered(case):
    part, p, yh, yf = case["part"], case["p"], case["yh"], case["yf"]
    for x in case["xs"]:
        assert overlap(part, vertical(case["end"], x, yh, z0=RACK.shelf, z1=20)) < TOL  # rests on the shelf's top
        assert overlap(part, vertical(case["end"], x, yh, z0=-15.0, z1=20)) > 1.0
        assert overlap(part, vertical(p.channel + 2, x, (yh + yf) / 2 + 2)) > 1.0


def test_a_bristle_head_hangs_clear_of_the_holder_and_the_wall(case):
    part, yh, head = case["part"], case["yh"], case["head"]
    for x in case["xs"]:
        below = vertical(head, x, yh, z0=RACK.bottom - 100, z1=RACK.bottom)
        assert overlap(part, below) < TOL
        assert yh - head / 2 >= RACK.rear  # its back is clear of the wall's front
    xs = case["xs"]
    assert all(b - a >= head for a, b in zip(xs, xs[1:]))  # neighbours' heads do not touch


@pytest.mark.parametrize("name", ["BRUSH", "PIPE"])
def test_presets_hold_the_stated_sizes(name):
    p = getattr(bc, name)
    assert p.channel > p.shaft and p.handle > p.rim and p.keyholes == (3 if name == "BRUSH" else 6)
