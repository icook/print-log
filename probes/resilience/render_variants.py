"""Render the hammer saddle's variants (rounded, as printed) with render.py's sheet: build/hammer-saddle/render-<name>.png."""
import sys
import render
from models.hammer_saddle import DEFAULT, make
from studies import hammer_saddle as hs
from rank import OUT, slug

OUT.mkdir(parents=True, exist_ok=True)
for name in sys.argv[1:] or hs.VARIANTS:
    part = make(hs._apply(DEFAULT, hs.VARIANTS[name]))
    path = OUT / f"render-{slug(name)}.png"
    render.sheet(*render.mesh(part), f"{name}: {render.measurements(part)}").save(path)
    print(path)
