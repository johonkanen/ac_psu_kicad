#!/usr/bin/env python3
"""v6 step 18 (run once, kipy): three screws and the copper their head, standoff or lug comes too close to
(REVIEW_CHECKLIST.md section 3, creepage check of 2026-12-05; user 2026-12-05 "move the screws").

  tools/p2k/bin/kipy tools/v6/v6_18_screws.py

Head 6.0 mm on top, standoff 6.4 mm (5.5 mm hexagon across the corners) below, as in v5 step 12; 2.5 mm to PE.
1. PE1 1.2 mm east: the corner of the square FILTER_IN1 pigtail pad (v6, mains side) was 1.72 mm from the head and
   1.52 mm from the standoff.
2. PE8 stays: a 15V track on B.Cu ran round it 1.36 mm from the standoff, and the screw has nowhere to go (the
   track on three sides, the body of C7 0.5 mm south of the head). The track now passes 6.0 mm from the centre
   (2.6 mm from the standoff): along y -42.6, south of the HV keep-out of the DC+ link vias.
3. PEC2 (CTRLGND bond, lug and screw on the bottom) 1.1 mm west, to the edge of its copper area (the barrier strip
   is next): the W1.1 pad (CTRL_W, a transformer lead) was 0.96 mm from the pad, inside a 6 mm lug; now 2.06 mm.
The 2.54 mm track of PE1 is extended to the new centre; pours of other nets give way to 2.5 mm from its head circle
(F.Cu) and standoff circle (B.Cu). Coordinates: IPC frame (Y up), mm.
"""
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "v4"), os.path.dirname(HERE)]
from v4board import Board, F, T, P  # noqa: E402

HEAD, STANDOFF, GAP, MARGIN, ERR = 6.0, 6.4, 2.5, 0.1, F(0.005)
MOVES = {  # ref: (old centre, new centre, layer of the tracks to extend or None, width, pours give way)
    "PE1": ((-51.5, -63.0), (-50.3, -63.0), "F.Cu", 2.54, True),
    "PEC2": ((105.6, -30.75), (104.5, -30.75), None, 0, False),
}

b = Board(7800)
for ref, (old, new, layer, width, pours) in MOVES.items():
    fp = b.fp(ref)
    pos = fp.GetPosition()
    if abs(T(pos.x) - old[0]) > 0.01 or abs(-T(pos.y) - old[1]) > 0.01:
        raise SystemExit(f"v6 step 18: {ref} is not at {old} (already applied?)")
    net = list(fp.Pads())[0].GetNetname()
    fp.SetPosition(P(*new))
    b.log.append(f"{ref} [{net}] moved from {old} to {new}")
    if layer:
        b.track(layer, [old, new], width, net)
    if not pours:
        continue
    for lname, dia in (("F.Cu", HEAD), ("B.Cu", STANDOFF)):
        lid = b.b.GetLayerID(lname)
        r, n = (dia / 2 + GAP + MARGIN) / math.cos(math.pi / 64), 64          # polygon around the circle
        ch = pcbnew.SHAPE_LINE_CHAIN()
        for k in range(n):
            ch.Append(F(new[0] + r * math.cos(2 * math.pi * k / n)), F(-(new[1] + r * math.sin(2 * math.pi * k / n))))
        ch.SetClosed(True)
        obst = pcbnew.SHAPE_POLY_SET()
        obst.AddOutline(ch)
        for z in b.b.Zones():
            if z.GetIsRuleArea() or not z.IsOnLayer(lid) or z.GetNetname() == net:
                continue
            hit = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(lid))
            hit.BooleanIntersection(obst)
            if hit.IsEmpty():
                continue
            z.Outline().BooleanSubtract(obst)
            b.log.append(f"pour '{z.GetZoneName()}' ({lname}, {z.GetNetname()}) gives way to {ref}: {hit.Area() / 1e12:.1f} mm2 of fill")

# 2. the 15V track round PE8 (36.5, -49.0), B.Cu, 0.4 mm: was (7.75, -46.8) - (31.95, -46.8), an arc of short pieces
#    4.77 mm from the centre to (39.1, -44.2), then the diagonal to (48.9, -54.0)
def near(t, a, c):
    s, e = t.GetStart(), t.GetEnd()
    return {(round(T(s.x), 2), round(-T(s.y), 2)), (round(T(e.x), 2), round(-T(e.y), 2))} == {a, c}


def in_box(t):
    s, e = t.GetStart(), t.GetEnd()
    return all(31.9 <= T(q.x) <= 48.95 and -54.05 <= -T(q.y) <= -44.15 for q in (s, e))


is15 = lambda t: t.GetNetname().split("/")[-1] == "15V" and b.b.GetLayerName(t.GetLayer()) == "B.Cu"
n = b.delete_tracks(lambda t: is15(t) and (in_box(t) or near(t, (7.75, -46.8), (31.95, -46.8))))
if n < 30:
    raise SystemExit(f"v6 step 18: only {n} pieces of the 15V track round PE8 found")
net15 = next(t.GetNetname() for t in b.b.GetTracks() if t.GetNetname().split("/")[-1] == "15V")
b.track("B.Cu", [(7.75, -46.8), (30.2, -46.8), (34.4, -42.6), (38.6, -42.6), (48.9, -52.9), (48.9, -54.0)], 0.4, net15)
b.save("v6 step 18: PE1 and PEC2 moved, the 15V track round PE8 moved out")
