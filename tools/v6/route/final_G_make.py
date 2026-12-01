#!/usr/bin/env python3
"""Makes tools/v6/route/final_G_copper.csv from the drawn design below (kipy; development tool of final_G_chain.sh).

  kipy final_G_make.py BASE_FILLED.kicad_pcb [OUT.kicad_pcb] [section ...] [--keep-going]

BASE_FILLED is the 055bd19 board refilled (geo.Ctx reads the pour fills). The final pass of block G (aux flyback,
V6_PLAN section 16) plus the ISOPGND tongues at J38 (block D proposal 5, approved). Every piece is drawn by script and
tested by geo.Ctx before it is added (2.5 mm high-voltage rule, domain gaps, other nets' pours, keep-outs); the
multi-layer A* of block D (block_D_maze.py) finds the short runs. Report: reports/v6/blocks/final_G.md.

Sections:
  isognd1  C94-2 (U8's 5V_ISOL output cap) -> the T1-9 / R109-2 / C116-2 B.Cu ISOGND group (B.Cu)
  isognd2  U8's ISOGND pours ("v4 fix 1" In1) -> the card I In1 ISOGND plane: a small In1 zone (no tracks on In1)
  gnd3     C41-2's B.Cu stub (76.5, -8.9) -> a via into G's In2 / In4 GND north zones
  v5       E's 5V In2 end (64.3, -24.514) -> G's 5V In3 run at (70.1, -24.55); G's dead In3 diagonal to (67.0, -21.45)
           is deleted
  isopgnd  ISOPGND tongues on F / In2 / In4 down over J38's south pins; block D's four 1.5 mm In2 / In4 links go
DC+ (band <-> pour 5) is not drawn: the two pours do not meet anywhere (final_G.md, proposal 1).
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
import drawlib as D  # noqa: E402
import block_D_make as DM  # noqa: E402
from geo import F, T, xy  # noqa: E402

FC, IN1, IN2, IN3, IN4, BC = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu
FIELDS = DM.FIELDS
CSV = os.path.join(HERE, "final_G_copper.csv")
DM.KEEP_GOING = "--keep-going" in sys.argv

# dead copper (net short name, layer, a, b), matched within 0.006 mm
DEAD = [
    # G's 5V In3 diagonal to the old west port (67.0, -21.45): E's 5V ends at (64.3, -24.514) In2 instead
    ("5V", "In3.Cu", (70.1, -24.55), (67.0, -21.45)),
    # block D's 1.5 mm J38 south pin -> north pin links: the widened tongues cover both pin rows
    ("ISOPGND", "In2.Cu", (22.23, 46.73), (22.23, 49.27)), ("ISOPGND", "In2.Cu", (24.77, 46.73), (24.77, 49.27)),
    ("ISOPGND", "In4.Cu", (22.23, 46.73), (22.23, 49.27)), ("ISOPGND", "In4.Cu", (24.77, 46.73), (24.77, 49.27)),
]
NEEDZONE = ["v6 bus ISOPGND F", "v6 bus ISOPGND In2", "v6 bus ISOPGND In4", "v4 fix 1 ISOGND under the 20 V iso return",
            "v5 card I In1.Cu ISOGND", "v6 aux P In2.Cu GND north", "v6 aux P In4.Cu GND north",
            "Proteus B.Cu pour 15", "Proteus F.Cu pour 22"]
# J38 tongue: x 21 .. 26 as the bus tongue, from y 44.9 (below the south pins' 2.5 mm clearance ring) into the tongue
TONGUE = [(21.0, 44.9), (26.0, 44.9), (26.0, 48.6), (21.0, 48.6)]
TONGUE_LAYERS = ["F.Cu", "In2.Cu", "In4.Cu"]
# In1 ISOGND bridge between "v4 fix 1" (priority 90, y <= -13) and "v5 card I In1.Cu ISOGND" (priority 126, y >= -9.4)
BRIDGE = [(94.5, -13.6), (97.4, -13.6), (97.4, -9.0), (94.5, -9.0)]
ZONES = []      # (layer, net, name, pts, priority, clearance, min thickness)

PWR = 0.5


def isognd1(B):
    B.maze("ISOGND", (96.08, -24.25), (95.9, -34.55), [BC], PWR, (88.5, -36.0, 97.4, -23.0), "C94-2 -> T1-9 group",
           step=0.05)


def isognd2(B):
    # In1 is a ground-plane layer in the card area (check_layout: no tracks there): a small ISOGND zone joins
    # "v4 fix 1" (U8's In1 ISOGND, down to y -13) to the card I In1 plane (from y -9.4); the 5V_ISOL via (96.1, -9.0)
    # and the 15V_ISO via (93.87, -11.21) stay outside its 0.3 mm fill clearance
    ZONES.append(("In1.Cu", "ISOGND", "v6 final G ISOGND bridge In1", BRIDGE, 91, 0.3, 0.25))


def gnd3(B):
    B.maze("GND", (76.5, -8.9), (76.0, -12.5), [BC, IN2], PWR, (72.0, -14.0, 80.0, -8.0),
           "C41-2 stub -> via into the In2 / In4 GND north zones", la=[BC], lb=[IN2], step=0.05)


def v5(B):
    B.maze("5V", (64.3, -24.514), (70.1, -24.55), [IN2, IN3], 0.4, (62.5, -27.5, 71.0, -20.5),
           "E's In2 end -> G's In3 run", la=[IN2], lb=[IN3], step=0.05)


def isopgnd(B):
    for L in TONGUE_LAYERS:
        ZONES.append((L, "ISOPGND", f"v6 final G ISOPGND tongue J38 {L}", TONGUE, 7, 2.5, 0.1))


def main():
    src = sys.argv[1]
    out_board = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else None
    b = pcbnew.LoadBoard(src)
    rows = []
    dead, left = [], list(DEAD)
    for t in list(b.GetTracks()):
        if t.Type() == pcbnew.PCB_VIA_T:
            continue
        n, L = t.GetNetname().split("/")[-1], b.GetLayerName(t.GetLayer())
        a, c = xy(t.GetStart()), xy(t.GetEnd())
        for k, (dn, dl, da, dc) in enumerate(left):
            if dn == n and dl == L and ((math.dist(a, da) < 0.006 and math.dist(c, dc) < 0.006) or
                                        (math.dist(a, dc) < 0.006 and math.dist(c, da) < 0.006)):
                dead.append(t)
                left.pop(k)
                break
    DM.need(not left, f"dead pieces not found: {left}")
    for t in dead:
        a, c = xy(t.GetStart()), xy(t.GetEnd())
        rows.append(dict(kind="deadtrack", net=t.GetNetname(), layer=b.GetLayerName(t.GetLayer()), x1=a[0], y1=a[1],
                         x2=c[0], y2=c[1]))
        b.Delete(t)
    D.say(f"dead copper: {len(dead)} tracks")

    B = DM.Board(b)
    B.cx.via_pierce |= {"GND"}
    secs = [s for s in sys.argv[3:] if not s.startswith("--")] if out_board else []
    for sec in secs or ["isognd1", "isognd2", "gnd3", "v5", "isopgnd"]:
        D.say(f"== {sec}")
        globals()[sec](B)

    import block_D as BD
    made_ids = {BD.item_key(b, o) for o in B.made}
    pre, seen, new_pts = [], set(), []
    for o in B.made:
        if o.Type() == pcbnew.PCB_VIA_T:
            new_pts.append((xy(o.GetPosition()), None, T(o.GetWidth(FC)) / 2, o.GetNetname()))
        else:
            for q in (o.GetStart(), o.GetEnd()):
                new_pts.append((xy(q), o.GetLayer(), T(o.GetWidth()) / 2, o.GetNetname()))
    # the pads under the new zones count as touched too (J38's four pins)
    zpads = []
    for L, net, name, pts, *_ in ZONES:
        for fp in b.GetFootprints():
            for p in fp.Pads():
                x, y = xy(p.GetPosition())
                if p.GetNetname() == net and min(q[0] for q in pts) <= x <= max(q[0] for q in pts) and \
                        min(q[1] for q in pts) <= y <= max(q[1] for q in pts):
                    zpads.append((fp.GetReference(), p.GetNumber(), round(x, 3), round(y, 3)))
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if not p.GetNetname():
                continue
            hit = (fp.GetReference(), p.GetNumber(), round(xy(p.GetPosition())[0], 3), round(xy(p.GetPosition())[1], 3)) in zpads
            for q, L, hw, n in new_pts:
                if hit:
                    break
                if n != p.GetNetname() or (L is not None and not p.IsOnLayer(L)):
                    continue
                if p.GetEffectiveShape(L if L is not None else FC).Collide(geo.P(*q), F(hw + 0.001)):
                    hit = True
            if hit:
                x, y = xy(p.GetPosition())
                tag = f"{fp.GetReference()}-{p.GetNumber()}@{x:.2f},{y:.2f}"
                if tag not in seen:
                    seen.add(tag)
                    pre.append(dict(kind="pad", net=p.GetNetname(), x1=x, y1=y, tag=f"{fp.GetReference()}-{p.GetNumber()}"))
    for t in b.GetTracks():
        if BD.item_key(b, t) in made_ids:
            continue
        isvia = t.Type() == pcbnew.PCB_VIA_T
        for q, L, hw, n in new_pts:
            if n != t.GetNetname():
                continue
            if not isvia and L is not None and L != t.GetLayer():
                continue
            lay = L if L is not None else (FC if isvia else t.GetLayer())
            if t.GetEffectiveShape(lay).Collide(geo.P(*q), F(hw + 0.001)):
                if isvia:
                    p = xy(t.GetPosition())
                    pre.append(dict(kind="needvia", net=t.GetNetname(), x1=p[0], y1=p[1]))
                else:
                    a, c = xy(t.GetStart()), xy(t.GetEnd())
                    pre.append(dict(kind="needtrack", net=t.GetNetname(), layer=b.GetLayerName(t.GetLayer()), x1=a[0],
                                    y1=a[1], x2=c[0], y2=c[1]))
                break
    for name in NEEDZONE:
        pre.append(dict(kind="needzone", tag=name))
    for o in B.made:
        if o.Type() == pcbnew.PCB_VIA_T:
            x, y = xy(o.GetPosition())
            rows.append(dict(kind="via", net=o.GetNetname(), x1=x, y1=y, x2=T(o.GetDrillValue()), w=T(o.GetWidth(FC))))
        else:
            a, c = xy(o.GetStart()), xy(o.GetEnd())
            rows.append(dict(kind="track", net=o.GetNetname(), layer=b.GetLayerName(o.GetLayer()), x1=a[0], y1=a[1],
                             x2=c[0], y2=c[1], w=T(o.GetWidth())))
    for L, net, name, pts, prio, clr, mt in ZONES:
        r = dict(kind="zone", net=net, layer=L, x1=float(prio), y1=clr, x2=mt,
                 tag=name + "|" + ";".join(f"{x:.3f} {y:.3f}" for x, y in pts))
        rows.append(r)
        import final_G as FG
        z = FG.mkzone(b, {k: ("" if v is None else (f"{v}" if not isinstance(v, str) else v)) for k, v in r.items()})
        b.Add(z)
        z.thisown = False
    order = {"pad": 0, "needtrack": 1, "needvia": 2, "needzone": 3, "deadtrack": 4, "track": 7, "via": 8, "zone": 9}
    allr = sorted(pre + rows, key=lambda r: order[r["kind"]])

    def f6(v):
        return f"{v:.6f}" if isinstance(v, float) else ("" if v is None else str(v))
    if not DM.FAIL:
        with open(CSV, "w", newline="") as fh:
            w = csv.DictWriter(fh, FIELDS)
            w.writeheader()
            for r in allr:
                w.writerow({k: f6(r.get(k)) for k in FIELDS})
        D.say(f"final_G_make: {dict(collections.Counter(r['kind'] for r in allr))} -> {CSV}")
    D.say(f"final_G_make: {len(B.made)} new items, {len(ZONES)} zones; failures: {len(DM.FAIL)}")
    for f in DM.FAIL:
        D.say("   " + f)
    if out_board:
        pcbnew.SaveBoard(out_board, b)
        D.say(f"final_G_make: dev board {out_board}")


if __name__ == "__main__":
    main()
