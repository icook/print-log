# tools/fab: printed parts as code

A part is a Python file. `dotf fab export` turns every model into a STEP and an STL, and a person
slices and prints them from Bambu Studio. Nothing here talks to the printer.

Used in place, never stowed.

```
tools/fab/
  models/
    __init__.py     MODELS registry: name -> function returning the part
    clip.py         straight snap-in clip for one round cable (prototype)
    bend.py            the door inside corner and the wall corner
    outside_corner.py  the turn round the corner block at the top of a door casing
    mount.py           key and socket that fix an adornment to a guide
    relief.py          shared pieces for the relief figures (snail.py, inchworm.py)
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
| `bird-clip` | Prototype, NOT DIMENSIONALLY VALIDATED, look not yet judged | The clip with a 22 x 10.6 mm bird silhouette standing 2.4 mm off the wall above the cable. Prints tail down with no supports. |
| `demo-plate` | Layout only | Clips for a 5.6, 6.0 and 6.4 mm cable (one, two and three notches in the back) and the bird clip, in a row for one print. Issue #65. |
| `door-inside-corner` | Prototype, NOT DIMENSIONALLY VALIDATED | Where the baseboard meets a door casing and the cable turns up the casing. A strip on the inside of the bend, no wider than the cable and its fence: 31 x 31 x 7.7 mm overall, 7.7 mm wide, flat back taped to the wall. Nothing sits on the baseboard and the corner the cable cuts across stays open. Rounded shoulder, ends that roll down to the plate. A cove with a lip, not a snap clip: see `models/bend.py`. No adornment socket. |
| `wall-corner` | Prototype, NOT DIMENSIONALLY VALIDATED | Where two walls meet. A cap over the cable, 22 x 22 x 8.8 mm, with a flat taped to each wall; the cable crosses about 18 mm out from the corner, under the cap, resting on a lip at the foot of its room side. The top and room-side edges are rounded 2 mm. Cable first, then hook the cap under it and press it into the corner. Two sockets in the top. The cable pulls it away from the corner, so the tape carries the load. Prints as mounted, open side down; the roof over the cable is a 7 mm bridge. |
| `door-corner` | Prototype, NOT DIMENSIONALLY VALIDATED | Fits against the corner block at the top of a door casing and carries the cable round it. The cable enters and leaves 1.2 mm from the block and swings 15 mm out at the corner. 60 x 60 x 7.7 mm crescent, flat back, one groove. A cove with a lip round the corner, a ramp and a clasp on each side; nothing flexes. One print fits both upper corners. Two sockets in the face toward the room. |
| `mount-key` | Prototype, NOT DIMENSIONALLY VALIDATED | The loose key that joins an adornment to a guide. 4.6 x 6.4 x 1.2 mm, printed flat. Reprint it to tune the fit. |
| `snail` | Prototype, NOT DIMENSIONALLY VALIDATED, look not yet judged | Relief figure, 28 x 16 x 7.5 mm: a domed shell with a spiral groove on a rounded body. Keyed onto a guide by the socket in its back, or taped to the wall above the cable with its scooped bottom edge resting on it. Prints on its back, no supports. |
| `inchworm` | Prototype, NOT DIMENSIONALLY VALIDATED, look not yet judged | Relief figure, 34 x 12 x 5.3 mm: a grooved rope humped mid-step, with a domed head. Mounts and prints like the snail. The body is 4 mm wide, so its socket's side walls thin to about 0.4 mm where a groove crosses them. |

The guides hold a 25 mm inside bend radius, the floor for a 6 mm Cat6 cable, and each wants a
straight clip a few centimetres away on either side.

The guides' cove is sized from the published clip that was printed as the baseline and fits the
cable: a 6.05 mm bore with its axis 4.5 mm off the wall. `clip`, `bird-clip` and `demo-plate` are
older prototypes with a 6.4 mm bore and 4.4 mm.

### Swapping adornments

The door corner and the wall corner each have two sockets in the top face, and every relief
figure has one in its back: a blind slot 6.2 x 1.4 mm. The door inside corner is too narrow for
one. A loose key, half in each, joins them, so a figure can be pulled off and
another pushed on. The key slips in through its thickness and presses in across its width, where
ribs 0.1 mm proud of the slot crush. A guide with no figure shows two small slots.

- A guide's sockets run beside the wall or casing, 1.5 mm from it. A figure's socket is 2 mm
  above its bottom edge, so the figure sits with its bottom edge toward that wall or casing.
- On the door corner the top face is toward the room, so the figure faces the room. On the
  wall corner the top face is toward the ceiling, so the figure lies flat on the cap.
- On the wall corner only one of the two sockets suits a given figure: the one that points its
  longer end away from the other wall.
- New figures: cut the socket with `relief.socketed`. Geometry and reasons are in
  `models/mount.py`.

The relief figures are decoration and do not hold the cable. Their shared pieces are in
`models/relief.py`.

## Printing

Open the STL in Bambu Studio, choose the real printer and filament, check the layer preview, and
send it by hand. Printer and filament details: see issue #56.

`demo-plate.stl` arrives as a single object. Right-click it and choose Split, To Objects, to move
or drop a part.
