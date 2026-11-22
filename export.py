"""Export every registered model to build/<name>.step and build/<name>.stl."""

from pathlib import Path

from build123d import export_step, export_stl

from models import MODELS

BUILD = Path(__file__).parent / "build"


def export_all(out: Path = BUILD) -> list[Path]:
    out.mkdir(exist_ok=True)
    written = []
    for name, make in MODELS.items():
        part = make()
        step, stl = out / f"{name}.step", out / f"{name}.stl"
        export_step(part, step)
        export_stl(part, stl)
        written += [step, stl]
    return written


if __name__ == "__main__":
    for path in export_all():
        print(f"{path.stat().st_size:>8} bytes  {path.relative_to(BUILD.parent)}")
