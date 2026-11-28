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
    peg_coupon.py      pegs of stepped widths, to find what fits the pegboard
    plier_holder.py    pegboard plier holder: a ring one handle hangs through, guide walls
    plier_rack.py      a row of plier loops screwed to the pegboard through printed expanding anchors
  studies/          one file per stress study: a part, a material, its load cases
  tests/            one file per model
  references/       surveys of published models: links and licences, never the files
  export.py         writes build/<name>.step and build/<name>.stl
  render.py         writes build/render/<name>.png: four views, bounding box, volume
  view.py           sends a model to the live viewer, again on every save with --watch
  fea.py            writes build/fea/<study>-<case>.png: tension and movement under a load
  probes/           the same clip written for other CAD tools, to compare them; not models
  justfile          `dotf fab test`, `export`, `render`, `viewer`, `watch`, `fea`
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

## Looking at a model

```sh
dotf fab test -k bend         # one model's tests, a few seconds, while iterating
dotf fab render wall-corner   # build/render/wall-corner.png and its measurements
dotf fab viewer               # leave running; open http://127.0.0.1:3939/viewer
dotf fab watch wall-corner    # in a second terminal: the viewer follows every save
```

The render is a sheet of top, front, right and isometric views at one scale with a 10 mm bar. It
needs no window, so an agent can read it to check a shape before a person looks. The viewer is
[OCP CAD Viewer](https://github.com/bernhard-42/vscode-ocp-cad-viewer) running standalone; a save
shows up in about three seconds and the camera stays where it was.

## Stress analysis

```sh
dotf fab fea cantilever           # build/fea/cantilever-tip-load.png, peak tension, movement
dotf fab fea cantilever --halve   # again with elements half the size
dotf fab fea plier-holder slot_w=19.0,19.4 ring=12,15  # every combination, one table, in parallel
```

A study (`studies/<name>.py`) names a part, a material and load cases: which surfaces are held,
which rest against something, and what force is spread over which surface. `fea.py` then runs
three stages, all inside the uv environment:

1. **Mesh.** [Gmsh](https://gmsh.info) fills the part with small tetrahedra, smaller round
   curves. The computer cannot solve a hook; it can solve a tetrahedron, thousands of times.
2. **Solve.** [scikit-fem](https://github.com/kinnala/scikit-fem) writes one equation per corner
   and edge of every tetrahedron (stiffness x movement = load) and solves them all together. The
   answer is how far every point moves.
3. **Read.** Stress is how unevenly neighbouring points moved. The sheet colours the surface by
   tension, light for none and dark for the most, rings the peak, and draws the part bent, with
   the bending exaggerated by the factor it states.

What to look at:

- **Peak tension**, in MPa. Tension is what pulls layers apart, so the dark patch is where a
  crack would start. Compare it with what the material can take, not with zero.
- **Largest movement**, in mm. A hook that droops lets the tool slide off long before it breaks.
- **`--halve`.** A real stress settles when the elements shrink: under about 5% change is settled.
  A peak that keeps climbing sits on a sharp inside corner or the edge of a support. Its number
  means nothing, and the cure is in the model: round the corner, or look a little away from the
  support.

The model treats the part as a solid, even block of springy material. It ranks one design against
another well. It does not give the load a print breaks at: expect to be 30 to 50% out, because a
print fails at layer bonds and voids that are not in the model. Material values are in
`studies/materials.py` and are assumed until a break test replaces them.

A study can name the places worth watching and the printer's up. Each place then gets two
numbers: the peak tension, and the part of it that pulls layers apart, which a print resists
about half as well.

Naming parameters of the part after the study runs every combination, each in its own process,
and prints one row per load case: the way to find which dimension matters before changing a
default. A study of the holder takes about 70 seconds on ten cores; a sweep runs its rows side by side.
The mesh and stiffness matrix are built once per part (20 to 30 s) and shared by its load cases,
which are then solved side by side in threads (about 20 s for four), and the sheets drawn.

Up to 400,000 unknowns the solver factors the matrix (CHOLMOD, from scikit-sparse): 8 s a case on
the holder against 50 to 86 s for conjugate gradients, with a far smaller residual. Above that, as
at `--halve`, the factor would not fit beside the mesh and the multigrid solver is used instead.
scikit-sparse builds against Homebrew's SuiteSparse: `brew install suite-sparse` before `uv sync`.

Watch every member that carries load. A place that is not watched is not reported, however dark
it is on the sheet: the front bar of the holder's first frame was the most pulled place in the
part and went unseen until it was added.

`cantilever` is the check that the three stages are right: a plain bar with a textbook answer,
which the solver matches within 1% (`tests/test_fea.py`). It also shows a climbing peak, at the
rigidly held end.

The handoff this started from named CalculiX as the solver. It has no Homebrew formula, so it
would have been built from source; scikit-fem installs with `uv sync` and takes the supports and
loads as Python. SciPy's own solver ran past six minutes at 225,000 unknowns where the multigrid
solver used here (PyAMG) took 23 seconds.

## Models

| Model | State | Notes |
| --- | --- | --- |
| `clip` | Prototype, NOT DIMENSIONALLY VALIDATED | Nominal 6.0 mm cable. Flat back for foam tape or hot glue, 8.8 x 12 mm at the defaults. Prints with the C profile flat on the bed. |
| `bird-clip` | Prototype, NOT DIMENSIONALLY VALIDATED, look not yet judged | The clip with a 22 x 10.6 mm bird silhouette standing 2.4 mm off the wall above the cable. Prints tail down with no supports. |
| `demo-plate` | Layout only | Clips for a 5.6, 6.0 and 6.4 mm cable (one, two and three notches in the back) and the bird clip, in a row for one print. Issue #65. |
| `door-inside-corner` | Prototype, NOT DIMENSIONALLY VALIDATED | Where the baseboard meets a door casing and the cable turns up the casing. A strip on the inside of the bend, no wider than the cable and its fence: 31 x 31 x 7.7 mm overall, 7.7 mm wide, flat back taped to the wall. Nothing sits on the baseboard and the corner the cable cuts across stays open. Rounded shoulder, ends that roll down to the plate. A cove with a lip, not a snap clip: see `models/bend.py`. No adornment socket. |
| `wall-corner` | Prototype, NOT DIMENSIONALLY VALIDATED | Where two walls meet. The door inside corner's strip lying flat, plate down, with the fence toward the room; each end carries on 18 mm along its wall as a plate under the cable and a flat behind it, 7.7 mm tall and 1.5 mm thick, which is what is taped. 51 x 51 x 7.7 mm overall, nothing in the corner itself. The cable pulls it away from the corner, so the tape carries the load. No adornment socket. Prints plate down, no supports. |
| `door-corner` | Prototype, NOT DIMENSIONALLY VALIDATED | Fits against the corner block at the top of a door casing and carries the cable round it. The cable enters and leaves 1.2 mm from the block and swings 15 mm out at the corner. 60 x 60 x 7.7 mm crescent, flat back, one groove. A cove with a lip round the corner, a ramp and a clasp on each side; nothing flexes. One print fits both upper corners. Two sockets in the face toward the room. |
| `mount-key` | Prototype, NOT DIMENSIONALLY VALIDATED | The loose key that joins an adornment to a guide. 4.6 x 6.4 x 1.2 mm, printed flat. Reprint it to tune the fit. |
| `peg-coupon` | Prototype, NOT DIMENSIONALLY VALIDATED | For the steel pegboard. An octagonal hub with eight straight pegs, 5.6 to 7.0 mm wide in 0.2 mm steps, each numbered. 52 x 52 x 5.25 mm. The nominal hole is 6.35 mm, not measured. Push each peg into a hole and note the widest that goes in by hand. Pegs are round with a flat top and bottom, the section a side-printed mount will have. Prints flat, numbers up, no supports. |
| `plier-holder` | Prototype, NOT DIMENSIONALLY VALIDATED | For the steel pegboard, one column wide (23.4 mm, 2 mm clear of the next). A plate on a hook and one short peg, 25.4 mm apart (measured), with an empty pocket for a 10 x 3 mm disc magnet between them. Each hole has a rim pressed back round it, 3 mm deep (measured), and the board stands 15.5 mm off the wall (measured), so the hook is a straight shank through the rim and an 8 mm quarter bend, 5.4 mm thick, with a domed end, reaching 13.7 mm behind the face: 0.23 mm of room hanging it on through the 6.32 mm holes of the smaller board and 0.31 through the 6.48 of the other (holes measured; room computed, side-section motion check). The lower peg is 5.8 mm at its root, tapers 5 degrees a side and ends in a dome; optional crush ribs (`rib`). A closed ring at the top, its front leaning out 35 degrees, takes one plier handle in a 19.4 mm slot (widest handle 18 mm, measured); its side walls are 2 mm. Below the ring the front is open and the two side walls run on down to z = -95 at the same 2 mm: they only guide the hanging handle. Every edge is rounded, 0.8 mm where nothing larger is. The U in the plate is 16 mm, so its legs stay 3.7 mm. 23.4 x 68.2 x 105.7 mm, 15.6 cm3. Prints on its side with tree supports; see the docstring. Stress study: `dotf fab fea plier-holder`. |
| `plier-holder-2` | Prototype, NOT DIMENSIONALLY VALIDATED | Second draft of `plier-holder`, after one PLA print of the first hung with its top standing off the board and cost a quarter of its filament in supports. Same hook, plate, slot and ring. The lower peg is a snap: two prongs 6.2 mm across with a 0.4 mm barb each, standing in a 3.5 mm pocket, that spring out behind the hole's rim and stay 0.1 mm squeezed in the 6.32 mm holes, so the plate is held to the board without the magnet (15.8 N/mm a prong and 2.3 % strain at the root as it goes in, computed; a detent, about 20 N to pull out, estimated). The body prints with no supports: one side wall and one leg, on the bed side; a 45 degree wedge (the haunch) closes the slot's back corner so the ring's upper side wall is a 24 mm bridge; cut corners and teardrop pockets. Only the hook and the prongs still need a small tree each (supports "on build plate only"). Costs: the slot is 24 mm front to back at full width, not 48; one guide wall; the ring's corner runs a quarter higher under the pry (sharp-edged model, computed). 23.4 x 68.2 x 105.7 mm, 13.5 cm3. Stress studies: `dotf fab fea plier-holder-2` and `plier-holder-2-snap`. |
| `plier-holder-2-coupon` | Prototype, NOT DIMENSIONALLY VALIDATED | The top 39 mm of `plier-holder-2`'s plate with its hook, magnet pocket and snap, 4.5 cm3: print it first, the same way up and with the same supports, to try the snap in both boards before printing the holder. |
| `plier-rack-post` | Prototype, NOT DIMENSIONALLY VALIDATED | One screw's mount for the pegboard, 3.5 cm3: a post over one hole that takes a 6-32 flat head screw (25.4 mm by default, `screw_len`) expanding a printed anchor behind the hole's rim, with a tapered dovetail key on its face for a block of loops to slide onto. Stays on the board while blocks are swapped. Needs one anchor from `plier-rack-anchors`. Nothing printed yet |
| `plier-rack-loops-1` | Prototype, NOT DIMENSIONALLY VALIDATED | One loop on two posts (slot 23.4 mm for handles up to 18 mm, measured; 14 mm high), the first holder's ring with the back leaning in to mirror the front. Slides down onto the posts' keys and wedges under its own weight; the keyways' 0.15 mm of room is assumed. Prints upright as it hangs, no supports, 6.0 cm3: the least to print to try the key |
| `plier-rack-loops-2` | Prototype, NOT DIMENSIONALLY VALIDATED | Two loops across three holes, one with the leaning back and one without, to compare. 9.7 cm3 |
| `plier-rack-loops-3` | Prototype, NOT DIMENSIONALLY VALIDATED | Three loops across four holes (90.2 mm wide at its pads, 55 mm deep), a wall in front of every hole. 14.2 cm3 |
| `plier-rack` | Prototype, NOT DIMENSIONALLY VALIDATED | The three loops and their two end posts in one piece, no key: for a size that has been settled, and the shape the stress study solves. 20.9 cm3. Needs two anchors |
| `plier-rack-anchors` | Prototype, NOT DIMENSIONALLY VALIDATED | Eight expanding anchors on a sprue, lying on their flats, 2.2 cm3: two each of the default and three variants (wider barbs, less spread, narrower barbs), marked with 0 to 3 grooves. The screw threads into the block and spreads two prongs 0.7 mm behind the board (computed: 2.4 % stretch against an assumed 2.5 %). Printed; the widest, 1 groove, was loose on the board (reported, not measured). Trial procedure: `trials/plier-rack-anchors.md` |
| `plier-rack-anchors-wider` | Prototype, NOT DIMENSIONALLY VALIDATED | The second trial set, 2.0 cm3: six anchors on a sprue, two each of three steps past the first set's widest, marked with 1 to 3 notches. Barbs 7.0, 7.3 and 7.6 mm across (8.5, 8.9 and 9.3 spread), wider than the hole, so they are pinched in; the neck thickens toward its end and wedges in the hole when the screw spreads it. Fits the post already printed. Computed stretch 2.7, 3.0 and 3.3 %, past the assumed 2.5 %. Printed; the widest, 3 notches, went nearly snug and then stopped hard with a little play left (reported, not measured) |
| `plier-rack-anchors-thicker` | Prototype, NOT DIMENSIONALLY VALIDATED | The third trial set, 0.7 cm3: two anchors on a sprue, one of each, marked with 1 and 2 notches in both edges. The 3 notch anchor's barbs and spread, with the neck thick from the lugs back (5.0 and 5.5 mm for 4.6), so it fills the hole just behind the board's face as well as at the rim's back. Fits the post already printed. Computed stretch at the root 3.4 and 3.6 %, past the assumed 2.5 %. Nothing printed yet |
| `snail` | Prototype, NOT DIMENSIONALLY VALIDATED, look not yet judged | Relief figure, 28 x 16 x 7.5 mm: a domed shell with a spiral groove on a rounded body. Keyed onto a guide by the socket in its back, or taped to the wall above the cable with its scooped bottom edge resting on it. Prints on its back, no supports. |
| `inchworm` | Prototype, NOT DIMENSIONALLY VALIDATED, look not yet judged | Relief figure, 34 x 12 x 5.3 mm: a grooved rope humped mid-step, with a domed head. Mounts and prints like the snail. The body is 4 mm wide, so its socket's side walls thin to about 0.4 mm where a groove crosses them. |

The guides hold a 25 mm inside bend radius, the floor for a 6 mm Cat6 cable, and each wants a
straight clip a few centimetres away on either side.

The guides' cove is sized from the published clip that was printed as the baseline and fits the
cable: a 6.05 mm bore with its axis 4.5 mm off the wall. `clip`, `bird-clip` and `demo-plate` are
older prototypes with a 6.4 mm bore and 4.4 mm.

### Swapping adornments

The door corner has two sockets in its top face, and every relief figure has one in its back:
a blind slot 6.2 x 1.4 mm. The two inside corners are too slim for one. A loose key, half in
each, joins them, so a figure can be pulled off and another pushed on. The key slips in through its thickness and presses in across its width, where
ribs 0.1 mm proud of the slot crush. A guide with no figure shows two small slots.

- The door corner's sockets run beside the casing's block, 1.5 mm from it. A figure's socket is
  2 mm above its bottom edge, so the figure sits with its bottom edge toward the block, and it
  faces the room.
- New figures: cut the socket with `relief.socketed`. Geometry and reasons are in
  `models/mount.py`.

The relief figures are decoration and do not hold the cable. Their shared pieces are in
`models/relief.py`.

## Printing

Open the STL in Bambu Studio, choose the real printer and filament, check the layer preview, and
send it by hand. Printer and filament details: see issue #56.

`demo-plate.stl` arrives as a single object. Right-click it and choose Split, To Objects, to move
or drop a part.
