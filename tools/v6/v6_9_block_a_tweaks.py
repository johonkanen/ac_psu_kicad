#!/usr/bin/env python3
"""v6 step 9 (run once, kipy, on the integrated board after block A, 43dffa5): the four block A part tweaks the user
approved on 2026-11-27 (block A report reports/v6/blocks/block_A.md, proposals 2, 3 and 5).

  tools/p2k/bin/kipy tools/v6/v6_9_block_a_tweaks.py [--rows OUT.csv]   (zones are refilled with kicad-cli afterwards)

AC_PSU_BOARD selects another board (board_common). Every piece of copper the moves invalidate is listed below by its
exact ends and deleted; the new copper is drawn from fixed points and tested by geo.Ctx before it is added (2.5 mm
high-voltage rule, 1.0 mm between two HV nets, the U5 side-1 nets as one group, domain gaps, pours, keep-outs).

1. C64 (U5 side-2 100n, bottom) turned 180 degrees in place: VCC west, GND east. The VCC via moves from the north-east
   of the pad (where the In4 run had to swing round) onto the In4 run's corner just south-west of the VCC pad; the
   GND riser from the edge run moves 0.96 mm east onto the GND pad.
2. R90 (Q14 gate pull-down, bottom) 0.2 mm south: R20-3 (AC_IN_1) to R90-1 (GPIO_BYPASS_RLY) 2.32 -> 2.52 mm. Its
   tracks end inside the moved pads (no copper changes).
3. "Proteus F.Cu pour 7" (PGND) clearance 2.0 -> 2.5 mm (it was 2.0 mm from the DC+ F.Cu pour 5).
4. R48 (AFE shunt, bottom, 4 terminals) turned to -90 degrees and moved 1.8 mm north: the AFE_CHOKE1 force pad (4)
   lies under FILTER_OUT1 (its B.Cu link is a 5.6 mm wide zone, 2.2 mm long) and replaces the 12-via field and its
   F.Cu / In1 / In2 / B.Cu zones. Turned in place the sense pad 1 would stand 0.1 mm from C91-2 and pad 3 0.95 mm
   from C71-2 (1.0 mm rule), hence the 1.8 mm north. The LEMOUT force pad (3) is fed from the east by the kept 2 mm
   LEMOUT run around FILTER_OUT1 (its tail redrawn), the sense pads 1 (SHUNT1) / 2 (SHUNT2) take their own tracks to
   R58-2 / R57-2 (Kelvin: no current path shares them).
Then fill keep-outs (rule areas that stop zone fills only, as block A's) around every new object that a
high-voltage pour of another net comes closer to than the rule.
"""
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "route"), os.path.join(os.path.dirname(HERE), "v4")]
import geo  # noqa: E402
from geo import F, T, xy  # noqa: E402
from blocks import block_of  # noqa: E402
from v4board import Board  # noqa: E402

SEED = 6900
FC, IN1, IN2, IN3, IN4, BC = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu
FILTER_INPUT, LEMOUT = "/01 afe/FILTER_INPUT", "/01 afe/LEMOUT"
GROUP = {"SHUNT1", "SHUNT2", "Net-(U5-VIN+)", "Net-(U5-VIN-)", "SDM_RAW_VOLTAGE", "Net-(D8-K)"}
PIERCE = {FILTER_INPUT, LEMOUT, "/01 afe/JEE", "AC_IN_1", "PGND"}
TAG = "v6 step 9 (tools/v6/v6_9_block_a_tweaks.py)"

# ---- parts: ref -> (expected position, orientation) before, (position, orientation) after ---------------------
PARTS = {
    "R48": (((-36.0, -62.4), 0.0), ((-36.0, -60.6), -90.0)),
    "C64": (((-28.0, -78.5), 0.0), ((-28.0, -78.5), 180.0)),
    "R90": (((-105.3, -64.6), -90.0), ((-105.3, -64.8), -90.0)),
}
# pads after the change (checked): ref-pad -> net, position
PADS_AFTER = {
    "R48-1": ("SHUNT1", (-38.05, -63.05)), "R48-2": ("SHUNT2", (-38.05, -58.15)),
    "R48-3": (LEMOUT, (-33.95, -63.05)), "R48-4": ("AFE_CHOKE1", (-33.95, -58.15)),
    "C64-1": ("GND", (-27.52, -78.5)), "C64-2": ("VCC", (-28.48, -78.5)),
    "R90-1": ("GPIO_BYPASS_RLY", (-105.3, -63.975)), "R90-2": ("GND", (-105.3, -65.625)),
}
POUR7 = ("Proteus F.Cu pour 7", "PGND", 2.0, 2.5)

# ---- copper the changes invalidate (net, layer, ends) -----------------------------------------------------------
DEAD_TRACKS = [
    # the AFE_CHOKE1 via field's ties to the old R48-4 (B.Cu) and to FILTER_OUT1 (In1)
    ("AFE_CHOKE1", "B.Cu", (-37.6, -54.7), (-37.6, -58.6)), ("AFE_CHOKE1", "B.Cu", (-39.6, -54.7), (-39.6, -58.6)),
    ("AFE_CHOKE1", "B.Cu", (-38.6, -54.7), (-38.6, -58.6)), ("AFE_CHOKE1", "B.Cu", (-39.6, -54.7), (-36.6, -54.7)),
    ("AFE_CHOKE1", "B.Cu", (-39.6, -55.7), (-36.6, -55.7)), ("AFE_CHOKE1", "B.Cu", (-39.6, -56.7), (-36.6, -56.7)),
    ("AFE_CHOKE1", "In1.Cu", (-36.6, -54.7), (-33.0, -52.0)),
    # SHUNT1 from the old R48-1 down to the C52-2 run
    ("SHUNT1", "B.Cu", (-33.55, -66.5), (-33.55, -64.45)), ("SHUNT1", "B.Cu", (-33.2, -66.85), (-33.55, -66.5)),
    ("SHUNT1", "B.Cu", (-33.2, -67.25), (-33.2, -66.85)), ("SHUNT1", "B.Cu", (-33.55, -67.6), (-33.2, -67.25)),
    ("SHUNT1", "B.Cu", (-33.55, -67.75), (-33.55, -67.6)), ("SHUNT1", "B.Cu", (-33.3, -68.0), (-33.55, -67.75)),
    # SHUNT2 from the old R48-2 to R57-2
    ("SHUNT2", "B.Cu", (-38.45, -64.45), (-36.87, -64.45)), ("SHUNT2", "B.Cu", (-36.87, -64.45), (-36.477, -64.843)),
    ("SHUNT2", "B.Cu", (-36.477, -64.843), (-36.477, -65.882)), ("SHUNT2", "B.Cu", (-36.477, -65.882), (-36.526, -65.932)),
    ("SHUNT2", "B.Cu", (-36.526, -65.932), (-37.914, -67.319)), ("SHUNT2", "B.Cu", (-37.914, -67.319), (-37.914, -68.009)),
    # C64: the GND riser to the old west GND pad, the VCC stub from the old east VCC pad to its via
    ("GND", "B.Cu", (-28.48, -82.3), (-28.48, -78.5)),
    ("VCC", "B.Cu", (-27.52, -78.5), (-27.0, -77.9)), ("VCC", "B.Cu", (-27.0, -77.9), (-26.55, -77.35)),
]
DEAD_VIAS = [("AFE_CHOKE1", (x, y)) for y in (-54.7, -55.7, -56.7) for x in (-39.6, -38.6, -37.6, -36.6)] + \
            [("VCC", (-26.55, -77.35))]
DEAD_ZONES = ["v6 AFE_CHOKE1 link F.Cu", "v6 AFE_CHOKE1 link In1.Cu", "v6 AFE_CHOKE1 link In2.Cu",
              "v6 AFE_CHOKE1 link B.Cu"]
# the tail of the kept 2 mm LEMOUT run into the old R48-3 (a staircase of short pieces): every LEMOUT B.Cu track
# with both ends in this box; the run is kept down to (-28.15, -57.5)
LEMOUT_TAIL_BOX = (-33.6, -60.4, -28.149, -57.45)
LEMOUT_TAIL_N = 25
# kept copper the new copper joins (must exist)
NEED_TRACKS = [
    (LEMOUT, "B.Cu", (-27.5, -56.85), (-28.15, -57.5)),           # the kept LEMOUT run, where the new tail starts
    ("SHUNT1", "B.Cu", (-36.656, -67.999), (-33.3, -68.0)),       # R58-2 to C52-2 (block A)
    ("VCC", "In4.Cu", (-38.0, -79.4), (-29.0, -79.4)),            # U5-8 via to the C64 via (block A)
    ("VCC", "In4.Cu", (-29.0, -79.4), (-26.55, -77.35)),          # on to the C port run (kept, joins at the corner)
    ("GND", "B.Cu", (-35.379, -82.3), (-28.48, -82.3)),           # the edge run U5-5 -> C64 -> U29-2 (block A)
    ("GND", "B.Cu", (-28.48, -82.3), (-25.3, -82.3)),
]

# ---- new copper -------------------------------------------------------------------------------------------------
NEW_TRACKS = [   # net, layer, points, width
    (LEMOUT, BC, [(-28.15, -57.5), (-28.15, -61.6), (-29.1, -62.55), (-32.0, -62.55)], 2.0),
    ("SHUNT1", BC, [(-37.95, -63.05), (-37.95, -65.0), (-36.656, -66.294), (-36.656, -67.999)], 0.2),
    ("SHUNT2", BC, [(-38.05, -58.15), (-38.9, -59.0), (-38.9, -64.9), (-38.3, -65.5), (-38.3, -67.3),
                    (-37.913, -67.687), (-37.913, -67.999)], 0.152),
    ("GND", BC, [(-27.52, -82.3), (-27.52, -78.5)], 0.3),
    ("VCC", BC, [(-28.48, -78.5), (-29.0, -79.4)], 0.3),
]
NEW_VIAS = [("VCC", (-29.0, -79.4))]
NEW_ZONES = [   # net, layer, name, priority, clearance, outline
    ("AFE_CHOKE1", "B.Cu", "v6 AFE_CHOKE1 link B.Cu", 16, 1.0,
     [(-36.6, -58.4), (-36.6, -51.0), (-30.4, -51.0), (-30.4, -58.4)]),
]


def r3(p):
    return (round(p[0] + 0.0, 3), round(p[1] + 0.0, 3))


def tkey(net, layer, a, c):
    return (net, layer) + tuple(sorted([r3(a), r3(c)]))


def near(p, q, tol=0.003):
    return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol


def short(n):
    return n.split("/")[-1]


def is_hv(n):
    return bool(n) and geo.is_hv(n)


_rule0 = geo.Ctx.rule


def rule(net, onet, lc=0.0):
    if net and onet and short(net) in GROUP and short(onet) in GROUP:
        return max(geo.CLR, lc)
    return _rule0(net, onet, lc)


geo.Ctx.rule = staticmethod(rule)


def fail(msg):
    sys.exit(f"v6_9: {msg}; nothing saved")


def find_track(b, net, layer, a, c):
    hit = []
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T or t.GetNetname() != net or b.GetLayerName(t.GetLayer()) != layer:
            continue
        s, e = xy(t.GetStart()), xy(t.GetEnd())
        if (near(s, a) and near(e, c)) or (near(s, c) and near(e, a)):
            hit.append(t)
    return hit


def find_via(b, net, p):
    return [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == net
            and near(xy(t.GetPosition()), p)]


def main():
    rows_out = sys.argv[sys.argv.index("--rows") + 1] if "--rows" in sys.argv else \
        os.path.join(os.path.dirname(os.path.dirname(HERE)), "reports", "v6", "v6_9_copper_rows.csv")
    bo = Board(SEED)
    b = bo.b
    log = bo.log
    rows = []          # (kind, layer, x0, y0, x1, y1, net, note)

    # -- state checks: all or nothing ------------------------------------------------------------------------------
    for ref, ((pos, rot), _) in PARTS.items():
        fp = b.FindFootprintByReference(ref)
        if fp is None or not near(xy(fp.GetPosition()), pos) or abs(fp.GetOrientationDegrees() - rot) > 0.01:
            fail(f"{ref} is not at {pos} / {rot} deg (step applied already, or not the 43dffa5 board)")
    z7 = [z for z in b.Zones() if z.GetZoneName() == POUR7[0]]
    if len(z7) != 1 or z7[0].GetNetname() != POUR7[1] or abs(T(z7[0].GetLocalClearance() or 0) - POUR7[2]) > 1e-6:
        fail(f"zone '{POUR7[0]}' [{POUR7[1]}] with clearance {POUR7[2]} mm not found")
    dead = []
    for n, L, a, c in DEAD_TRACKS:
        h = find_track(b, n, L, a, c)
        if len(h) != 1:
            fail(f"dead track {n} {L} {a}-{c}: {len(h)} found")
        dead.append(h[0])
    tail = []
    x0, y0, x1, y1 = LEMOUT_TAIL_BOX
    for t in b.GetTracks():
        if t.Type() != pcbnew.PCB_VIA_T and t.GetNetname() == LEMOUT and t.GetLayer() == BC and all(
                x0 <= p[0] <= x1 and y0 <= p[1] <= y1 for p in (xy(t.GetStart()), xy(t.GetEnd()))):
            tail.append(t)
    if len(tail) != LEMOUT_TAIL_N:
        fail(f"LEMOUT tail: {len(tail)} pieces in the box, expected {LEMOUT_TAIL_N}")
    for v in [v for n, p in DEAD_VIAS for v in find_via(b, n, p)]:
        dead.append(v)
    if len(dead) != len(DEAD_TRACKS) + len(DEAD_VIAS):
        fail("dead vias missing")
    dzones = [z for z in b.Zones() if z.GetZoneName() in DEAD_ZONES]
    if len(dzones) != len(DEAD_ZONES):
        fail(f"dead zones: {len(dzones)} of {len(DEAD_ZONES)} found")
    for n, L, a, c in NEED_TRACKS:
        if len(find_track(b, n, L, a, c)) != 1:
            fail(f"kept track {n} {L} {a}-{c} missing")

    # -- 3. PGND pour 7 clearance ---------------------------------------------------------------------------------
    z7[0].SetLocalClearance(F(POUR7[3]))
    log.append(f"3. zone '{POUR7[0]}' [{POUR7[1]}] clearance {POUR7[2]} -> {POUR7[3]} mm")

    # -- delete the invalidated copper (area rows: one per piece) ---------------------------------------------------
    def area_row(o, note):
        if o.Type() == pcbnew.PCB_VIA_T:
            x, y = xy(o.GetPosition())
            r = T(o.GetWidth(FC)) / 2 + 0.1
            rows.append(("area", "*", x - r, y - r, x + r, y + r, "", note))
        else:
            a, c = xy(o.GetStart()), xy(o.GetEnd())
            m = T(o.GetWidth()) / 2 + 0.1
            rows.append(("area", b.GetLayerName(o.GetLayer()), min(a[0], c[0]) - m, min(a[1], c[1]) - m,
                         max(a[0], c[0]) + m, max(a[1], c[1]) + m, "", note))
    for t in dead + tail:
        area_row(t, f"{TAG}: {short(t.GetNetname())} {'via' if t.Type() == pcbnew.PCB_VIA_T else 'track'} deleted "
                    "(invalidated by the R48 / C64 turn)")
        b.Delete(t)
    for z in dzones:
        bb = z.GetBoundingBox()
        L = b.GetLayerName(z.GetLayer())
        rows.append(("area", L, T(bb.GetLeft()), -T(bb.GetBottom()), T(bb.GetRight()), -T(bb.GetTop()), "",
                     f"{TAG}: zone '{z.GetZoneName()}' deleted with the AFE_CHOKE1 via field"))
        b.Remove(z)
    log.append(f"deleted: {len(DEAD_TRACKS)} tracks + {len(tail)} pieces of the LEMOUT tail, {len(DEAD_VIAS)} vias "
               f"(12 AFE_CHOKE1 field, 1 VCC), {len(dzones)} zones ({', '.join(DEAD_ZONES)})")

    # -- 1. / 2. / 4. parts -----------------------------------------------------------------------------------------
    old_pads = {}
    for ref, ((pos, rot), (npos, nrot)) in PARTS.items():
        fp = b.FindFootprintByReference(ref)
        old_pads[ref] = [(p.GetNumber(), xy(p.GetPosition())) for p in fp.Pads()]
        fp.SetOrientationDegrees(nrot)
        fp.SetPosition(geo.P(*npos))
        log.append(f"{ref}: ({pos[0]:.2f}, {pos[1]:.2f}) {rot:.0f} deg -> ({npos[0]:.2f}, {npos[1]:.2f}) {nrot:.0f} deg")
    bad = []
    for tag, (net, want) in PADS_AFTER.items():
        ref, num = tag.split("-")
        p = geo.pad(b, ref, num)
        if p.GetNetname() != net or not near(xy(p.GetPosition()), want, 0.005):
            bad.append(f"{tag} [{p.GetNetname()}] at {xy(p.GetPosition())}, expected [{net}] at {want}")
    if bad:
        fail("pads after the move: " + "; ".join(bad))
    # R90 moved (lib/v6_deviations.csv 'moved'); its old and new pad copper as one area row on B.Cu
    fp = b.FindFootprintByReference("R90")
    pts = [q for _, q in old_pads["R90"]] + [xy(p.GetPosition()) for p in fp.Pads()]
    rows.append(("area", "B.Cu", min(q[0] for q in pts) - 0.7, min(q[1] for q in pts) - 0.7,
                 max(q[0] for q in pts) + 0.7, max(q[1] for q in pts) + 0.7, "",
                 f"{TAG}: R90 moved 0.2 mm south (2.5 mm from R20-3, user 2026-11-27); its tracks end in the pads"))

    # -- new copper, tested by geo.Ctx --------------------------------------------------------------------------------
    cx = geo.Ctx(b)
    cx.pierce = set(PIERCE)
    made = []
    for net, L, pts, w in NEW_TRACKS:
        err = cx.poly(net, L, pts, w)
        if err:
            fail(f"{short(net)} on {b.GetLayerName(L)}: {err}")
        made.extend(cx.last)
        log.append(f"track {short(net)} {b.GetLayerName(L)} w {w}: " + " ".join(f"({x:.3f},{y:.3f})" for x, y in pts))
    for net, (x, y) in NEW_VIAS:
        why = []
        v = cx.via_ok(net, x, y, why=why)
        if v is None:
            fail(f"via {net} at ({x}, {y}): {why}")
        cx.commit(v)
        made.append(v)
        log.append(f"via {net} at ({x:.3f}, {y:.3f})")
    for net, L, name, prio, clr, pts in NEW_ZONES:
        z = pcbnew.ZONE(b)
        z.SetLayer(b.GetLayerID(L))
        z.SetNetCode(b.GetNetcodeFromNetname(net))
        ch = pcbnew.SHAPE_LINE_CHAIN()
        for x, y in pts:
            ch.Append(F(x), F(-y))
        ch.SetClosed(True)
        z.Outline().AddOutline(ch)
        z.SetZoneName(name)
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(F(clr))
        z.SetMinThickness(F(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetFillMode(pcbnew.ZONE_FILL_MODE_POLYGONS)
        z.SetLocked(True)
        b.Add(z)
        z.thisown = False
        rows.append(("unrouted", "*", min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts),
                     max(p[1] for p in pts), "", f"{TAG}: zone '{name}' [{net}], FILTER_OUT1 to the turned R48-4"))
        log.append(f"zone '{name}' [{net}] {L} priority {prio} clearance {clr}")
    for o in made:
        if o.Type() == pcbnew.PCB_VIA_T:
            x, y = xy(o.GetPosition())
            r = T(o.GetWidth(FC)) / 2 + 0.1
            rows.append(("unrouted", "*", x - r, y - r, x + r, y + r, "", f"{TAG}: new {short(o.GetNetname())} via"))
        else:
            a, c = xy(o.GetStart()), xy(o.GetEnd())
            m = T(o.GetWidth()) / 2 + 0.1
            rows.append(("unrouted", "*", min(a[0], c[0]) - m, min(a[1], c[1]) - m, max(a[0], c[0]) + m,
                         max(a[1], c[1]) + m, "", f"{TAG}: new {short(o.GetNetname())} copper on "
                                                    f"{b.GetLayerName(o.GetLayer())}"))
    # fence: every new end / via / zone corner in A
    for o in made:
        for q in ([xy(o.GetPosition())] if o.Type() == pcbnew.PCB_VIA_T else [xy(o.GetStart()), xy(o.GetEnd())]):
            if block_of(*q) != "A":
                fail(f"new copper outside block A at {q}")

    # -- fill keep-outs: HV pours of another net cut back from the new objects (and the moved pads) -------------------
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
            ch = pcbnew.SHAPE_LINE_CHAIN()
            for x, y in pts:
                ch.Append(F(x), F(-y))
            ch.SetClosed(True)
            z.Outline().AddOutline(ch)
            name = f"v6 step 9 HV keep-out {b.GetLayerName(L)} {k + 1}"
            z.SetZoneName(name)
            z.SetLocked(True)
            b.Add(z)
            z.thisown = False
            nk += 1
            rows.append(("area", b.GetLayerName(L), min(p[0] for p in pts), min(p[1] for p in pts),
                         max(p[0] for p in pts), max(p[1] for p in pts), "",
                         f"{TAG}: fill keep-out '{name}' (an HV pour loses copper inside it)"))
            log.append(f"fill keep-out '{name}': x {min(p[0] for p in pts):.2f} .. {max(p[0] for p in pts):.2f}, "
                       f"y {min(p[1] for p in pts):.2f} .. {max(p[1] for p in pts):.2f}")
    log.append(f"{len(made)} new tracks / vias, {len(NEW_ZONES)} zone, {nk} fill keep-outs; via balance: "
               f"-{len(DEAD_VIAS)} +{len(NEW_VIAS)}")

    with open(rows_out, "w") as fh:
        fh.write("kind,layer,x,y,x1,y1,net,note\n")
        for k, L, a0, b0, a1, b1, net, note in rows:
            fh.write(f'{k},{L},{a0:.2f},{b0:.2f},{a1:.2f},{b1:.2f},{net},"{note}"\n')
    log.append(f"{len(rows)} rows for lib/v6_copper.csv -> {os.path.relpath(rows_out)}")
    pcbnew.SaveBoard(b.GetFileName(), b)
    print("\n".join(["== v6 step 9: block A part tweaks (C64 180, R90 0.2 mm, PGND pour 7 2.5 mm, R48 turned)"]
                    + ["  " + x for x in log] + [f"  saved {b.GetFileName()}"]))


if __name__ == "__main__":
    main()
