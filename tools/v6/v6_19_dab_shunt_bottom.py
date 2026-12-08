#!/usr/bin/env python3
"""v6 step 19 (run once, kipy): the DAB shunt R64 goes to the bottom side (user 2026-12-07).

  tools/p2k/bin/kipy tools/v6/v6_19_dab_shunt_bottom.py

R64 (FKK5R0020FE, ISOPGND - DAB_GROUND) is flipped top to bottom and set 4.1 mm north, so that its two force pads
lie exactly under their old places (x 105.75 ... 108.65 and 110.65 ... 113.55, y 41.8 ... 47.4). The power copper
stays on F.Cu as it is:
1. a 2.9 mm F.Cu track stands where each top pad was, and 15 vias (0.3 mm drill, 3 x 5) in each pad join it to the
   bottom pad (via in pad, filled and capped like the others; about 0.08 mOhm per pad).
2. The Kelvin pads are now on the north side (y 48.7, 3.55 mm from the ISODC+ pigtail pad J41). Their lines run on
   B.Cu down the 2 mm lane between the force pads (under the shunt body) to two vias at y 40.6 and join the old
   F.Cu lines to R74 / R73 there. Pad 1 (DAB_SHUNT2) stays west: the sign of the measurement is unchanged.
3. The 15V_ISO track on B.Cu that crossed the new pad 3 goes 1.05 mm south-west of its old diagonal instead.
Coordinates: IPC frame (Y up), mm.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "v4"), os.path.dirname(HERE)]
from v4board import Board, F, T, P  # noqa: E402

OLD, NEW = (109.65, 42.55), (109.65, 46.65)
PADS = {"1": (107.2, 48.7), "2": (112.1, 48.7), "3": (107.2, 44.6), "4": (112.1, 44.6)}   # after the move

b = Board(7900)
fp = b.fp("R64")
pos = fp.GetPosition()
if fp.GetLayerName() != "F.Cu" or abs(T(pos.x) - OLD[0]) > 0.01 or abs(-T(pos.y) - OLD[1]) > 0.01:
    raise SystemExit("v6 step 19: R64 is not on the top side at its old place (already applied?)")
fp.Flip(pos, pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
fp.SetPosition(P(*NEW))
net = {}
for pad in fp.Pads():
    q = pad.GetPosition()
    want = PADS[pad.GetNumber()]
    if abs(T(q.x) - want[0]) > 0.01 or abs(-T(q.y) - want[1]) > 0.01 or not pad.IsOnLayer(pcbnew.B_Cu):
        raise SystemExit(f"v6 step 19: pad {pad.GetNumber()} landed at ({T(q.x):.2f}, {-T(q.y):.2f})")
    net[pad.GetNumber()] = pad.GetNetname()
b.log.append(f"R64 flipped to the bottom side, {OLD} -> {NEW}; pads {net}")

# 1. force pads: F.Cu copper where the top pads were, 15 vias per pad
for num in ("3", "4"):
    x, y = PADS[num]
    b.track("F.Cu", [(x, y - 1.35), (x, y + 1.35)], 2.9, net[num])
    for dx in (-0.95, 0.0, 0.95):
        for dy in (-2.2, -1.1, 0.0, 1.1, 2.2):
            b.via(x + dx, y + dy, net[num])

# 2. Kelvin lines: the old F.Cu ends into the top pads go, B.Cu lines in the lane between the force pads
ENDS = {"DAB_SHUNT2": [(109.64, 40.11), (109.22, 40.54), (107.24, 40.54), (107.2, 40.5)],
        "DAB_SHUNT1": [(110.13, 40.11), (110.48, 40.46), (112.06, 40.46), (112.1, 40.5)]}


def ends(t):
    s, e = t.GetStart(), t.GetEnd()
    return {(round(T(s.x), 2), round(-T(s.y), 2)), (round(T(e.x), 2), round(-T(e.y), 2))}


for name, pts in ENDS.items():
    pairs = [{p, q} for p, q in zip(pts, pts[1:])]
    n = b.delete_tracks(lambda t: t.GetNetname() == name and t.GetLayerName() == "F.Cu" and ends(t) in pairs)
    if n != 3:
        raise SystemExit(f"v6 step 19: {n} of 3 old {name} pieces found")
W = 0.1524
b.track("F.Cu", [(109.64, 40.11), (109.25, 40.6)], W, "DAB_SHUNT2")
b.via(109.25, 40.6, "DAB_SHUNT2")
b.track("B.Cu", [(109.25, 40.6), (109.25, 48.2), (108.75, 48.7), PADS["1"]], W, "DAB_SHUNT2")
b.track("F.Cu", [(110.13, 40.11), (110.05, 40.6)], W, "DAB_SHUNT1")
b.via(110.05, 40.6, "DAB_SHUNT1")
b.track("B.Cu", [(110.05, 40.6), (110.05, 48.2), (110.55, 48.7), PADS["2"]], W, "DAB_SHUNT1")

# 3. 15V_ISO on B.Cu, 0.2 mm: via (107.75, 35.85) ... via (101.35, 42.1) ran through (105.7, 41.95) and (103.3, 44.35)


def in_run(t):
    s, e = t.GetStart(), t.GetEnd()
    return (t.GetNetname() == "15V_ISO" and t.GetLayerName() == "B.Cu" and abs(T(t.GetWidth()) - 0.2) < 0.01
            and all(101.3 <= T(q.x) <= 107.8 and 35.8 <= -T(q.y) <= 44.4 for q in (s, e)))


n = b.delete_tracks(in_run)
if n != 19:
    raise SystemExit(f"v6 step 19: {n} pieces of the 15V_ISO run found, 19 expected")
b.track("B.Cu", [(107.75, 35.85), (106.0, 37.6), (104.95, 37.6), (102.2, 40.35), (101.35, 41.2), (101.35, 42.1)],
        0.2, "15V_ISO")
b.save("v6 step 19: DAB shunt R64 on the bottom side")
