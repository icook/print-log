"""The final table of the hammer-saddle ranking: PYTHONPATH=.:tests uv run python probes/resilience/summary.py [coarse fine]."""
import json
import sys

import rank
from studies import hammer_saddle as hs


def row(name, coarse, fine, geo):
    cf, cc = rank.load(name, fine), rank.load(name, coarse)
    if not cf:
        return None
    ev = rank.evaluate(cf)
    gov = min(ev, key=lambda k: ev[k]["h"])
    v, e = cf["places"][gov], ev[gov]
    mv = lambda a, b: 100 * (a / b - 1)  # noqa: E731
    mt = mv(v["tension"], cc["places"][gov]["tension"]) if cc else float("nan")
    ma = mv(v["across"], cc["places"][gov]["across"]) if cc else float("nan")
    settled = abs(mt if e["which"] == "plane" else ma) < 10 if cc else False  # the strength that sets h
    u = e[e["which"]]["U"]
    return dict(name=name, solid=geo["solid"], sliced=geo["sliced"] + geo["extra_sliced"], d=cf["d"], gov=gov, t=v["tension"], a=v["across"],
                at=v["at"], settled=settled, mt=mt, ma=ma, n=min(e["plane"]["n"], e["across"]["n"]), U=u, h=e["h"], which=e["which"])


def main(coarse=1.5, fine=1.0):
    geo = json.loads((rank.OUT / "geometry.json").read_text())
    rows = [r for r in (row(n, coarse, fine, geo[n]) for n in hs.VARIANTS) if r]
    base = rows[0]
    print("name | solid | sliced(+post) | d | place | tens | across | moved% t/a | settled | n | U mJ | h | h/base | rest 1/n | dh per sliced cm3")
    for r in rows:
        ds = r["sliced"] - base["sliced"]
        gain = (r["h"] - base["h"]) / ds if ds > 0.05 else float("nan")
        print(f"{r['name']} | {r['solid']:.2f} | {r['sliced']:.2f} | {r['d']:.4f} | {r['gov']} {[round(c, 1) for c in r['at']]} | {r['t']:.3f} | {r['a']:.3f} | "
              f"{r['mt']:+.0f}/{r['ma']:+.0f} | {'yes' if r['settled'] else 'NO'} | {r['n']:.1f} | {r['U']:.2f} | {r['h']:.2f} ({r['which']}) | "
              f"{r['h'] / base['h']:.1f}x | {1 / r['n']:.3f} | {gain:.1f}")


if __name__ == "__main__":
    main(*[float(a) for a in sys.argv[1:3]])
