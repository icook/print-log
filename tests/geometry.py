"""Helpers shared by the model tests."""

from build123d import Box, Pos

from models.mount import MOUNT, socket

TOL = 1e-3


def overlap(a, b) -> float:
    """Volume shared by two solids, 0.0 when they do not touch."""
    common = a & b
    return 0.0 if common is None else common.volume


def socket_shell(depth: float, wall: float):
    """The solid a socket needs round it: wall thick at its sides and its end, clear of the mouth's chamfer."""
    h = depth - MOUNT.lead + wall
    outer = Pos(0, 0, MOUNT.lead + h / 2) * Box(MOUNT.slot_l + 2 * wall, MOUNT.slot_w + 2 * wall, h)
    return outer - socket(depth)


def socket_is_sound(part, at, depth: float, wall: float = 0.8) -> bool:
    """The socket at location `at` is open, and has `wall` of solid at its sides and its end."""
    shell = socket_shell(depth, wall)
    return overlap(part, at * socket(depth)) < TOL and abs(overlap(part, at * shell) - shell.volume) < TOL
