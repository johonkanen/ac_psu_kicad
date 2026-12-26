#!/usr/bin/env python3
"""High-voltage gaps on the whole board (kipy): no pair of copper objects closer than the 2.5 mm rule (1.0 mm between two
high-voltage nets) beyond those accepted in lib/v6_hv_gaps.csv, and none of those closer than listed there.

  tools/p2k/bin/kipy tools/v6/hv_gaps.py            exit 1 on a new or narrower pair
  tools/p2k/bin/kipy tools/v6/hv_gaps.py --write    accept the present pairs (read the diff of the list before committing)

The measurement is tools/v6/route/block_A_hv.py. The accepted pairs are the pins of the divider resistors, the current
sense parts and the like, whose own pin pitch is below 2.5 mm.
"""
import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIST = os.path.join(ROOT, "lib", "v6_hv_gaps.csv")
write = "--write" in sys.argv
sys.argv = [sys.argv[0], "--all"]
sys.path.insert(0, os.path.join(ROOT, "tools", "v6", "route"))
import block_A_hv as hv  # noqa: E402

pairs = {}
for layer, a, o, gap, req in hv.check(hv.pcbnew.LoadBoard(os.path.join(ROOT, "kicad", "ac_psu.kicad_pcb"))):
    pos = a[6] or o[6] or (0, 0)
    ends = sorted(f"{x[5]} [{x[0].split('/')[-1]}]" for x in (a, o))
    k = (layer, ends[0], ends[1], f"{pos[0]:.1f}", f"{pos[1]:.1f}")
    pairs[k] = min(gap, pairs.get(k, 99))
if write:
    with open(LIST, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["layer", "a", "b", "x", "y", "gap"])
        w.writerows([*k, f"{g:.2f}"] for k, g in sorted(pairs.items()))
    print(f"hv_gaps: {len(pairs)} pairs written to lib/v6_hv_gaps.csv, smallest {min(pairs.values()):.2f} mm")
    sys.exit(0)
known = {tuple(r[:5]): float(r[5]) for r in list(csv.reader(open(LIST)))[1:]}
bad = [(k, g, known.get(k)) for k, g in sorted(pairs.items()) if k not in known or g < known[k] - 0.03]
for k, g, w in bad:
    print(f"hv_gaps: {k[0]}: {k[1]} - {k[2]} at ({k[3]}, {k[4]}): {g:.2f} mm" + (f", {w:.2f} accepted" if w else ", not in the list"))
print(f"hv_gaps: {len(pairs)} pairs under the rule, {len(bad)} new or narrower: " + ("FAILED" if bad else "OK"))
sys.exit(1 if bad else 0)
