#!/usr/bin/env python3
"""v6 step 28 (run once, kipy): 2.5 mm local clearance back on the pads of J5S and FILTER_IN1, and the values of
tools/v6/v6_parts.py VALUES_28.

  tools/p2k/bin/kipy tools/v6/v6_28_terminal_gaps.py

Step 25 swapped the two footprints without the pads' local clearance: the GND pour on In4.Cu came to 0.30 mm from the
switch node SW_AFE_1 at J5S (review of 2026-12-26). The other terminals (J31 ... J42, J5, J7, J7S, J9, J10) kept theirs.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v6_parts as V  # noqa: E402
from v6_edit import Board, F  # noqa: E402

b = Board(8800)
for ref in ("J5S", "FILTER_IN1"):
    for p in b.fp(ref).Pads():
        if p.GetLocalClearance() is not None:
            raise SystemExit("v6 step 28: already applied")
        p.SetLocalClearance(F(2.5))
    b.log.append(f"{ref}: 2.5 mm local clearance on its pads")
for ref, (old, new, note) in V.VALUES_28.items():
    if b.comps[ref]["value"] != new:
        raise SystemExit(f"{ref}: the schematic says {b.comps[ref]['value']}, not {new}")
    b.set_value(ref, new)
b.save("v6 step 28: terminal clearances, C16 / C39 4.7u")
