#!/usr/bin/env python3
"""v6 step 20 (run once, kipy): T1's isolated pin row fits the measured bobbin (2026-12-08, before the PCB order).

  tools/p2k/bin/kipy tools/v6/v6_20_t1_holes.py

The user measured the 4 + 6 EEL19 bobbin: 12.38 mm over the outside of the two pin rows, so 11.6 ... 11.8 mm centre
to centre with 0.6 ... 0.8 mm pins (diameter not measured); the footprint had 12.5 mm and 0.9 mm holes in the isolated
row. Pads 9 (ISOGND) and 10 (AUX_W2) move 0.6 mm towards the primary row (rows 11.9 mm apart) and become 2.0 mm pads
with 1.3 mm holes. The primary row (1.0 mm holes) stays: a 15V track passes 0.2 mm from pad 2. Each B.Cu track that
ended on an old pad centre gets a 0.6 mm piece to the new one. The 15V_ISO track beside pad 9 moves 0.375 mm west (0.5 mm wide). Same change in tools/gen_footprints.py.
Coordinates: IPC frame (Y up), mm.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "v4"), os.path.dirname(HERE)]
from v4board import Board, F, T  # noqa: E402

LOCAL = {"9": (5.65, -4.05), "10": (5.65, -6.75)}       # footprint frame, as in the library file
WIDTH = {"9": 0.8, "10": 1.0}

b = Board(8000)
fp = b.fp("T1")
for pad in fp.Pads():
    num = pad.GetNumber()
    if num not in LOCAL:
        continue
    if abs(T(pad.GetDrillSize().x) - 1.3) < 0.01:      # the pads were done in a first run (the check found the short)
        b.log.append(f"T1 pad {num}: already moved")
        continue
    if abs(T(pad.GetDrillSize().x) - 0.9) > 0.01:
        raise SystemExit("v6 step 20: T1 pad %s does not have its 0.9 mm hole" % num)
    old = pad.GetPosition()
    pad.SetFPRelativePosition(pcbnew.VECTOR2I(F(LOCAL[num][0]), F(LOCAL[num][1])))
    pad.SetSize(pcbnew.F_Cu, pcbnew.VECTOR2I(F(2.0), F(2.0)))
    pad.SetDrillSize(pcbnew.VECTOR2I(F(1.3), F(1.3)))
    new = pad.GetPosition()
    d = ((T(new.x) - T(old.x)) ** 2 + (T(new.y) - T(old.y)) ** 2) ** 0.5
    if abs(d - 0.6) > 0.01:
        raise SystemExit(f"v6 step 20: pad {num} moved {d:.3f} mm, 0.6 expected")
    o, n = (T(old.x), -T(old.y)), (T(new.x), -T(new.y))
    b.track("B.Cu", [o, n], WIDTH[num], pad.GetNetname())
    b.log.append(f"T1 pad {num} ({pad.GetNetname()}): ({o[0]:.2f}, {o[1]:.2f}) -> ({n[0]:.2f}, {n[1]:.2f}), 2.0 mm pad, 1.3 mm hole")
fp.SetLibDescription(fp.GetLibDescription().replace("(rows 12.5 mm apart)", "(rows 11.9 mm apart, isolated row in 1.3 mm holes: v6 step 20)"))

# The 15V_ISO track R109.1 -> C116.1 on B.Cu (0.8 mm, at x 91.9) would touch the new pad 9 (edge at x 92.05). It goes
# 0.375 mm west and is 0.5 mm wide: 0.275 mm from R109 pad 2 (ISOGND, edge x 91.0) and from pad 9. (A first try at
# x 91.4, 0.6 mm wide, was 0.10 mm from R109 pad 2: its pieces are removed here too.)
OLD = [(90.3, -32.59), (91.9, -33.2), (91.9, -36.4), (93.0, -38.95)]
TRY = [(90.3, -32.59), (91.4, -33.3), (91.4, -36.6), (93.0, -38.95)]
pairs = [{p, q} for pts in (OLD, TRY) for p, q in zip(pts, pts[1:])]


def ends(t):
    s, e = t.GetStart(), t.GetEnd()
    return {(round(T(s.x), 2), round(-T(s.y), 2)), (round(T(e.x), 2), round(-T(e.y), 2))}


n = b.delete_tracks(lambda t: t.GetNetname() == "15V_ISO" and t.GetLayerName() == "B.Cu" and ends(t) in pairs)
if n != 3:
    raise SystemExit(f"v6 step 20: {n} of 3 old 15V_ISO pieces found")
b.track("B.Cu", [(90.3, -32.59), (91.525, -33.3), (91.525, -36.6), (93.0, -38.95)], 0.5, "15V_ISO")
b.save("v6 step 20: T1 isolated pin row 0.6 mm towards the primary row, 1.3 mm holes")
