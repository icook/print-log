from math import pi

import pytest
from build123d import Pos, Vector

from geometry import TOL, overlap
from models.relief import cable, dome
from models.snail import SHELL, SnailParams, _shell, make

P = SnailParams()


def test_one_valid_solid():
    part = make()
    assert len(part.solids()) == 1
    assert part.is_valid


def test_size_and_flat_back():
    part = make()
    box = part.bounding_box()
    assert (box.min.X, box.min.Y, box.min.Z) == pytest.approx((-13.0, 0, 0), abs=TOL)
    assert box.max.Z == pytest.approx(P.shell_h, abs=TOL), "the shell stands proudest"
    assert 27 < box.size.X < 30
    assert 15 < box.size.Y < 17
    back = sum(f.area for f in part.faces() if abs(f.center().Z) < TOL)
    assert back > 200, "under 2 square centimetres of back is not much to tape"


def test_rests_on_the_cable_without_entering_it():
    part = make()
    r = P.seat.cable_d / 2
    assert overlap(part, cable(P.seat, r)) == pytest.approx(0, abs=TOL)
    assert overlap(part, Pos(0, 1.0, 0) * cable(P.seat, r)) > 1, "the bottom edge has to sit right on the cable"


def test_spiral_groove_is_skin_deep():
    plain = dome(P.shell_r, P.shell_h)
    shell = _shell(P)
    removed = plain.volume - shell.volume
    assert removed > 5, "no groove was cut"
    assert removed < 0.1 * plain.volume
    assert plain.volume == pytest.approx(2 / 3 * pi * P.shell_r**2 * P.shell_h, rel=1e-4)
    part = make()
    below = P.shell_h - P.groove_depth - 0.3
    for dx in (-4.0, -2.0, 0.0, 2.0, 4.0):
        assert part.is_inside(Vector(SHELL[0] + dx, SHELL[1], below * 0.7)), "the groove went through"


def test_rejects_a_groove_that_weakens_the_shell():
    with pytest.raises(ValueError):
        SnailParams(groove_depth=2.0)


def test_rejects_an_edge_rounding_taller_than_the_body():
    with pytest.raises(ValueError):
        SnailParams(edge_r=5.0)


def test_mount_socket_is_sound_and_near_the_bottom_edge():
    from geometry import socket_is_sound
    from models.mount import MOUNT
    from models.snail import SOCKET

    assert socket_is_sound(make(), SOCKET, MOUNT.figure_depth, MOUNT.min_wall)
    # Near enough the bottom edge that the figure stays off whatever the guide's socket runs beside.
    assert SOCKET.position.Y <= MOUNT.edge_offset
    assert make().bounding_box().min.Y == pytest.approx(0, abs=1e-3)
