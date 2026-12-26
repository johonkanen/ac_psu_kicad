#!/usr/bin/env python3
"""v6 step 23 (run once, kipy): a wide ISOPGND strip from the inverter leg B card's DC- terminal J38 to the bulk
capacitors C8 / C61 / C72 (design review 2026-12-23).

  tools/p2k/bin/kipy tools/v6/v6_23_isopgnd_strip.py

On F.Cu the only copper from J38 to the capacitor pour (pour 8) was a 0.6 mm track, about 6 mm long: 8 mOhm of the bus
in one line, 12 A per mm of width at 20 A. A strip 5 mm wide or more replaces it. Room for it:
- ISODC+ pour 11 ended north of C8 in a dead end (nothing is connected to it there): cut back to y 33;
- the GPIO_BYPASS_RLY_ISO track hopped from In2 to B.Cu and back through two vias at (22.1, 38.8) and (24.0, 39.1):
  it now runs straight through on In2;
- the fill keep-out of J37 started at x 25.9; now at x 27.5 (4.2 mm from J37's pads).
Coordinates: IPC frame (Y up), mm.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v6_edit import Board, F, cut, drop_via, pcbnew  # noqa: E402

NAME = "v6 step 23 ISOPGND strip J38 F.Cu"
b = Board(8300)
if any(z.GetZoneName() == NAME for z in b.b.Zones()):
    raise SystemExit("v6 step 23: already applied")
ka = [z for z in b.b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == "v6 block D fill keep-out F.Cu pour 8 J37"]
assert len(ka) == 1, len(ka)
o, n = ka[0].Outline(), 0
for i in range(o.TotalVertices()):
    v = o.CVertex(i)
    if v.x < F(26.5):
        o.SetVertex(i, pcbnew.VECTOR2I(F(27.5), v.y))
        n += 1
b.log.append(f"keep-out '{ka[0].GetZoneName()}': {n} corners from x 25.9 to 27.5")
g = "GPIO_BYPASS_RLY_ISO"
cut(b, g, "B.Cu", [((23.97, 39.06), (22.43, 39.06)), ((22.43, 39.06), (22.14, 38.77))])
drop_via(b, g, 22.14, 38.77)
drop_via(b, g, 23.97, 39.06)
b.track("In2.Cu", [(22.14, 38.77), (22.43, 39.06), (23.97, 39.06)], 0.15, g)
p11 = [z for z in b.b.Zones() if z.GetZoneName() == "Proteus F.Cu pour 11"]
assert len(p11) == 1, len(p11)
box = pcbnew.SHAPE_POLY_SET()
ch = pcbnew.SHAPE_LINE_CHAIN()
for x, y in ((19.0, 33.0), (25.0, 33.0), (25.0, 50.0), (19.0, 50.0)):
    ch.Append(F(x), F(-y))
ch.SetClosed(True)
box.AddOutline(ch)
p11[0].Outline().BooleanSubtract(box)
b.log.append("pour 'Proteus F.Cu pour 11' (ISODC+): dead end x > 19, y > 33 cut off")
net = b.fp("J38").Pads()[0].GetNetname()
b.zone("F.Cu", [(21.0, 47.0), (27.4, 47.0), (27.4, 41.9), (30.5, 41.9), (30.5, 35.6), (21.0, 35.6)], net, NAME, 45, 0.3)
b.save("v6 step 23: ISOPGND strip J38 - capacitors")
