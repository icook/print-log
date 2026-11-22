# tools/fab: printed parts as code

A part is a Python file. `dotf fab export` turns every model into a STEP and an STL, and a person
slices and prints them from Bambu Studio. Nothing here talks to the printer.

Used in place, never stowed.

```
tools/fab/
  models/
    __init__.py     MODELS registry: name -> function returning the part
    clip.py         straight snap-in clip for one round cable (prototype)
  tests/            one file per model
  references/       surveys of published models: links and licences, never the files
  export.py         writes build/<name>.step and build/<name>.stl
  justfile          `dotf fab test`, `dotf fab export`
  AGENTS.md         rules for agents doing CAD work here
  build/            generated geometry, gitignored
```

## Mechanics

- **Toolchain.** [build123d](https://github.com/gumyr/build123d) on Python 3.12, managed by uv.
  `uv.lock` is committed; `.venv/` is not. `uv sync` rebuilds the environment.
- **Units.** Millimetres.
- **Source and outputs.** The `.py` is the editable form. STEP is the exchange format for other
  CAD tools, STL is what the slicer takes, and both are regenerated, never committed. A 3MF
  project saved from the slicer is printer-specific and also stays out of the repo.
- **Adding a model.** Write `models/<name>.py` with a frozen params dataclass and a
  `make(params)` function, register it in `models/__init__.py`, and add `tests/test_<name>.py`.

```sh
dotf fab test      # every model: valid solid, size, fit constraints
dotf fab export    # build/clip.step, build/clip.stl
```

## Models

| Model | State | Notes |
| --- | --- | --- |
| `clip` | Prototype, NOT DIMENSIONALLY VALIDATED | Nominal 6.0 mm cable. Flat back for foam tape or hot glue, 8.8 x 12 mm at the defaults. Prints with the C profile flat on the bed. |

## Printing

Open the STL in Bambu Studio, choose the real printer and filament, check the layer preview, and
send it by hand. Printer and filament details: see issue #56.
