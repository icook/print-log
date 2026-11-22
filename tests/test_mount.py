from dataclasses import replace

import pytest
from build123d import Box, Plane, Pos, Rot, extrude

from geometry import TOL, overlap
from models.mount import MOUNT as M
from models.mount import key, key_profile, socket


def in_sockets(shape):
    """Put a key, modelled flat, where it sits in use: pushed in along z, its width along x.

    The guide's socket is the one going into +z and the adornment's the one going into -z.
    """
    middle = (M.guide_depth - M.figure_depth) / 2
    return Plane(origin=(0, -M.key_t / 2, middle), x_dir=(0, 0, 1), z_dir=(0, 1, 0)) * shape


def joined():
    """A guide and an adornment face to face, as one lump with both sockets cut."""
    return Box(20, 20, 20) - socket(M.guide_depth) - Rot(180, 0, 0) * socket(M.figure_depth)


def test_key_is_one_valid_solid_of_the_stated_size():
    part = key()
    assert len(part.solids()) == 1
    assert part.is_valid
    box = part.bounding_box()
    assert box.size.X == pytest.approx(M.key_len, abs=TOL)
    assert box.size.Y == pytest.approx(M.key_w + 2 * (M.fit + M.crush), abs=TOL)
    assert (box.min.Z, box.max.Z) == pytest.approx((0, M.key_t), abs=TOL)


def test_key_without_its_ribs_slips_into_both_sockets():
    plain = extrude(key_profile(ribs=False), M.key_t)
    assert overlap(joined(), in_sockets(plain)) == pytest.approx(0, abs=TOL)


def test_ribs_press_into_each_socket_by_the_crush_and_no_more():
    lump, ribbed = joined(), in_sockets(key())
    guide_half = Pos(0, 0, 10) * Box(20, 20, 20)
    in_guide = overlap(lump & guide_half, ribbed)
    in_figure = overlap(lump, ribbed) - in_guide
    assert 0.005 < in_guide < 0.1
    assert 0.005 < in_figure < 0.1
    # Across the width the key is wider than the socket by twice the crush, and nowhere else.
    assert ribbed.bounding_box().size.X == pytest.approx(M.slot_l + 2 * M.crush, abs=TOL)
    assert M.key_t < M.slot_w


def test_key_is_shorter_than_the_two_sockets_so_the_faces_meet():
    assert M.key_len == pytest.approx(M.guide_depth + M.figure_depth - M.end_gap)
    box = in_sockets(key()).bounding_box()
    assert box.max.Z < M.guide_depth and box.min.Z > -M.figure_depth


def test_socket_mouth_is_chamfered_wider_than_the_slot():
    cut = socket(M.guide_depth)
    box = cut.bounding_box()
    assert (box.size.X, box.size.Y) == pytest.approx((M.slot_l + 2 * M.lead, M.slot_w + 2 * M.lead), abs=TOL)
    assert (box.min.Z, box.max.Z) == pytest.approx((0, M.guide_depth), abs=TOL)
    assert cut.volume > M.slot_l * M.slot_w * M.guide_depth


@pytest.mark.parametrize(
    "bad",
    [
        {"crush": 0.3},  # will not press in
        {"crush": 0.0},  # does not grip
        {"guide_depth": 1.0, "figure_depth": 1.0},  # no room for a rib in each half
    ],
)
def test_rejects_parameters_that_cannot_work(bad):
    with pytest.raises(ValueError):
        replace(M, **bad)
