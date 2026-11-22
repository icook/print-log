# Off-the-shelf cable clips: survey for a 6 mm Cat6 run

Surveyed 2026-11-21 for issue #64. Use case: one round white Cat6 cable, about 6 mm, along the top
of white baseboards, round inside and outside corners, and round a sliding door frame.

**Mounting, decided after the survey:** adhesive only, foam mounting tape or hot glue. The
baseboards are caulked to the wall, so there is no gap to wedge into, and nothing gets nailed or
cut. That rules out A and B below as they are published.

**Bottom line:** nothing published does the whole job. No model found is a disappearing clip for a
6 mm cable on top of a baseboard, one corner guide respects the bend radius, and the whimsical
category is close to empty. Print one published clip as a baseline; design the rest.

Links and licences only. Model files are downloaded by hand and kept outside the repo.

## How this was checked

- Every row below was loaded in a browser and its page text read. Plain HTTP fetches got a 403 on
  all three hubs.
- **Photos were not looked at for the first shortlist (A to H).** What is said there about how
  visible a clip is comes from the written description. The adhesive candidates (J to N) and E
  were judged from their main photo.
- The hubs show counters without labels. Popularity figures here are the raw numbers in page
  order; which one is downloads versus likes is a guess.
- Thingiverse search appeared to ignore the query terms, so its coverage is poor.
- Licence text is as shown on the page on the survey date. Recheck before publishing a remix.

## Shortlist

| # | Model | Hub | Licence | Remix | Source | Mount | Near 6 mm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | [No Screw, No Glue cable clip for baseboards](https://makerworld.com/en/models/1950187) | MakerWorld | CC BY-NC-SA 4.0 | Yes | Parametric customiser | Friction, in the gap between wall and baseboard | Settable |
| B | [Parametric cable clip, plug-in tab](https://makerworld.com/en/models/2887515) | MakerWorld | Standard Digital File | Not confirmed | Parametric customiser | Thin tab pushed behind the baseboard | Settable, default 4 mm |
| C | [Cable clip with label for ethernet cable](https://makerworld.com/en/models/475787) | MakerWorld | Standard Digital File | Not confirmed | Print files | Snaps on the cable; not a wall mount | Yes, "about 6 mm" |
| D | [Nail-in cable clips, 10 sizes](https://makerworld.com/en/models/2410761) | MakerWorld | CC BY-NC | Yes | Print files | Wire nail up to 2 mm | Yes, 5 and 6 mm |
| E | [Durable cable clip](https://makerworld.com/en/models/575983) | MakerWorld | Standard Digital File | Not confirmed | Print files | Screw; one reviewer used tape | Yes, 4 to 7 mm |
| F | [Parametric corner cable holder, 90 degrees](https://www.printables.com/model/59665-parametric-corner-cable-holder-90degrees) | Printables | CC BY-NC-SA 4.0 | Yes | Fusion 360 parametric, STL | Not stated | STL at 6.2 mm |
| G | [Corner cable clip](https://printables.com/model/741818-corner-cable-clip) | Printables | CC0 | Yes | STEP | Not stated | About 7 mm, editable |
| H | [Cable Corners](https://www.thingiverse.com/thing:1182945) | Thingiverse | CC BY-NC-ND | **No** | STL | Friction | Up to 7.25 mm |

## Notes

- **A** is the closest published match for "nothing stuck to the wall". Its page lists a print
  profile that includes the H2C (0.28 mm layers, 4 walls). Released 2025-11-02, 27 reviews. It
  depends on a gap between baseboard and wall; a baseboard caulked or fitted tight defeats it.
  Its default cable size and how much of it shows were not confirmed.
- **B** uses the same gap idea with named parameters (tab 1.0 mm thick and 20 mm long, clip depth
  8 mm, an opening factor). Released 2026-06-04 with no reviews, so unproven. Useful as a
  parameter reference even if never printed.
- **C** is the only one whose description names a 6 mm ethernet cable, and the most printed here
  (455 reviews). It is a label holder, so bulky. The snap geometry is the part worth studying.
- **D** is the cleanest ready-made 6 mm option with a licence that allows remixing, and a 2 mm
  nail through a guide hole is a plausible brad-into-the-baseboard mount. Its author recommends
  PETG or ABS at full infill because PLA can shatter under the nail. That warning applies to us.
- **E** is a popular general screw clip (122 reviews), not a snap clip.
- **F** is the only corner model that states a bend radius: 4 times the cable diameter, 24.8 mm
  for its 6.2 mm cable. Prints flat without supports. Last updated March 2021.
- **G** is public domain with STEP, so the legally cleanest thing to build on. Its bend radius is
  unknown.
- **H** is the old favourite and forbids derivatives. Its slots hold the cable to whatever curve
  you form by hand, so the radius is up to the installer.

## Adhesive-mount candidates

Second pass, after mounting was decided. Pages read in a browser and, this time, the main photo
of each was looked at.

| # | Model | Hub | Licence | Remix | Sizes | Back | Proof of use |
| --- | --- | --- | --- | --- | --- | --- | --- |
| J | [Strong cable clips](https://makerworld.com/en/models/1775885), tape version | MakerWorld | Standard Digital File | Not confirmed | 4, 5, **6**, 8, 10 mm | Plain rectangular tab, size not stated | 1,486 reviews, rated 4.9 to 5.0 |
| K | [Adhesive wall cable clips](https://makerworld.com/en/models/2321091) | MakerWorld | Standard Digital File | Not confirmed | 5 mm, **6.5 mm**, six others | Made for a 20 mm adhesive pad | 25 reviews, rated 4.9 to 5.0 |
| L | [Parametric double-sided tape cable mount](https://www.printables.com/model/761475-parametric-double-sided-tape-cable-mount) | Printables | CC BY-NC-SA 4.0 | Yes | Any, parametric | Parametric; example sized for 19 mm tape | 48 downloads, no makes |
| M | [Ethernet wall clip](https://www.printables.com/model/1309669-ethernet-wall-clip) | Printables | CC BY 4.0 | Yes | Not stated | Small flat plate | 21 downloads, no makes |
| N | [Parametric cable clip](https://makerworld.com/en/models/2427359) | MakerWorld | Not confirmed | Not confirmed | Any, parametric | Thickness only | 2 reviews at 3.5; one says the cable falls out |

- **J** is the nearest thing to a standard: by far the most reviewed, with an exact 6 mm size. In
  its photo it is a chunky block about twice the height of the cable, so it will show.
- **K** is the only one built round a stated tape pad and sized for Cat6. Its photo shows a flat
  plate with a rounded hook about one cable width high: lower than J, still a visible bump. Its
  6.5 mm size may be loose on a cable nearer 6 mm.
- **L** is the least visible of everything surveyed: a low arch taped down over the cable, with
  nothing standing proud. It does not snap; the tape is what holds the cable. Worth trying as a
  second minimal design alongside the hidden-back C clip.
- **M** is a short channel on a small plate, low profile, with no stated cable size.
- **N** needs tree supports and has a poor review. Not worth printing.
- J, K and N list the H2C in their print profiles. E, from the first table, can be taped but is
  bulkier than J or K and keeps a visible screw hole.
- A MakerWorld "renter-friendly" clip set seen in search turned out to be for flat cable only.

## Gaps

- **Inside versus outside corners.** F, G and H bend the cable in the plane of a flat plate. None
  says how that maps onto a horizontal run turning each kind of wall corner.
- **Door frame.** The adhesive candidates above would work on a frame, but none is minimal and
  none is designed for sun or heat.
- **Whimsical.** Searches for birds, snails, mice and vines found nothing usable. The one adjacent
  model read, a [leafy plant tie](https://makerworld.com/en/models/1523014), is not a wall clip
  and its licence forbids altering it.
- **No dominant model.** Download counts are spread across many clips; there is no single clip
  that everyone prints for this cable size.

## Verdict

| Use | Verdict | Reason |
| --- | --- | --- |
| Baseline print | **J at 6 mm**, with K at 6.5 mm beside it if there is room on the plate | J is what most people print and has the exact size; K is lower and built for a tape pad |
| Straight runs | Design our own, in two shapes | Nothing published hides behind the cable. Try the hidden-back C clip and a low taped arch after L |
| Corners | Design our own, using F's radius rule | F proves the 4x rule prints flat; the inside and outside cases are unsolved |
| Door frame | Design our own | Published adhesive clips are bulky and not designed for heat |
| Whimsical | Design our own | The category is effectively unserved |

Licence consequences if we do remix: anything derived from A or F must stay non-commercial and
share-alike; D needs attribution and is non-commercial; G is unrestricted; H may not be remixed.

## Seen but not read

Search results only, none opened, listed so they are not rediscovered from scratch:
"Electric Wire Wall Mount - Parametric" and "Ultimate Parametric Pipe & Cable Clip" on
MakerWorld; a Cat6 wall-mount clip with a zip-tie channel on Printables; MakerWorld cable guides
claiming 4x and 5x bend radii.
