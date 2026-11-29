# Pegboard plier holder: log

What was made, printed and found, in order. Newest at the bottom. Dates before 2026-11-28 are
taken from file dates, not from notes. Every "reported" is Isaac's word after trying a print;
"computed" comes from the model or a stress study; "measured" is his calipers.

The models' docstrings hold the reasoning and the numbers. This file holds the sequence.

## Fixed facts (measured)

- Two steel pegboards. Holes 6.32 mm in one, 6.48 mm in the other. Pitch 25.4 mm (254 mm over
  ten holes).
- Each hole has a rim pressed back round it, 3 mm deep from the board's face ("about").
- 15.5 mm from the board's face to the wall behind, the least of both boards.
- Widest plier handle 18 mm.
- Printer: Bambu H2C, 0.4 mm nozzle. Drafts in PLA, final parts in PETG.
- Screws: 6-32 slotted flat heads from an electrician's kit, 19.05 to 76.2 mm long. Thread and
  head sizes are the standard's, not measured.

## By 2026-11-25: peg coupon, render, view

- `peg-coupon`: eight pegs 5.6 to 7.0 mm, to find what a hole takes by hand.
- `render.py` (four views and measurements as a PNG) and `view.py`.

## By 2026-11-27: first holder, second holder, stress studies

- `plier-holder` (models/plier_holder.py): a plate on a hook and one short peg, a ring for one
  handle. Printed once in PLA. Reported: liked; hung with its top standing off the board, with a
  reasonable gap; a quarter of its filament went in supports.
- Reported on the second (upstairs) board: "definitely not as good of a fit". Asked for a screw
  or something like a reusable drywall anchor, no supports, and a tight fit without the magnet.
- `plier-holder-2` (models/plier_holder2.py) and its coupon: the lower peg as a snap. Not known
  to have been printed.
- `fea.py` and `studies/`: linear stress studies (Gmsh, scikit-fem). Material values assumed.
- Both holders are left as they are. Work moved to the rack.

## 2026-11-27 to 28: the rack

- `plier-rack` (models/plier_rack.py): posts that stay on the board, one 6-32 screw each into a
  printed expanding anchor; blocks of loops that slide onto a dovetail key on each post. Loops
  stand in front of the posts. Everything prints upright with no supports; anchors print lying
  on a flat.
- Stress study (studies/plier_rack.py): the walls between loops are what bend. `ring` raised
  from 12 to 14 mm. Figures in the study's docstring.
- Trial procedure written: trials/plier-rack-anchors.md.

## 2026-11-28: anchor trials

1. **First set printed** (`plier-rack-anchors`, eight anchors, 0 to 3 grooves) with one
   `plier-rack-post`. Slicer: 6.6 g for both.
   Reported: 1 groove, the widest, "still pretty loosey-goosey" with the screw right in.
2. **Why, as computed.** Spread, a first-set neck stands 0.20 to 0.28 mm clear of the hole's
   wall. It grips only when the screw draws it 0.56 to 0.64 mm forward onto the ramps. A wider
   barb alone changes nothing. Added `taper`, `squeeze`, `wedge`, `draw` to `Mount`.
3. **Correction.** The prongs' stretch had been read against movement averaged along the barb.
   Read where the screw first bears, the first set is at 2.4 %, not 1.9 % (assumed limit 2.5 %).
   `Mount.strain` still uses the old fit and does not see slot width, taper or neck thickness.
4. **Second set printed** (`plier-rack-anchors-wider`, six anchors, 1 to 3 notches): tapered
   necks, barbs wider than the hole that pinch in, a little more spread.
   Reported: the largest "snugs up pretty well", but "when I'm completely bottomed out, there's
   still a little bit of play". Wanted: the last turns of the screw to take it as tight as
   wished. Taken to mean the 3 notch anchor; not confirmed.
5. **Reported: about eight anchors were never tried.** Too many printed. From here: one of each
   variant, only in the direction the last result points.
6. **Third set made, not printed** (`plier-rack-anchors-thicker`, two anchors, 1 and 2 notches
   in both edges): the 3 notch barbs and spread with the neck thick from the lugs back (5.0 and
   5.5 mm for 4.6). Computed stretch at the root 3.4 and 3.6 %.
   Why the 3 notch anchor stopped short is not established. Candidates in the model's docstring.
7. **Other ways to hold a post were listed** (cone, TPU sleeve, rivet nut, opposed hooks, zip
   tie, magnets, bolt and nut, tape) with rough filament, strength and ease. All estimates.
   Isaac: the zip tie "sounds relatively promising". Nothing modelled.

## 2026-11-29: sixteen holder prototypes

Sixteen pegboard holders were modelled from a list of concepts: `plate-rack`, `cutter-ridge`,
`tape-rail`, `clamp-bar`, `screwdriver-comb`, `drill-holster`, `caliper-cradle` and
`caliper-bumper`, `tweezer-fins`, `hammer-saddle` and `mallet-saddle`, `wrench-spine`,
`driver-block` and `hex-key-comb`, `spool-peg`, `parts-tray`. All hang on the plier-rack posts'
keys through the shared `models/pegblock.py`. Every tool dimension is assumed; nobody measured a
tool. Nothing printed. The key and the anchor are still unproven, so none of these has been tried
on a board either.
