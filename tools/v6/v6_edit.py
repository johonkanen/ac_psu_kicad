"""Helpers of the v6 board steps 22 ... 25 (run under tools/p2k/bin/kipy): swap a footprint in place, move a part,
cut the pours back round a screw. IPC frame (Y up), mm."""
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "v4"), os.path.dirname(HERE)]
from v4board import Board, F, T, P, load_fp  # noqa: E402,F401


def name(fp):
    return str(fp.GetFPID().GetLibItemName())


def at(fp):
    q = fp.GetPosition()
    return round(T(q.x), 3), round(-T(q.y), 3)


def swap(b, refs, fpid, places=None):
    """Replace the footprints of `refs` by `fpid` at the same place, side, angle, nets and schematic link (or at
    places[ref]). Board.Remove breaks later lookups in pcbnew, Delete does not."""
    olds = []
    for ref in refs:
        old = b.fp(ref)
        if name(old) == fpid.split(":")[1]:
            raise SystemExit(f"{ref} already has {fpid} (step already applied?)")
        net = {p.GetNumber(): p.GetNetname() for p in old.Pads()}
        gaps = {}                                       # local clearances live on the board's pads only (step 28)
        for p in old.Pads():
            if p.GetLocalClearance() is not None:
                gaps[p.GetNumber()] = max(p.GetLocalClearance(), gaps.get(p.GetNumber(), 0))
        olds.append((ref, old, net, gaps))
    for ref, old, net, gaps in olds:
        new = load_fp(fpid)
        new.SetReference(ref)
        new.SetValue(b.comps[ref]["value"] if ref in b.comps else old.GetValue())
        new.SetPath(old.GetPath())
        new.SetSheetname(old.GetSheetname())
        new.SetSheetfile(old.GetSheetfile())
        for f_ in (pcbnew.FIELD_T_DATASHEET, pcbnew.FIELD_T_DESCRIPTION):
            new.GetField(f_).SetText(old.GetField(f_).GetText())
        if old.IsBoardOnly():
            new.SetAttributes(old.GetAttributes())
        b.b.Add(new)
        new.thisown = False
        new.SetPosition(old.GetPosition())
        if old.IsFlipped():
            new.Flip(new.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        new.SetOrientation(old.GetOrientation())
        if places and ref in places:
            new.SetPosition(P(*places[ref]))
        for g_new, g_old in ((new.Reference(), old.Reference()), (new.Value(), old.Value())):   # labels as they were
            g_new.SetVisible(g_old.IsVisible())
            if not (places and ref in places):
                g_new.SetPosition(g_old.GetPosition())
                g_new.SetTextAngle(g_old.GetTextAngle())
                g_new.SetTextSize(g_old.GetTextSize())
                g_new.SetTextThickness(g_old.GetTextThickness())
            g_new.SetLayer(g_old.GetLayer())
        for p in new.Pads():
            if net.get(p.GetNumber()):
                p.SetNet(b.net(net[p.GetNumber()]))
            if p.GetNumber() in gaps:
                p.SetLocalClearance(gaps[p.GetNumber()])
        b.log.append(f"{ref}: {name(old)} -> {name(new)} at {at(new)}{' bottom' if new.IsFlipped() else ''}")
    for ref, old, net, gaps in olds:
        b.b.Delete(old)


def move(b, ref, d=(0.0, 0.0), rot=None):
    """Shift a part by d; rot = new absolute angle. Returns its pad centres."""
    fp = b.fp(ref)
    a = at(fp)
    if rot is not None:
        fp.SetOrientationDegrees(rot)
    fp.SetPosition(P(a[0] + d[0], a[1] + d[1]))
    pads = {p.GetNumber(): (round(T(p.GetPosition().x), 3), round(-T(p.GetPosition().y), 3)) for p in fp.Pads()}
    b.log.append(f"{ref}: {a} -> {at(fp)}" + (f", turned to {rot} deg" if rot is not None else "") + f"; pads {pads}")
    return pads


def cut_pours(b, ref, centre, net, rules, margin=0.1):
    """Pours of other nets give way to a screw: rules = [(layer, radius from the centre)]."""
    for lname, rad in rules:
        lid = b.b.GetLayerID(lname)
        r, n = (rad + margin) / math.cos(math.pi / 64), 64
        ch = pcbnew.SHAPE_LINE_CHAIN()
        for k in range(n):
            ch.Append(F(centre[0] + r * math.cos(2 * math.pi * k / n)), F(-(centre[1] + r * math.sin(2 * math.pi * k / n))))
        ch.SetClosed(True)
        obst = pcbnew.SHAPE_POLY_SET()
        obst.AddOutline(ch)
        for z in b.b.Zones():
            if z.GetIsRuleArea() or not z.IsOnLayer(lid) or (net and z.GetNetname() == net):
                continue
            hit = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(lid))
            hit.BooleanIntersection(obst)
            if hit.IsEmpty():
                continue
            z.Outline().BooleanSubtract(obst)
            b.log.append(f"pour '{z.GetZoneName()}' ({lname}, {z.GetNetname()}) gives way to {ref}: {hit.Area() / 1e12:.1f} mm2 of fill")


def is_track(t, net, layer, *ends):
    """Track of `net` on `layer` between the two points (0.02 mm)."""
    s, e = t.GetStart(), t.GetEnd()
    pts = ((T(s.x), -T(s.y)), (T(e.x), -T(e.y)))
    near = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1]) < 0.02
    return t.GetNetname().split("/")[-1] == net and t.GetLayerName() == layer and (
        (near(pts[0], ends[0]) and near(pts[1], ends[1])) or (near(pts[1], ends[0]) and near(pts[0], ends[1])))


def cut(b, net, layer, segs):
    """Delete the listed pieces; every one of them has to be there."""
    for a, c in segs:
        n = b.delete_tracks(lambda t: is_track(t, net, layer, a, c))
        if n < 1:
            raise SystemExit(f"track {net} {layer} {a} - {c} not found (step already applied?)")


def drop_via(b, net, x, y):
    v = [t for t in b.b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname().split("/")[-1] == net
         and math.hypot(T(t.GetPosition().x) - x, -T(t.GetPosition().y) - y) < 0.02]
    if len(v) != 1:
        raise SystemExit(f"via {net} at ({x}, {y}): {len(v)} found")
    b.b.Delete(v[0])
    b.log.append(f"deleted via {net} at ({x}, {y})")
