#!/usr/bin/env python3
"""Export a board as plain part boxes for tools/mech/build_scene.py (run with tools/p2k/bin/kipy).

  tools/p2k/bin/kipy tools/mech/export_parts.py BOARD.kicad_pcb OUT.json

Coordinates: x = KiCad x, y = -KiCad y (mm). Per footprint: ref, value, footprint name, side (F / B), through-hole
flag, the courtyard box (pads box if there is no courtyard), the pad box and the body outline on the fabrication layer
("fab", None if there is none; used by build_step.py).
"""
import json
import sys

import pcbnew

T = pcbnew.ToMM


def bbox_of(shape_boxes):
    xs0, ys0, xs1, ys1 = zip(*shape_boxes)
    return [round(min(xs0), 3), round(min(ys0), 3), round(max(xs1), 3), round(max(ys1), 3)]


def box(bb):
    return (T(bb.GetX()), -T(bb.GetBottom()), T(bb.GetRight()), -T(bb.GetY()))


def main(src, out):
    b = pcbnew.LoadBoard(src)
    e = b.GetBoardEdgesBoundingBox()
    parts = []
    for f in b.GetFootprints():
        pads = [box(p.GetBoundingBox()) for p in f.Pads()]
        cy = []
        for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            ps = f.GetCourtyard(layer)
            if ps.OutlineCount():
                cy.append(box(ps.BBox()))
        if not cy and not pads:
            continue
        fab = []
        for g in f.GraphicalItems():
            if g.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab) and g.GetClass() == "PCB_SHAPE":
                x0, y0, x1, y1 = box(g.GetBoundingBox())
                w = T(g.GetWidth()) / 2                       # line centre, not its outer edge
                fab.append((x0 + w, y0 + w, x1 - w, y1 - w))
        th = any(p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) for p in f.Pads())
        parts.append({"ref": f.GetReference(), "value": f.GetValue(), "fp": str(f.GetFPID().GetLibItemName()),
                      "side": "B" if f.IsFlipped() else "F", "th": th, "pos": [round(T(f.GetPosition().x), 3), round(-T(f.GetPosition().y), 3)],
                      "rot": f.GetOrientationDegrees(), "box": bbox_of(cy or pads), "pads": bbox_of(pads) if pads else None,
                      "fab": bbox_of(fab) if fab else None})
    json.dump({"board": src, "edge": [round(v, 3) for v in box(e)], "parts": parts}, open(out, "w"))
    print("exported", out, len(parts), "parts, edge", [round(v, 2) for v in box(e)])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
