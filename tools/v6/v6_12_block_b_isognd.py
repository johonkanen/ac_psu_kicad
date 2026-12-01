#!/usr/bin/env python3
"""v6 step 12 (run once, kipy, on the integrated board after step 11, e2b584e): the two block B follow-ups the user
approved on 2026-11-29 (step 11 report reports/v6/v6_11_block_b_tweaks.md, proposals 2, 3 and 4).

  tools/p2k/bin/kipy tools/v6/v6_12_block_b_isognd.py [--rows OUT.csv]   (zones are refilled with kicad-cli afterwards)

AC_PSU_BOARD selects another board (board_common). Every piece of copper the changes invalidate is listed below by its
exact ends and deleted; the new copper is drawn from fixed points and tested by geo.Ctx before it is added (2.5 mm
high-voltage rule, 1.0 mm between two HV nets, the U4 side-1 nets as one group, domain gaps, pours, keep-outs).

1. U4's ISOGND (side 2: U4-5 / C37-1 and the C37-1 via) reaches U30-2 on In3 instead of the detour In3 west and south
   to the ISOGND via (-98.37, 45.49) and In4 back east through the J9 / J7 gap. Step 11 cut the In3 reserve "sdm west
   run" to x >= -38, so In3 is free in B. The new run starts at the end of the kept In3 piece from the C37-1 via
   (-98.5, 57.8), goes south past the west end of the ISO_AFE_SDM_RAW_VOLTAGE fence (its via at (-95.55, 55.5)), east
   at y 52.5 under that fence, up to y 54.3 between J9-1 and the INU_SHUNT2 run (y 58.2), and diagonally down into
   U30-2. Dead: the In3 piece south to the via and its stub, the via, the 8-piece In4 run from the via to U30-2.
   The block B fill keep-outs 'F.Cu 1' / 'B.Cu 1' (only the 2.81 mm circles round that via since step 11) go.
   'v6 block B HV keep-out B.Cu 2' is redrawn without the bump round the U4-8 via that step 11 deleted: the old
   outline cut down to the 2.5 mm (+ 0.08) offsets of the B.Cu copper still there.
2. The INDUCTOR_OUTPUT neck between the D-port track landing and the link zone 'v6 INDUCTOR_OUTPUT link B.Cu' is set
   by the CM3-2 clearance ring and the 45 degree AC_OUT_2 track south-east of CM3-2. That diagonal moves DIAG mm
   south-east (its two corners slide east along the two straight runs). AC_OUT_1 runs parallel 2.08 mm south-east of
   it; it moves the same distance, so the pair keeps its spacing (the two nets are 1.65 mm apart elsewhere). A second
   INDUCTOR_OUTPUT track to R91-3 is not possible on B.Cu (R91-3 lies between R91-1 / R91-4 and the two sense tracks
   to U4; J9-1 north of the landing), so it is not drawn.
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
from hv import is_hv  # noqa: E402
from v4board import Board  # noqa: E402

SEED = 7200
FC, IN3, IN4, BC = pcbnew.F_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu
IO = "/05 VSI/INDUCTOR_OUTPUT"
GROUP = {"INU_SHUNT1", "INU_SHUNT2", "Net-(U4-VIN+)", "Net-(U4-VIN-)", "ISO_AFE_SDM_RAW_VOLTAGE", "Net-(D9-K)"}
TAG = "v6 step 12 (tools/v6/v6_12_block_b_isognd.py)"
M = 0.5                       # row margin (mm)

# ---- 1. ISOGND --------------------------------------------------------------------------------------------------
V_OLD = (-98.370898, 45.49366)          # the ISOGND via at the old C162-2 stub
P_KEEP = (-98.5, 57.8)                  # end of the kept In3 piece from the C37-1 via
DEAD_TRACKS = [
    ("ISOGND", "In3.Cu", P_KEEP, (-98.4, 45.5)), ("ISOGND", "In3.Cu", (-98.4, 45.5), V_OLD),
    ("ISOGND", "In4.Cu", V_OLD, (-91.8, 45.5)), ("ISOGND", "In4.Cu", (-91.8, 45.5), (-89.9, 47.4)),
    ("ISOGND", "In4.Cu", (-89.9, 47.4), (-83.9, 47.4)), ("ISOGND", "In4.Cu", (-83.9, 47.4), (-77.1, 54.2)),
    ("ISOGND", "In4.Cu", (-77.1, 54.2), (-64.2, 54.2)), ("ISOGND", "In4.Cu", (-64.2, 54.2), (-61.4, 51.4)),
    ("ISOGND", "In4.Cu", (-61.4, 51.4), (-61.4, 51.35)), ("ISOGND", "In4.Cu", (-61.4, 51.35), (-58.25, 51.35)),
    ("ISOGND", "In4.Cu", (-58.25, 51.35), (-58.25, 50.124)),
]
DEAD_VIAS = [("ISOGND", V_OLD)]
NEED_TRACKS = [
    ("ISOGND", "In3.Cu", (-95.3, 61.0), P_KEEP),                  # C37-1 via -> start of the new run (kept)
    ("ISOGND", "B.Cu", (-94.033, 60.771), (-95.3, 61.0)),         # C37-1 -> its via (kept)
    ("ISOGND", "B.Cu", (-94.065, 61.91), (-94.033, 60.771)),      # U4-5 -> C37-1 (kept)
    ("ISOGND", "In3.Cu", (-58.25, 50.124), (-61.8, 46.6)),        # U30-2 -> the relay group's via (kept)
]
NEED_VIAS = [("ISOGND", (-95.3, 61.0))]
ISO_PATH = [P_KEEP, (-98.5, 53.3), (-97.7, 52.5), (-91.0, 52.5), (-89.2, 54.3), (-63.0, 54.3), (-58.824, 50.124)]
ISO_W = [0.4, 0.3, 0.25]
KEEP_DEL = {"v6 block B HV keep-out F.Cu 1": "F.Cu", "v6 block B HV keep-out B.Cu 1": "B.Cu"}
KEEP_B2 = "v6 block B HV keep-out B.Cu 2"
BUMP = (-95.6, 69.0)                    # inside the old U4-8 via circle only (the via at (-95.6, 66.5), r 2.81)

# ---- 2. AC_OUT_2 / AC_OUT_1 diagonals south-east of CM3-2 --------------------------------------------------------
DIAG = 1.5                              # perpendicular shift (mm); the corners slide east by DIAG * sqrt(2)
S = round(DIAG * math.sqrt(2), 4)
AC = {   # net: (old polyline, new polyline); the outer ends stay
    "AC_OUT_2": ([(-54.4, 36.7), (-62.4, 36.7), (-67.8, 31.3), (-77.8, 31.3)],
                 [(-54.4, 36.7), (-62.4 + S, 36.7), (-67.8 + S, 31.3), (-77.8, 31.3)]),
    "AC_OUT_1": ([(-53.5, 34.6), (-61.3468, 34.6), (-66.8468, 29.1), (-77.0, 29.1)],
                 [(-53.5, 34.6), (-61.3468 + S, 34.6), (-66.8468 + S, 29.1), (-77.0, 29.1)]),
}
AC_W = 0.1524
AC_PARTNER = {"AC_OUT_2": "AC_OUT_1", "AC_OUT_1": "AC_OUT_2"}
LIMIT = 2.5                             # new AC copper to every other net (the partner excepted), mm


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
    sys.exit(f"v6_12: {msg}; nothing saved")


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


def outline_pts(ol):
    return [(round(T(ol.CPoint(i).x), 3), round(-T(ol.CPoint(i).y), 3)) for i in range(ol.PointCount())]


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


def min_gap(shape, others, lim):
    """Smallest gap (mm, 0.001 steps) from shape to the objects (net, shape, desc), None if all >= lim."""
    best = None
    for n, s, d in others:
        if not shape.Collide(s, F(lim)):
            continue
        lo, hi = 0.0, lim
        for _ in range(14):
            m = (lo + hi) / 2
            if shape.Collide(s, F(m)):
                hi = m
            else:
                lo = m
        if best is None or hi < best[0]:
            best = (hi, n, d)
    return best


def main():
    rows_out = sys.argv[sys.argv.index("--rows") + 1] if "--rows" in sys.argv else \
        os.path.join(os.path.dirname(os.path.dirname(HERE)), "reports", "v6", "v6_12_copper_rows.csv")
    bo = Board(SEED)
    b = bo.b
    log = bo.log
    rows = []          # (kind, layer, x0, y0, x1, y1, net, note)

    # -- state checks: all or nothing ------------------------------------------------------------------------------
    dead = []
    for n, L, a, c in DEAD_TRACKS:
        h = find_track(b, n, L, a, c)
        if len(h) != 1:
            fail(f"dead track {n} {L} {a}-{c}: {len(h)} found (step applied already, or not the e2b584e board)")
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
    # the old via carries nothing else: every ISOGND track end at it (0.05 mm) is one of the dead pieces
    at_via = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and short(t.GetNetname()) == "ISOGND"
              and (near(xy(t.GetStart()), V_OLD, 0.05) or near(xy(t.GetEnd()), V_OLD, 0.05))]
    if not at_via or any(t not in dead for t in at_via):
        fail(f"the ISOGND via {V_OLD}: a track end within 0.05 mm that is not a dead piece")
    ac_dead = {}
    for net, (old, new) in AC.items():
        ac_dead[net] = []
        for a, c in zip(old, old[1:]):
            h = find_track(b, net, "B.Cu", a, c)
            if len(h) != 1:
                fail(f"AC track {net} B.Cu {a}-{c}: {len(h)} found")
            ac_dead[net].append(h[0])
        # the outer ends carry the kept rest of the run
        for p in (old[0], old[-1]):
            ends = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and short(t.GetNetname()) == net
                    and t.GetLayer() == BC and (near(xy(t.GetStart()), p) or near(xy(t.GetEnd()), p))]
            if len([t for t in ends if t not in ac_dead[net]]) != 1:
                fail(f"{net}: the kept run at {p} not found")
    zs = {z.GetZoneName(): z for z in b.Zones() if z.GetIsRuleArea()}
    for name in list(KEEP_DEL) + [KEEP_B2]:
        if name not in zs:
            fail(f"keep-out '{name}' missing")
    for name, L in KEEP_DEL.items():
        z = zs[name]
        bx = bbox(outline_pts(z.Outline().Outline(0)))
        if z.Outline().OutlineCount() != 1 or abs((bx[0] + bx[2]) / 2 - V_OLD[0]) > 0.05 or \
                abs((bx[1] + bx[3]) / 2 - V_OLD[1]) > 0.05 or abs(bx[2] - bx[0] - 2 * 2.809) > 0.05:
            fail(f"keep-out '{name}' is not the step 11 circle round {V_OLD}: {bx}")
    kb2 = zs[KEEP_B2]
    if kb2.Outline().OutlineCount() != 1 or not kb2.Outline().Contains(geo.P(*BUMP)):
        fail(f"keep-out '{KEEP_B2}' has no bump at {BUMP}")
    # the net names come from the pads
    iso_net = geo.pad(b, "U30", "2").GetNetname()
    if short(iso_net) != "ISOGND" or geo.pad(b, "C37", "1").GetNetname() != iso_net or \
            geo.pad(b, "U4", "5").GetNetname() != iso_net:
        fail("U30-2 / C37-1 / U4-5 are not one ISOGND net")
    ac_net = {}
    for net, ref in (("AC_OUT_2", ("CM3", "4")), ("AC_OUT_1", None)):
        ac_net[net] = ac_dead[net][0].GetNetname()
        if short(ac_net[net]) != net:
            fail(f"{net} track carries net {ac_net[net]}")
        if ref and geo.pad(b, *ref).GetNetname() != ac_net[net]:
            fail(f"{net} is not the net of {ref}")

    # -- delete the invalidated copper (area rows: one per piece) ---------------------------------------------------
    def drop(t, why):
        n = short(t.GetNetname())
        if t.Type() == pcbnew.PCB_VIA_T:
            x, y = xy(t.GetPosition())
            r = T(t.GetWidth(FC)) / 2 + M
            rows.append(("area", "*", x - r, y - r, x + r, y + r, "", f"{TAG}: {n} via deleted ({why})"))
        else:
            a, c = xy(t.GetStart()), xy(t.GetEnd())
            m = T(t.GetWidth()) / 2 + M
            rows.append(("area", b.GetLayerName(t.GetLayer()), min(a[0], c[0]) - m, min(a[1], c[1]) - m,
                         max(a[0], c[0]) + m, max(a[1], c[1]) + m, "", f"{TAG}: {n} track deleted ({why})"))
        b.Delete(t)
    for t in dead:
        drop(t, "U4 ISOGND detour, now In3 to U30-2")
    for net, ts in ac_dead.items():
        for t in ts:
            drop(t, f"{net} diagonal {DIAG} mm south-east, INDUCTOR_OUTPUT neck")
    log.append(f"deleted: {len(DEAD_TRACKS)} ISOGND tracks and the ISOGND via {V_OLD}; "
               f"{sum(len(v) for v in ac_dead.values())} AC_OUT tracks")

    # -- new copper, tested by geo.Ctx --------------------------------------------------------------------------------
    cx = geo.Ctx(b)
    made = []

    def line(net, L, pts, w, what):
        err = cx.poly(net, L, pts, w)
        if err:
            fail(f"{short(net)} {what} on {b.GetLayerName(L)}: {err}")
        made.extend(cx.last)
        log.append(f"track {short(net)} {b.GetLayerName(L)} w {w} ({what}), {geo.plen(pts):.1f} mm: "
                   + " ".join(f"({x:.3f},{y:.3f})" for x, y in pts))

    # 1. ISOGND on In3
    u2 = geo.pad_xy(b, "U30", "2")
    pts = ISO_PATH + [u2]
    for w in ISO_W:
        why = cx.poly(iso_net, IN3, pts, w, dry=True)
        if why is None:
            line(iso_net, IN3, pts, w, "kept C37-1 via piece to U30-2")
            break
        log.append(f"ISOGND In3 w {w}: {why}")
    else:
        fail("no legal In3 ISOGND run to U30-2")
    old_len = 4.525 + 12.3 + 0.03 + 46.2
    log.append(f"ISOGND U4 side 2 to U30-2: about {old_len:.0f} mm and 1 via -> "
               f"{4.525 + geo.plen(pts):.1f} mm on In3, no via (C37-1 via to U30-2)")

    # 2. AC_OUT_2 / AC_OUT_1, each tested by geo.Ctx and then against every other net at LIMIT (partner excepted)
    # the INDUCTOR_OUTPUT pours (pour 14, clearance 2.0, and the link zone, 2.5) were filled round the old diagonals;
    # their refill keeps their own clearance from the new ones (above the 1.0 mm HV-HV rule), so they are not obstacles
    cx.pierce = {IO}
    for net in ("AC_OUT_1", "AC_OUT_2"):
        line(ac_net[net], BC, AC[net][1], AC_W, f"diagonal {DIAG} mm south-east")
    cx.pierce = set()
    others = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.IsOnLayer(BC) and p.GetNetname():
                others.append((p.GetNetname(), p.GetEffectiveShape(BC), f"pad {fp.GetReference()}-{p.GetNumber()}"))
    for t in b.GetTracks():
        if t.GetNetname() and (t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() == BC):
            others.append((t.GetNetname(), t.GetEffectiveShape(BC), f"{'via' if t.Type() == pcbnew.PCB_VIA_T else 'track'}"
                                                                  f" {xy(t.GetStart())}"))
    for o in made:
        n = short(o.GetNetname())
        if n not in AC:
            continue
        g = min_gap(o.GetEffectiveShape(BC), [x for x in others if short(x[0]) not in (n, AC_PARTNER[n])], LIMIT)
        if g:
            fail(f"new {n} piece {xy(o.GetStart())}-{xy(o.GetEnd())} is {g[0]:.3f} mm from {g[1]} ({g[2]})")
    # the pair's spacing: the new diagonals are as far apart as the old ones
    d_old = abs((AC["AC_OUT_2"][0][1][1] - AC["AC_OUT_2"][0][1][0]) - (AC["AC_OUT_1"][0][1][1] - AC["AC_OUT_1"][0][1][0]))
    d_new = abs((AC["AC_OUT_2"][1][1][1] - AC["AC_OUT_2"][1][1][0]) - (AC["AC_OUT_1"][1][1][1] - AC["AC_OUT_1"][1][1][0]))
    if abs(d_old - d_new) > 1e-3:
        fail("the AC_OUT pair spacing changed")
    log.append(f"AC_OUT_2 / AC_OUT_1 diagonals {DIAG} mm south-east (corners {S} mm east); pair spacing "
               f"{d_old / math.sqrt(2) - AC_W:.2f} mm edge to edge, unchanged; every new piece >= {LIMIT} mm from all other "
               "nets")

    # -- 1. keep-outs: the two circles round the old via go, B.Cu 2 loses its U4-8 via bump ---------------------------
    for name, L in KEEP_DEL.items():
        z = zs[name]
        x0, y0, x1, y1 = bbox(outline_pts(z.Outline().Outline(0)), M)
        rows.append(("area", L, x0, y0, x1, y1, "", f"{TAG}: fill keep-out '{name}' deleted with the ISOGND via "
                                                       "(old outline; the HV pour fills in again)"))
        b.Remove(z)
        log.append(f"fill keep-out '{name}' deleted (x {x0 + M:.2f} .. {x1 - M:.2f}, y {y0 + M:.2f} .. {y1 - M:.2f})")
    old = pcbnew.SHAPE_POLY_SET(kb2.Outline())
    old_pts = outline_pts(old.Outline(0))
    ob = kb2.GetBoundingBox()
    cover = pcbnew.SHAPE_POLY_SET()
    nobj = 0
    for fp in b.GetFootprints():
        for p in fp.Pads():
            n = p.GetNetname()
            if p.IsOnLayer(BC) and n and n != IO and not is_hv(n) and ob.Intersects(p.GetBoundingBox()):
                p.TransformShapeToPolygon(cover, BC, F(rule(n, IO) + 0.08), F(0.01), pcbnew.ERROR_OUTSIDE)
                nobj += 1
    for t in b.GetTracks():
        n = t.GetNetname()
        if n and n != IO and not is_hv(n) and (t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() == BC) \
                and ob.Intersects(t.GetBoundingBox()):
            t.TransformShapeToPolygon(cover, BC, F(rule(n, IO) + 0.08), F(0.01), pcbnew.ERROR_OUTSIDE)
            nobj += 1
    cover.Simplify()
    new = pcbnew.SHAPE_POLY_SET(old)
    new.BooleanIntersection(cover)
    new.Simplify()
    if new.OutlineCount() != 1 or new.HoleCount(0):
        fail(f"'{KEEP_B2}' redrawn: {new.OutlineCount()} outlines")
    if new.Contains(geo.P(*BUMP)):
        fail(f"'{KEEP_B2}' still has the bump at {BUMP}")
    new_pts = outline_pts(new.Outline(0))
    set_outline(kb2, new_pts)
    x0, y0, x1, y1 = bbox(old_pts, M)
    rows.append(("area", "B.Cu", x0, y0, x1, y1, "", f"{TAG}: fill keep-out '{KEEP_B2}' redrawn without the U4-8 via "
                                                     "bump (old outline)"))
    lost = pcbnew.SHAPE_POLY_SET(old)
    lost.BooleanSubtract(new)
    log.append(f"fill keep-out '{KEEP_B2}': {len(old_pts)} -> {len(new_pts)} points, "
               f"{old.Area() / 1e12:.2f} -> {new.Area() / 1e12:.2f} mm2 (offsets of {nobj} B.Cu objects); "
               f"removed {lost.Area() / 1e12:.2f} mm2 round the old U4-8 via")

    # -- rows for the new copper; fence ------------------------------------------------------------------------------
    for o in made:
        a, c = xy(o.GetStart()), xy(o.GetEnd())
        m = T(o.GetWidth()) / 2 + M
        rows.append(("unrouted", "*", min(a[0], c[0]) - m, min(a[1], c[1]) - m, max(a[0], c[0]) + m,
                     max(a[1], c[1]) + m, "", f"{TAG}: new {short(o.GetNetname())} copper on "
                                                f"{b.GetLayerName(o.GetLayer())}"))
        for q in (a, c):
            if block_of(*q) != "B":
                fail(f"new copper outside block B at {q}")
    log.append(f"{len(made)} new tracks, 0 vias; via balance -{len(DEAD_VIAS)} +0; 2 keep-outs deleted, 1 redrawn")

    with open(rows_out, "w") as fh:
        fh.write("kind,layer,x,y,x1,y1,net,note\n")
        for k, L, a0, b0, a1, b1, net, note in rows:
            fh.write(f'{k},{L},{a0:.2f},{b0:.2f},{a1:.2f},{b1:.2f},{net},"{note}"\n')
    log.append(f"{len(rows)} rows for lib/v6_copper.csv -> {os.path.relpath(rows_out)}")
    pcbnew.SaveBoard(b.GetFileName(), b)
    print("\n".join(["== v6 step 12: block B ISOGND to U30 on In3, INDUCTOR_OUTPUT neck (AC_OUT diagonals)"]
                    + ["  " + x for x in log] + [f"  saved {b.GetFileName()}"]))


if __name__ == "__main__":
    main()
