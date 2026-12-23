#!/usr/bin/env python3
"""v6 step 25 (run once, kipy): screw terminals for the switch-node wires of the two AFE cards (design review
2026-12-23): FILTER_IN1 (AFE leg 2) and J5S (AFE leg 1) were soldered pigtail holes.

  tools/p2k/bin/kipy tools/v6/v6_25_terminals.py

Both become the M3 press-fit terminal of the power cards (Wuerth 7462810). FILTER_IN1 stays at (-58.5, -68.5). J5S moves
from under the rim of the AFE choke to (10.6, -77.7); the SW_AFE_1 pours on F.Cu and In1.Cu grow east to x 13.6 (their
2.5 mm clearance pushes the DC+ / PGND pours back). Coordinates: IPC frame (Y up), mm.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v6_edit import Board, F, pcbnew, swap  # noqa: E402

b = Board(8500)
swap(b, ["FILTER_IN1", "J5S"], "ac_psu:Wuerth_REDCUBE-PressFit_7462810_M3", {"J5S": (10.6, -77.7)})
for nm in ("v6 SW_AFE_1 F.Cu", "v6 SW_AFE_1 In1.Cu"):
    z = [z for z in b.b.Zones() if z.GetZoneName() == nm]
    assert len(z) == 1, (nm, len(z))
    o, n = z[0].Outline(), 0
    for i in range(o.TotalVertices()):
        v = o.CVertex(i)
        if v.x > F(1.9):
            o.SetVertex(i, pcbnew.VECTOR2I(F(13.6), v.y))
            n += 1
    b.log.append(f"pour '{nm}': {n} corners to x 13.6")
b.save("v6 step 25: FILTER_IN1 and J5S as M3 press-fit terminals")
