## CAD work in tools/fab

- **Millimetres everywhere.** No unit conversions, no inches.
- **The `.py` under `models/` is the source of truth.** STEP and STL in `build/` are outputs:
  regenerate them, never edit them, never commit them. The same goes for 3MF and G-code.
- **Change parameters, not geometry, where a parameter exists.** Add a parameter before
  hard-coding a number that describes the real world (a cable, a wall, a filament).
- **Every model gets tests** for: exactly one valid solid, bounding box, and whatever makes it fit
  (a clearance that must stay open, a mouth that must stay narrower than the cable).
  `dotf fab test` must pass before a model is called done.
- **Say how it prints.** Each model's docstring states the print orientation and why, and any
  clearance it assumes.
- **A valid solid is not a working part.** Do not say a part fits, snaps or holds until someone has
  printed it and tried it. Unproven dimensions stay marked NOT DIMENSIONALLY VALIDATED.
- **Never send a print.** No G-code upload, no printer discovery, no MQTT, no LAN access codes,
  no firmware or network-mode changes. Slicing, preview and sending are done by a person in
  Bambu Studio.
- **Third-party models are not committed.** Keep the link and the licence; keep the files outside
  the repo.
- Use build123d APIs that exist in the pinned version. Run the code; do not guess an API name.
