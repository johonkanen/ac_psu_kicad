#!/usr/bin/env python3
"""v6 step 24 (run once, kipy): the M3 screws (design review 2026-12-23).

  tools/p2k/bin/kipy tools/v6/v6_24_screw_holes.py

1. H1-H4, PE1-PE8, PEC1, PEC2: 3.2 mm holes (were 3.0 mm: JLC's tolerance allows 2.92 mm), pads unchanged.
2. H1-H4 stand on metal standoffs of the earthed chassis, and v5 step 12 / v6 step 18 only cleared the PE screws. Same
   rule now: 2.5 mm from the 6.0 mm head (F.Cu) and the 6.4 mm standoff (B.Cu). Pours give way at H1, H2, H3. At H4
   the 15V track leaves B.Cu for In3.Cu, a GND via moves 1.1 mm west and C28 0.3 mm west.
3. PEC1: three logic tracks ran 2.2 mm from the hole centre, under the screw head. ADASEL2 / GPIO_BYPASS_RLY and
   ADCLK on F.Cu and ISOADA1 on B.Cu now pass 3.2 mm or more from the centre; the GPIO_BYPASS_RLY via moves into its
   pad U15-5 (one more filled via).
Not changed: the pad of J7S is 2.27 mm from the corner of H1's standoff (2.7 mm from its flat).
Coordinates: IPC frame (Y up), mm.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v6_edit import Board, T, at, cut, cut_pours, drop_via, move, swap  # noqa: E402

b = Board(8400)
HOLES = [f"H{i}" for i in range(1, 5)] + [f"PE{i}" for i in range(1, 9)] + ["PEC1", "PEC2"]
swap(b, HOLES, "ac_psu:Terminal_D4.0mm_Drill3.2mm")
HEAD, STANDOFF, GAP = 3.0, 3.2, 2.5
for h in ("H1", "H2", "H3", "H4"):
    cut_pours(b, h, at(b.fp(h)), "", [("F.Cu", HEAD + GAP), ("B.Cu", STANDOFF + GAP)])

# H4: 15V from the via (80.30, -21.65) to C28-1 on In3.Cu, east of the AUX_GATE track at x 74.15
cut(b, "15V", "B.Cu", [((80.30, -21.65), (79.60, -20.95)), ((79.60, -20.95), (79.60, -19.60)), ((79.60, -19.60), (78.40, -18.60)),
                       ((78.40, -18.60), (77.00, -17.60)), ((77.00, -17.60), (75.90, -16.50)), ((75.90, -16.50), (74.45, -16.50))])
move(b, "C28", d=(-0.3, 0.0))
b.track("B.Cu", [(74.15, -16.50), (74.45, -16.50)], 0.5, "15V")
b.via(74.85, -17.45, "15V")
b.via(75.50, -17.45, "15V")
b.track("B.Cu", [(74.85, -16.60), (74.85, -17.45), (75.50, -17.45)], 0.5, "15V")
b.track("In3.Cu", [(80.30, -21.65), (76.10, -17.45), (74.85, -17.45)], 0.8, "15V")
# H4: the GND via of C41
cut(b, "GND", "B.Cu", [((76.50, -8.90), (76.50, -12.00))])
cut(b, "GND", "In2.Cu", [((76.50, -12.00), (76.00, -12.50))])
drop_via(b, "GND", 76.50, -12.00)
b.track("B.Cu", [(76.50, -8.90), (76.50, -10.50), (75.40, -11.60), (75.40, -12.40)], 0.5, "GND")
b.via(75.40, -12.40, "GND")

# PEC1 (51.0, 17.6)
cut(b, "ADASEL2_ISO", "F.Cu", [((53.40, 15.00), (53.75, 14.65)), ((47.10, 21.65), (47.10, 18.25)), ((53.75, 14.65), (53.75, 14.25)),
                               ((47.10, 18.25), (50.35, 15.00)), ((53.75, 14.25), (53.05, 13.55)), ((50.35, 15.00), (53.40, 15.00))])
cut(b, "GPIO_BYPASS_RLY_ISOLATED", "F.Cu", [((53.20, 14.45), (52.95, 14.45)), ((52.95, 14.45), (51.75, 13.25))])
drop_via(b, "GPIO_BYPASS_RLY_ISOLATED", 53.20, 14.45)
b.via(51.77, 13.55, "GPIO_BYPASS_RLY_ISOLATED")
b.track("In3.Cu", [(53.30, 14.55), (52.30, 13.55), (51.77, 13.55)], 0.2, "GPIO_BYPASS_RLY_ISOLATED")
b.track("F.Cu", [(47.10, 21.65), (47.10, 16.70), (49.55, 14.25), (52.60, 14.25), (53.03, 13.82), (53.03, 13.50)], 0.2, "ADASEL2_ISO")
cut(b, "ADCLK_ISO", "F.Cu", [((51.95, 19.90), (54.95, 16.90)), ((49.85, 19.90), (51.95, 19.90))])
for t in [t for t in b.b.GetTracks() if t.GetClass() != "PCB_VIA" and t.GetNetname() == "ADCLK_ISO" and t.GetLayerName() == "F.Cu"
          and max(abs(T(t.GetStart().x) - 49.75), abs(-T(t.GetStart().y) - 19.8)) < 0.2]:
    b.log.append("deleted the stub at the ADCLK_ISO via")
    b.b.Delete(t)
drop_via(b, "ADCLK_ISO", 49.70, 19.75)
cut(b, "ADCLK_ISO", "In3.Cu", [((49.65, 23.90), (49.65, 19.80))])
b.via(49.75, 20.90, "ADCLK_ISO")
b.track("In3.Cu", [(49.65, 23.90), (49.65, 21.00), (49.75, 20.90)], 0.2, "ADCLK_ISO")
b.track("F.Cu", [(49.75, 20.90), (52.60, 20.90), (54.95, 18.55), (54.95, 16.90)], 0.2, "ADCLK_ISO")
cut(b, "ISOADA1_OUT", "B.Cu", [((48.60, 23.10), (52.10, 19.60)), ((52.10, 19.60), (59.55, 19.60))])
b.track("B.Cu", [(48.60, 23.10), (50.50, 21.20), (54.00, 21.20), (55.60, 19.60), (59.55, 19.60)], 0.2, "ISOADA1_OUT")
b.save("v6 step 24: 3.2 mm screw holes, copper clear of the mounting screws and of PEC1")
