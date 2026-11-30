#!/usr/bin/env python3
"""v6 step 15 (run once, kipy, through tools/v6/v6_15_fab_cleanup.sh): manufacturing clean-up of the routed baseboard
(user 2026-11-30, "go ahead with the cleanup"; STATUS.md "Next, before ordering", item 1).

  tools/p2k/bin/kipy tools/v6/v6_15_fab_cleanup.py dangling DRC.json KEEP   delete what DRC flags as dangling
  tools/p2k/bin/kipy tools/v6/v6_15_fab_cleanup.py finish              U16, reference labels, fiducials

dangling: DRC (zones refilled, the board's rules) decides, not pcbnew's connectivity test, which also calls a stub
  ending in a pour dangling. The driver repeats DRC + delete until none is left (deleting one piece of a chain can
  leave the next one dangling).
finish:
  1. U16: its graphics carry 1 nm rounding from the v5 turn (-135 -> -90 degrees), which DRC reports as a library
     mismatch; the offsets from the footprint origin are snapped to 1 um (the library values have 3 decimals).
  2. Reference labels that lie on a pad (any footprint, same side), on another footprint's silkscreen, on another
     label or within 0.3 mm of the board edge move to the nearest free spot around their footprint (same angle
     first, then turned 90 degrees, within 4 mm of the footprint). Labels with no free spot stay and are listed.
  3. Fiducials: 3 per side (Fiducial_1mm_Mask2mm from the KiCad library, board-only, out of BOM and placement files)
     on free spots near the board corners spanning the largest triangle. Free = no pad, track, via or hole of that
     side within 1.6 mm, no courtyard, no rule area, no silkscreen within 1.2 mm, 3 mm from the edge.
Vias need no change: all are 0.457 / 0.3 mm or larger (JLC 6 layers: 0.15 mm drill, 0.25 mm pad).
Silkscreen graphics over pads (the 35 mm snap-in caps' polarity hatch, library graphics against the Proteus pads)
are left to the plot: the Gerbers are plotted with the solder mask subtracted from the silkscreen.
"""
import itertools
import json
import math
import os
import sys

import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOARD = os.environ.get("V6_BOARD", os.path.join(ROOT, "kicad", "ac_psu.kicad_pcb"))   # V6_BOARD: trial copy
IU, MM = pcbnew.FromMM, pcbnew.ToMM
SEED = 6016
FID_CRT = 1.3    # courtyard radius of Fiducial_1mm_Mask2mm with its line (checked when loading it)


def ipc(p):
    return f"({MM(p.x):.2f}, {-MM(p.y):.2f})"


def unconnected(b):
    b.BuildConnectivity()
    return b.GetConnectivity().GetUnconnectedCount(False)


def dangling(report, keepfile):
    """Delete what DRC flags as dangling, but never a piece whose removal opens a connection (pcbnew's ratsnest
    on the filled board): a track can pass through a via in its middle that carries the real link (U7B-- at
    (104.5, 10.3)) while DRC calls the track's far end dangling. Kept pieces are listed in keepfile and skipped
    in later rounds."""
    rep = json.load(open(report))
    keep = set(open(keepfile).read().split()) if os.path.exists(keepfile) else set()
    flagged = {i["uuid"]: i["description"] for v in rep["violations"]
               if v["type"] in ("track_dangling", "via_dangling") for i in v["items"] if i["uuid"] not in keep}
    b = pcbnew.LoadBoard(BOARD)
    base = unconnected(b)
    ok = []
    for u in flagged:                # one at a time on a fresh load: KiCad 10's Python has no safe undo
        b = pcbnew.LoadBoard(BOARD)
        for t in list(b.GetTracks()):
            if t.m_Uuid.AsString() in ok or t.m_Uuid.AsString() == u:
                b.Delete(t)
        if unconnected(b) > base:
            keep.add(u)
            print(f"  kept {flagged[u]}: removing it opens a connection")
        else:
            ok.append(u)
    b = pcbnew.LoadBoard(BOARD)
    for t in list(b.GetTracks()):
        if t.m_Uuid.AsString() in ok:
            a = t.GetPosition() if t.Type() == pcbnew.PCB_VIA_T else t.GetStart()
            e = "" if t.Type() == pcbnew.PCB_VIA_T else f" - {ipc(t.GetEnd())}"
            print(f"  removed {flagged[t.m_Uuid.AsString()]} at {ipc(a)}{e}")
            b.Delete(t)
    assert unconnected(b) == base
    pcbnew.SaveBoard(BOARD, b)
    open(keepfile, "w").write("\n".join(sorted(keep)))
    print(f"  {len(ok)} dangling tracks / vias removed, {len(keep)} kept")


def trim(keepfile):
    """A kept dangling track (its link runs through a via or pad in its middle) is cut back to that link point:
    its free end moves to the nearest same-net via / pad / track end on the segment."""
    keep = set(open(keepfile).read().split()) if os.path.exists(keepfile) else set()
    b = pcbnew.LoadBoard(BOARD)
    base = unconnected(b)
    for t in list(b.GetTracks()):
        if t.m_Uuid.AsString() not in keep or t.Type() != pcbnew.PCB_TRACE_T:
            continue
        net, a, e = t.GetNetCode(), t.GetStart(), t.GetEnd()
        pts = [v.GetPosition() for v in b.GetTracks() if v.GetNetCode() == net and v.Type() == pcbnew.PCB_VIA_T]
        pts += [p.GetPosition() for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() == net]
        for o in b.GetTracks():
            if o.GetNetCode() == net and o.Type() == pcbnew.PCB_TRACE_T and o is not t \
                    and o.m_Uuid.AsString() != t.m_Uuid.AsString() and o.IsOnLayer(t.GetLayer()):
                pts += [o.GetStart(), o.GetEnd()]
        free = [q for q in (a, e) if not any(math.hypot(q.x - p.x, q.y - p.y) < IU(0.01) for p in pts)]
        if len(free) != 1:
            print(f"  trim {t.GetNetname()} at {ipc(a)} - {ipc(e)}: {len(free)} free ends, left")
            continue
        fe = free[0]
        other = e if fe == a else a
        L = math.hypot(e.x - a.x, e.y - a.y)
        best = None
        for p in pts:
            u = ((p.x - a.x) * (e.x - a.x) + (p.y - a.y) * (e.y - a.y)) / (L * L)
            d = abs((p.x - a.x) * (e.y - a.y) - (p.y - a.y) * (e.x - a.x)) / L
            if 0 < u < 1 and d < IU(0.01) and math.hypot(p.x - other.x, p.y - other.y) > IU(0.01):
                dd = math.hypot(p.x - fe.x, p.y - fe.y)
                if best is None or dd < best[0]:
                    best = (dd, p)
        if best is None:
            print(f"  trim {t.GetNetname()} at {ipc(a)} - {ipc(e)}: no link point on the segment, left")
            continue
        old = ipc(fe)
        (t.SetStart if fe == a else t.SetEnd)(pcbnew.VECTOR2I(best[1].x, best[1].y))
        print(f"  trimmed {t.GetNetname()} on {t.GetLayerName()}: free end {old} -> {ipc(best[1])}")
    assert unconnected(b) == base
    pcbnew.SaveBoard(BOARD, b)


# ---------------------------------------------------------------- finish
def snap_u16(b):
    f = b.FindFootprintByReference("U16")
    o = f.GetPosition()

    def s(p):
        return pcbnew.VECTOR2I(o.x + round((p.x - o.x) / 1000) * 1000, o.y + round((p.y - o.y) / 1000) * 1000)
    n = 0
    for g in f.GraphicalItems():
        if g.GetClass() != "PCB_SHAPE":
            continue
        if g.GetShape() == pcbnew.SHAPE_T_POLY:
            ps = g.GetPolyShape()
            for k in range(ps.OutlineCount()):
                ol = ps.Outline(k)
                for i in range(ol.PointCount()):
                    ol.SetPoint(i, s(ol.CPoint(i)))
        else:
            g.SetStart(s(g.GetStart()))
            g.SetEnd(s(g.GetEnd()))
        n += 1
    print(f"U16: {n} graphics snapped to 1 um")


class Grid:
    def __init__(self, cell=2.0):
        self.c, self.cells = IU(cell), {}

    def keys(self, bb):
        for i in range(bb.GetX() // self.c, bb.GetRight() // self.c + 1):
            for j in range(bb.GetY() // self.c, bb.GetBottom() // self.c + 1):
                yield i, j

    def add(self, bb, item):
        for k in self.keys(bb):
            self.cells.setdefault(k, []).append(item)

    def near(self, bb):
        seen = set()
        for k in self.keys(bb):
            for it in self.cells.get(k, ()):
                if id(it) not in seen:
                    seen.add(id(it))
                    yield it


def rect(bb, grow=0):
    g = IU(grow)
    return pcbnew.BOX2I(pcbnew.VECTOR2I(bb.GetX() - g, bb.GetY() - g), pcbnew.VECTOR2L(bb.GetWidth() + 2 * g,
                                                                                       bb.GetHeight() + 2 * g))


def shape_rect(bb):
    return pcbnew.SHAPE_RECT(bb)


def move_labels(b):
    outline = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(outline, False)
    edges = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    out = []
    for back in (False, True):
        silk = pcbnew.B_SilkS if back else pcbnew.F_SilkS
        cu = pcbnew.B_Cu if back else pcbnew.F_Cu
        pads, gfx, refs = Grid(), Grid(), Grid()
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.IsOnLayer(cu):
                    sh = p.GetEffectiveShape(cu)
                    pads.add(rect(p.GetBoundingBox(), 0.2), (f.GetReference(), sh))
            for g in f.GraphicalItems():
                if g.GetLayer() == silk and g.GetClass() == "PCB_SHAPE":
                    gfx.add(g.GetBoundingBox(), (f.GetReference(), g.GetEffectiveShape(silk)))
                elif g.GetLayer() == silk and g.IsVisible():
                    gfx.add(g.GetBoundingBox(), (f.GetReference(), shape_rect(g.GetBoundingBox())))
            if f.Value().IsVisible() and f.Value().GetLayer() == silk:
                gfx.add(f.Value().GetBoundingBox(), (f.GetReference(), shape_rect(f.Value().GetBoundingBox())))
        for d in b.GetDrawings():
            if d.GetLayer() == silk:
                gfx.add(d.GetBoundingBox(), ("", shape_rect(d.GetBoundingBox()) if d.GetClass() != "PCB_SHAPE"
                                             else d.GetEffectiveShape(silk)))
        labels = {}
        for f in b.GetFootprints():
            r = f.Reference()
            if r.IsVisible() and r.GetLayer() == silk:
                labels[f.GetReference()] = (f, r)
                refs.add(r.GetBoundingBox(), [f.GetReference(), r.GetBoundingBox()])
        refbox = {it[0]: it for k in refs.cells for it in refs.cells[k]}

        def bad(ref, bb, m=1.0):
            # m = 0: DRC's own test (silk clearance 0); m = 1: the margins wanted at a new spot
            if any(sh.Collide(shape_rect(bb), IU(0.15 * m)) for _, sh in pads.near(rect(bb, 0.2))):
                return "pad"
            if any(o != ref and sh.Collide(shape_rect(bb), IU(0.1 * m)) for o, sh in gfx.near(rect(bb, 0.1))):
                return "silk"
            if any(it[0] != ref and rect(it[1], 0.1 * m).Intersects(bb) for it in refs.near(rect(bb, 0.1))):
                return "label"
            g = rect(bb, 0.3 * m)
            corners = [pcbnew.VECTOR2I(x, y) for x in (g.GetX(), g.GetRight()) for y in (g.GetY(), g.GetBottom())]
            if not all(outline.Contains(c) for c in corners) or any(
                    e.GetEffectiveShape().Collide(shape_rect(g), 0) for e in edges):
                return "edge"
            return None

        for ref, (f, r) in sorted(labels.items()):
            bb0 = r.GetBoundingBox()
            why = bad(ref, bb0, 0)
            if not why:
                continue
            bbs = [p.GetBoundingBox() for p in f.Pads()] + [g.GetBoundingBox() for g in f.GraphicalItems()
                                                           if g.GetLayer() == silk and g.GetClass() == "PCB_SHAPE"]
            if not bbs:
                continue
            fx0, fy0 = min(q.GetX() for q in bbs), min(q.GetY() for q in bbs)
            fb = pcbnew.BOX2I(pcbnew.VECTOR2I(fx0, fy0), pcbnew.VECTOR2L(max(q.GetRight() for q in bbs) - fx0,
                                                                       max(q.GetBottom() for q in bbs) - fy0))
            pos0, ang0 = r.GetPosition(), r.GetTextAngleDegrees()
            best = None
            for ang in (ang0, (ang0 + 90) % 180):
                r.SetTextAngleDegrees(ang)
                r.SetPosition(pos0)
                bb = r.GetBoundingBox()
                w, h = bb.GetWidth(), bb.GetHeight()
                dx, dy = pos0.x - bb.GetCenter().x, pos0.y - bb.GetCenter().y
                cx, cy = fb.GetCenter().x, fb.GetCenter().y
                cands = []
                for gap in (0.25, 0.75, 1.5, 2.5, 4.0):
                    gp = IU(gap)
                    top, bot = fb.GetY() - gp - h // 2, fb.GetBottom() + gp + h // 2
                    lef, rig = fb.GetX() - gp - w // 2, fb.GetRight() + gp + w // 2
                    for x, y in ((cx, top), (cx, bot), (lef, cy), (rig, cy),
                                 (lef, top), (rig, top), (lef, bot), (rig, bot)):
                        cands.append((x, y))
                    # slide along the sides
                    for t in (-0.5, -0.25, 0.25, 0.5):
                        cands += [(cx + int(t * fb.GetWidth()), top), (cx + int(t * fb.GetWidth()), bot),
                                  (lef, cy + int(t * fb.GetHeight())), (rig, cy + int(t * fb.GetHeight()))]
                for x, y in cands:
                    nb = pcbnew.BOX2I(pcbnew.VECTOR2I(x - w // 2, y - h // 2), pcbnew.VECTOR2L(w, h))
                    if not bad(ref, nb):
                        d = math.hypot(x - bb0.GetCenter().x, y - bb0.GetCenter().y) + (IU(1.0) if ang != ang0 else 0)
                        if best is None or d < best[0]:
                            best = (d, ang, pcbnew.VECTOR2I(x + dx, y + dy), nb)
                if best is not None and best[1] == ang0:
                    break
            if best is None:
                r.SetTextAngleDegrees(ang0)
                r.SetPosition(pos0)
                out.append(f"  {ref}: label on {why}, no free spot within 4 mm; left")
                continue
            _, ang, pos, nb = best
            r.SetTextAngleDegrees(ang)
            r.SetPosition(pos)
            refbox[ref][1] = r.GetBoundingBox()
            refs.add(r.GetBoundingBox(), refbox[ref])
            out.append(f"  {ref}: label on {why}, moved {ipc(pos0)} -> {ipc(pos)}"
                       + (f", turned {ang0:g} -> {ang:g} deg" if ang != ang0 else ""))
    moved = sum(1 for x in out if "moved" in x)
    print(f"reference labels: {moved} moved, {len(out) - moved} left")
    print("\n".join(out))


def add_fiducials(b):
    lib = os.path.join(os.environ["KICAD_MOUNT"], "share", "kicad", "footprints", "Fiducial.pretty")
    name, k, keep, clr = "Fiducial_1mm_Mask2mm", 3, 3.0, 1.6
    rules = [z for z in b.Zones() if z.GetIsRuleArea()]
    e = b.GetBoardEdgesBoundingBox()
    x0, y0, x1, y1 = (MM(v) for v in (e.GetX(), e.GetY(), e.GetRight(), e.GetBottom()))
    outline = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(outline, False)
    n = 0
    for back in (False, True):
        cu, silk = (pcbnew.B_Cu, pcbnew.B_SilkS) if back else (pcbnew.F_Cu, pcbnew.F_SilkS)
        obst = Grid()
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.IsOnLayer(cu) or p.HasHole():
                    obst.add(rect(p.GetBoundingBox(), clr), p.GetEffectiveShape(cu) if p.IsOnLayer(cu)
                             else p.GetEffectiveHoleShape())
            for g in f.GraphicalItems():
                if g.GetLayer() == silk:
                    obst.add(rect(g.GetBoundingBox(), 1.2), shape_rect(rect(g.GetBoundingBox(), 1.2 - clr)))
            for crt in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
                if (crt == pcbnew.B_CrtYd) == back:
                    c = f.GetCourtyard(crt)
                    if not c.IsEmpty():
                        obst.add(rect(c.BBox(), clr), shape_rect(rect(c.BBox(), FID_CRT + 0.1 - clr)))
            for t in (f.Reference(), f.Value()):
                if t.IsVisible() and t.GetLayer() == silk:
                    obst.add(rect(t.GetBoundingBox(), 1.2), shape_rect(rect(t.GetBoundingBox(), 1.2 - clr)))
        for t in b.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() == cu:
                obst.add(rect(t.GetBoundingBox(), clr), t.GetEffectiveShape(cu))
        proto = pcbnew.FootprintLoad(lib, name)
        cb = proto.GetCourtyard(pcbnew.F_CrtYd).BBox()
        assert MM(max(cb.GetWidth(), cb.GetHeight())) / 2 <= FID_CRT + 1e-3, MM(cb.GetWidth())
        spots = []
        y = y0 + keep
        while y <= y1 - keep:
            x = x0 + keep
            while x <= x1 - keep:
                c = pcbnew.VECTOR2I(IU(x), IU(y))
                box = pcbnew.BOX2I(pcbnew.VECTOR2I(IU(x - keep), IU(y - keep)), pcbnew.VECTOR2L(IU(2 * keep), IU(2 * keep)))
                circ = pcbnew.SHAPE_CIRCLE(c, IU(clr))
                if all(outline.Contains(pcbnew.VECTOR2I(bx, by)) for bx in (box.GetX(), box.GetRight())
                       for by in (box.GetY(), box.GetBottom())) \
                        and not any(z.GetLayerSet().Contains(cu) and z.Outline().Contains(c) for z in rules) \
                        and not any(s.Collide(circ, 0) for s in obst.near(rect(pcbnew.BOX2I(c, pcbnew.VECTOR2L(0, 0)), clr))):
                    spots.append((x, y))
                x += 0.5
            y += 0.5
        near = list(dict.fromkeys(min(spots, key=lambda s: math.hypot(s[0] - cx, s[1] - cy))
                                  for cx, cy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))))
        area = lambda a, b_, c: abs((b_[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b_[1] - a[1])) / 2
        chosen = max(itertools.combinations(near, k), key=lambda t: area(*t)) if len(near) > k else near
        for x, y in chosen:
            n += 1
            f = pcbnew.FootprintLoad(lib, name)
            f.SetFPID(pcbnew.LIB_ID(pcbnew.UTF8("Fiducial"), pcbnew.UTF8(name)))
            f.SetReference(f"FID{n}")
            f.SetValue("Fiducial")
            f.SetPosition(pcbnew.VECTOR2I(IU(x), IU(y)))
            b.Add(f)                    # before Flip: flipping a footprint with no board crashes KiCad 10
            if back:
                f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            f.SetBoardOnly(True)
            f.SetExcludedFromBOM(True)
            f.SetExcludedFromPosFiles(True)
            f.Reference().SetVisible(False)
            f.Value().SetVisible(False)
            print(f"  FID{n} {'bottom' if back else 'top'} at ({x:.2f}, {-y:.2f})")
    print(f"fiducials: {n}")


def finish():
    pcbnew.KIID.SeedGenerator(SEED)
    b = pcbnew.LoadBoard(BOARD)
    if any(f.GetReference().startswith("FID") for f in b.GetFootprints()):
        raise SystemExit("v6 step 15 already applied")
    snap_u16(b)
    move_labels(b)
    pcbnew.SaveBoard(BOARD, b)  # KiCad 10's Python: save and reload between the edits and the adds
    b = pcbnew.LoadBoard(BOARD)
    add_fiducials(b)
    pcbnew.SaveBoard(BOARD, b)


if __name__ == "__main__":
    if sys.argv[1] == "dangling":
        dangling(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "trim":
        trim(sys.argv[2])
    elif sys.argv[1] == "finish":
        finish()
    else:
        sys.exit(__doc__)
