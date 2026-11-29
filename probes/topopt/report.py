"""Tables, the headline numbers and the filament-vs-stiffness chart from compare.json.

    uv run --with matplotlib python probes/topopt/report.py
"""

import json
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[2] / "build" / "probes" / "topopt"
CASES = ["front6.9N", "back6.9N", "side5N"]


def main():
    rows = json.loads((OUT / "compare.json").read_text())
    base_solid = next(r for r in rows if r["label"] == "baseline" and r["mode"] == "solid")
    c0 = [base_solid[f"C_{c}"] for c in CASES]
    for r in rows:
        r["S"] = sum(r[f"C_{c}"] / k for c, k in zip(CASES, c0))  # the objective: 3.00 for the baseline solid
        r["vm"] = max(r[f"vm_{c}"] for c in CASES)
        r["vm99"] = max(r[f"vm99_{c}"] for c in CASES)

    def name(r):
        if r["mode"] == "solid":
            return "solid"
        return f"{r['mode']} {int(round(r['infill'] * 100))}%"

    lines = [
        "| shape | printed as | filament cm3 | solid cm3 | front defl um | C front | C back | C side | S (sum/c0) | peak vM MPa | p99 vM | thin % | down mm2 | bad mm2 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['label']} | {name(r)} | {r['filament_cm3']:.2f} | {r['solid_cm3']:.2f} | {1000 * r['defl_front6.9N']:.1f} | "
            f"{r['C_front6.9N']:.3f} | {r['C_back6.9N']:.3f} | {r['C_side5N']:.3f} | {r['S']:.2f} | {r['vm']:.2f} | {r['vm99']:.2f} | "
            f"{100 * r['thin_frac']:.1f} | {r['down_mm2']} | {r['bad_mm2']} |"
        )
    (OUT / "table.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    def logint(xs, ys, x):
        """Log-log interpolation of y at x on points sorted by x; None outside their range."""
        o = np.argsort(xs)
        xs, ys = np.array(xs)[o], np.array(ys)[o]
        if x < xs[0] or x > xs[-1]:
            return None
        return float(np.exp(np.interp(np.log(x), np.log(xs), np.log(ys))))

    print()
    for mode in ("bend", "axial"):
        b = next(r for r in rows if r["label"] == "baseline" and r["mode"] == mode and abs(r["infill"] - 0.15) < 1e-9)
        print(f"== headline, infill model '{mode}' (baseline as printed at 15%: {b['filament_cm3']:.2f} cm3, S {b['S']:.3f}, C front {b['C_front6.9N']:.3f}) ==")
        for fam in ("A", "B", "Aam", "Bam"):
            pts = [r for r in rows if r["group"] == "opt" and r["mode"] == mode and r["label"].split()[1].split("-")[0] == fam]
            if not pts:
                continue
            fs = [r["filament_cm3"] for r in pts]
            for key, nm in (("S", "weighted S"), ("C_front6.9N", "front compliance")):
                ys = [r[key] for r in pts]
                s_eq = logint(fs, ys, b["filament_cm3"])
                f_eq = logint(ys, fs, b[key])
                a = f"{100 * (s_eq / b[key] - 1):+.1f}% compliance at equal filament" if s_eq else "equal filament not bracketed"
                c = f"{100 * (f_eq / b['filament_cm3'] - 1):+.1f}% filament at equal {nm}" if f_eq else "equal stiffness not bracketed"
                print(f"  {fam:3s} {nm:17s}: {a}; {c}")
            best = min(pts, key=lambda r: r["S"] if r["filament_cm3"] <= b["filament_cm3"] else 1e9)
            if best["filament_cm3"] <= b["filament_cm3"]:
                print(f"      stiffest at or under the baseline's filament: {best['label']}  {best['filament_cm3']:.2f} cm3, S {best['S']:.3f}")
            for r in pts:
                print(f"      {r['label']:18s} fil {r['filament_cm3']:.2f}  S {r['S']:.3f}  Cfront {r['C_front6.9N']:.3f}")

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True)
    for ax, mode in zip(axs, ("bend", "axial")):
        series = {}
        for r in rows:
            if r["mode"] not in (mode, "solid"):
                continue
            if r["label"] == "baseline":
                key = "baseline (infill 5, 10, 15 % and solid)"
            elif r["group"] == "cheap":
                key = "cheap alternatives (15 %)" if r["mode"] != "solid" else None
            else:
                key = f"optimised {r['label'].split()[1].split('-')[0]}"
            if key:
                series.setdefault(key, []).append(r)
        style = {"baseline (infill 5, 10, 15 % and solid)": ("k", "o-"), "cheap alternatives (15 %)": ("tab:green", "s"), "optimised A": ("tab:blue", "^-"),
                 "optimised B": ("tab:orange", "v-"), "optimised Aam": ("tab:cyan", "^--"), "optimised Bam": ("tab:red", "v--")}
        for key, rs in series.items():
            rs = sorted(rs, key=lambda r: r["filament_cm3"])
            col, fmt = style.get(key, ("grey", "x"))
            ax.plot([r["filament_cm3"] for r in rs], [r["S"] for r in rs], fmt, color=col, label=key, ms=6)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("filament as sliced, cm3 (assumed skin 1 mm + infill model)")
        ax.set_title(f"infill modulus model: {mode} ({'E 0.15^2' if mode == 'bend' else 'E 0.15'}); solid points too")
        ax.grid(True, which="both", alpha=0.3)
    axs[0].set_ylabel("S = sum of case compliances / baseline solid's (lower = stiffer)")
    axs[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "filament-vs-stiffness.png", dpi=130)


if __name__ == "__main__":
    main()
