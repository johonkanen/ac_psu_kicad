#!/usr/bin/env python3
"""Export a board's copper as plain geometry for tools/review/copper_loss.py.

Run under KiCad's python:  tools/p2k/bin/kipy tools/review/copper_export.py BOARD.kicad_pcb OUT.json

Output (mm, KiCad file coordinates, y down):
  layers: copper layer names top to bottom
  polys[layer][net]: list of [outer, hole, hole, ...], each a list of [x, y]
      (filled zones, tracks and pads; pad drills are not cut out)
  vias: [x, y, drill, top_layer, bottom_layer, net]
  pads: [ref, number, net, x, y, drill (0 = SMD), [layers], [outline per layer]]
"""
import json
import math
import sys

import pcbnew

MM = 1e-6


def chain_pts(ch):
    return [[round(ch.CPoint(i).x * MM, 4), round(ch.CPoint(i).y * MM, 4)] for i in range(ch.PointCount())]


def polyset(ps):
    out = []
    for i in range(ps.OutlineCount()):
        rings = [chain_pts(ps.Outline(i))]
        for k in range(ps.HoleCount(i)):
            rings.append(chain_pts(ps.Hole(i, k)))
        if len(rings[0]) >= 3:
            out.append(rings)
    return out


def stroke(pts, w, n=10):
    """Outline of a polyline of width w with round ends (list of [x, y])."""
    r = w / 2.0
    left, right = [], []
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        d = math.hypot(x1 - x0, y1 - y0)
        if d == 0:
            continue
        nx, ny = -(y1 - y0) / d * r, (x1 - x0) / d * r
        left += [[x0 + nx, y0 + ny], [x1 + nx, y1 + ny]]
        right += [[x0 - nx, y0 - ny], [x1 - nx, y1 - ny]]
    if not left:
        x, y = pts[0]
        return [[x + r * math.cos(2 * math.pi * k / 16), y + r * math.sin(2 * math.pi * k / 16)] for k in range(16)]

    def cap(c, a0):
        return [[c[0] + r * math.cos(a0 - math.pi * k / n), c[1] + r * math.sin(a0 - math.pi * k / n)] for k in range(1, n)]

    a_end = math.atan2(left[-1][1] - pts[-1][1], left[-1][0] - pts[-1][0])
    a_start = math.atan2(right[0][1] - pts[0][1], right[0][0] - pts[0][0])
    return left + cap(pts[-1], a_end) + right[::-1] + cap(pts[0], a_start)


def arc_pts(s, m, e):
    ax, ay, bx, by, cx, cy = s[0], s[1], m[0], m[1], e[0], e[1]
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return [s, e]
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    a0, a1, a2 = (math.atan2(p[1] - uy, p[0] - ux) for p in (s, m, e))
    two = 2 * math.pi
    ccw = (a1 - a0) % two < (a2 - a0) % two
    span = (a2 - a0) % two if ccw else -((a0 - a2) % two)
    n = max(4, int(abs(span) / (math.pi / 24)))
    return [[ux + r * math.cos(a0 + span * k / n), uy + r * math.sin(a0 + span * k / n)] for k in range(n + 1)]


def main():
    board = pcbnew.LoadBoard(sys.argv[1])
    cu = [l for l in board.GetEnabledLayers().CuStack()]
    names = [board.GetLayerName(l) for l in cu]
    polys = {n: {} for n in names}

    def add(layer, net, rings):
        polys[board.GetLayerName(layer)].setdefault(net, []).append(rings)

    for z in board.Zones():
        if z.GetIsRuleArea() or not z.GetNetname():
            continue
        for l in z.GetLayerSet().Seq():
            if l in cu and z.HasFilledPolysForLayer(l):
                for rings in polyset(z.GetFilledPolysList(l)):
                    add(l, z.GetNetname(), rings)

    vias = []
    for t in board.GetTracks():
        net = t.GetNetname()
        if not net:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            top, bot = t.TopLayer(), t.BottomLayer()
            vias.append([p.x * MM, p.y * MM, t.GetDrillValue() * MM, board.GetLayerName(top), board.GetLayerName(bot), net])
            i0, i1 = cu.index(top), cu.index(bot)
            for l in cu[i0:i1 + 1]:
                add(l, net, [stroke([[p.x * MM, p.y * MM]], t.GetWidth(l) * MM)])
            continue
        s, e = t.GetStart(), t.GetEnd()
        s, e = [s.x * MM, s.y * MM], [e.x * MM, e.y * MM]
        if t.Type() == pcbnew.PCB_ARC_T:
            m = t.GetMid()
            pts = arc_pts(s, [m.x * MM, m.y * MM], e)
        else:
            pts = [s, e]
        add(t.GetLayer(), net, [stroke(pts, t.GetWidth() * MM)])

    pads = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            net = p.GetNetname()
            if not net:
                continue
            layers, outlines = [], []
            for l in cu:
                if not p.IsOnLayer(l):
                    continue
                ps = pcbnew.SHAPE_POLY_SET()
                p.TransformShapeToPolygon(ps, l, 0, 5000, pcbnew.ERROR_INSIDE)
                rs = polyset(ps)
                if not rs:
                    continue
                for rings in rs:
                    add(l, net, rings)
                layers.append(board.GetLayerName(l))
                outlines.append(rs[0][0])
            pos = p.GetPosition()
            drill = p.GetDrillSize().x * MM if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else 0.0
            pads.append([fp.GetReference(), p.GetNumber(), net, pos.x * MM, pos.y * MM, drill, layers, outlines])

    bb = board.GetBoardEdgesBoundingBox()
    refs = [[fp.GetReference(), fp.GetPosition().x * MM, fp.GetPosition().y * MM] for fp in board.GetFootprints()]
    json.dump({"board": sys.argv[1], "layers": names, "polys": polys, "vias": vias, "pads": pads, "refs": refs,
               "bbox": [bb.GetX() * MM, bb.GetY() * MM, bb.GetRight() * MM, bb.GetBottom() * MM]},
              open(sys.argv[2], "w"))
    print("exported", sys.argv[2], "layers", names, "vias", len(vias), "pads", len(pads))


if __name__ == "__main__":
    main()
