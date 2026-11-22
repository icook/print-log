import pytest
from build123d import Pos, Vector, Wire

from geometry import TOL, overlap
from models.inchworm import HEAD, ROPE_W, InchwormParams, _spine, make
from models.mount import MOUNT
from models.relief import cable, dome, rope

P = InchwormParams()


def test_one_valid_solid():
    part = make()
    assert len(part.solids()) == 1
    assert part.is_valid


def test_size_and_flat_back():
    part = make()
    box = part.bounding_box()
    assert (box.min.X, box.min.Y, box.min.Z) == pytest.approx((-15.0, 0, 0), abs=TOL)
    assert (box.max.X, box.max.Z) == pytest.approx((HEAD[0] + P.head_r, P.head_h), abs=TOL)
    assert 11.5 < box.size.Y < 12.5, "the hump"
    back = sum(f.area for f in part.faces() if abs(f.center().Z) < TOL)
    assert back > 150, "under 1.5 square centimetres of back is not much to tape"


def test_rests_on_the_cable_without_entering_it():
    part = make()
    r = P.seat.cable_d / 2
    assert overlap(part, cable(P.seat, r)) == pytest.approx(0, abs=TOL)
    assert overlap(part, Pos(0, 1.0, 0) * cable(P.seat, r)) > 1, "the bottom edge has to sit right on the cable"


def test_grooves_mark_the_segments_without_cutting_the_body():
    part = make()
    plain = rope(_spine(), ROPE_W, P.rope_h) + Pos(*HEAD) * dome(P.head_r, P.head_h)
    removed = plain.volume - part.volume
    assert 10 < removed < 0.15 * plain.volume
    spine = Wire(_spine())
    stations = int(spine.length // P.pitch)
    assert stations >= 12
    probe = MOUNT.figure_depth + 0.5  # above the mount socket, which is cut into the back
    for i in range(1, stations):
        at = spine @ (i * P.pitch / spine.length)
        assert part.is_inside(Vector(at.X, at.Y, probe)), f"groove {i} cut through the body"
        assert not part.is_inside(Vector(at.X, at.Y, P.rope_h - 0.2)), f"groove {i} is missing"


def test_rejects_grooves_that_leave_too_little_body():
    with pytest.raises(ValueError):
        InchwormParams(groove_depth=1.5)


def test_mount_socket_is_sound_and_near_the_bottom_edge():
    from geometry import socket_is_sound
    from models.mount import MOUNT
    from models.inchworm import SOCKET

    # Measured with a square-cornered shell, which is stricter than the rope's rounded section.
    assert socket_is_sound(make(), SOCKET, MOUNT.figure_depth, 0.3)
    # Near enough the bottom edge that the figure stays off whatever the guide's socket runs beside.
    assert SOCKET.position.Y <= MOUNT.edge_offset
    assert make().bounding_box().min.Y == pytest.approx(0, abs=1e-3)
