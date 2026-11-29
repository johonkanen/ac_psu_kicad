#!/usr/bin/env python3
"""Neck of the INDUCTOR_OUTPUT B.Cu copper between the D-port track landing (block B, east of CM3-2) and the body of
pour 14 (kipy, refilled board; v6 steps 11 / 12).

  tools/p2k/bin/kipy tools/v6/route/io_neck.py BOARD

The union of the INDUCTOR_OUTPUT B.Cu fills (pour 14 + 'v6 INDUCTOR_OUTPUT link B.Cu'), tracks and pads is eroded by d
until its largest outline (the pour body) no longer reaches into the landing box; the neck is 2 d. A track thinner
than the neck vanishes first, so it does not count.
"""
import sys

import pcbnew

F = pcbnew.FromMM
IO = "/05 VSI/INDUCTOR_OUTPUT"
BOX = (-67.5, 43.0, -61.5, 50.5)       # the landing area: link zone east of CM3-2, round the track end (-66.25, 44)


def box_poly():
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in ((BOX[0], BOX[1]), (BOX[2], BOX[1]), (BOX[2], BOX[3]), (BOX[0], BOX[3])):
        ch.Append(F(x), F(-y))
    ch.SetClosed(True)
    ps = pcbnew.SHAPE_POLY_SET()
    ps.AddOutline(ch)
    return ps


def copper(b):
    bc = pcbnew.B_Cu
    u = pcbnew.SHAPE_POLY_SET()
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.GetNetname() == IO and z.IsOnLayer(bc):
            u.BooleanAdd(z.GetFilledPolysList(bc))
    for t in b.GetTracks():
        if t.Type() != pcbnew.PCB_VIA_T and t.GetNetname() == IO and t.GetLayer() == bc:
            t.TransformShapeToPolygon(u, bc, 0, F(0.005), pcbnew.ERROR_INSIDE)
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == IO and p.IsOnLayer(bc):
                p.TransformShapeToPolygon(u, bc, 0, F(0.005), pcbnew.ERROR_INSIDE)
    u.Simplify()
    return u


def joined(u, d):
    e = pcbnew.SHAPE_POLY_SET(u)
    if d > 0:
        e.Inflate(-F(d), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, F(0.005))
    if not e.OutlineCount():
        return False
    k = max(range(e.OutlineCount()), key=lambda i: e.Outline(i).Area())
    one = pcbnew.SHAPE_POLY_SET()
    one.AddOutline(e.Outline(k))
    for h in range(e.HoleCount(k)):
        one.AddHole(e.Hole(k, h))
    one.BooleanIntersection(box_poly())
    return one.OutlineCount() > 0


def main():
    u = copper(pcbnew.LoadBoard(sys.argv[1]))
    if not joined(u, 0.0):
        sys.exit("io_neck: the landing box and the pour body are not joined")
    lo, hi = 0.0, 3.0
    for _ in range(22):
        m = (lo + hi) / 2
        if joined(u, m):
            lo = m
        else:
            hi = m
    print(f"io_neck: {2 * lo:.2f} mm (landing box x {BOX[0]} .. {BOX[2]}, y {BOX[1]} .. {BOX[3]} to the body of pour 14)")


if __name__ == "__main__":
    main()
