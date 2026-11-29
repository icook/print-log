"""Step 2: impact factor from step 1's delta_st.   python probes/impact/step2.py [size]

Mass m dropped h onto a linear spring of static deflection delta_st (under the weight W):
    peak force = W (1 + sqrt(1 + 2 h / delta_st)).
The elastic model is linear, so peak tension scales with the same factor.
"""

import json
import sys
from math import sqrt
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "build" / "probes" / "impact"
HEIGHTS = (0, 10, 30, 60, 100)
# ASSUMED PLA figures, for a ranking only. The repo has none in MPa (materials.py has PETG alone); README says a print
# resists tension across its layers about half as well as in them. 50 MPa is a typical published tensile figure.
IN_LAYER, ACROSS = 50.0, 25.0


def factor(h: float, delta: float) -> float:
    return 1 + sqrt(1 + 2 * h / delta)


def main(size: str = "1.5") -> None:
    data = json.loads((OUT / f"step1-{size}.json").read_text())
    for pos in ("back", "front"):
        d = data[pos]
        delta = d["delta_st_mean"]
        peak, across = d["anywhere"]
        print(f"\n{pos}: delta_st {delta * 1000:.1f} um (mean over the patch; max {d['delta_st_max'] * 1000:.1f} um), "
              f"static peak {peak:.2f} MPa, across layers {across:.2f} MPa (computed)")
        print("   h mm   factor   force N   peak MPa   across MPa   peak/50   across/25")
        for h in HEIGHTS:
            k = factor(h, delta)
            print(f"  {h:4d}  {k:7.1f}  {k * 6.9:8.0f}  {k * peak:9.1f}  {k * across:11.1f}  {k * peak / IN_LAYER:8.2f}  {k * across / ACROSS:9.2f}")
        need = 30 / 40  # factor 10 -> sqrt(1+2h/d) = 9 -> d = h / 40
        print(f"  for h = 30 mm to stay under factor 10, delta_st must be at least {need:.2f} mm; "
              f"here {delta:.4f} mm, so the saddle is {need / delta:.0f}x too stiff for that")
        # what drop height gives factor 10, and the height at which the scaled across-layer peak reaches 25 MPa
        h10 = 40 * delta
        k25 = ACROSS / across
        h25 = delta * ((k25 - 1) ** 2 - 1) / 2
        print(f"  factor 10 at h = {h10:.2f} mm; scaled across-layer peak reaches {ACROSS:g} MPa at factor {k25:.1f}, h = {h25:.2f} mm")


def contact_rows() -> None:
    """Same formula with the contact model's delta_st (step 3, front position). Seating and slip are not a recoverable
    spring, so this is shakier still; it is shown only to see how far the factor moves with a softer saddle."""
    print("\nfront position, delta_st from step 3 (computed; patch mean):")
    print("   model              delta_st um   h=10   h=30   h=60   h=100  (factor)")
    for name, d in (("glued, step 1", 33.3), ("tie, step 3", 61.9), ("contact, seated", 206.6), ("contact, as drawn", 1213.9)):
        print(f"  {name:18s} {d:10.1f}  " + "  ".join(f"{factor(h, d / 1000):5.1f}" for h in (10, 30, 60, 100)))


if __name__ == "__main__":

    main(sys.argv[1] if len(sys.argv) > 1 else "1.5")
    contact_rows()
