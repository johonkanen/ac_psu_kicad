#!/usr/bin/env python3
"""v6 step 16 (run once, kipy): the two narrow power joints found by the 20 A copper-loss check
(REVIEW_CHECKLIST.md section 1, tools/review/copper_loss.py; user 2026-12-01 "fix the three necks").

  tools/p2k/bin/kipy tools/v6/v6_16_necks.py        (zones are refilled with kicad-cli afterwards)

1. INU_CHOKE, J9 -> R91 pad 4 (inverter inductor to its shunt): the only copper was a 2 mm track on In3 (15 um) and
   one via; 4.7 mOhm, 1.9 W at 20 A. A 3.0 mm B.Cu track now joins the two pads directly (5.2 mm between the pads,
   nothing else on B.Cu there). The In3 track and its via stay as a parallel path.
2. ISOPGND to R64 pad 3 (the DAB secondary's return through its shunt): the bus pours of step 4 end at J40
   (x 86.5) and R64 hung on a 0.8 mm B.Cu track, one via and a 2 mm strip of the old F.Cu pour; 13.1 mOhm, 5.3 W
   at 20 A from J40. An F.Cu pour now runs from the bus east past J26 (south of its pins and through the gap to
   J41's 2.5 mm clearance) and along the lane between J41 and R64 into the pad. F.Cu only: B.Cu, In1 and In3 hold
   the ISODC+ bus there, In4 the ISOGND strip, and In2 could only join through vias in the ISODC+ planes.
Coordinates: IPC frame (Y up), mm.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "v4"), os.path.dirname(HERE)]
from v4board import Board  # noqa: E402

ZONE = "v6 step 16 ISOPGND R64 link F.Cu"
b = Board(7600)
if any(z.GetZoneName() == ZONE for z in b.b.Zones()):
    raise SystemExit("v6 step 16 already applied")

# 1. INU_CHOKE: R91 pad 4 (x -82.5 ... -79.6, y 43.45 ... 49.05) to J9 (pad x -74.4 ... -69.4, y 45.9 ... 50.9)
b.track("B.Cu", [(-80.9, 47.45), (-71.9, 47.45)], 3.0, "INU_CHOKE")

# 2. ISOPGND: from the bus end at J40 (overlap x 83 ... 86.5) to R64 pad 3 (x 105.75 ... 108.65, y 41.8 ... 47.4)
b.zone("F.Cu", [(83.0, 69.2), (99.3, 69.2), (99.3, 50.4), (108.65, 50.4), (108.65, 47.0), (83.0, 47.0)],
       "ISOPGND", ZONE, 26, clearance=0.5)
b.save("v6 step 16: INU_CHOKE link on B.Cu, ISOPGND pour to R64")
