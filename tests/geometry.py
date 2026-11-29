"""Helpers shared by the model tests."""

from math import radians, sin

import numpy as np
from build123d import Box, Pos, Vector

from models.mount import MOUNT, socket
from models.pegblock import posts
from models.plier_rack import RACK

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


def overhangs(part, r):
    """Faces of a sharp-edged piece that lean out more than `overhang` from upright as it prints,
    leaving out the bed: (normal, lowest corner, highest corner) of each."""
    limit = -sin(radians(r.overhang)) - 1e-3
    found = []
    for face in part.faces():
        points, triangles = face.tessellate(0.02, 0.2)
        v = np.array([(p.X, p.Y, p.Z) for p in points])
        steep = []
        for t in triangles:
            centre = v[list(t)].mean(axis=0)
            n = face.normal_at(Vector(*centre))
            if np.array([n.X, n.Y, n.Z]) @ np.array(r.up) < limit and centre[2] > r.bottom + 1e-3:
                steep.append(v[list(t)])
        if steep:
            steep = np.concatenate(steep)
            found.append((face.normal_at(), steep.min(axis=0), steep.max(axis=0)))
    return found


def seats(part, pegs: int, r=RACK) -> bool:
    """A holder as it hangs (see models/pegblock.py) shares no volume with the posts on its holes,
    and none lifted by 5, 10, 15 and 30 mm: it slides on from above and lifts off again. Level with
    the posts it touches none of them, as plier_rack's block does: `key_fit` at each flank."""
    on = posts(pegs, r)
    return all(overlap(Pos(0, 0, lift) * part, on) < TOL for lift in (0, 5, 10, 15, 30))
