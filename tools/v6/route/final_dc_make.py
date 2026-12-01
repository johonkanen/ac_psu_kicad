#!/usr/bin/env python3
"""Makes tools/v6/route/final_dc_copper.csv: the DC+ link between the primary bus band and the bulk caps' pour 5 at
J31's tongue (final_G.md proposal 1 with the In1 doubling, chosen by the user 2026-11-29). kipy; dev tool of
final_dc_chain.sh.

  kipy final_dc_make.py zones BASE_FILLED.kicad_pcb OUT_ZONES.kicad_pcb      stage 1: add the two zones (refill next)
  kipy final_dc_make.py vias  ZONES_FILLED.kicad_pcb OUT.kicad_pcb [--keep-going]
                                                                            stage 2: stitching vias + keep-outs, CSV

Stage 1 adds (the In1 zone's south corner stays off the In1 tongue's corner (18.5, -57.5): a shared corner left a
0.0 mm2 sliver island of the bus zone)
  - "v6 final DC+ link F.Cu J31": DC+ F.Cu, priority 25 (over PGND F.Cu pour 7's 24), clearance 2.5; it overlaps pour
    5's lobe (x 21.6 .. 31.8, to y -46) and J31's band tongue (x 8.5 .. 18.5, from y -56);
  - "v6 final DC+ link In1.Cu J31": DC+ In1 over the same path, overlapping J31's In1 band tongue in the south and
    running east under pour 5 (x 18.5 .. 33, y -40.5 .. -52; the fill keeps 2.5 mm from PE8 / C10 / C7 and the
    GPIO_BYPASS_RLY In1 lane) to the via field at x 32.6 .. 36.1, y -36 .. -39.
Stage 2 places a field of through vias in the overlap of the refilled F.Cu DC+ copper (pour 5 / link zone) and the
In1 link zone, each tested by geo.Ctx (2.5 mm high-voltage rule on every layer, domain gaps, other pours) with PGND
pierceable; the PGND pours they cross (B.Cu pour 0) get one fill keep-out per layer, the union of 2.5 mm + via radius
+ 0.08 mm discs (as blocks C / D), so the fill keeps the high-voltage rule.
"""
import collections
import csv
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geo  # noqa: E402
from geo import F, T, xy  # noqa: E402
from hv import is_hv  # noqa: E402

FIELDS = ["kind", "net", "layer", "x1", "y1", "x2", "y2", "w", "tag"]
CSV = os.path.join(HERE, "final_dc_copper.csv")
FZ = ("F.Cu", "DC+", "v6 final DC+ link F.Cu J31", 25, 2.5, 0.25,
      [(9.0, -57.0), (18.5, -57.0), (18.5, -52.0), (22.5, -52.0), (22.5, -44.0), (24.0, -44.0), (24.0, -40.5),
       (9.0, -40.5)])
IZ = ("In1.Cu", "DC+", "v6 final DC+ link In1.Cu J31", 25, 2.5, 0.25,
      [(9.0, -58.5), (18.3, -58.5), (18.3, -56.5), (18.5, -56.5), (18.5, -52.0), (33.0, -52.0), (33.0, -47.0), (37.0, -47.0), (37.0, -35.0),
       (32.0, -35.0), (32.0, -40.5), (9.0, -40.5)])
ZONES = [FZ, IZ]
NEEDZONE = ["Proteus F.Cu pour 5 (fix 14)", "v6 bus DC+ F", "v6 bus DC+ In1", "Proteus F.Cu pour 7",
            "Proteus B.Cu pour 0 (fix 14)"]
# via field search box: the only place where a DC+ via clears every layer near the link's north end. In3 carries MDATA
# along y -42 (x < 39) and down x 39, B.Cu 15V along y -46.8, In1 GPIO_BYPASS_RLY along y -39.3 and then NE from
# (28.26, -39.3): the field lies north of MDATA, west of its x 39 run and east of GPIO's diagonal (x 32.6 .. 36.1)
FIELD = (32.0, -40.0, 37.0, -35.0)
PITCH = 0.9


def zone_row(z):
    L, net, name, prio, clr, mt, pts = z
    return dict(kind="zone", net=net, layer=L, x1=float(prio), y1=clr, x2=mt,
                tag=name + "|" + ";".join(f"{x:.3f} {y:.3f}" for x, y in pts))


def stage_zones(src, out):
    import final_dc as FD
    b = pcbnew.LoadBoard(src)
    for z in ZONES:
        r = {k: (v if isinstance(v, str) else f"{v}") for k, v in zone_row(z).items()}
        o = FD.mkzone(b, r)
        b.Add(o)
        o.thisown = False
    pcbnew.SaveBoard(out, b)
    print(f"final_dc_make: {len(ZONES)} zones added -> {out} (refill it next)")


def fills(b, layer, net):
    L = b.GetLayerID(layer)
    return [z.GetFilledPolysList(L) for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(L)
            and z.GetNetname() == net]


def stage_vias(src, out):
    b = pcbnew.LoadBoard(src)
    cx = geo.Ctx(b)
    cx.via_pierce = {"PGND"}       # PGND pours are cut back by the keep-outs below
    fF, fI = fills(b, "F.Cu", "DC+"), fills(b, "In1.Cu", "DC+")
    vias, why_n = [], collections.Counter()
    r_in = geo.VIA / 2 + 0.3       # the via disc must lie inside both DC+ fills with 0.3 mm to spare
    x0, y0, x1, y1 = FIELD
    y = y1
    while y >= y0 - 1e-9:
        x = x0
        while x <= x1 + 1e-9:
            ok = all(_disc_in(fs, x, y, r_in) for fs in (fF, fI))
            if ok and all(math.dist((x, y), q) >= PITCH - 1e-6 for q in vias):
                why = []
                v = cx.via_ok("DC+", x, y, why=why)
                if v is not None:
                    cx.commit(v)
                    vias.append((x, y))
                else:
                    why_n[why[-1].split(":")[0] if why else "?"] += 1
            x = round(x + 0.2, 4)
        y = round(y - 0.2, 4)
    print(f"final_dc_make: {len(vias)} stitching vias; rejected by layer: {dict(why_n)}")
    if len(vias) < 6:
        sys.exit("final_dc_make: FAILED: fewer than 6 stitching vias fit")
    # keep-outs: PGND pours (other nets' HV-relevant pours) within the rule of each via, one union per layer
    rows, ko = [], {}
    for L in cx.layers:
        ps = pcbnew.SHAPE_POLY_SET()
        for znet, fill, zb, zc in cx.zones[L]:
            if znet != "PGND" or not fill.OutlineCount():
                continue
            r = max(geo.Ctx.rule("DC+", znet), zc)
            for (x, y) in vias:
                if fill.Collide(geo.P(x, y), F(r + geo.VIA / 2 + 0.3)):
                    ch = pcbnew.SHAPE_LINE_CHAIN()
                    rr = (r + geo.VIA / 2 + 0.08) / math.cos(math.pi / 24)
                    for k in range(48):
                        a = 2 * math.pi * k / 48
                        ch.Append(F(x + rr * math.cos(a)), F(-(y + rr * math.sin(a))))
                    ch.SetClosed(True)
                    ps.AddOutline(ch)
        if ps.OutlineCount():
            ps.Simplify()
            ko[b.GetLayerName(L)] = ps
    for L, ps in ko.items():
        for k in range(ps.OutlineCount()):
            ol = ps.Outline(k)
            pts = [(round(T(ol.CPoint(i).x), 3), round(-T(ol.CPoint(i).y), 3)) for i in range(ol.PointCount())]
            rows.append(dict(kind="keepout", layer=L,
                             tag=f"v6 final DC+ link HV keep-out {L} {k + 1}|" + ";".join(f"{x} {y}" for x, y in pts)))
    print(f"final_dc_make: keep-outs: " + ", ".join(f"{L} {ps.OutlineCount()}" for L, ps in ko.items()))
    # pads in the zones' outlines that the new copper joins (DC+), checked by the replay
    pre = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == "DC+" and fp.GetReference() == "J31":
                x, y = xy(p.GetPosition())
                pre.append(dict(kind="pad", net="DC+", x1=x, y1=y, tag=f"J31-{p.GetNumber()}"))
    for nm in ("C11", "C10"):
        fp = b.FindFootprintByReference(nm)
        for p in fp.Pads():
            x, y = xy(p.GetPosition())
            pre.append(dict(kind="pad", net=p.GetNetname(), x1=x, y1=y, tag=f"{nm}-{p.GetNumber()}"))
    for name in NEEDZONE:
        pre.append(dict(kind="needzone", tag=name))
    vrows = [dict(kind="via", net="DC+", x1=x, y1=y, x2=geo.DRILL, w=geo.VIA) for x, y in vias]
    allr = pre + vrows + [zone_row(z) for z in ZONES] + rows

    def f6(v):
        return f"{v:.6f}" if isinstance(v, float) else ("" if v is None else str(v))
    with open(CSV, "w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        for r in allr:
            w.writerow({k: f6(r.get(k)) for k in FIELDS})
    print(f"final_dc_make: {dict(collections.Counter(r['kind'] for r in allr))} -> {CSV}")
    for r in rows:
        import final_dc as FD
        o = FD.mkkeepout(b, {k: (v if isinstance(v, str) else f"{v}") for k, v in r.items()})
        b.Add(o)
        o.thisown = False
    pcbnew.SaveBoard(out, b)
    print(f"final_dc_make: dev board {out}")


def _disc_in(fs, x, y, r):
    c = geo.P(x, y)
    for f in fs:
        if not f.Contains(c):
            continue
        # every point of the disc inside the fill: the centre is inside and the outline is farther than r
        if _outline_dist(f, c) >= F(r):
            return True
    return False


def _outline_dist(f, c):
    best = None
    for k in range(f.OutlineCount()):
        ol = f.Outline(k)
        d = ol.SquaredDistance(c, True)
        best = d if best is None else min(best, d)
    return math.sqrt(best) if best is not None else 1e18


if __name__ == "__main__":
    if sys.argv[1] == "zones":
        stage_zones(sys.argv[2], sys.argv[3])
    else:
        stage_vias(sys.argv[2], sys.argv[3])
