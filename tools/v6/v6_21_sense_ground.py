#!/usr/bin/env python3
"""v6 step 21 (run once, kipy): a ground pour under the mains-side voltage sense tracks (user 2026-12-08).

  tools/p2k/bin/kipy tools/v6/v6_21_sense_ground.py

The two input nodes of U1A (the mains voltage amplifier, "vac_in" / ADA2) run 65 mm on In2.Cu from the divider
chains at x -14 to U1 at x 51, side by side 1.5 mm apart (y -23.2 and -24.7), with no copper on In1 or In3 over or
under them; the two middle nodes of the filter-voltage dividers (U1B, ADA3) run beside them (y -18.9 and -21.2). On
the first baseboard the mains voltage reading had seven times the switching noise of the filter voltage reading
(tz100_ac_psu bringup/measurements/2026-12-08_noise).
This step puts a GND pour on In3.Cu (0.1 mm of prepreg under In2) below all four tracks, from the divider end to
U1, and ties it to the GND planes on In1 / In4 with four vias at the amplifier end (one between the pair's two end
vias). In3 and In4 were empty there. The outline keeps 6.0 mm from the centre of mounting hole H3 (34.1, -9.7):
2.8 mm from a 6.4 mm standoff. The track of the filter divider's middle node at x 40.1 runs on the pour's edge.
The tracks themselves are not moved. Coordinates: IPC frame (Y up), mm.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "v4"), os.path.dirname(HERE)]
from v4board import Board  # noqa: E402

NAME = "v6 step 21 In3.Cu GND under the mains sense tracks"
H3, R = (34.1, -9.7), 6.0
ARC = [(round(H3[0] + R * math.cos(math.radians(a)), 2), round(H3[1] + R * math.sin(math.radians(a)), 2))
       for a in (-135, -112.5, -90, -67.5, -45, -22.5, 0)]
PTS = [(-23.0, -14.0)] + ARC + [(40.1, 2.5), (47.6, 2.5), (47.6, -17.0), (38.1, -26.5), (-23.0, -26.5)]
VIAS = [(43.75, -13.9), (46.75, -13.75), (44.0, -5.5), (44.5, 2.0)]

b = Board(8100)
if any(z.GetZoneName() == NAME for z in b.b.Zones()):
    raise SystemExit("v6 step 21: already applied")
b.zone("In3.Cu", PTS, "GND", NAME, 150, clearance=0.5)
for x, y in VIAS:
    b.via(x, y, "GND")
b.save("v6 step 21: GND pour on In3.Cu under the mains voltage sense tracks")
