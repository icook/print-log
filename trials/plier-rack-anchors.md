# Plier rack anchors: trial procedure

For `plier-rack-anchors`, `plier-rack-anchors-wider`, `plier-rack-anchors-thicker` and one
`plier-rack-post`
(models/plier_rack.py). The trial is what replaces the assumed numbers. It answers three
questions.

Status: the first set and one post are printed. The 1-groove anchor, the widest of that set,
stayed loose on the board with its screw right in (reported; nothing measured yet). The second
set, marked with notches, is the answer to that: see "Second set" below. It is printed too: its
widest, 3 notches, went nearly snug and then stopped hard with a little play left (reported). The
third set, two anchors with notches in both edges, is the answer to that: see "Third set".

1. Does an anchor go through the hole, spread, and hold a post tight to both boards?
2. Which of the four variants does that best on each board?
3. Does it come out again and survive being reused?

Do the parts in order. Each one can stop the trial early, and says what to change if it does.

## What you need

- The printed sprue of eight anchors and one post. Print both as exported, no supports.
- One 6-32 flat head screw, 25.4 mm long, and a slotted driver that fills its slot.
- Calipers, flush cutters, a pen.
- Both pegboards (holes 6.32 mm and 6.48 mm, measured).

Write the plastic on the record sheet. A PLA draft tells you about fit; only PETG tells you about
the prongs, because PLA is more brittle.

## The four variants

Two of each, marked by grooves on top of the block. Keep one of each pair for the bench (part C)
and one for the board (part D), so a prong strained on the bench does not confuse the board test.

| Grooves | What differs | Barbs relaxed | Barbs spread | Catch behind rim, 6.32 / 6.48 hole | Neck stretch |
|---|---|---|---|---|---|
| 0 | default | 6.1 mm | 7.5 mm | 0.59 / 0.51 mm | 1.8 % |
| 1 | wider barbs | 6.4 mm | 7.8 mm | 0.74 / 0.66 mm | 1.8 % |
| 2 | less spread | 6.1 mm | 7.1 mm | 0.39 / 0.31 mm | 1.3 % |
| 3 | narrower barbs | 5.8 mm | 7.2 mm | 0.44 / 0.36 mm | 1.8 % |

All computed from the model and the measured holes. The stretch is against an assumed 2.5 % that
PETG springs back from.

## A. Look and measure, before any screw

1. Snip each anchor off the sprue and trim the nub flush. A nub left on a flat will jam it in the
   bore.
2. Sort them by grooves. If the grooves are not readable, mark the pairs with the pen now.
3. Measure one of each variant and write it down:
   - across the two barbs (the table's "relaxed" column);
   - across the two flats (drawn 4.6 mm; this is the height off the bed);
   - the slot between the prongs at their free end (drawn 2.1 mm, 2.5 mm for 2 grooves).
4. Look down the pilot hole in the block. It should be open and round (drawn 3.1 mm).

Stop if: the prongs are fused together, or the pilot is closed. That is a print problem, not a
design one; reprint before going on.

## B. Fit, without a screw

1. **Anchor in the board.** Push each bench anchor into a hole by hand, on each board, up to its
   lugs. Record: drops in, light push, hard push, or will not go.
   - Expected: 0, 2 and 3 grooves go in with a light push on both boards. 1 groove is wider than
     the 6.32 mm hole by 0.08 mm, so it should need squeezing there and go easily in 6.48 mm.
2. **Anchor in the post.** Push each into the bore from the back of the post, flats to the sides.
   Record: slides, tight, or will not go. Then try to turn it: it must not turn.
   - Expected: slides with a little rattle (0.15 mm of room each side, assumed).
3. **Screw in the post.** Drop the screw through the post's face with no anchor in it. It should
   pass freely and the head should sit in the countersink, flush or a little under.

Stop if: no variant enters the 6.32 mm holes (barbs too wide: `barb_d`), or no anchor enters the
bore (`fit`).

## C. Screw in hand: does it spread, and does it spring back?

Do this for the bench anchor of each variant, with no board.

1. Put the anchor in the post from the back. Hold a finger behind its lugs so the screw cannot
   push it out.
2. Drive the screw, straight, until the head is down in the countersink. Count nothing yet; feel
   for three things:
   - the thread cutting into the block (steady, light resistance);
   - a rise in resistance near the end as the screw's tip spreads the prongs;
   - no cracking sound.
3. With the head down, stop. Measure across the barbs and write it down (the table's "spread"
   column).
4. Look at the block for a split along the layers, and at the prongs' necks for whitening.
5. Back the screw right out. Measure across the barbs again. The difference from part A is the
   permanent set.

Reading it:

- Spread within 0.2 mm of the table: the screw and slot work as drawn.
- Spread well short: the screw is thinner than the 3.5 mm assumed, or the slot printed wide.
  Measure the screw's threads and note it.
- Set of 0.1 mm or less: the prongs spring back. More than that, or whitening: stretched too far
  in this plastic. The 2-groove anchor is the one to use; if that also sets, the prongs need to
  be longer (`screw_len` up a size).
- Block split: the pilot is too tight (`pilot_d`).
- Screw turns freely and never tightens: the pilot is too loose, or the thread stripped.

Stop if: every variant splits or strips. Nothing on the board will be better.

## D. On the board

Start with the 0-groove board anchor on the 6.32 mm board. Repeat on the 6.48 mm board. Try
another variant only where part B, C or this part points to it.

1. Put the anchor in the post from the back and hold the post to the board with the anchor in a
   hole.
2. Drive the screw, pressing the post to the board. If it goes suddenly hard before the head is
   down, stop: the screw's end may be on the wall behind the board (drawn to clear it by 1 mm).
3. When the head reaches the countersink, start counting turns. Keep turning until it is snug,
   then stop. The thread is plastic: snug, not tight.
   - Expected: snug within about one turn. The screw advances 0.79 mm a turn (the standard's for
     6-32); the anchor has 0.4 mm to take up before its ramps meet the back of the rim and 1.5 mm
     before its block bottoms in the post, about two turns (computed, with the rim's 3.0 mm
     assumed).
4. Check, and record each:
   - **Gap.** Is the post's back flat on the board all round? Slide a sheet of paper behind it.
   - **Rock.** Push the top of the post toward and away from the board, then side to side. The
     hook this replaces had 3.2 mm of slack (measured); the aim is none you can feel.
   - **Pull.** A firm tug straight out, by hand.
   - **Turn.** One post on one screw can pivot about it. That is expected and is not a fault.
5. Look behind the board if you can reach or see: both barbs should be out past the hole's edge.

Reading it:

- Snug in about one turn, no gap, no rock: this variant works on this board.
- Two turns, then hard, and it still rocks: the block bottomed before the ramps gripped. Either
  the rim is thinner than 3.0 mm or the barbs are slipping into the hole. Try 1 groove.
- Pulls out with a tug: not enough catch. Try 1 groove. If 1 groove would not enter in part B,
  the two boards need different anchors; record that.
- Never snug, screw keeps turning: stripped. Go back to part C with a fresh anchor.

Optional, if a luggage scale is to hand: loop a cord round the post and pull straight out. The
stress study's 50 N push on a loop asks about 70 N of each of two screws (computed; the push is
assumed). The tools alone ask far less.

## E. Out again, and again

1. Back the screw out until it is free of the prongs. The post should come away with its anchor
   in it, by hand, without levering.
2. Measure across the barbs. Compare with part A.
3. Mount it again in the same hole with the same anchor. Do this five times in all, recording the
   turns to snug each time and the first time the thread feels soft.

Reading it:

- Comes out clean and the turns to snug stay the same: reusable.
- Stuck in the hole: the barbs have taken a set. With the screw out, pull steadily while rocking
  the post; the 45 degree ramps behind the rim push the prongs in. Note which variant, and prefer
  2 or 3 grooves.
- Turns to snug creeping up, or the thread going soft before five: the plastic thread is the
  weak point. Note the count; a longer threaded block (`thread`) is the change.

## F. Leave one up

Leave the best anchor mounted for a day or more with the post hand-loaded now and then. Check the
rock test again, and whether a quarter turn takes up any looseness. Plastic under steady load
creeps, and this is the only step that shows it.

## Second set: wider anchors, marked with notches

`plier-rack-anchors-wider`: six anchors on a sprue, two of each, marked with 1, 2 or 3 short
notches through the block's upper edge (the first set's marks are long grooves). They go in the
post already printed: nothing that meets the post differs.

### Why the first set can be loose

Spread by the screw, a first-set anchor does not touch the hole. Its neck stands 0.20 mm clear of
the 6.32 mm hole's wall and 0.28 mm clear of the 6.48 mm (computed). It only goes tight when the
screw's head, seated in the post, draws the anchor 0.56 to 0.64 mm forward until the ramps behind
the board meet the rim's back edge (computed, with the rim's 3.0 mm assumed). So:

- An anchor with a screw through it and no post is loose by design. There is nothing for the
  head to pull against.
- A wider barb alone does not help. The ramp starts where the neck ends whatever it climbs to,
  so 1 groove needs exactly the draw that 0 grooves does.
- The post lets the anchor come forward 1.5 mm and no more. A rim shallower than 3.0 mm, a hole
  broken out wider at the back, or a screw thinner than 3.5 mm each use some of that up.

### 0. Two minutes with what is printed, before printing more

With a first-set anchor in the post, on the board, drive the screw until its head is down, then
keep turning and count. Which of these happens says what was wrong:

- Goes snug within a turn or so, and the post is then firm: the first set works with the post.
  It was only loose as a bare anchor.
- About two turns, then a hard stop, and the post still moves: the block bottomed in the post
  before the ramps reached the rim. The second set is the fix.
- Turns freely and never goes hard: the thread in the block has stripped. Try a fresh anchor of
  the same grooves, gently, before blaming the shape.

Also worth writing down: the screw's threads across (drawn as 3.5 mm), the barbs across with the
screw in and no board (drawn as 7.8 mm for 1 groove), and what the back of a hole looks like, if
it can be seen: a clean edge, or broken out into a crater.

### What differs

Each has a neck that thickens toward its end, a wider barb, a little more spread and a longer
nose than the one before, and all three more than 1 groove.

| Mark | Barbs relaxed | Barbs spread | Each prong squeezed to enter, 6.32 / 6.48 | Spread neck against the hole's wall, 6.32 / 6.48 | Catch behind rim, 6.32 / 6.48 | Stretch, root / neck |
|---|---|---|---|---|---|---|
| 1 groove (first set) | 6.4 mm | 7.8 mm | 0.04 / 0 mm | clear by 0.20 / 0.28 mm | 0.74 / 0.66 mm | 2.0 / 2.4 % |
| 1 notch | 7.0 mm | 8.5 mm | 0.34 / 0.26 mm | presses in 0.11 / 0.03 mm | 1.09 / 1.01 mm | 2.5 / 2.7 % |
| 2 notches | 7.3 mm | 8.9 mm | 0.49 / 0.41 mm | presses in 0.28 / 0.20 mm | 1.29 / 1.21 mm | 2.7 / 3.0 % |
| 3 notches | 7.6 mm | 9.3 mm | 0.64 / 0.56 mm | presses in 0.46 / 0.38 mm | 1.49 / 1.41 mm | 3.2 / 3.3 % |

All computed from the model and the measured holes. "Presses in" is how far the spread neck
would stand into the hole's wall at the back of the rim if nothing gave: the prong, the plastic
and the board's edge share it. Nobody knows yet how much of it this board will take, which is
what the three steps are for. The slots between the prongs are drawn 2.0, 1.9 and 1.8 mm.

The stretch is computed for a prong spread in free air, and is the same in any plastic. PETG is
assumed to spring back from 2.5 %, so all three of the second set are past that on purpose, 3
notches furthest. A prong that stays bent, or whitens where the neck meets the lugs or at the
root, after the screw comes out is the sign: write down which mark and where.

### How the parts of the procedure change

- **B, anchor in the board.** The barbs are wider than the hole. Pinch the two prongs together
  and push: the anchor should snap through and then stay in the hole by itself, lugs on the
  face. Record how hard the push was. Stop if a prong whitens or cracks going in.
- **B, with no screw.** The neck now nearly fills the hole (drawn 0.5 to 0.9 mm under the 6.32 mm
  hole at the rim's back, against 1.7 mm for the first set). Note how much it rattles.
- **C, screw in hand.** As before. Measure the barbs spread against the table, and the set
  afterwards. The stretch is higher than the first set's, 3 notches most.
- **D, on the board.** Expect the screw to stiffen earlier, as the neck jams in the hole, about
  eight turns before the head is down. That is the design working. If it goes hard and stays
  hard before the head is down, stop: that anchor is too big for that hole. Back it out and try
  one notch fewer. Then check gap, rock and pull as before; there should be no draw to count.
- **D, the anchor alone.** With these, an anchor with a screw through it and no post should
  already be firm in the hole. Try it: it is the quickest comparison with the first set.
- **E, out again.** With the screw out, slide the post off forward; the anchor stays in the
  board. Pull it out by its block, rocking: the ramps squeeze the prongs in. Record how hard, and
  whether the hole's edge is marked.

Start with 1 notch on the 6.48 mm board and 1 notch on the 6.32 mm board. Go up a notch only
where the one before is still loose.

## Third set: thicker necks, marked with notches in both edges

`plier-rack-anchors-thicker`: two anchors on a sprue, one of each, 0.7 cm3. One notch in each
edge of the block, and two in each. They go in the post already printed.

### Why 3 notches stopped short

A hard stop with play left is the block reaching the end of its bore in the post: the screw had
drawn the anchor forward the whole 1.5 mm and the hole still was not full. By the second set's
table that should not happen: 3 notches presses 0.46 mm into the 6.32 mm hole's wall. That figure
is taken 3.0 mm behind the board's face, at the back of the rim pressed round each hole
(measured), and takes the rim for a plain tube of the measured width. A tapered neck is thickest
there and thin near the face. If the hole grips nearer the face, because the rim opens toward its
back edge, it meets the thin part. That is one candidate. The others: a screw under 3.5 mm
across its threads, which spreads the prongs less than drawn, or a hole wider than measured.
The thicker necks help in each case.

| Spread neck against the hole's wall, 6.32 / 6.48 | 1.25 mm behind the face | 3.0 mm behind the face | Stretch, root / neck |
|---|---|---|---|
| 3 notches | clear by 0.11 / 0.19 mm | presses in 0.46 / 0.38 mm | 3.2 / 3.3 % |
| 1 notch in both edges | presses in 0.06 / clear by 0.02 mm | presses in 0.57 / 0.49 mm | 3.4 / 1.2 % |
| 2 notches in both edges | presses in 0.26 / 0.18 mm | presses in 0.65 / 0.57 mm | 3.6 / 0.8 % |

All computed. The barbs (7.6 mm relaxed, 9.3 spread), the spread and the nose are those of 3
notches. Only the neck differs: 5.0 and 5.5 mm across at the lugs for 4.6, and 6.0 and 6.1 at
its thickest, which is 0.16 and 0.11 mm a side under the 6.32 mm hole before the screw goes in.

Where the hole grips is inferred, not measured. Two things settle it, and neither needs a print.
Look at the neck of the 3 notch anchor that was tried: the hole leaves a mark round it. Measure
from the lugs' back to that mark. And measure the screw across its threads.

### What to expect

- **In the board, no screw.** They pinch in like 3 notches. The neck now nearly fills the hole,
  so there should be little rattle. If one will not go in a 6.32 mm hole, stop: that hole is
  under size, and that is worth knowing.
- **Screw going in.** It should stiffen well before the head is down and keep stiffening, with no
  hard stop. That is the neck filling the hole. Stop when it is snug: the thread is plastic.
- **If it goes hard and the post is still loose,** the block has bottomed again, and the neck is
  not what is short. Write down how many turns from head-down to the stop.
- **The root.** The prongs' roots, at the end of the slot, are stretched more than any anchor
  before (3.4 and 3.6 %, against an assumed 2.5 %). Look there for whitening after a day.

Try 1 notch in both edges first. Use 2 only if it is still short of snug.

## Record sheet

Plastic: ________  Screw threads measured: ______ mm  Date: ________

Bench (parts A to C), one row per variant:

| Grooves | Barbs relaxed | Slot | Enters 6.32 | Enters 6.48 | In bore | Barbs spread | Barbs after | Split or white? |
|---|---|---|---|---|---|---|---|---|
| 0 | | | | | | | | |
| 1 | | | | | | | | |
| 2 | | | | | | | | |
| 3 | | | | | | | | |
| 1 notch | | | | | | | | |
| 2 notches | | | | | | | | |
| 3 notches | | | | | | | | |
| 1 notch, both edges | | | | | | | | |
| 2 notches, both edges | | | | | | | | |

Board (parts D to F), one row per mount tried:

| Board | Mark | Head flush? | Turns to snug | Gap | Rock | Pull | Out clean? | Cycles before soft | After a day |
|---|---|---|---|---|---|---|---|---|---|
| 6.32 | | | | | | | | | |
| 6.48 | | | | | | | | | |
| | | | | | | | | | |
| | | | | | | | | | |

## What the results change

| Result | Parameter in `Mount` |
|---|---|
| Which mark held on both boards | `barb_d`, `spread`, `taper`, `nose` take that variant's values |
| Spread measured against the table | `spread`, and `screw_d` if the screw was measured |
| Split block, or stripped thread | `pilot_d`, `thread` |
| Anchor tight or loose in the bore | `fit` |
| Turns to snug, and whether it bottomed | `rim`, `slack`, `travel` |
| Which notches jammed before the head was down | the most `taper` and `spread` the board takes |
| Head proud or deep | `head_d` |
| Set in the prongs | `strain_max`, now assumed 2.5 % |

Until these are filled in from a print, every dimension stays NOT DIMENSIONALLY VALIDATED.
