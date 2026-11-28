#!/usr/bin/env python3
"""Makes tools/v6/route/block_B_copper.csv from the drawn design below (kipy; development tool of block_B_chain.sh).

  kipy block_B_make.py BASE_FILLED.kicad_pcb [OUT.kicad_pcb]

BASE_FILLED is the adc6548 board refilled (geo.Ctx reads the pour fills). Every piece is drawn by script and tested
by geo.Ctx: 2.5 mm between a high-voltage net (hv.py) and any other net on a layer, 1.0 mm between two high-voltage
nets, the domain gaps, pours and keep-outs. The side-1 nets of U4 (INU_SHUNT1 / 2, U4 VIN+ / VIN-,
ISO_AFE_SDM_RAW_VOLTAGE, D9-K) count as one group among themselves (their Proteus spacing, as block A does for U5).
New low-voltage pieces may enter the high-voltage pours INDUCTOR_OUTPUT (B.Cu pour 14) and INU_FILTER_INPUT (F.Cu
pour 29) at the U4 / C162 group; those pours are then cut back by fill keep-outs around every object in B that the
fill comes closer to than the rule (as block A).

What block B adds (block_B.md):
  - the inverter current sense supply and isolated side: U30 (isolated DC/DC, moved 3 mm south in step 5) joined
    again: INU_SHUNT2 (F.Cu from the kept In3 run's via to U30-4), ISO_AFE_SDM_RAW_VOLTAGE (In3 from the R94-2 via to
    U30-6, the dead stub deleted), ISOGND (U30-2 on In3 to the relay group's ISOGND via, i.e. F's port, and on In4
    to C162 / U4-5 / C37-1), 5V_ISOL (U30-1 on In4 to C162-1 and to the D2 port);
  - U4 side 2: vias west of U4 for 3V3_ISO / INU_ADCLK / MDATA_INU / ISOGND, C37 joined to U4-5 / U4-8;
  - the ISO sigma-delta link (3V3_ISO, INU_ADCLK, MDATA_INU) on In4 from U4 east, through the J9 / J7 gap, north of
    U30, down the column between U30-6 and J7S and east between J10 and J7S to the D port on x = -38;
  - INDUCTOR_OUTPUT (the R62 divider in D): B.Cu from the D port west between U30-4 / U30-6 into pour 14.
"""
import collections
import csv
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geo  # noqa: E402
import drawlib as D  # noqa: E402
from geo import F, T, xy  # noqa: E402

FC, IN1, IN2, IN3, IN4, BC = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu
FIELDS = ["kind", "net", "layer", "x1", "y1", "x2", "y2", "w", "tag"]
CSV = os.path.join(HERE, "block_B_copper.csv")

IO, IFI = "/05 VSI/INDUCTOR_OUTPUT", "/05 VSI/INU_FILTER_INPUT"
GROUP = {"INU_SHUNT1", "INU_SHUNT2", "Net-(U4-VIN+)", "Net-(U4-VIN-)", "ISO_AFE_SDM_RAW_VOLTAGE", "Net-(D9-K)"}

_rule0 = geo.Ctx.rule


def rule(net, onet, lc=0.0):
    if net and onet and net.split("/")[-1] in GROUP and onet.split("/")[-1] in GROUP:
        return max(geo.CLR, lc)
    return _rule0(net, onet, lc)


geo.Ctx.rule = staticmethod(rule)

# ---- the design ------------------------------------------------------------------------------------------------
X_D = -38.0
PORTS = {   # crossing nets: edge point, layer, neighbour
    "3V3_ISO": ((X_D, 56.9), "In4.Cu", "D (ISO link; E's 3V3_ISO via (66.34, 38.73))"),
    "INU_ADCLK": ((X_D, 56.4), "In4.Cu", "D (ISO link; E's port at (74.0, 46))"),
    "MDATA_INU": ((X_D, 55.9), "In4.Cu", "D (ISO link; E's port at (64.9, 46))"),
    IO: ((X_D, 57.6), "B.Cu", "D: R62-2 (-20.07, 48.0) B.Cu"),
    "5V_ISOL": ((X_D, 40.6), "In4.Cu", "D2: C155-1 (8.5, 43.73)"),
}
# kept copper the new copper joins (must exist)
NEED = [
    ("INU_SHUNT2", "In3.Cu", (-80.45, 58.2), (-62.4, 58.2)),
    ("ISO_AFE_SDM_RAW_VOLTAGE", "In3.Cu", (-90.2, 58.8), (-93.5, 55.5)),
    ("ISOGND", "In1.Cu", (-67.812, 11.733), (-66.933, 11.733)),
]
NEEDVIA = [("INU_SHUNT2", (-62.4, 58.2)), ("ISO_AFE_SDM_RAW_VOLTAGE", (-90.2, 58.8)), ("ISOGND", (-67.812, 11.733))]
NEEDZONE = ["v6 SW_INV_B F.Cu", "v6 SW_INV_B In1.Cu", "v6 SW_INV_B In2.Cu", "v6 J10 link In1.Cu",
            "v6 J10 link In2.Cu", "Proteus B.Cu pour 14"]
# dead copper deleted: the INU_SHUNT2 F.Cu stub to the old U30-4 place (U30 moved 3 mm south in step 5) and the
# ISO_AFE_SDM_RAW_VOLTAGE In3 stub towards the old U30-6 run
DEAD = [("INU_SHUNT2", "F.Cu", (-62.4, 58.2), (-58.25, 58.2)),
        ("ISO_AFE_SDM_RAW_VOLTAGE", "In3.Cu", (-90.2, 58.8), (-88.25, 60.75))]

PADS = ["U30-1", "U30-2", "U30-4", "U30-6", "U4-5", "U4-7", "U4-8", "C37-1", "C37-2", "R50-2", "C162-1", "C162-2"]
PIERCE = {IO, IFI}
SIG, PWR = 0.152, 0.25


FAIL_BOARD = []


def need(cond, msg):
    if not cond:
        D.say("block_B_make: FAILED: " + msg)
        if FAIL_BOARD and len(sys.argv) > 2:
            pcbnew.SaveBoard(sys.argv[2] + ".fail.kicad_pcb", FAIL_BOARD[0])
        sys.exit(1)


def main():
    src = sys.argv[1]
    out_board = sys.argv[2] if len(sys.argv) > 2 else None
    b = pcbnew.LoadBoard(src)
    FAIL_BOARD.append(b)
    rows = []

    def r3(p):
        return (round(p[0], 3), round(p[1], 3))
    want = {(n, L) + tuple(sorted([r3(a), r3(c)])) for n, L, a, c in DEAD}
    dead = []
    for t in list(b.GetTracks()):
        if t.Type() == pcbnew.PCB_VIA_T:
            continue
        a, c = xy(t.GetStart()), xy(t.GetEnd())
        k = (t.GetNetname().split("/")[-1], b.GetLayerName(t.GetLayer())) + tuple(sorted([r3(a), r3(c)]))
        if k in want:
            want.discard(k)
            dead.append((t.GetNetname(), k[1], a, c, t))
    need(not want, f"dead pieces not found: {sorted(want)}")
    for n, L, a, c, t in dead:
        rows.append(dict(kind="deadtrack", net=n, layer=L, x1=a[0], y1=a[1], x2=c[0], y2=c[1]))
        b.Delete(t)
    D.say(f"dead copper: {len(dead)} tracks")

    cx = geo.Ctx(b)
    cx.pierce = set(PIERCE)
    made = []

    def via(net, x, y):
        why = []
        v = cx.via_ok(net, x, y, why=why)
        need(v is not None, f"via {net} at ({x}, {y}): {why}")
        cx.commit(v)
        made.append(v)
        return (x, y)

    def line(net, layer, pts, w, what=""):
        err = cx.poly(net, layer, pts, w)
        need(err is None, f"{net} {what} on {b.GetLayerName(layer)}: {err}")
        made.extend(cx.last)
        D.say(f"{net} {what}: {geo.plen(pts):.1f} mm on {b.GetLayerName(layer)}")

    def route(net, layer, a, c, w, box, what="", walls=(), step=None, leader=None):
        """grid run on one layer (geo.Grid, A*), then the staircases taken out: from each point the farthest later
        point that a straight piece at a multiple of 45 degrees reaches legally (geo.Ctx, dry), then drawn"""
        import math

        def octo(p, q):
            ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) % 45.0
            return min(ang, 45.0 - ang) < 0.5
        g = geo.Grid(cx, layer, box, w, net, step=step)
        for r in walls:
            if isinstance(r[0], (list, tuple)):
                g.block_poly(r[0], r[1])
            else:
                g.wall(*r)
        g.cost = [2.0 if q else 0.0 for q in g.soft]
        pts = g.route(a, c)
        need(pts is not None, f"{net} {what}: no route on {b.GetLayerName(layer)}")
        pts = D.simplify(pts)
        out, i = [pts[0]], 0
        while i < len(pts) - 1:
            for j in range(len(pts) - 1, i, -1):
                if j == i + 1 or (octo(pts[i], pts[j]) and cx.poly(net, layer, [pts[i], pts[j]], w, dry=True) is None):
                    out.append(pts[j])
                    i = j
                    break
        pts = D.simplify(out)
        line(net, layer, pts, w, what)
        D.say("    " + " ".join(f"({x:.2f},{y:.2f})" for x, y in pts))
        return pts

    def port(net, layer, a, w, box, what, **kw):
        """route to 3 mm short of the port, then straight onto it"""
        (px, py), _, _ = PORTS[net]
        pts = route(net, layer, a, (px - 3.0, py), w, box, what, **kw)
        line(net, layer, [(px - 3.0, py), (px, py)], w, what + ": straight onto the port")
        return pts + [(px, py)]

    pad = lambda r, n: geo.pad_xy(b, r, n)  # noqa: E731

    # -- high-voltage side of U30 --------------------------------------------------------------------------------
    route("INU_SHUNT2", FC, (-62.4, 58.2), pad("U30", "4"), 0.3, (-64.0, 53.0, -56.0, 60.0), "kept In3 via to U30-4")
    route("ISO_AFE_SDM_RAW_VOLTAGE", IN3, (-90.2, 58.8), pad("U30", "6"), 0.3, (-92.0, 58.0, -56.0, 63.0),
          "R94-2 via to U30-6")
    # INDUCTOR_OUTPUT: D port -> between U30-4 / U30-6 -> into the north tongue of pour 14 at x -66.3
    io_pts = route(IO, BC, (-66.25, 44.0), (X_D - 3.0, PORTS[IO][0][1]), PWR, (-68.0, 42.0, -37.0, 60.0),
                   "pour 14 tongue to the D port")
    line(IO, BC, [(X_D - 3.0, PORTS[IO][0][1]), PORTS[IO][0]], PWR, "straight onto the port")

    # -- U4 side 2 -------------------------------------------------------------------------------------------------
    line("ISOGND", BC, [pad("U4", "5"), pad("C37", "1")], 0.3, "U4-5 to C37-1")
    VIAS = {}
    for net, ref, num, cand in [
            ("3V3_ISO", "U4", "8", [(-95.6, 66.5), (-95.9, 66.2), (-96.2, 66.6)]),
            ("INU_ADCLK", "U4", "7", [(-95.5, 65.1), (-95.4, 64.9), (-95.3, 65.0)]),
            ("MDATA_INU", "R50", "2", [(-97.3, 65.0), (-97.2, 65.3), (-97.4, 64.6)]),
            ("ISOGND", "C37", "1", [(-95.3, 61.0), (-95.4, 60.6), (-95.6, 61.6)]),
            ("3V3_ISO", "C37", "2", [(-93.6, 59.8), (-93.5, 59.7), (-93.8, 59.7)])]:
        p = pad(ref, num)
        for q in cand:
            why = []
            v = cx.via_ok(net, *q, why=why)
            if v is None:
                D.say(f"  via {net} {q}: {why}")
                continue
            t = cx.mktrack(net, BC, p, q, 0.2)
            if not cx.clear(net, t.GetEffectiveShape(BC), t.GetBoundingBox(), BC):
                D.say(f"  via {net} {q}: stub blocked")
                continue
            cx.commit(v, t)
            made += [v, t]
            VIAS[(net, ref)] = q
            D.say(f"via {net} at {q} with a stub to {ref}-{num}")
            break
        need((net, ref) in VIAS, f"no via for {net} at {ref}-{num}")

    BOX_W = (-101.0, 42.0, -37.0, 69.5)
    route("3V3_ISO", IN4, VIAS[("3V3_ISO", "C37")], VIAS[("3V3_ISO", "U4")], SIG, (-98.0, 58.0, -91.0, 68.0),
          "C37-2 via to U4-8 via")

    # -- C162 (5V_ISOL / ISOGND at the U30 input) and U4-5 / C37-1 ISOGND -------------------------------------------
    # ISOGND via north of C162-2, 5V_ISOL via south of C162-1: the pair arrives from the east without crossing
    c1, c2 = pad("C162", "1"), pad("C162", "2")
    vg = via("ISOGND", c2[0], c2[1] + 1.2)
    line("ISOGND", BC, [c2, vg], PWR, "C162-2 to its via")
    v5 = via("5V_ISOL", c1[0], c1[1] - 1.2)
    line("5V_ISOL", BC, [c1, v5], PWR, "C162-1 to its via")
    route("ISOGND", IN3, VIAS[("ISOGND", "C37")], vg, PWR, (-101.0, 44.0, -93.0, 63.0),
          "C37-1 via to C162-2 via, west of the ISO_AFE_SDM_RAW_VOLTAGE via")
    # the pair to U30 through the J9 / J7 gap, next to J9 (drawn before the link, which passes north of it)
    j9 = pad("J9", "1")
    pair_walls = [(-101.0, 51.0, -87.0, 69.5), (-87.0, 52.3, -79.2, 60.0)]
    # ISOGND enters U30-2 from the north (between it and the 2.5 mm of U30-4), so that 5V_ISOL passes west of
    # U30-2 to U30-1
    iso_pts = route("ISOGND", IN4, vg, (-61.4, 51.35), PWR, (-101.0, 42.0, -56.0, 62.0), "C162-2 via to U30-2",
          walls=pair_walls + [(j9[0] - 5.1, 44.0, j9[0] + 5.9, 54.1)] + [([q, (q[0] + 0.01, q[1])], r) for q, r in
                              [((-79.0, 46.25), 3.7), (pad("CM3", "1"), 5.1)]])     # J9 is a 5 mm square pad
    line("ISOGND", IN4, [(-61.4, 51.35), (pad("U30", "2")[0], 51.35), pad("U30", "2")], PWR, "into U30-2 from the north")
    route("5V_ISOL", IN4, v5, (-70.0, 53.65), PWR, (-101.0, 42.0, -56.0, 62.0), "C162-1 via to the J9 / J7 gap",
          walls=pair_walls)
    # parallel to ISOGND (0.53 mm south-west of its diagonal), west of U30-2, into U30-1
    line("5V_ISOL", IN4, [(-70.0, 53.65), (-64.4, 53.65), (-61.7, 50.95), (-59.45, 48.7), (-59.45, 48.0),
                          pad("U30", "1")], PWR, "J9 / J7 gap to U30-1, west of U30-2")
    port("5V_ISOL", IN4, pad("U30", "1"), PWR, (-60.0, 38.0, -37.0, 49.0), "U30-1 to the D2 port")
    # -- the ISO link on In4 ------------------------------------------------------------------------------------------
    # the column between U30-6 (2.5 mm) and the J7S corner pad (its 2.5 mm local clearance): 1.0 mm at the pinch on
    # the line between the two centres; the three tracks cross it as straight parallel pieces at 0.302 mm pitch
    import math
    c6, cj = pad("U30", "6"), (-49.94, 61.66)
    dd = math.dist(c6, cj)
    u = ((cj[0] - c6[0]) / dd, (cj[1] - c6[1]) / dd)
    v = (-u[1], u[0])                                   # along the column, northwards
    r6, rj = 0.8 + 2.5, 1.6 + 2.5
    PITCH = SIG + 0.15 + 0.03
    slack = dd - r6 - rj - 2 * (geo.MARGIN + SIG / 2) - 2 * PITCH
    need(slack > 0.05, f"column too narrow: slack {slack:.3f}")
    col = {}
    for k, net in enumerate(["MDATA_INU", "INU_ADCLK", "3V3_ISO"]):
        t = r6 + geo.MARGIN + SIG / 2 + slack / 2 + k * PITCH
        pk = (c6[0] + u[0] * t, c6[1] + u[1] * t)
        # straight along the column from the lane's own latitude north of U30-6 (63.9 / 64.3 / 64.7) down to its
        # port latitude, then straight east onto the port: the lanes nest without crossing
        ytop, ybot = 63.9 + 0.4 * k, PORTS[net][0][1]
        top = (round(pk[0] + v[0] * (ytop - pk[1]) / v[1], 3), ytop)
        bot = (round(pk[0] + v[0] * (ybot - pk[1]) / v[1], 3), ybot)
        col[net] = (top, bot)
    D.say(f"column slack {slack:.3f} mm: " + "; ".join(f"{n} {a} -> {c}" for n, (a, c) in col.items()))
    # MDATA_INU / INU_ADCLK leave U4 west of the ISO_AFE_SDM_RAW_VOLTAGE vias and go south and east; 3V3_ISO leaves
    # from the C37-2 via north-east of them, between the U4 side-1 vias
    pinch = (-94.8, 55.8, -91.2, 58.6)                 # between the two ISO_AFE_SDM_RAW_VOLTAGE vias (0.8 mm)
    # lanes k = 0 (MDATA_INU, inner) .. 2 (3V3_ISO, outer) round J9 (room for the 5V_ISOL / ISOGND pair next to
    # it), the INU_SHUNT2 via west of U30 and U30-6: circle walls grown by one lane pitch per k
    j9 = pad("J9", "1")
    def rings(k):
        return [([q, (q[0] + 0.01, q[1])], r + k * 0.4) for q, r in
                [(j9, 6.6), ((-62.4, 58.2), 2.9), (c6, 3.45)]] + \
               [(iso_pts, PWR / 2 + 0.15 + SIG / 2 + 0.05 + k * 0.4)]   # lanes north of the ISOGND run
    south = [pinch, (-101.0, 66.0, -84.0, 69.5), (-95.0, 56.0, -84.0, 66.0), (-101.0, 42.0, -80.0, 50.5)]
    for net, start, walls in [("3V3_ISO", VIAS[("3V3_ISO", "C37")],
                               [pinch, (-101.0, 42.0, -95.0, 60.0), (-90.0, 42.0, -62.0, 54.3)] + rings(2)),
                              ("INU_ADCLK", VIAS[("INU_ADCLK", "U4")], south + rings(1)),
                              ("MDATA_INU", VIAS[("MDATA_INU", "R50")], south + rings(0))]:
        a, c = col[net]
        route(net, IN4, start, a, SIG, BOX_W, "U4 side via to the column", walls=walls)
        line(net, IN4, [a, c, PORTS[net][0]], SIG, "down the column and east onto the D port")
    route("ISOGND", IN3, pad("U30", "2"), (-67.812, 11.733), PWR, (-70.0, 9.0, -55.0, 52.0),
          "U30-2 to the relay group's ISOGND via (F's port)", step=0.2)


    # -- fill keep-outs: the HV pours of PIERCE cut back from every object in B that needs it -----------------------
    from blocks import block_of
    objs = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if block_of(*xy(p.GetPosition())) == "B":
                objs.append(p)
    for t in b.GetTracks():
        q = t.GetPosition() if t.Type() == pcbnew.PCB_VIA_T else t.GetStart()
        if block_of(*xy(q)) == "B":
            objs.append(t)
    keep = {}
    for L in (FC, BC):
        ps = pcbnew.SHAPE_POLY_SET()
        for o in objs:
            if not o.IsOnLayer(L):
                continue
            n = o.GetNetname()
            if not n:
                continue
            shp = o.GetEffectiveShape(L)
            if any(zn == n and fill.OutlineCount() and fill.Collide(shp, F(0.3)) for zn, fill, _, _ in cx.zones[L]):
                continue
            for znet, fill, zb, zc in cx.zones[L]:
                if znet not in cx.pierce or znet == n or not fill.OutlineCount():
                    continue
                r = rule(n, znet)
                if r <= zc + 1e-6:
                    continue
                if not fill.Collide(shp, F(r - 0.01)):
                    continue
                o.TransformShapeToPolygon(ps, L, F(r + 0.08), F(0.01), pcbnew.ERROR_OUTSIDE)
        ps.Simplify()
        keep[L] = ps
    nk = 0
    for L, ps in keep.items():
        for k in range(ps.OutlineCount()):
            ol = ps.Outline(k)
            pts = [(round(T(ol.CPoint(i).x), 3), round(-T(ol.CPoint(i).y), 3)) for i in range(ol.PointCount())]
            name = f"v6 block B HV keep-out {b.GetLayerName(L)} {k + 1}"
            rows.append(dict(kind="keepout", layer=b.GetLayerName(L),
                             tag=name + "|" + ";".join(f"{x:.3f} {y:.3f}" for x, y in pts)))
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
            z.SetZoneName(name)
            b.Add(z)
            z.thisown = False
            nk += 1
    D.say(f"fill keep-outs: {nk} ({', '.join(f'{b.GetLayerName(L)} {ps.OutlineCount()}' for L, ps in keep.items())})")

    # -- CSV ------------------------------------------------------------------------------------------------------
    pre = []
    for tag in PADS:
        ref, num = tag.rsplit("-", 1)
        p = geo.pad(b, ref, num)
        x, y = xy(p.GetPosition())
        pre.append(dict(kind="pad", net=p.GetNetname(), x1=x, y1=y, tag=tag))
    for n, L, a, c in NEED:
        full = [t.GetNetname() for t in b.GetTracks() if t.GetNetname().split("/")[-1] == n][:1]
        pre.append(dict(kind="needtrack", net=full[0] if full else n, layer=L, x1=a[0], y1=a[1], x2=c[0], y2=c[1]))
    for n, p in NEEDVIA:
        full = [t.GetNetname() for t in b.GetTracks() if t.GetNetname().split("/")[-1] == n][:1]
        pre.append(dict(kind="needvia", net=full[0] if full else n, x1=p[0], y1=p[1]))
    for name in NEEDZONE:
        pre.append(dict(kind="needzone", tag=name))
    for o in made:
        if o.Type() == pcbnew.PCB_VIA_T:
            x, y = xy(o.GetPosition())
            rows.append(dict(kind="via", net=o.GetNetname(), x1=x, y1=y, x2=T(o.GetDrillValue()),
                             w=T(o.GetWidth(FC))))
        else:
            a, c = xy(o.GetStart()), xy(o.GetEnd())
            rows.append(dict(kind="track", net=o.GetNetname(), layer=b.GetLayerName(o.GetLayer()), x1=a[0],
                             y1=a[1], x2=c[0], y2=c[1], w=T(o.GetWidth())))
    order = {"pad": 0, "needtrack": 1, "needvia": 2, "needzone": 3, "deadtrack": 4, "cuttrack": 4.5, "track": 5,
             "via": 6, "zone": 7, "keepout": 8}
    allr = sorted(pre + rows, key=lambda r: order[r["kind"]])

    def f6(v):
        return f"{v:.6f}" if isinstance(v, float) else ("" if v is None else str(v))
    with open(CSV, "w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        for r in allr:
            w.writerow({k: f6(r.get(k)) for k in FIELDS})
    D.say(f"block_B_make: {dict(collections.Counter(r['kind'] for r in allr))} -> {CSV}")
    if out_board:
        pcbnew.SaveBoard(out_board, b)
        D.say(f"block_B_make: dev board {out_board}")


if __name__ == "__main__":
    main()
