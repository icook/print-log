import pytest

from export import export_all, resolve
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


def test_export_writes_step_and_stl_for_the_models_named(tmp_path):
    written = export_all(tmp_path, ["clip", "bird-clip"])
    assert {p.name for p in written} == {f"{n}.{e}" for n in ("clip", "bird-clip") for e in ("step", "stl")}
    assert all(p.stat().st_size > 0 for p in written)


def test_export_takes_every_registered_name_and_refuses_an_unknown_one():
    assert resolve() == list(MODELS)  # no names: all of them, as `dotf fab export` always did
    assert resolve(list(MODELS)) == list(MODELS)  # no registered name is refused, none is built
    with pytest.raises(ValueError, match="unknown model no-such-model"):
        resolve(["clip", "no-such-model"])
