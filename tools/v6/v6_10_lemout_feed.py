#!/usr/bin/env python3
"""v6 step 10 (run once, kipy, after step 9): a wide LEMOUT feed to R48 pad 3 (user 2026-11-28, "go with the
recommended widenings"; proposal of reports/v6/v6_9_block_a_tweaks.md).

  tools/p2k/bin/kipy tools/v6/v6_10_lemout_feed.py      (zones are refilled with kicad-cli afterwards)

The full AFE choke current reaches R48's LEMOUT pad (pad 3) on a 2 mm B.Cu track from C21-1, east around FILTER_OUT1
and down to the pad from the east (the sense pads 1 / 2 sit between pad 3 and the LEMOUT pour to the west). This step
adds a LEMOUT zone on B.Cu along that path, 4.6 ... 5.6 mm wide, 2.5 mm from every other net, one priority above the
LEMOUT pour 10 (same net; KiCad flags equal-priority overlaps), below the AFE_CHOKE1 link; it beats only PGND
pour 0 (priority 0), as it would at any priority above 0. The 2 mm track stays as the guaranteed link.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "v4"), os.path.dirname(HERE)]
from v4board import Board, T, F  # noqa: E402

b = Board(6015)
B = b.b
if any(z.GetZoneName() == "v6 LEMOUT feed R48 B.Cu" for z in B.Zones()):
    raise SystemExit("v6 step 10 already applied")
pour10 = next(z for z in B.Zones() if z.GetZoneName().startswith("Proteus B.Cu pour 10"))
r48 = B.FindFootprintByReference("R48")
p3 = next(p for p in r48.Pads() if p.GetNumber() == "3")
assert p3.GetNetname().endswith("LEMOUT"), p3.GetNetname()
c21 = next(p for p in B.FindFootprintByReference("C21").Pads() if p.GetNumber() == "1")
assert c21.GetNetname().endswith("LEMOUT")
px, py = T(p3.GetPosition().x), -T(p3.GetPosition().y)
cx, cy = T(c21.GetPosition().x), -T(c21.GetPosition().y)
# the path of the 2 mm track: along y -44.2 east of C21-1, down x -27, west into pad 3
RECTS = [(cx - 1.2, -46.5, -24.5, -41.9),          # C21-1 east, over the track at y -44.2
         (-29.0, py - 2.8, -24.5, -41.9),          # down along x -27
         (px - 1.45, py - 2.8, -24.5, py + 2.8)]   # west into pad 3 (pad 2.9 x 5.6 mm)
sp = pcbnew.SHAPE_POLY_SET()
for x0, y0, x1, y1 in RECTS:
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ch.Append(F(x), F(-y))
    ch.SetClosed(True)
    sp.AddOutline(ch)
sp.Simplify()
o = sp.Outline(0)
pts = [(round(T(o.CPoint(i).x), 3), round(-T(o.CPoint(i).y), 3)) for i in range(o.PointCount())]
b.zone("B.Cu", pts, p3.GetNetname(), "v6 LEMOUT feed R48 B.Cu", pour10.GetAssignedPriority() + 1, clearance=2.5)
b.log.append(f"R48 pad 3 at ({px:.2f}, {py:.2f}), C21-1 at ({cx:.2f}, {cy:.2f}); priority {pour10.GetAssignedPriority() + 1}")
pcbnew.SaveBoard(B.GetFileName(), B)
print("\n".join(["== v6 step 10: LEMOUT feed to R48 pad 3"] + ["  " + x for x in b.log]))
