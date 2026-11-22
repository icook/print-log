import pytest

from export import export_all
from geometry import TOL
from models import MODELS
from models.demo_plate import GAP, SIZES, make


def test_plate_holds_every_part_apart_and_on_the_bed():
    solids = sorted(make().solids(), key=lambda s: s.bounding_box().min.X)
    assert len(solids) == len(SIZES) + 1
    boxes = [s.bounding_box() for s in solids]
    for box in boxes:
        assert box.min.Z == pytest.approx(0, abs=TOL)
        assert box.min.Y == pytest.approx(0, abs=TOL)
    for left, right in zip(boxes, boxes[1:]):
        assert right.min.X - left.max.X == pytest.approx(GAP, abs=TOL)


def test_plate_sizes_grow_left_to_right():
    solids = sorted(make().solids(), key=lambda s: s.bounding_box().min.X)
    widths = [s.bounding_box().size.X for s in solids[: len(SIZES)]]
    assert widths == sorted(widths)
    assert widths[-1] - widths[0] == pytest.approx(SIZES[-1] - SIZES[0], abs=TOL)


def test_export_writes_step_and_stl_for_every_model(tmp_path):
    written = export_all(tmp_path)
    expected = {f"{name}.{ext}" for name in MODELS for ext in ("step", "stl")}
    assert {p.name for p in written} == expected
    assert all(p.stat().st_size > 0 for p in written)
