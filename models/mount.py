"""Mount: how an adornment is fixed to a guide so that it can be taken off and swapped.

PROTOTYPE - NOT DIMENSIONALLY VALIDATED. No key has been printed or tried in a socket.

Every guide has a socket in its top face and every adornment has the same socket in its back: a
blind slot. A loose key, half in each, joins the two.

Why a loose key and not a peg on one of the parts: guide and adornment both print flat with
nothing sticking out of either, a guide with no adornment shows only a small slot, and the fit is
set by the key alone, so it is tuned by reprinting a part that takes two minutes.

The key is a slip fit through its thickness and a press fit across its width, where two ribs on
each edge are wider than the socket by crush and give when pressed in.

Socket coordinates (millimetres): the mouth is on z = 0 and the slot goes into +z. Its long side
is along x. A key can go in either way round, so an adornment can be turned half a turn.

Print orientation: the key lies flat, thickness up, so the ribs are drawn in the plane where the
printer is most accurate. A socket in a guide opens upward. A socket in an adornment's back opens
onto the bed; its roof is a bridge no wider than the slot, and the chamfer at its mouth keeps the
first layer's spread from closing it.
"""

from dataclasses import dataclass

from build123d import Circle, Location, Part, Polygon, Pos, Rectangle, Rot, Sketch, extrude


@dataclass(frozen=True)
class MountParams:
    key_w: float = 6.0  # width of the key: the socket's long side
    key_t: float = 1.2  # thickness of the key: six layers at 0.2 mm
    fit: float = 0.1  # gap between key and socket on every side
    crush: float = 0.1  # how much wider than the socket each rib is, per side
    rib_r: float = 0.4
    guide_depth: float = 3.0  # socket depth in a guide's top
    figure_depth: float = 2.0  # socket depth in an adornment's back
    end_gap: float = 0.4  # the key is this much shorter than the two sockets together
    lead: float = 0.3  # chamfer at a socket's mouth and on the key's corners
    edge: float = 1.5  # material between a guide's socket and the wall or casing beside it
    min_wall: float = 0.8  # least material a guide keeps round a socket elsewhere

    def __post_init__(self) -> None:
        if not 0 < self.crush <= 0.2:
            raise ValueError("crush over 0.2 mm per side will not press in; 0 or less does not grip")
        if self.key_len / 2 < 2 * self.rib_r + self.lead:
            raise ValueError("sockets this shallow leave no room for a rib in each half of the key")

    @property
    def slot_l(self) -> float:
        return self.key_w + 2 * self.fit

    @property
    def slot_w(self) -> float:
        return self.key_t + 2 * self.fit

    @property
    def key_len(self) -> float:
        return self.guide_depth + self.figure_depth - self.end_gap

    @property
    def edge_offset(self) -> float:
        """A guide socket's centre line, measured from the wall or casing beside it."""
        return self.edge + self.slot_w / 2

    @property
    def keep_out(self) -> float:
        """From a socket's centre line to where other features may start, across the slot."""
        return self.slot_w / 2 + self.lead + self.min_wall


MOUNT = MountParams()


def socket(depth: float, m: MountParams = MOUNT) -> Part:
    """What to cut for a socket: the slot, and the chamfer round its mouth."""
    slot = extrude(Rectangle(m.slot_l, m.slot_w), depth)
    mouth = extrude(Rectangle(m.slot_l + 2 * m.lead, m.slot_w + 2 * m.lead), m.lead, taper=45)
    return slot + mouth


def keyed(figure: Part, its_socket: Location, onto: Location) -> Part:
    """Place an adornment so that the socket in its back meets a guide's socket, mouth to mouth.

    The adornment's bottom edge ends up toward the wall or casing the guide's socket runs beside.
    """
    return onto * Rot(180, 0, 0) * its_socket.inverse() * figure


def key_profile(m: MountParams = MOUNT, ribs: bool = True) -> Sketch:
    """The key seen flat: x is the way it is pushed in, y is across."""
    a, b, c = m.key_len / 2, m.key_w / 2, m.lead
    profile = Polygon(
        (-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c),
        align=None,
    )
    if ribs:
        proud = m.fit + m.crush  # past the key's edge
        for x in (-a / 2, a / 2):  # one in each socket
            for side in (-1, 1):
                profile += Pos(x, side * (b + proud - m.rib_r)) * Circle(m.rib_r)
    return profile


def key(m: MountParams = MOUNT) -> Part:
    return extrude(key_profile(m), m.key_t)
