#!/usr/bin/env python3
"""v6 step 11 (run once, kipy, on the integrated board after block B, 50233ab): the four block B follow-ups the user
approved on 2026-11-29 (block B report reports/v6/blocks/block_B.md, proposals 2, 3, 4 and 6).

  tools/p2k/bin/kipy tools/v6/v6_11_block_b_tweaks.py [--rows OUT.csv]   (zones are refilled with kicad-cli afterwards)

AC_PSU_BOARD selects another board (board_common). Every piece of copper the changes invalidate is listed below by its
exact ends and deleted; the new copper is drawn from fixed points and tested by geo.Ctx before it is added (2.5 mm
high-voltage rule, 1.0 mm between two HV nets, the U4 side-1 nets as one group, domain gaps, pours, keep-outs).

1. C162 (U30 input 1u, 5V_ISOL / ISOGND, bottom) from beside U4 (-99.15, 44.29) to just south of U30's courtyard at
   (-59.0, 45.4), turned 180 degrees: pad 1 (5V_ISOL) right under U30-1, pad 2 (ISOGND) west of it. Two B.Cu tracks
   join it to U30-1 / U30-2 (U30 is through-hole). West of U30 the INDUCTOR_OUTPUT track and the pour 14 tongue
   (change 4) leave no room, east of it lies the ISODC+ pour; U30's body (bottom side) covers its own courtyard.
   Dead: C162's two B.Cu stubs, the 5V_ISOL via and the 5V_ISOL In4 run from it to U30-1 (10 pieces). Kept: the
   ISOGND via at the old C162-2 stub (-98.37, 45.49): it joins U4-5 / C37-1 (In3) to U30-2 (In4), and is tied to
   C37-1 by track. The block B fill keep-outs 'F.Cu 1' / 'B.Cu 1' (round C162 and its two vias) shrink to the
   2.5 mm circle round that via (same names).
2. C37 (U4 decoupling, bottom) 0.2 mm west: C37-2 (3V3_ISO) to R94-2 (ISO_AFE_SDM_RAW_VOLTAGE) 2.34 -> 2.51 mm
   (R94 0.2 mm east gives the same gap but grows its courtyard overlap with D9; C37 west shrinks the one with U4).
   Its tracks end inside the moved pads. 3V3_ISO now runs from C37-2 to U4-8 on B.Cu, east of U4-5 ... U4-7; the
   U4-8 via, its stub and the In4 piece from the C37-2 via to it are deleted. The C37-2 via stays: the ISO link to
   the D port starts there on In4.
3. The In3 rule area "v6 route reserve sdm west run In3" cut to x >= -38 (block B's part, over U30 and the column
   beside it, dropped).
4. A zone "v6 INDUCTOR_OUTPUT link B.Cu" (priority 15, clearance 2.5) over the narrow tongue of pour 14 that the
   INDUCTOR_OUTPUT track from the D port lands in: it joins the track to the body of pour 14 south of CM3-2 / J9
   with its own outline, so a change of pour 14 cannot cut it.
Then fill keep-outs (rule areas that stop zone fills only, as blocks A / B) around every new object or moved pad that
a high-voltage pour of another net comes closer to than the rule.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "route"), os.path.join(os.path.dirname(HERE), "v4")]
import geo  # noqa: E402
from geo import F, T, xy  # noqa: E402
from blocks import block_of  # noqa: E402
from v4board import Board  # noqa: E402

SEED = 7100
FC, IN3, IN4, BC = pcbnew.F_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu
IO, IFI = "/05 VSI/INDUCTOR_OUTPUT", "/05 VSI/INU_FILTER_INPUT"
GROUP = {"INU_SHUNT1", "INU_SHUNT2", "Net-(U4-VIN+)", "Net-(U4-VIN-)", "ISO_AFE_SDM_RAW_VOLTAGE", "Net-(D9-K)"}
PIERCE = {IO, IFI}
TAG = "v6 step 11 (tools/v6/v6_11_block_b_tweaks.py)"

# ---- parts: ref -> (expected position, orientation) before, (position, orientation) after ---------------------
PARTS = {
    "C162": (((-99.146, 44.294), 0.0), ((-59.0, 45.4), 180.0)),
    "C37": (((-93.553, 60.771), 0.0), ((-93.753, 60.771), 0.0)),
}
PADS_AFTER = {
    "C162-1": ("5V_ISOL", (-58.225, 45.4)), "C162-2": ("ISOGND", (-59.775, 45.4)),
    "C37-1": ("ISOGND", (-94.233, 60.771)), "C37-2": ("3V3_ISO", (-93.273, 60.771)),
}
GAP_PADS = (("C37", "2"), ("R94", "2"), 2.5)

# ---- copper the changes invalidate (net, layer, ends) -----------------------------------------------------------
C162_2, C162_1 = (-98.370898, 44.29366), (-99.920898, 44.29366)
V_ISOGND, V_5V = (-98.370898, 45.49366), (-99.920898, 43.09366)
DEAD_TRACKS = [
    # 1. C162: its stubs, the 5V_ISOL run from its via to U30-1
    ("ISOGND", "B.Cu", C162_2, V_ISOGND), ("5V_ISOL", "B.Cu", C162_1, V_5V),
    ("5V_ISOL", "In4.Cu", V_5V, (-93.5, 43.1)), ("5V_ISOL", "In4.Cu", (-93.5, 43.1), (-89.8, 46.8)),
    ("5V_ISOL", "In4.Cu", (-89.8, 46.8), (-83.8, 46.8)), ("5V_ISOL", "In4.Cu", (-83.8, 46.8), (-77.0, 53.6)),
    ("5V_ISOL", "In4.Cu", (-77.0, 53.6), (-70.0, 53.65)), ("5V_ISOL", "In4.Cu", (-70.0, 53.65), (-64.4, 53.65)),
    ("5V_ISOL", "In4.Cu", (-64.4, 53.65), (-61.7, 50.95)), ("5V_ISOL", "In4.Cu", (-61.7, 50.95), (-59.45, 48.7)),
    ("5V_ISOL", "In4.Cu", (-59.45, 48.7), (-59.45, 48.0)), ("5V_ISOL", "In4.Cu", (-59.45, 48.0), (-58.25, 47.584038)),
    # 2. 3V3_ISO: the U4-8 stub and via, the In4 piece from the C37-2 via to it
    ("3V3_ISO", "B.Cu", (-94.065, 65.719999), (-95.6, 66.5)),
    ("3V3_ISO", "In4.Cu", (-93.6, 59.8), (-93.6, 64.5)), ("3V3_ISO", "In4.Cu", (-93.6, 64.5), (-95.6, 66.5)),
]
DEAD_VIAS = [("5V_ISOL", V_5V), ("3V3_ISO", (-95.6, 66.5))]
# kept copper the new copper or the kept via depends on (must exist)
NEED_TRACKS = [
    ("ISOGND", "In3.Cu", (-98.4, 45.5), (-98.370898, 45.49366)),          # C37-1 via -> the kept ISOGND via
    ("ISOGND", "In4.Cu", (-98.370898, 45.49366), (-91.8, 45.5)),          # the kept via -> U30-2
    ("ISOGND", "B.Cu", (-94.033, 60.771), (-95.3, 61.0)),                 # C37-1 -> its via
    ("3V3_ISO", "B.Cu", (-93.073, 60.771), (-93.6, 59.8)),                # C37-2 -> its via
    ("3V3_ISO", "In4.Cu", (-93.6, 59.8), (-93.6, 60.3)),                  # start of the ISO link run
    ("5V_ISOL", "In4.Cu", (-58.25, 47.584038), (-58.2, 47.6)),            # U30-1 -> D2 port (kept)
    (IO, "B.Cu", (-66.25, 44.0), (-66.2, 50.2)),                          # INDUCTOR_OUTPUT, the tongue end
]
NEED_VIAS = [("ISOGND", V_ISOGND), ("3V3_ISO", (-93.6, 59.8))]
KEEPOUTS = {"v6 block B HV keep-out F.Cu 1": "F.Cu", "v6 block B HV keep-out B.Cu 1": "B.Cu"}
RESERVE = ("v6 route reserve sdm west run In3", [(-62.0, 52.6), (5.0, 52.6), (5.0, 60.0), (-62.0, 60.0)],
           [(-38.0, 52.6), (5.0, 52.6), (5.0, 60.0), (-38.0, 60.0)])
# 4. the INDUCTOR_OUTPUT link zone over the tongue of pour 14 (its 2.5 mm clearance shapes the fill)
LINK = ("v6 INDUCTOR_OUTPUT link B.Cu", "B.Cu", 15, 2.5, [(-68.0, 34.0), (-61.5, 34.0), (-61.5, 50.5), (-68.0, 50.5)])
# 3V3_ISO C37-2 -> U4-8: x of the run east of U4-5 ... U4-7, width (first that passes geo.Ctx)
V3_CAND = [(-92.85, 0.2), (-92.8, 0.2), (-92.9, 0.152), (-92.85, 0.152)]


def near(p, q, tol=0.003):
    return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol


def short(n):
    return n.split("/")[-1]


_rule0 = geo.Ctx.rule


def rule(net, onet, lc=0.0):
    if net and onet and short(net) in GROUP and short(onet) in GROUP:
        return max(geo.CLR, lc)
    return _rule0(net, onet, lc)


geo.Ctx.rule = staticmethod(rule)


def fail(msg):
    sys.exit(f"v6_11: {msg}; nothing saved")


def find_track(b, net, layer, a, c):
    hit = []
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T or short(t.GetNetname()) != short(net) or b.GetLayerName(t.GetLayer()) != layer:
            continue
        s, e = xy(t.GetStart()), xy(t.GetEnd())
        if (near(s, a) and near(e, c)) or (near(s, c) and near(e, a)):
            hit.append(t)
    return hit


def find_via(b, net, p):
    return [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and short(t.GetNetname()) == short(net)
            and near(xy(t.GetPosition()), p)]


def outline_pts(z):
    o = z.Outline().Outline(0)
    return [(round(T(o.CPoint(i).x), 3), round(-T(o.CPoint(i).y), 3)) for i in range(o.PointCount())]


def set_outline(z, pts):
    z.Outline().RemoveAllContours()
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in pts:
        ch.Append(F(x), F(-y))
    ch.SetClosed(True)
    z.Outline().AddOutline(ch)


def bbox(pts, m=0.0):
    return (min(p[0] for p in pts) - m, min(p[1] for p in pts) - m, max(p[0] for p in pts) + m,
            max(p[1] for p in pts) + m)


def pad_gap(b, a, c):
    sa, sc = geo.pad(b, *a).GetEffectiveShape(BC), geo.pad(b, *c).GetEffectiveShape(BC)
    lo, hi = 0.0, 5.0
    for _ in range(20):
        m = (lo + hi) / 2
        if sa.Collide(sc, F(m)):
            hi = m
        else:
            lo = m
    return lo


def main():
    rows_out = sys.argv[sys.argv.index("--rows") + 1] if "--rows" in sys.argv else \
        os.path.join(os.path.dirname(os.path.dirname(HERE)), "reports", "v6", "v6_11_copper_rows.csv")
    bo = Board(SEED)
    b = bo.b
    log = bo.log
    rows = []          # (kind, layer, x0, y0, x1, y1, net, note)

    # -- state checks: all or nothing ------------------------------------------------------------------------------
    for ref, ((pos, rot), _) in PARTS.items():
        fp = b.FindFootprintByReference(ref)
        if fp is None or not near(xy(fp.GetPosition()), pos) or abs(fp.GetOrientationDegrees() - rot) > 0.01:
            fail(f"{ref} is not at {pos} / {rot} deg (step applied already, or not the 50233ab board)")
    dead = []
    for n, L, a, c in DEAD_TRACKS:
        h = find_track(b, n, L, a, c)
        if len(h) != 1:
            fail(f"dead track {n} {L} {a}-{c}: {len(h)} found")
        dead.append(h[0])
    for n, p in DEAD_VIAS:
        h = find_via(b, n, p)
        if len(h) != 1:
            fail(f"dead via {n} {p}: {len(h)} found")
        dead.append(h[0])
    for n, L, a, c in NEED_TRACKS:
        if len(find_track(b, n, L, a, c)) != 1:
            fail(f"kept track {n} {L} {a}-{c} missing")
    for n, p in NEED_VIAS:
        if len(find_via(b, n, p)) != 1:
            fail(f"kept via {n} {p} missing")
    kz = {z.GetZoneName(): z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() in KEEPOUTS}
    if len(kz) != len(KEEPOUTS):
        fail(f"keep-outs {sorted(set(KEEPOUTS) - set(kz))} missing")
    rz = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == RESERVE[0]]
    if len(rz) != 1 or outline_pts(rz[0]) != RESERVE[1]:
        fail(f"rule area '{RESERVE[0]}' not found with outline {RESERVE[1]}")
    if any(z.GetZoneName() == LINK[0] for z in b.Zones()):
        fail(f"zone '{LINK[0]}' exists already")
    pour14 = [z for z in b.Zones() if z.GetZoneName() == "Proteus B.Cu pour 14"]
    if len(pour14) != 1 or pour14[0].GetNetname() != IO or pour14[0].GetAssignedPriority() >= LINK[2]:
        fail("pour 14 [INDUCTOR_OUTPUT] not found below the link zone's priority")
    # other-net B.Cu zones that the link zone (higher priority) would beat
    lx0, ly0, lx1, ly1 = bbox(LINK[4])
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(BC) or z.GetNetname() == IO:
            continue
        zb = z.GetBoundingBox()
        if T(zb.GetRight()) > lx0 and T(zb.GetLeft()) < lx1 and -T(zb.GetTop()) > ly0 and -T(zb.GetBottom()) < ly1:
            ol = pcbnew.SHAPE_POLY_SET()
            ch = pcbnew.SHAPE_LINE_CHAIN()
            for x, y in LINK[4]:
                ch.Append(F(x), F(-y))
            ch.SetClosed(True)
            ol.AddOutline(ch)
            ol.BooleanIntersection(z.Outline())
            if ol.OutlineCount():
                fail(f"link zone outline overlaps zone '{z.GetZoneName()}' [{z.GetNetname()}]")
    gap0 = pad_gap(b, *GAP_PADS[:2])

    # -- delete the invalidated copper (area rows: one per piece) ---------------------------------------------------
    for t in dead:
        n = short(t.GetNetname())
        why = "C162 moved to U30" if n == "5V_ISOL" or (n == "ISOGND") else "3V3_ISO C37-2 to U4-8 on B.Cu"
        if t.Type() == pcbnew.PCB_VIA_T:
            x, y = xy(t.GetPosition())
            r = T(t.GetWidth(FC)) / 2 + 0.6
            rows.append(("area", "*", x - r, y - r, x + r, y + r, "", f"{TAG}: {n} via deleted ({why})"))
        else:
            a, c = xy(t.GetStart()), xy(t.GetEnd())
            m = T(t.GetWidth()) / 2 + 0.6
            rows.append(("area", b.GetLayerName(t.GetLayer()), min(a[0], c[0]) - m, min(a[1], c[1]) - m,
                         max(a[0], c[0]) + m, max(a[1], c[1]) + m, "", f"{TAG}: {n} track deleted ({why})"))
        b.Delete(t)
    log.append(f"deleted: {len(DEAD_TRACKS)} tracks, {len(DEAD_VIAS)} vias (5V_ISOL at the old C162, 3V3_ISO at U4-8)")

    # -- 1. / 2. parts -----------------------------------------------------------------------------------------------
    for ref, ((pos, rot), (npos, nrot)) in PARTS.items():
        fp = b.FindFootprintByReference(ref)
        old = [xy(p.GetPosition()) for p in fp.Pads()]
        fp.SetOrientationDegrees(nrot)
        fp.SetPosition(geo.P(*npos))
        new = [xy(p.GetPosition()) for p in fp.Pads()]
        log.append(f"{ref}: ({pos[0]:.3f}, {pos[1]:.3f}) {rot:.0f} deg -> ({npos[0]:.3f}, {npos[1]:.3f}) {nrot:.0f} deg")
        why = "next to U30 (user 2026-11-29)" if ref == "C162" else "0.2 mm west, 2.5 mm from R94-2 (user 2026-11-29)"
        if math_dist(old[0], new[0]) > 5:
            groups = [("old", old), ("new", new)]
        else:
            groups = [("old and new", old + new)]
        for what, pts in groups:
            x0, y0, x1, y1 = bbox(pts, 1.2)
            rows.append(("area", "B.Cu", x0, y0, x1, y1, "", f"{TAG}: {ref} moved {why}: {what} pad place"))
    bad = []
    for tag, (net, want) in PADS_AFTER.items():
        ref, num = tag.split("-")
        p = geo.pad(b, ref, num)
        if p.GetNetname() != net or not near(xy(p.GetPosition()), want, 0.005):
            bad.append(f"{tag} [{p.GetNetname()}] at {xy(p.GetPosition())}, expected [{net}] at {want}")
    if bad:
        fail("pads after the move: " + "; ".join(bad))
    gap1 = pad_gap(b, *GAP_PADS[:2])
    if gap1 < GAP_PADS[2]:
        fail(f"C37-2 to R94-2 {gap1:.3f} mm after the move")
    log.append(f"C37-2 [3V3_ISO] to R94-2 [ISO_AFE_SDM_RAW_VOLTAGE]: {gap0:.3f} -> {gap1:.3f} mm")
    # C37's kept tracks end inside its moved pads
    for n, a, num in [("ISOGND", (-94.033, 60.771), "1"), ("3V3_ISO", (-93.073, 60.771), "2")]:
        if not geo.pad(b, "C37", num).HitTest(geo.P(*a)):
            fail(f"kept {n} track end {a} is outside the moved C37-{num}")

    # -- new copper, tested by geo.Ctx --------------------------------------------------------------------------------
    cx = geo.Ctx(b)
    cx.pierce = set(PIERCE)
    made = []
    pad = lambda r, n: geo.pad_xy(b, r, n)  # noqa: E731

    def line(net, L, pts, w, what):
        err = cx.poly(net, L, pts, w)
        if err:
            fail(f"{short(net)} {what} on {b.GetLayerName(L)}: {err}")
        made.extend(cx.last)
        log.append(f"track {short(net)} {b.GetLayerName(L)} w {w} ({what}): "
                   + " ".join(f"({x:.3f},{y:.3f})" for x, y in pts))
    c1, c2, u1, u2 = pad("C162", "1"), pad("C162", "2"), pad("U30", "1"), pad("U30", "2")
    line("5V_ISOL", BC, [c1, u1], 0.3, "C162-1 to U30-1")
    line("ISOGND", BC, [c2, (c2[0], u2[1] - 0.674), (u2[0] - 0.851, u2[1]), u2], 0.3, "C162-2 to U30-2")
    s, u8 = pad("C37", "2"), pad("U4", "8")
    for x, w in V3_CAND:
        pts = [s, (x, s[1] + (x - s[0])), (x, u8[1] - 0.35), (x - 0.35, u8[1]), u8]
        if cx.poly("3V3_ISO", BC, pts, w, dry=True) is None:
            line("3V3_ISO", BC, pts, w, "C37-2 to U4-8, east of U4-5 ... U4-7")
            break
        log.append(f"3V3_ISO candidate x {x} w {w}: {cx.poly('3V3_ISO', BC, pts, w, dry=True)}")
    else:
        fail("no legal 3V3_ISO B.Cu run from C37-2 to U4-8")

    # -- 1. the C162 keep-outs shrink to the kept ISOGND via ---------------------------------------------------------
    v = find_via(b, "ISOGND", V_ISOGND)[0]
    for name, L in KEEPOUTS.items():
        z = kz[name]
        old = outline_pts(z)
        ps = pcbnew.SHAPE_POLY_SET()
        v.TransformShapeToPolygon(ps, b.GetLayerID(L), F(2.5 + 0.08), F(0.01), pcbnew.ERROR_OUTSIDE)
        ps.Simplify()
        o = ps.Outline(0)
        pts = [(round(T(o.CPoint(i).x), 3), round(-T(o.CPoint(i).y), 3)) for i in range(o.PointCount())]
        set_outline(z, pts)
        x0, y0, x1, y1 = bbox(old)
        rows.append(("area", L, x0, y0, x1, y1, "", f"{TAG}: fill keep-out '{name}' shrunk to the ISOGND via "
                                                       "(old outline; the HV pour fills in again)"))
        log.append(f"fill keep-out '{name}': x {x0:.2f} .. {x1:.2f}, y {y0:.2f} .. {y1:.2f} -> "
                   f"circle r 2.81 round the ISOGND via {V_ISOGND} ({len(pts)} points)")

    # -- 3. the In3 reserve cut to x >= -38 ---------------------------------------------------------------------------
    set_outline(rz[0], RESERVE[2])
    log.append(f"rule area '{RESERVE[0]}': {RESERVE[1]} -> {RESERVE[2]}")

    # -- 4. the INDUCTOR_OUTPUT link zone ----------------------------------------------------------------------------
    name, L, prio, clr, pts = LINK
    z = pcbnew.ZONE(b)
    z.SetLayer(b.GetLayerID(L))
    z.SetNetCode(b.GetNetcodeFromNetname(IO))
    set_outline(z, pts)
    z.SetZoneName(name)
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(F(clr))
    z.SetMinThickness(F(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetFillMode(pcbnew.ZONE_FILL_MODE_POLYGONS)
    z.SetLocked(True)
    b.Add(z)
    z.thisown = False
    x0, y0, x1, y1 = bbox(pts, 0.5)
    rows.append(("unrouted", "*", x0, y0, x1, y1, "", f"{TAG}: zone '{name}' [INDUCTOR_OUTPUT], the D-port track "
                                                       "to the body of pour 14"))
    log.append(f"zone '{name}' [{short(IO)}] {L} priority {prio} clearance {clr}: x {pts[0][0]} .. {pts[1][0]}, "
               f"y {pts[0][1]} .. {pts[2][1]}")

    # -- rows for the new copper; fence ------------------------------------------------------------------------------
    for o in made:
        a, c = xy(o.GetStart()), xy(o.GetEnd())
        m = T(o.GetWidth()) / 2 + 0.6
        rows.append(("unrouted", "*", min(a[0], c[0]) - m, min(a[1], c[1]) - m, max(a[0], c[0]) + m,
                     max(a[1], c[1]) + m, "", f"{TAG}: new {short(o.GetNetname())} copper on "
                                                f"{b.GetLayerName(o.GetLayer())}"))
        for q in (a, c):
            if block_of(*q) != "B":
                fail(f"new copper outside block B at {q}")
    # one row over each new cluster (its tracks and the moved part's pads), so that the round trip finds every corner
    # of the cluster's box in one row
    for ref, nets in (("C162", {"5V_ISOL", "ISOGND"}), ("C37", {"3V3_ISO"})):
        pts = [xy(p.GetPosition()) for p in b.FindFootprintByReference(ref).Pads()]
        pts += [q for o in made if short(o.GetNetname()) in nets for q in (xy(o.GetStart()), xy(o.GetEnd()))]
        x0, y0, x1, y1 = bbox(pts, 1.2)
        rows.append(("unrouted", "*", x0, y0, x1, y1, "", f"{TAG}: {ref} at its new place with its new tracks"))

    # -- fill keep-outs: HV pours of another net cut back from the new objects and the moved pads --------------------
    objs = list(made)
    for ref in PARTS:
        objs.extend(b.FindFootprintByReference(ref).Pads())
    keep = {}
    for L in cx.layers:
        ps = pcbnew.SHAPE_POLY_SET()
        for o in objs:
            if not o.IsOnLayer(L):
                continue
            n = o.GetNetname()
            shp = o.GetEffectiveShape(L)
            if any(zn == n and fill.OutlineCount() and fill.Collide(shp, F(0.3)) for zn, fill, _, _ in cx.zones[L]):
                continue        # touches a pour of its own net: a keep-out would cut that connection
            for znet, fill, zb, zc in cx.zones[L]:
                if znet not in PIERCE or znet == n or not fill.OutlineCount():
                    continue
                r = rule(n, znet)
                if r <= zc + 1e-6 or not fill.Collide(shp, F(r - 0.01)):
                    continue
                o.TransformShapeToPolygon(ps, L, F(r + 0.08), F(0.01), pcbnew.ERROR_OUTSIDE)
        ps.Simplify()
        if ps.OutlineCount():
            keep[L] = ps
    nk = 0
    for L, ps in keep.items():
        for k in range(ps.OutlineCount()):
            ol = ps.Outline(k)
            pts = [(round(T(ol.CPoint(i).x), 3), round(-T(ol.CPoint(i).y), 3)) for i in range(ol.PointCount())]
            z = pcbnew.ZONE(b)
            z.SetIsRuleArea(True)
            z.SetLayer(L)
            z.SetDoNotAllowZoneFills(True)
            z.SetDoNotAllowTracks(False)
            z.SetDoNotAllowVias(False)
            z.SetDoNotAllowPads(False)
            z.SetDoNotAllowFootprints(False)
            set_outline(z, pts)
            name = f"v6 step 11 HV keep-out {b.GetLayerName(L)} {k + 1}"
            z.SetZoneName(name)
            z.SetLocked(True)
            b.Add(z)
            z.thisown = False
            nk += 1
            x0, y0, x1, y1 = bbox(pts)
            rows.append(("area", b.GetLayerName(L), x0, y0, x1, y1, "",
                         f"{TAG}: fill keep-out '{name}' (an HV pour loses copper inside it)"))
            log.append(f"fill keep-out '{name}': x {x0:.2f} .. {x1:.2f}, y {y0:.2f} .. {y1:.2f}")
    log.append(f"{len(made)} new tracks, 1 zone, {nk} fill keep-outs, 2 keep-outs shrunk, 1 rule area cut; "
               f"via balance: -{len(DEAD_VIAS)} +0")

    with open(rows_out, "w") as fh:
        fh.write("kind,layer,x,y,x1,y1,net,note\n")
        for k, L, a0, b0, a1, b1, net, note in rows:
            fh.write(f'{k},{L},{a0:.2f},{b0:.2f},{a1:.2f},{b1:.2f},{net},"{note}"\n')
    log.append(f"{len(rows)} rows for lib/v6_copper.csv -> {os.path.relpath(rows_out)}")
    pcbnew.SaveBoard(b.GetFileName(), b)
    print("\n".join(["== v6 step 11: block B tweaks (C162 to U30, C37 0.2 mm, In3 reserve cut, INDUCTOR_OUTPUT link)"]
                    + ["  " + x for x in log] + [f"  saved {b.GetFileName()}"]))


def math_dist(p, q):
    return ((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** 0.5


if __name__ == "__main__":
    main()
