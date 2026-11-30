# print-log: printed parts as code

A part is a Python file. `just export` turns every model into a STEP and an STL, and a person
slices and prints them from Bambu Studio. Nothing here talks to the printer.

```
print-log/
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
    pegblock.py        shared base for the holders built on the plier-rack posts' keys: the back wall, pads, keyways, `keyed`
    key_rail.py        a strip of the posts' keys, wood-screwed to a solid wall, for the same holders to slide onto
    plate_rack.py, cutter_ridge.py, tape_rail.py, clamp_bar.py, screwdriver_comb.py, drill_holster.py,
    caliper_cradle.py, tweezer_fins.py, hammer_saddle.py, wrench_spine.py, driver_block.py, spool_peg.py,
    soap_shelf.py, brush_comb.py, glove_fork.py  three sink-side holders, wet-proof and drained, built the same way
    parts_tray.py     sixteen holder prototypes (registry names below), each a body passed through `pegblock.keyed`
  studies/          one file per stress study: a part, a material, its load cases
  tests/            one file per model
  references/       surveys of published models: links and licences, never the files
  export.py         writes build/<name>.step and build/<name>.stl
  render.py         writes build/render/<name>.png: four views, bounding box, volume
  view.py           sends a model to the live viewer, again on every save with --watch
  fea.py            writes build/fea/<study>-<case>.png: tension and movement under a load
  probes/           the same clip written for other CAD tools, to compare them; not models
  justfile          `just test`, `export`, `render`, `viewer`, `watch`, `fea`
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
just test      # every model: valid solid, size, fit constraints (pytest-xdist, four workers)
just export    # build/<name>.step and .stl for every model; `export clip` for one
```

The suite runs on four pytest-xdist workers by default (`addopts` in `pyproject.toml`): 626 tests in
about 4.5 minutes against about 20 serial, peaking near 9 GB across all workers (measured 2026-11-29;
the stress solves dominate). `-n 0` runs one process. If the host is busy, capping each worker's
threads (`OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=3`) took 242 s against 272 s in one noisy pair of runs.

## Setup

`uv sync` builds `scikit-sparse` from source (it ships no wheel), so it needs SuiteSparse's headers
and libraries first.

- **macOS:** `brew install suite-sparse`, then `uv sync`.
- **Linux without sudo:** unpack the Ubuntu SuiteSparse debs into a private prefix and point the
  build at it. Checked on Ubuntu 24.04 (SuiteSparse 7.6.1); the debs are `libsuitesparse-dev`,
  `libcholmod5`, `libamd3`, `libcamd3`, `libcolamd3` and `libccolamd3`.

  ```sh
  S=$HOME/.local/share/fab/sysroot; L=$S/usr/lib/x86_64-linux-gnu
  mkdir -p $S/deb && cd $S/deb
  apt-get download libsuitesparse-dev libcholmod5 libamd3 libcamd3 libcolamd3 libccolamd3
  for d in *.deb; do dpkg -x "$d" "$S"; done
  cd - && SUITESPARSE_INCLUDE_DIR=$S/usr/include/suitesparse SUITESPARSE_LIBRARY_DIR=$L \
    LDFLAGS="-L$L -Wl,--disable-new-dtags,-rpath,$L" uv sync
  ```

  The `-rpath` with `--disable-new-dtags` makes it an RPATH rather than a RUNPATH, so
  `libcholmod`'s own dependencies resolve inside the prefix. The `.venv` then depends on that
  prefix staying where it is. The exact commands above are reconstructed from the working
  setup (the prefix, the debs and the venv's RPATH were inspected); the `apt-get download` and
  `uv sync` lines have not been re-run from scratch. If `libsuitesparse-dev` is installed
  system-wide, none of this is needed.
- **CalculiX (only for `probes/impact`):** `probes/impact/ccx-env.sh` is meant to be sourced
  before those scripts (`runccx.sh` does it, `step3.py` reads it). It expects the Ubuntu
  CalculiX 2.21 package unpacked into the same prefix, `$HOME/.local/share/fab/sysroot`, and
  sets `LD_LIBRARY_PATH` to the prefix's lib directories (plus a `stub` directory) and `CCX` to
  `$S/usr/bin/ccx`. The debs in the working setup were `calculix-ccx`, `libarpack2t64`,
  `libblas3`, `liblapack3`, `libopenblas0-pthread`, `libgfortran5` and `libspooles2.2t64`, all
  unpacked with `dpkg -x` as above. The `stub` directory holds a `libmpi.so.40` built from a
  three-symbol C file (`ompi_mpi_byte`, `ompi_mpi_double`, `ompi_mpi_int`) so `ccx` loads without
  MPI; how it was compiled is not recorded here (presumably `cc -shared -fPIC`). The core
  models, tests and the scikit-fem studies need none of this.

## Looking at a model

```sh
just test -k bend         # one model's tests, a few seconds, while iterating
just test -n 0 -x         # one process, stop at the first failure (workers are the default)
just render wall-corner   # build/render/wall-corner.png and its measurements
just viewer               # leave running; open http://127.0.0.1:3939/viewer
just watch wall-corner    # in a second terminal: the viewer follows every save
```

The render is a sheet of top, front, right and isometric views at one scale with a 10 mm bar. It
needs no window, so an agent can read it to check a shape before a person looks. The viewer is
[OCP CAD Viewer](https://github.com/bernhard-42/vscode-ocp-cad-viewer) running standalone; a save
shows up in about three seconds and the camera stays where it was.

## Stress analysis

```sh
just fea cantilever           # build/fea/cantilever-tip-load.png, peak tension, movement
just fea cantilever --halve   # again with elements half the size
just fea plier-holder slot_w=19.0,19.4 ring=12,15  # every combination, one table, in parallel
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
scikit-sparse builds against SuiteSparse; see Setup.

Watch every member that carries load. A place that is not watched is not reported, however dark
it is on the sheet: the front bar of the holder's first frame was the most pulled place in the
part and went unseen until it was added.

`cantilever` is the check that the three stages are right: a plain bar with a textbook answer,
which the solver matches within 1% (`tests/test_fea.py`). It also shows a climbing peak, at the
rigidly held end.

CalculiX was the first solver considered. It has no Homebrew formula, so it would have been
built from source; scikit-fem installs with `uv sync` and takes the supports and
loads as Python. SciPy's own solver ran past six minutes at 225,000 unknowns where the multigrid
solver used here (PyAMG) took 23 seconds.

## Models

| Model | State | Notes |
| --- | --- | --- |
| `clip` | Prototype, NOT DIMENSIONALLY VALIDATED | Nominal 6.0 mm cable. Flat back for foam tape or hot glue, 8.8 x 12 mm at the defaults. Prints with the C profile flat on the bed. |
| `bird-clip` | Prototype, NOT DIMENSIONALLY VALIDATED, look not yet judged | The clip with a 22 x 10.6 mm bird silhouette standing 2.4 mm off the wall above the cable. Prints tail down with no supports. |
| `demo-plate` | Layout only | Clips for a 5.6, 6.0 and 6.4 mm cable (one, two and three notches in the back) and the bird clip, in a row for one print. |
| `door-inside-corner` | Prototype, NOT DIMENSIONALLY VALIDATED | Where the baseboard meets a door casing and the cable turns up the casing. A strip on the inside of the bend, no wider than the cable and its fence: 31 x 31 x 7.7 mm overall, 7.7 mm wide, flat back taped to the wall. Nothing sits on the baseboard and the corner the cable cuts across stays open. Rounded shoulder, ends that roll down to the plate. A cove with a lip, not a snap clip: see `models/bend.py`. No adornment socket. |
| `wall-corner` | Prototype, NOT DIMENSIONALLY VALIDATED | Where two walls meet. The door inside corner's strip lying flat, plate down, with the fence toward the room; each end carries on 18 mm along its wall as a plate under the cable and a flat behind it, 7.7 mm tall and 1.5 mm thick, which is what is taped. 51 x 51 x 7.7 mm overall, nothing in the corner itself. The cable pulls it away from the corner, so the tape carries the load. No adornment socket. Prints plate down, no supports. |
| `door-corner` | Prototype, NOT DIMENSIONALLY VALIDATED | Fits against the corner block at the top of a door casing and carries the cable round it. The cable enters and leaves 1.2 mm from the block and swings 15 mm out at the corner. 60 x 60 x 7.7 mm crescent, flat back, one groove. A cove with a lip round the corner, a ramp and a clasp on each side; nothing flexes. One print fits both upper corners. Two sockets in the face toward the room. |
| `mount-key` | Prototype, NOT DIMENSIONALLY VALIDATED | The loose key that joins an adornment to a guide. 4.6 x 6.4 x 1.2 mm, printed flat. Reprint it to tune the fit. |
| `peg-coupon` | Prototype, NOT DIMENSIONALLY VALIDATED | For the steel pegboard. An octagonal hub with eight straight pegs, 5.6 to 7.0 mm wide in 0.2 mm steps, each numbered. 52 x 52 x 5.25 mm. The nominal hole is 6.35 mm, not measured. Push each peg into a hole and note the widest that goes in by hand. Pegs are round with a flat top and bottom, the section a side-printed mount will have. Prints flat, numbers up, no supports. |
| `plier-holder` | Prototype, NOT DIMENSIONALLY VALIDATED | For the steel pegboard, one column wide (23.4 mm, 2 mm clear of the next). A plate on a hook and one short peg, 25.4 mm apart (measured), with an empty pocket for a 10 x 3 mm disc magnet between them. Each hole has a rim pressed back round it, 3 mm deep (measured), and the board stands 15.5 mm off the wall (measured), so the hook is a straight shank through the rim and an 8 mm quarter bend, 5.4 mm thick, with a domed end, reaching 13.7 mm behind the face: 0.23 mm of room hanging it on through the 6.32 mm holes of the smaller board and 0.31 through the 6.48 of the other (holes measured; room computed, side-section motion check). The lower peg is 5.8 mm at its root, tapers 5 degrees a side and ends in a dome; optional crush ribs (`rib`). A closed ring at the top, its front leaning out 35 degrees, takes one plier handle in a 19.4 mm slot (widest handle 18 mm, measured); its side walls are 2 mm. Below the ring the front is open and the two side walls run on down to z = -95 at the same 2 mm: they only guide the hanging handle. Every edge is rounded, 0.8 mm where nothing larger is. The U in the plate is 16 mm, so its legs stay 3.7 mm. 23.4 x 68.2 x 105.7 mm, 15.6 cm3. Prints on its side with tree supports; see the docstring. Stress study: `just fea plier-holder`. |
| `plier-holder-2` | Prototype, NOT DIMENSIONALLY VALIDATED | Second draft of `plier-holder`, after one PLA print of the first hung with its top standing off the board and cost a quarter of its filament in supports. Same hook, plate, slot and ring. The lower peg is a snap: two prongs 6.2 mm across with a 0.4 mm barb each, standing in a 3.5 mm pocket, that spring out behind the hole's rim and stay 0.1 mm squeezed in the 6.32 mm holes, so the plate is held to the board without the magnet (15.8 N/mm a prong and 2.3 % strain at the root as it goes in, computed; a detent, about 20 N to pull out, estimated). The body prints with no supports: one side wall and one leg, on the bed side; a 45 degree wedge (the haunch) closes the slot's back corner so the ring's upper side wall is a 24 mm bridge; cut corners and teardrop pockets. Only the hook and the prongs still need a small tree each (supports "on build plate only"). Costs: the slot is 24 mm front to back at full width, not 48; one guide wall; the ring's corner runs a quarter higher under the pry (sharp-edged model, computed). 23.4 x 68.2 x 105.7 mm, 13.5 cm3. Stress studies: `just fea plier-holder-2` and `plier-holder-2-snap`. |
| `plier-holder-2-coupon` | Prototype, NOT DIMENSIONALLY VALIDATED | The top 39 mm of `plier-holder-2`'s plate with its hook, magnet pocket and snap, 4.5 cm3: print it first, the same way up and with the same supports, to try the snap in both boards before printing the holder. |
| `plier-rack-post` | Prototype, NOT DIMENSIONALLY VALIDATED | One screw's mount for the pegboard, 3.5 cm3: a post over one hole that takes a 6-32 flat head screw (25.4 mm by default, `screw_len`) expanding a printed anchor behind the hole's rim, with a tapered dovetail key on its face for a block of loops to slide onto. Stays on the board while blocks are swapped. Needs one anchor from `plier-rack-anchors`. Nothing printed yet |
| `plier-rack-loops-1` | Prototype, NOT DIMENSIONALLY VALIDATED | One loop on two posts (slot 23.4 mm for handles up to 18 mm, measured; 14 mm high), the first holder's ring with the back leaning in to mirror the front. Slides down onto the posts' keys and wedges under its own weight; the keyways' 0.15 mm of room is assumed. Prints upright as it hangs, no supports, 6.0 cm3: the least to print to try the key |
| `plier-rack-loops-2` | Prototype, NOT DIMENSIONALLY VALIDATED | Two loops across three holes, one with the leaning back and one without, to compare. 9.7 cm3 |
| `plier-rack-loops-3` | Prototype, NOT DIMENSIONALLY VALIDATED | Three loops across four holes (90.2 mm wide at its pads, 55 mm deep), a wall in front of every hole. 14.2 cm3 |
| `plier-rack` | Prototype, NOT DIMENSIONALLY VALIDATED | The three loops and their two end posts in one piece, no key: for a size that has been settled, and the shape the stress study solves. 20.9 cm3. Needs two anchors |
| `plier-rack-anchors` | Prototype, NOT DIMENSIONALLY VALIDATED | Eight expanding anchors on a sprue, lying on their flats, 2.2 cm3: two each of the default and three variants (wider barbs, less spread, narrower barbs), marked with 0 to 3 grooves. The screw threads into the block and spreads two prongs 0.7 mm behind the board (computed: 2.4 % stretch against an assumed 2.5 %). Printed; the widest, 1 groove, was loose on the board (reported, not measured). Trial procedure: `trials/plier-rack-anchors.md` |
| `plier-rack-anchors-wider` | Prototype, NOT DIMENSIONALLY VALIDATED | The second trial set, 2.0 cm3: six anchors on a sprue, two each of three steps past the first set's widest, marked with 1 to 3 notches. Barbs 7.0, 7.3 and 7.6 mm across (8.5, 8.9 and 9.3 spread), wider than the hole, so they are pinched in; the neck thickens toward its end and wedges in the hole when the screw spreads it. Fits the post already printed. Computed stretch 2.7, 3.0 and 3.3 %, past the assumed 2.5 %. Printed; the widest, 3 notches, went nearly snug and then stopped hard with a little play left (reported, not measured) |
| `plier-rack-anchors-thicker` | Prototype, NOT DIMENSIONALLY VALIDATED | The third trial set, 0.7 cm3: two anchors on a sprue, one of each, marked with 1 and 2 notches in both edges. The 3 notch anchor's barbs and spread, with the neck thick from the lugs back (5.0 and 5.5 mm for 4.6), so it fills the hole just behind the board's face as well as at the rim's back. Fits the post already printed. Computed stretch at the root 3.4 and 3.6 %, past the assumed 2.5 %. Nothing printed yet |
| `plate-rack` | Prototype, NOT DIMENSIONALLY VALIDATED | A vertical toast rack for spare build plates: a low floor and three thin fins in front of the keyed back wall, slots 3.5 mm wide, open at the top and ends (spans 2 holes, 14.0 cm3). Built on `models/pegblock.py` (shared back wall, pads and keyways), so it slides onto the plier-rack posts' keys. The sheet and slot sizes are assumed. Prints upright on the bed, no supports; the fins hide the screws' heads. Nothing printed yet |
| `key-rail` | Prototype, NOT DIMENSIONALLY VALIDATED | A strip of the plier-rack posts' keys, 13 of them at the 25.4 mm pitch, for a wall of solid wood with no pegboard (a utility sink): 8 mm thick, flat back against the wood, four countersunk holes above the keys for #8 wood screws. Any `pegblock.keyed` holder slides onto it as onto posts. About 320 x 10.4 x 29.2 mm (x, y, z), 76 cm3, so it may need the bed's diagonal (bed not measured); or build fewer keys. The wall, the screws' and the strip's sizes are assumed. Prints upright as the posts do, no supports. Nothing printed yet |
| `cutter-ridge` | Prototype, NOT DIMENSIONALLY VALIDATED | A knife-edge rail standing off the back wall for flush cutters and wire strippers, draped over it jaws up, with the roof 60 degrees included (spans 3 holes, 10.0 cm3). Slides onto the plier-rack posts' keys. Every tool dimension is assumed. Prints upright, no supports. Nothing printed yet |
| `tape-rail` | Prototype, NOT DIMENSIONALLY VALIDATED | A bar behind which a tape measure's own belt clip hangs, with a ledge under the tape's body that is meant to take its weight (spans 2 holes, 25.0 cm3). Slides onto the plier-rack posts' keys. The tape's and clip's dimensions are assumed. Prints upright, no supports; the wall hides the screws' heads. Nothing printed yet |
| `clamp-bar` | Prototype, NOT DIMENSIONALLY VALIDATED | A cantilevered T-bar for bar clamps: one rail standing level out of the wall's middle, an upright stop at its front end, gussets in plan at its root (spans 2 holes, 25.1 cm3). Slides onto the plier-rack posts' keys. Every clamp dimension is assumed. Prints upright, no supports. Nothing printed yet |
| `screwdriver-comb` | Prototype, NOT DIMENSIONALLY VALIDATED | A shelf of keyhole slots, one per screwdriver: a channel in from the front edge to a round through-hole with a funnel round it (spans 5 holes, 60.4 cm3). Slides onto the plier-rack posts' keys. The shaft and handle sizes are assumed. Prints upright, no supports, a solid slab heavy in filament. Nothing printed yet |
| `drill-holster` | Prototype, NOT DIMENSIONALLY VALIDATED | A forked holster for a cordless drill: two rails out from the wall with a gap between, tops rising toward the tips, a nub on each (spans 3 holes, 38.5 cm3). Slides onto the plier-rack posts' keys. The drill's dimensions and mass are assumed. Prints upright, no supports; the rails hide the outer two screws' heads. Nothing printed yet |
| `caliper-cradle` | Prototype, NOT DIMENSIONALLY VALIDATED | A cradle for a 150 mm digital caliper: two prongs out from the wall that carry the undersides of the jaws, the beam hanging between them (spans 3 holes, 6.1 cm3). Slides onto the plier-rack posts' keys. The caliper's dimensions are assumed. Prints upright, no supports. Nothing printed yet |
| `caliper-bumper` | Prototype, NOT DIMENSIONALLY VALIDATED | The pad that goes with `caliper-cradle`: one hole, mounted lower down the board, whose flat face stands as far out as the back of the caliper's beam (1.6 cm3). Slides onto a post's key. Prints upright, no supports. Nothing printed yet |
| `tweezer-fins` | Prototype, NOT DIMENSIONALLY VALIDATED | A row of tapered fins on the keyed wall, thin at the top and wider at the bottom, for tweezers slid down over a fin (spans 2 holes, 16.2 cm3). Slides onto the plier-rack posts' keys. The tweezers' dimensions are assumed. Prints upright, no supports. Nothing printed yet |
| `hammer-saddle` | Prototype, NOT DIMENSIONALLY VALIDATED | An open-front U saddle for a hammer by its head: two arms out from the wall with a slot between, tops sloping down toward the board, a lip at each front (spans 2 holes, 19.7 cm3). Slides onto the plier-rack posts' keys. The tool's dimensions are assumed. Prints upright, no supports. Nothing printed yet |
| `mallet-saddle` | Prototype, NOT DIMENSIONALLY VALIDATED | The same saddle with a wider slot, wider and longer arms and a shallow scoop in each arm's top for a cylindrical head (spans 3 holes, 42.4 cm3). Slides onto the plier-rack posts' keys. The tool's dimensions are assumed. Prints upright, no supports. Nothing printed yet |
| `wrench-spine` | Prototype, NOT DIMENSIONALLY VALIDATED | A tall spine with a column of short fins leaning back 45 degrees, a step at each fin's root, for combination wrenches, smallest gap at the top (spans 2 holes, 39.9 cm3). Slides onto the plier-rack posts' keys. The wrenches' dimensions are assumed. Prints upright, no supports; the spine hides the screws' heads. Nothing printed yet |
| `driver-block` | Prototype, NOT DIMENSIONALLY VALIDATED | A stadium block of two tiers of vertical funnelled holes for precision screwdrivers hung by their handles (spans 4 holes, 55.1 cm3). Slides onto the plier-rack posts' keys. The shaft and handle sizes are assumed. Prints upright, no supports; hides the screws' heads. Nothing printed yet |
| `hex-key-comb` | Prototype, NOT DIMENSIONALLY VALIDATED | A shelf with slots cut in from the front edge for L-shaped hex keys, nine sizes along x, the shelf top sloping toward the board (spans 4 holes, 51.9 cm3). Slides onto the plier-rack posts' keys. The key sizes and leg lengths are assumed. Prints upright, no supports; does not hide the screws' heads. Nothing printed yet |
| `spool-peg` | Prototype, NOT DIMENSIONALLY VALIDATED | A dowel out of the wall rising 10 degrees toward its tip, with a lip at the tip and a 3 mm guide hole through the nose, for a solder spool or tape roll hung by its bore (spans 2 holes, 9.4 cm3). Slides onto the plier-rack posts' keys. The spool and roll dimensions are assumed. Prints upright, no supports. Nothing printed yet |
| `parts-tray` | Prototype, NOT DIMENSIONALLY VALIDATED | A wedge with its top face tilted 18 degrees, with pockets cut square to it for nozzles, microSD cards, USB-A drives and SD cards (spans 3 holes, 37.2 cm3). Slides onto the plier-rack posts' keys. Every card, plug and nozzle size is assumed. Prints upright, no supports. Nothing printed yet |
| `soap-shelf` | Prototype, NOT DIMENSIONALLY VALIDATED | A tray for two pump soap bottles: a flat deck 70 mm front to back with a 12 mm, 2.4 mm fence round the front and sides and the keyed wall raised to match, 15 drain slots (5 mm wide, 12 mm apart) cut through the deck, and each front corner of the fence cut away to deck level so water does not pool (spans 7 holes, 153.8 cm3). Slides onto the plier-rack posts' keys. Bottle size (88 x 62 each) is assumed. Prints upright, no supports, a solid slab heavy in filament; the wall hides the screws' heads. Nothing printed yet |
| `brush-comb` | Prototype, NOT DIMENSIONALLY VALIDATED | `screwdriver-comb`'s keyhole shelf with three keyholes for bottle brushes: shaft up to 12 mm (channel 14, hole 17, funnel 27), hole centre 36.5 mm out so a 60 mm bristle head hangs clear of the wall, 66 mm apart (spans 7 holes, 124.8 cm3). Slides onto the plier-rack posts' keys. Brush sizes are assumed. Prints upright, no supports. Nothing printed yet |
| `pipe-brush-comb` | Prototype, NOT DIMENSIONALLY VALIDATED | The same comb with six keyholes for pipe-cleaner brushes hung by the loop of the wire: wire up to 3 mm (channel 4.5, hole 6.5, funnel 14), loop at least 16 mm, bristles up to 25 mm, 28 mm apart (spans 6 holes, 72.7 cm3). Slides onto the plier-rack posts' keys. Sizes are assumed. Prints upright, no supports. Nothing printed yet |
| `glove-forks` | Prototype, NOT DIMENSIONALLY VALIDATED | Four open A-frames for drying work gloves cuff-down: each two 8 x 6 mm rounded legs 64 mm apart at the wall converging to a 24 mm rounded tip, 170 mm along the frame, the plane leaning 40 degrees from upright (tip 109 mm out and 130 mm up); the window's roof is a gable, not an arch, so it prints without support; frames 3 holes apart on a raised wall (spans 12 holes, 85.5 cm3). Slides onto the plier-rack posts' keys. Frame sizes are assumed. Prints upright, no supports; the wall hides the screws' heads. Nothing printed yet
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
send it by hand.

`demo-plate.stl` arrives as a single object. Right-click it and choose Split, To Objects, to move
or drop a part.

## Licence

- **Code** (`*.py`, shell scripts, the justfile, configuration): [MIT](LICENSE).
- **Models' geometry outputs, drawings, renders, published files and documentation**
  (including this README and everything under `archive/`):
  [Creative Commons Attribution 4.0](LICENSE-CC-BY-4.0.md) (CC BY 4.0).

Third-party models surveyed under `references/` are linked, never copied, and keep their own
licences.
