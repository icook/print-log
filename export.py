"""Export registered models to build/<name>.step and build/<name>.stl: all of them, or those named."""

import sys
from pathlib import Path

from build123d import export_step, export_stl

from models import MODELS

BUILD = Path(__file__).parent / "build"


def resolve(names: list[str] | None = None) -> list[str]:
    """The models to export: `names` in the order given, or every registered one if there are none."""
    names = list(names or MODELS)
    unknown = [n for n in names if n not in MODELS]
    if unknown:
        raise ValueError(f"unknown model {', '.join(unknown)}; known: {', '.join(MODELS)}")
    return names


def export_all(out: Path = BUILD, names: list[str] | None = None) -> list[Path]:
    names = resolve(names)
    out.mkdir(exist_ok=True)
    written = []
    for name in names:
        part = MODELS[name]()
        step, stl = out / f"{name}.step", out / f"{name}.stl"
        export_step(part, step)
        export_stl(part, stl)
        written += [step, stl]
    return written


if __name__ == "__main__":
    try:
        paths = export_all(names=sys.argv[1:])
    except ValueError as err:
        sys.exit(str(err))
    for path in paths:
        print(f"{path.stat().st_size:>8} bytes  {path.relative_to(BUILD.parent)}")
