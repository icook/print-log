"""Helpers shared by the model tests."""

TOL = 1e-3


def overlap(a, b) -> float:
    """Volume shared by two solids, 0.0 when they do not touch."""
    common = a & b
    return 0.0 if common is None else common.volume
