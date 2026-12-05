#!/usr/bin/env python3
"""v6 step 17 (run once, kipy): the two smallest bus-voltage gaps of the old copper (REVIEW_CHECKLIST.md section 3,
listed 2026-12-05 with tools/v6/route/block_A_hv.py --all; user 2026-12-05 "make the fixes").

  tools/p2k/bin/kipy tools/v6/v6_17_bus_gaps.py

Pours give way, as in v4 fix 14: the zone outline loses what lies within GAP + 0.1 mm of the obstacle.
1. ISODC+ F.Cu pour ("Proteus F.Cu pour 11") around the two through vias of the U2 divider taps, Net-(U2-+) and
   Net-(U2--): the pour's own clearance left 0.15 mm between the ISO bus voltage and nets a few volts from ISOGND.
2. The pour of the opposite bus around the positive pad of four bulk capacitors, 0.55 mm before: PGND B.Cu
   around C11-1 and C12-1 (DC+), ISOPGND F.Cu around C61-1 and C72-1 (ISODC+).
Coordinates: IPC frame (Y up), mm.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "v4"), os.path.dirname(HERE)]
from v4board import Board, F, T  # noqa: E402

GAP, MARGIN, ERR = 2.5, 0.1, F(0.005)
VIAS = [("Net-(U2-+)", 14.18, 29.48), ("Net-(U2--)", 14.07, 27.37)]      # obstacle for ISODC+ on F.Cu
PADS = [("C11", "1", "B.Cu", "PGND"), ("C12", "1", "B.Cu", "PGND"), ("C61", "1", "F.Cu", "ISOPGND"), ("C72", "1", "F.Cu", "ISOPGND")]

b = Board(7700)      # a second run stops below: no pour is left within the gap
short = lambda n: n.split("/")[-1]


def give_way(layer, net, shape, what):
    lid = b.b.GetLayerID(layer)
    obst = pcbnew.SHAPE_POLY_SET(shape)
    obst.Inflate(F(GAP + MARGIN), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, ERR)
    n = 0
    for z in b.b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(lid) or short(z.GetNetname()) != net:
            continue
        hit = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(lid))
        hit.BooleanIntersection(obst)
        if hit.IsEmpty():
            continue
        z.Outline().BooleanSubtract(obst)
        bb = obst.BBox()
        b.log.append(f"pour '{z.GetZoneName()}' ({layer}, {net}) gives way to {what}: {hit.Area() / 1e12:.1f} mm2 of fill, "
                     f"box x {T(bb.GetLeft()):.2f} ... {T(bb.GetRight()):.2f}, y {-T(bb.GetBottom()):.2f} ... {-T(bb.GetTop()):.2f}")
        n += 1
    if not n:
        raise SystemExit(f"v6 step 17: no {net} pour on {layer} within {GAP} mm of {what} (already applied?)")


for net, x, y in VIAS:
    v = [t for t in b.b.GetTracks() if t.GetClass() == "PCB_VIA" and short(t.GetNetname()) == net
         and abs(T(t.GetPosition().x) - x) < 0.02 and abs(-T(t.GetPosition().y) - y) < 0.02]
    if len(v) != 1:
        raise SystemExit(f"v6 step 17: via {net} at ({x}, {y}) not found")
    ps = pcbnew.SHAPE_POLY_SET()
    v[0].TransformShapeToPolygon(ps, pcbnew.F_Cu, 0, ERR, pcbnew.ERROR_OUTSIDE)
    give_way("F.Cu", "ISODC+", ps, f"via {net} ({x}, {y})")
for ref, num, layer, net in PADS:
    pad = next(p for p in b.fp(ref).Pads() if p.GetNumber() == num)
    ps = pcbnew.SHAPE_POLY_SET()
    pad.TransformShapeToPolygon(ps, b.b.GetLayerID(layer), 0, ERR, pcbnew.ERROR_OUTSIDE)
    give_way(layer, net, ps, f"{ref}-{num} [{short(pad.GetNetname())}]")
b.save("v6 step 17: bus pours give way to the U2 tap vias and to four bulk capacitor pads (2.5 mm)")
