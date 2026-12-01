#!/usr/bin/env python3
"""v6 step 13 (run once, kipy, on the integrated board with block C, cd77700): the block C follow-ups the user
approved on 2026-11-29 (reports/v6/blocks/block_C.md, proposals 2 and 4, and G's GND port).

  tools/p2k/bin/kipy tools/v6/v6_13_block_c_tweaks.py [--rows OUT.csv]   (zones are refilled with kicad-cli afterwards)

AC_PSU_BOARD selects another board (board_common). Nothing is deleted; the new copper is drawn from fixed points and
tested by geo.Ctx before it is added (2.5 mm high-voltage rule, 1.0 mm between two HV nets, domain gaps, pours,
keep-outs).

1. Fill keep-out 'v6 step 13 HV keep-out In4 C7-2' on In4: C7-2 (DC+) is 1.0 mm from the In4 GND strip
   'v6 strip In4 GND' (clearance 0.3), the last old high-voltage pair of block C. The keep-out is C7-2's In4 pad shape
   grown by 2.5 + 0.08 mm, so the refilled strip stays 2.5 mm away. Tracks and vias stay allowed.
2. The PWM lanes are NOT changed (reports/v6/v6_13_block_c_tweaks.md): moving PE8 5 mm west opens no way west
   (C7-1 / C10-2, same earth net, still close y -51.4 ... -58.6 below it), and a port swap within the groups needs
   the two In3 lanes of a group to cross inside E, i.e. a via in E for each via saved in C.
3. G's aux GND island (In2 zone 'v5 aux P In2.Cu GND', P side of the aux barrier strip) to J23-2 through a GND port
   at (82.6, -54.6) on In2: a 0.3 mm stub into G's fill (the least copper in G), then a diagonal and a straight run
   into J23-2 from the west. Same net GND (P domain) at both ends; the 5 mm aux barrier strip (x 82.93 ... 87.91)
   ends at y -52.98, north of the port, and separates the P side from the I side of the aux supply, not the two ends.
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

SEED = 7300
IN2, IN4 = pcbnew.In2_Cu, pcbnew.In4_Cu
TAG = "v6 step 13 (tools/v6/v6_13_block_c_tweaks.py)"
M = 0.5                       # row margin (mm)

# ---- 1. In4 strip keep-out round C7-2 -----------------------------------------------------------------------------
STRIP = "v6 strip In4 GND"
KEEP = "v6 step 13 HV keep-out In4 C7-2"
C72 = (44.2, -55.0)
HV_GAP = 2.5 + 0.08           # as blocks A / B / C: the rule plus 0.08 mm

# ---- 3. G's GND to J23-2 ------------------------------------------------------------------------------------------
GZONE = "v5 aux P In2.Cu GND"
BARRIER = "v5 barrier strip aux 1 (5 mm, reinforced)"
PORT = (82.6, -54.6)          # on G's south edge (y -54.6), In2
G_IN = (82.6, -54.3)          # 0.3 mm into G's In2 fill
J232 = (88.01, -58.165)
GND_W = [0.5, 0.4, 0.3]


def fail(msg):
    sys.exit(f"v6_13: {msg}; nothing saved")


def near(p, q, tol=0.003):
    return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol


def short(n):
    return n.split("/")[-1]


def outline_pts(ol):
    return [(round(T(ol.CPoint(i).x), 3), round(-T(ol.CPoint(i).y), 3)) for i in range(ol.PointCount())]


def bbox(pts, m=0.0):
    return (min(p[0] for p in pts) - m, min(p[1] for p in pts) - m, max(p[0] for p in pts) + m,
            max(p[1] for p in pts) + m)


def main():
    rows_out = sys.argv[sys.argv.index("--rows") + 1] if "--rows" in sys.argv else \
        os.path.join(os.path.dirname(os.path.dirname(HERE)), "reports", "v6", "v6_13_copper_rows.csv")
    bo = Board(SEED)
    b = bo.b
    log = bo.log
    rows = []          # (kind, layer, x0, y0, x1, y1, net, note)

    # -- state checks: all or nothing ------------------------------------------------------------------------------
    c72 = geo.pad(b, "C7", "2")
    j232 = geo.pad(b, "J23", "2")
    if short(c72.GetNetname()) != "DC+" or not near(xy(c72.GetPosition()), C72):
        fail(f"C7-2 is not DC+ at {C72}: {c72.GetNetname()} {xy(c72.GetPosition())}")
    if not c72.IsOnLayer(IN4):
        fail("C7-2 has no In4 pad")
    if short(j232.GetNetname()) != "GND" or not near(xy(j232.GetPosition()), J232):
        fail(f"J23-2 is not GND at {J232}: {j232.GetNetname()} {xy(j232.GetPosition())}")
    gnd = j232.GetNetname()
    zs = {}
    for z in b.Zones():
        zs.setdefault(z.GetZoneName(), []).append(z)
    if KEEP in zs:
        fail(f"keep-out '{KEEP}' exists already (step applied?)")
    for name in (STRIP, GZONE, BARRIER):
        if len(zs.get(name, [])) != 1:
            fail(f"zone '{name}': {len(zs.get(name, []))} found")
    strip, gz, bar = zs[STRIP][0], zs[GZONE][0], zs[BARRIER][0]
    if strip.GetNetname() != gnd or not strip.IsOnLayer(IN4):
        fail(f"'{STRIP}' is not the In4 {short(gnd)} strip")
    if gz.GetNetname() != gnd or not gz.IsOnLayer(IN2):
        fail(f"'{GZONE}' carries {gz.GetNetname()}, not J23-2's net {gnd}")
    if geo.dom_of(gnd) != "P":
        fail(f"{gnd} is not a P net")
    if gz.GetFilledPolysList(IN2).OutlineCount() == 0 or not gz.GetFilledPolysList(IN2).Contains(geo.P(*G_IN)):
        fail(f"G's In2 GND fill does not cover {G_IN} (refill the board first)")
    bb = bar.GetBoundingBox()
    bar_box = (T(bb.GetLeft()), -T(bb.GetBottom()), T(bb.GetRight()), -T(bb.GetTop()))
    if not (bar.GetIsRuleArea() and bar_box[0] > PORT[0] and bar_box[1] > PORT[1]):
        fail(f"the aux barrier strip {bar_box} is not east / north of the port {PORT}")
    # nothing of GND in C touches the island yet (the open DRC pair): no GND track within 1 mm of the port
    for t in b.GetTracks():
        if t.GetNetname() == gnd and t.GetEffectiveShape(IN2).Collide(geo.P(*PORT), F(1.0)) and \
                (t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() == IN2):
            fail(f"GND copper at the port already: {xy(t.GetStart())}")
    if block_of(*PORT) != "G" or block_of(PORT[0], PORT[1] - 0.01) != "C":
        fail(f"{PORT} is not on the C / G edge")
    log.append(f"pads: C7-2 {c72.GetNetname()} {xy(c72.GetPosition())}, J23-2 {gnd} {xy(j232.GetPosition())}; "
               f"'{GZONE}' net {gz.GetNetname()} (domain {geo.dom_of(gnd)}); barrier strip x {bar_box[0]:.2f} .. "
               f"{bar_box[2]:.2f}, y {bar_box[1]:.2f} .. {bar_box[3]:.2f}")

    # -- 1. fill keep-out round C7-2 on In4 --------------------------------------------------------------------------
    ps = pcbnew.SHAPE_POLY_SET()
    c72.TransformShapeToPolygon(ps, IN4, F(HV_GAP), F(0.01), pcbnew.ERROR_OUTSIDE)
    ps.Simplify()
    if ps.OutlineCount() != 1:
        fail(f"C7-2 keep-out: {ps.OutlineCount()} outlines")
    pts = outline_pts(ps.Outline(0))
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetLayer(IN4)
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
    z.SetZoneName(KEEP)
    b.Add(z)
    z.thisown = False
    x0, y0, x1, y1 = bbox(pts)
    rows.append(("area", "In4.Cu", x0 - M, y0 - M, x1 + M, y1 + M, "",
                 f"{TAG}: fill keep-out '{KEEP}' (the In4 GND strip 2.5 mm from C7-2)"))
    log.append(f"fill keep-out '{KEEP}' on In4: C7-2's pad + {HV_GAP} mm, {len(pts)} points, x {x0:.2f} .. {x1:.2f}, "
               f"y {y0:.2f} .. {y1:.2f}")

    # -- 3. G's GND to J23-2 on In2 ------------------------------------------------------------------------------------
    cx = geo.Ctx(b)
    path = [G_IN, PORT, (round(PORT[0] + (PORT[1] - J232[1]), 3), J232[1]), xy(j232.GetPosition())]
    for w in GND_W:
        why = cx.poly(gnd, IN2, path, w, dry=True)
        if why is None:
            cx.poly(gnd, IN2, path, w)
            made = list(cx.last)
            log.append(f"track {short(gnd)} In2 w {w} (G's In2 GND fill -> port {PORT} -> J23-2), "
                       f"{geo.plen(path):.2f} mm ({geo.plen(path[:2]):.2f} mm in G): "
                       + " ".join(f"({x:.3f},{y:.3f})" for x, y in path))
            break
        log.append(f"GND In2 w {w}: {why}")
    else:
        fail("no legal In2 GND run from the port to J23-2")
    for o in made:
        a, c = xy(o.GetStart()), xy(o.GetEnd())
        m = T(o.GetWidth()) / 2 + M
        rows.append(("unrouted", "*", min(a[0], c[0]) - m, min(a[1], c[1]) - m, max(a[0], c[0]) + m,
                     max(a[1], c[1]) + m, "", f"{TAG}: new {short(o.GetNetname())} copper on "
                                              f"{b.GetLayerName(o.GetLayer())} (G's GND to J23-2)"))
        for q in (a, c):
            if block_of(*q) not in ("C", "G") or (block_of(*q) == "G" and not near(q, G_IN) and not near(q, PORT)):
                fail(f"new copper outside C (or G's 0.3 mm stub) at {q}")
    log.append(f"{len(made)} new tracks, 0 vias, 1 fill keep-out; nothing deleted, no part moved")

    with open(rows_out, "w") as fh:
        fh.write("kind,layer,x,y,x1,y1,net,note\n")
        for k, L, a0, b0, a1, b1, net, note in rows:
            fh.write(f'{k},{L},{a0:.2f},{b0:.2f},{a1:.2f},{b1:.2f},{net},"{note}"\n')
    log.append(f"{len(rows)} rows for lib/v6_copper.csv -> {os.path.relpath(rows_out)}")
    pcbnew.SaveBoard(b.GetFileName(), b)
    print("\n".join(["== v6 step 13: block C tweaks (In4 strip keep-out at C7-2, G's GND to J23-2)"]
                    + ["  " + x for x in log] + [f"  saved {b.GetFileName()}"]))


if __name__ == "__main__":
    main()
