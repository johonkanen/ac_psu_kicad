#!/usr/bin/env python3
"""Makes tools/v6/route/block_C_copper.csv from the drawn design below (kipy; development tool of block_C_chain.sh).

  kipy block_C_make.py BASE_FILLED.kicad_pcb [OUT.kicad_pcb]

BASE_FILLED is the e2b584e board refilled (geo.Ctx reads the pour fills). Every piece is drawn by script and tested
by geo.Ctx: 2.5 mm between a high-voltage net (hv.py) and any other net on a layer, 1.0 mm between two high-voltage
nets, the domain gaps (PE8 / C7 / C10 are earth: 2.5 mm from P copper), pours and keep-outs. Low-voltage pours that
a piece may cross are named per piece (the refill makes room: In4 GND strip, PGND pour 7 / pour 0, 15V pour 20).
The only high-voltage pour new copper enters is the DC+ F.Cu pour 5 at C150 / C151 (the 0603 caps of J22 stand in
it with a 1.5 mm ring); fill keep-outs cut it back 2.5 mm from every object of block C it comes closer to (as
blocks A and B).

What block C adds (block_C.md):
  - the nine primary PWMs from E's ports (y -46, x 41.5 .. 45.5) to J21 / J22 / J23. PE8, C7 and C10 (earth,
    2.5 mm) close the way west, so all nine go down the one channel east of C7 (x 48 .. 49.6), then west under the
    C7 / C10 row. J21's three go up between C10-1 and C10-2 and west to J21 (PWM_TRANS1 ends on F.Cu, the swap of
    its pair). J22's three drop to B.Cu (vias on a diagonal), J23's three to In4; both come back east. J23's run on
    In4 north of J22, beside the 15V In4 run, under J34 / J33 (the only way past J33 inside C);
  - A's ports: 15V / VCC / 5V on In4 and GND on In1 at J21; J21's GND pins, C148 / C149 to the In4 GND strip;
  - J22's caps C150 / C151, the 15V trunk end, C10-1 (PGND) to the bus, C57 (E's 5V, GND pour 19) to the strip and
    to J23's 5V;
  - pass-1 copper redrawn: the 5V F.Cu run J21 - J22 moved 2.5 mm south (the vias of the PWM U-turn stand on its
    old line), the 15V In4 run's east end turned so the J23 PWMs pass it; dead pass-1 stubs deleted.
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
from blocks import block_of  # noqa: E402
from geo import F, T, xy  # noqa: E402

FC, IN1, IN2, IN3, IN4, BC = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu
FIELDS = ["kind", "net", "layer", "x1", "y1", "x2", "y2", "w", "tag"]
CSV = os.path.join(HERE, "block_C_copper.csv")

STRIP = "v6 strip In4 GND"
POUR7 = "Proteus F.Cu pour 7"
POUR0 = "Proteus B.Cu pour 0 (fix 14)"
POUR20 = "Proteus F.Cu pour 20"
POUR5 = "Proteus F.Cu pour 5 (fix 14)"
SIG, PWR = 0.2, 0.3

# ---- ports (met as they are) -----------------------------------------------------------------------------------
Y_E = -46.0
EPORT = {   # E's ports on y = -46 (block_E.md): x, layer
    "PWM_G1": (41.5, IN3), "PWM_G2": (42.0, IN2), "PWM_TRANS1": (42.5, IN3),
    "PWM_G3": (43.0, IN3), "PWM_G4": (43.5, IN3), "PWM_TRANS2": (44.0, IN2),
    "DAB_PWM_PRI_HI": (44.5, IN2), "DAB_PWM_PRI_LO": (45.0, IN2), "PWM_TRANS3": (45.5, IN3)}
# the PWM bundle: latitude of the eastward run under the ports, x of the descent, latitude of the westward run
LANE = {   # net: (y_top, x_down, y_bottom)
    "PWM_TRANS3": (-46.9, 49.55, -62.95), "PWM_G4": (-47.3, 49.15, -60.55), "PWM_G3": (-47.7, 48.75, -59.95),
    "PWM_TRANS1": (-48.1, 48.35, -59.10), "PWM_G1": (-48.5, 47.95, -58.70),
    "DAB_PWM_PRI_LO": (-46.9, 49.15, -62.35), "DAB_PWM_PRI_HI": (-47.3, 48.75, -61.75),
    "PWM_TRANS2": (-47.7, 48.35, -61.15), "PWM_G2": (-48.1, 47.95, -58.70)}
# U-turn vias on a diagonal (NW -> SE): J22's three to B.Cu, J23's three to In4
UVIA = {"PWM_G3": (43.45, -59.95), "PWM_G4": (44.10, -60.55), "PWM_TRANS2": (44.75, -61.15),
        "DAB_PWM_PRI_HI": (45.40, -61.75), "DAB_PWM_PRI_LO": (46.05, -62.35), "PWM_TRANS3": (46.70, -62.95)}

# kept copper the new copper joins or keeps (must exist): (net, layer, a, b)
NEED = [
    ("15V", "B.Cu", (48.9, -54.0), (48.9, -56.05)),          # 15V trunk end (C150-1 joins it ... see below)
    ("VCC", "B.Cu", (2.6, -52.2), (2.65, -52.25)),            # C's VCC copper, A's VCC port joins it
    ("5V", "F.Cu", (21.2, -59.0), (21.25, -59.05)),           # the 5V F.Cu run, kept part
    ("5V", "In3.Cu", (58.4, -59.5), (63.05, -54.85)),         # 5V In3 trunk J22 -> J23 (C151-1 joins it)
    ("15V", "In4.Cu", (63.6, -66.3), (82.4, -66.3)),          # 15V In4 run J22 -> J23, kept part
    ("15V", "In4.Cu", (59.15, -61.85), (63.6, -66.3)),
    ("5V", "B.Cu", (93.9, -63.2), (94.9, -63.2)),             # J23's 5V, C57 joins it at the via
]
NEEDVIA = [("15V", (59.15, -61.85)), ("15V", (85.15, -63.55)), ("5V", (95.45, -63.1)), ("5V", (20.0, -55.2))]
NEEDZONE = [STRIP, POUR5, "v6 bus PGND B", "v6 bus DC+ In1", "v6 bus DC+ In3", "v6 bus PGND In2", "v6 bus DC+ F",
            "v6 SW_AFE_1 F.Cu", "v6 SW_AFE_1 In1.Cu"]
# dead / moved pass-1 copper (deleted): (net, layer, a, b), matched within 0.006 mm
DEAD = [
    # dangling GND / 15V stubs at J21
    ("GND", "B.Cu", (3.1, -50.14), (3.1, -49.71)), ("GND", "In1.Cu", (3.1, -49.71), (3.1, -49.25)),
    ("GND", "In1.Cu", (3.1, -49.25), (3.08, -49.24)),
    ("15V", "In3.Cu", (3.2, -49.05), (3.25, -49.05)), ("15V", "In3.Cu", (3.25, -49.05), (4.0, -49.8)),
    ("15V", "In3.Cu", (4.0, -49.8), (4.0, -49.85)), ("15V", "In3.Cu", (4.0, -49.85), (4.0, -49.86)),
    # the 5V F.Cu run J21 - J22 at y -61.1 (moved to y -63.65)
    ("5V", "F.Cu", (21.25, -61.05), (21.25, -59.05)), ("5V", "F.Cu", (21.3, -61.1), (21.25, -61.05)),
    ("5V", "F.Cu", (53.95, -61.1), (21.3, -61.1)), ("5V", "F.Cu", (54.0, -61.05), (53.95, -61.1)),
    ("5V", "F.Cu", (54.1, -61.05), (54.0, -61.05)), ("5V", "F.Cu", (54.15, -61.0), (54.1, -61.05)),
    ("5V", "F.Cu", (54.2, -61.0), (54.15, -61.0)), ("5V", "F.Cu", (54.3, -60.9), (54.2, -61.0)),
    ("5V", "F.Cu", (54.35, -60.9), (54.3, -60.9)), ("5V", "F.Cu", (54.6, -60.65), (54.35, -60.9)),
    ("5V", "F.Cu", (54.6, -60.55), (54.6, -60.65)), ("5V", "F.Cu", (55.0, -60.15), (54.6, -60.55)),
    ("5V", "F.Cu", (55.02, -60.13), (55.0, -60.15)),
    # the 15V In4 run's east end (turned so the J23 PWMs rise west of it)
    ("15V", "In4.Cu", (82.4, -66.3), (85.15, -63.55)),
]
# the pass-1 PWM_G1 In3 stub at J21-1 (37 pieces of a cut run): every PWM_G1 In3 piece in this box
DEADBOX = [("PWM_G1", "In3.Cu", (1.4, -52.1, 7.2, -51.0))]

PADS = ["J21-1", "J21-2", "J21-3", "J21-4", "J21-5", "J21-6", "J21-7", "J21-9", "J22-1", "J22-2", "J22-3", "J22-5",
        "J22-6", "J22-7", "J22-9", "J23-1", "J23-3", "J23-5", "C148-2", "C149-2", "C150-1", "C150-2", "C151-1",
        "C151-2", "C10-1", "C57-1", "C57-2", "PE8-1", "C7-1", "C7-2", "C10-2", "J31-1", "J32-1", "J33-1", "J34-1",
        "J35-1", "J36-1"]

FAIL_BOARD = []


def need(cond, msg):
    if not cond:
        D.say("block_C_make: FAILED: " + msg)
        if FAIL_BOARD and len(sys.argv) > 2:
            pcbnew.SaveBoard(sys.argv[2] + ".fail.kicad_pcb", FAIL_BOARD[0])
        sys.exit(1)


class Ctx(geo.Ctx):
    """geo.Ctx with the pours remembered by name: self.skip (zone names) are left out of the tests of one piece."""

    def __init__(self, b):
        super().__init__(b)
        self.named = {l: [] for l in self.layers}
        for z in b.Zones():
            for l in self.layers:
                if z.IsOnLayer(l) and not z.GetIsRuleArea():
                    self.named[l].append(z.GetZoneName())
        for l in self.layers:
            assert len(self.named[l]) == len(self.zones[l])
        self.all_zones = {l: list(self.zones[l]) for l in self.layers}

    def skip(self, names=()):
        names = set(names)
        for l in self.layers:
            self.zones[l] = [z for n, z in zip(self.named[l], self.all_zones[l]) if n not in names]


def lane_pts(net):
    """the PWM run from E's port to the U-turn (J22 / J23) or to J21's climb, on the port's layer"""
    x0, L = EPORT[net]
    yt, xd, yb = LANE[net]
    pts = [(x0, Y_E), (x0, yt), (xd, yt), (xd, yb)]
    if net in UVIA:
        pts.append(UVIA[net])
    return pts, L


def main():
    src = sys.argv[1]
    out_board = sys.argv[2] if len(sys.argv) > 2 else None
    b = pcbnew.LoadBoard(src)
    FAIL_BOARD.append(b)
    rows = []

    # -- dead copper --------------------------------------------------------------------------------------------
    dead = []
    left = list(DEAD)
    for t in list(b.GetTracks()):
        if t.Type() == pcbnew.PCB_VIA_T:
            continue
        n, L = t.GetNetname().split("/")[-1], b.GetLayerName(t.GetLayer())
        a, c = xy(t.GetStart()), xy(t.GetEnd())
        for k, (dn, dl, da, dc) in enumerate(left):
            if dn == n and dl == L and ((math.dist(a, da) < 0.006 and math.dist(c, dc) < 0.006) or
                                        (math.dist(a, dc) < 0.006 and math.dist(c, da) < 0.006)):
                dead.append((t, a, c, L))
                left.pop(k)
                break
        else:
            for dn, dl, (bx0, by0, bx1, by1) in DEADBOX:
                if dn == n and dl == L and all(bx0 <= p[0] <= bx1 and by0 <= p[1] <= by1 for p in (a, c)):
                    dead.append((t, a, c, L))
    need(not left, f"dead pieces not found: {left}")
    for t, a, c, L in dead:
        rows.append(dict(kind="deadtrack", net=t.GetNetname(), layer=L, x1=a[0], y1=a[1], x2=c[0], y2=c[1]))
        b.Delete(t)
    D.say(f"dead copper: {len(dead)} tracks")

    cx = Ctx(b)
    made = []
    pad = lambda r, n: geo.pad_xy(b, r, n)  # noqa: E731

    def full(n):
        """the board's net name for a short name (nets can be hierarchical; never create a net)"""
        for code, ni in b.GetNetsByNetcode().items():
            if ni.GetNetname().split("/")[-1] == n:
                return ni.GetNetname()
        need(False, f"net {n} not on the board")

    def via(net, x, y, skip=(), what=""):
        cx.skip(skip)
        why = []
        v = cx.via_ok(full(net), x, y, why=why)
        cx.skip()
        need(v is not None, f"via {net} {what} at ({x}, {y}): {why}")
        cx.commit(v)
        made.append(v)
        return (x, y)

    def line(net, layer, pts, w, what="", skip=()):
        cx.skip(skip)
        err = cx.poly(full(net), layer, pts, w)
        cx.skip()
        need(err is None, f"{net} {what} on {b.GetLayerName(layer)}: {err}")
        made.extend(cx.last)
        D.say(f"{net} {what}: {geo.plen(pts):.1f} mm on {b.GetLayerName(layer)}")

    def route(net, layer, a, c, w, box, what="", skip=(), walls=(), step=None):
        """grid run on one layer (geo.Grid, A*), the staircases straightened at 45-degree multiples (geo.Ctx, dry)"""
        def octo(p, q):
            ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) % 45.0
            return min(ang, 45.0 - ang) < 0.5
        fn = full(net)
        cx.skip(skip)
        g = geo.Grid(cx, layer, box, w, fn, step=step)
        for r in walls:
            g.wall(*r)
        g.cost = [2.0 if q else 0.0 for q in g.soft]
        pts = g.route(a, c)
        if pts is None:
            cx.skip()
            need(False, f"{net} {what}: no route on {b.GetLayerName(layer)}")
        pts = D.simplify(pts)
        out, i = [pts[0]], 0
        while i < len(pts) - 1:
            for j in range(len(pts) - 1, i, -1):
                if j == i + 1 or (octo(pts[i], pts[j]) and cx.poly(fn, layer, [pts[i], pts[j]], w, dry=True) is None):
                    out.append(pts[j])
                    i = j
                    break
        pts = [(round(x, 3), round(y, 3)) for x, y in D.simplify(out)]
        cx.skip()
        line(net, layer, pts, w, what, skip=skip)
        D.say("    " + " ".join(f"({x:.2f},{y:.2f})" for x, y in pts))
        return pts

    # == A's ports at J21 ===========================================================================================
    j21 = {n: pad("J21", n) for n in ("1", "2", "3", "4", "5", "6", "7", "9")}
    line("15V", IN4, [(-2.0, -48.6), (j21["6"][0], -48.6), j21["6"]], PWR, "A port -48.6 In4 to J21-6 from the north",
         skip=[STRIP])
    line("5V", IN4, [(-2.0, -53.6), (j21["7"][0], -53.6), j21["7"]], PWR, "A port -53.6 In4 to J21-7 from the south",
         skip=[STRIP])
    vv = via("VCC", 0.3, -52.4, skip=[POUR7], what="beside J21-1")
    line("VCC", IN4, [(-2.0, -52.4), vv], PWR, "A port -52.4 In4 to its via", skip=[STRIP])
    line("VCC", BC, [vv, (2.6, -52.2)], 0.254, "via to C's VCC copper at (2.6, -52.2)")
    # GND: A's In1 port through J21-2 into J21-4, round the north of the pin row into J21-9, C148-2 / C149-2 by
    # vias onto that run, J21-9 on In4 down the J32 / J31 gap into the strip
    line("GND", IN1, [(-2.0, -49.86), j21["2"], j21["4"]], PWR, "A port -49.86 In1 through J21-2 to J21-4")
    line("GND", IN1, [j21["4"], (j21["4"][0], -49.0), (7.4, -49.0), (7.4, j21["9"][1]), j21["9"]], 0.25,
         "J21-4 north of the pin row to J21-9")
    c148, c149 = pad("C148", "2"), pad("C149", "2")
    g1 = via("GND", 2.73, -47.15, skip=[POUR7], what="C148-2")
    line("GND", FC, [c148, g1], 0.3, "C148-2 to its via", skip=[POUR7])
    line("GND", IN1, [g1, (2.73, -49.0)], 0.25, "C148-2 via down to the J21 GND run")
    g2 = via("GND", 6.25, -47.0, skip=[POUR7], what="C149-2")
    line("GND", FC, [c149, g2], 0.3, "C149-2 to its via", skip=[POUR7])
    line("GND", IN1, [g2, (6.25, -49.0)], 0.25, "C149-2 via down to the J21 GND run")
    line("GND", IN4, [j21["9"], (7.4, -51.99), (8.25, -52.84), (8.25, -66.0)], PWR,
         "J21-9 down the J32 / J31 gap into the In4 strip", skip=[STRIP])

    # == the nine PWMs ===============================================================================================
    for net in ["PWM_TRANS3", "PWM_G4", "PWM_G3", "PWM_TRANS1", "PWM_G1",
                "DAB_PWM_PRI_LO", "DAB_PWM_PRI_HI", "PWM_TRANS2", "PWM_G2"]:
        pts, L = lane_pts(net)
        if net in ("PWM_G1", "PWM_G2", "PWM_TRANS1"):
            continue
        line(net, L, pts, SIG, "E port down the channel east of C7 and west to the U-turn via")
        via(net, *UVIA[net], skip=[STRIP], what="U-turn")
    # J21: west under the C7 / C10 row, up between C10-1 and C10-2, west to J21
    XUP = {"PWM_G1": 26.4, "PWM_G2": 26.4, "PWM_TRANS1": 26.0}
    YW = {"PWM_G1": -52.4, "PWM_G2": -52.4, "PWM_TRANS1": -53.0}
    for net, pin in [("PWM_G1", "1"), ("PWM_G2", "3"), ("PWM_TRANS1", "5")]:
        pts, L = lane_pts(net)
        yb = LANE[net][2]
        px, py = j21[pin]
        pts += [(XUP[net], yb), (XUP[net], YW[net]), (px, YW[net])]
        if net != "PWM_TRANS1":
            pts.append((px, py))
        line(net, L, pts, SIG, f"E port down the channel east of C7, west, up between C10-1 / C10-2, to J21-{pin}")
    tv = via("PWM_TRANS1", j21["5"][0], YW["PWM_TRANS1"], skip=[POUR7, STRIP], what="below J21-5")
    line("PWM_TRANS1", FC, [tv, j21["5"]], SIG, "via up into J21-5 (the swap with PWM_G1)", skip=[POUR7])
    # J22 on B.Cu from the U-turn vias, into the south pin row (pin 1 from the west)
    j22 = {n: pad("J22", n) for n in ("1", "2", "3", "5", "6", "7", "9")}
    line("PWM_G3", BC, [UVIA["PWM_G3"], (50.7, -59.95), j22["1"]], SIG, "U-turn via to J22-1")
    line("PWM_G4", BC, [UVIA["PWM_G4"], (49.75, -60.55), (50.15, -60.95), (j22["3"][0], -60.95), j22["3"]], SIG,
         "U-turn via to J22-3")
    line("PWM_TRANS2", BC, [UVIA["PWM_TRANS2"], (49.7, -61.15), (49.95, -61.4), (j22["5"][0], -61.4), j22["5"]],
         SIG, "U-turn via to J22-5")
    # J23 on In4: back east, north of J22, beside the 15V In4 run under J34 / J33, up into the south pin row
    j23 = {n: pad("J23", n) for n in ("1", "3", "5")}
    c15 = -2.7          # the 15V In4 diagonal (59.15, -61.85) -> (63.6, -66.3): x + y = -2.7
    for net, k, pin in [("DAB_PWM_PRI_HI", 2, "1"), ("DAB_PWM_PRI_LO", 1, "3"), ("PWM_TRANS3", 0, "5")]:
        d = 0.48 + 0.38 * k                        # offset from the 15V run, centre to centre
        cc = c15 + d * math.sqrt(2)
        xu = 48.8 - 0.4 * k                        # climb west of J22
        yn = -58.06 + 0.38 * k                     # north of J22
        xs = 60.4 + 0.38 * k                       # the drop east of J22, west of J34
        yh = -66.3 + d                             # under J34 / J33
        xr = 83.14 - 0.38 * k                      # the climb east of J33
        ye = -60.99 + 0.38 * k                     # under J23's south row
        v = UVIA[net]
        px, py = j23[pin]
        pts = [v, (xu, v[1]), (xu, yn), (xs, yn), (xs, round(cc - xs, 3)), (round(cc - yh, 3), round(yh, 3)),
               (xr, round(yh, 3)), (xr, ye), (px, ye), (px, py)]
        line(net, IN4, pts, SIG, f"U-turn via north of J22, under J34 / J33 beside the 15V run, to J23-{pin}",
             skip=[STRIP])
    line("15V", IN4, [(82.4, -66.3), (84.0, -66.3), (85.15, -65.15), (85.15, -63.55)], 0.4,
         "15V In4 run's end turned east of the J23 PWMs", skip=[STRIP])

    # == J22's caps ===================================================================================================
    c150_1, c150_2, c151_1, c151_2 = pad("C150", "1"), pad("C150", "2"), pad("C151", "1"), pad("C151", "2")
    line("15V", FC, [c150_1, (c150_1[0], -56.0), (51.5, -57.27), (j22["6"][0], -57.27), j22["6"]], 0.3,
         "C150-1 to J22-6 from the north", skip=[POUR5])
    vg = via("GND", 51.9, -56.05, skip=[POUR5, POUR0, STRIP], what="C150-2")
    line("GND", FC, [c150_2, vg], 0.3, "C150-2 to its via", skip=[POUR5])
    line("GND", IN1, [vg, (j22["2"][0], -56.74), j22["2"]], 0.25, "C150-2 via to J22-2 from the north")
    v5 = via("5V", c151_1[0], -56.1, skip=[POUR5, POUR0, STRIP], what="C151-1")
    line("5V", FC, [c151_1, v5], 0.3, "C151-1 to its via", skip=[POUR5])
    line("5V", IN3, [v5, (61.8, -56.1)], 0.3, "C151-1 via to the 5V In3 trunk (J22 -> J23)")
    line("GND", FC, [c151_2, (c151_2[0], j22["9"][1]), j22["9"]], 0.3, "C151-2 to J22-9 from the east", skip=[POUR5])
    # 15V: the pass-1 B.Cu trunk end to C150-1's run (both reach J22-6; nothing more needed) -- see block_C.md
    # 5V F.Cu run J21 - J22 moved south of the U-turn vias
    line("5V", FC, [(21.25, -59.05), (21.25, -63.25), (21.65, -63.65), (54.62, -63.65), (j22["7"][0], -63.25),
                    j22["7"]], 0.4, "5V F.Cu run J21 - J22 at y -63.65 (was -61.1)")

    # == PGND: C10-1 (the Y cap) to the bus ===========================================================================
    c10 = pad("C10", "1")
    line("PGND", BC, [c10, (c10[0], -67.0)], 0.5, "C10-1 to the PGND bus band (B.Cu)")

    # == east end: C57 (E's 5V regulator output, GND pour 19) =========================================================
    c57_1, c57_2 = pad("C57", "1"), pad("C57", "2")
    g3 = via("GND", c57_1[0], -50.6, skip=[POUR20, STRIP], what="C57-1")
    line("GND", FC, [c57_1, g3], 0.5, "C57-1 to its via", skip=[POUR20])
    route("GND", IN4, g3, (108.9, -64.5), PWR, (96.0, -66.0, 118.0, -47.0), "C57-1 via to the In4 strip", skip=[STRIP])
    v57 = via("5V", c57_2[0], -50.6, skip=[POUR20], what="C57-2")
    line("5V", FC, [c57_2, v57], 0.5, "C57-2 to its via", skip=[POUR20])
    route("5V", BC, v57, (95.45, -63.1), PWR, (92.0, -65.0, 110.0, -48.0), "C57-2 via to J23's 5V via")

    # -- fill keep-outs: DC+ pour 5 cut back from every object of block C that it comes closer to than the rule -----
    objs = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if block_of(*xy(p.GetPosition())) == "C":
                objs.append(p)
    for t in b.GetTracks():
        q = t.GetPosition() if t.Type() == pcbnew.PCB_VIA_T else t.GetStart()
        if block_of(*xy(q)) == "C":
            objs.append(t)
    ps = pcbnew.SHAPE_POLY_SET()
    fills = [z for n, z in zip(cx.named[FC], cx.all_zones[FC]) if n == POUR5]
    for o in objs:
        if not o.IsOnLayer(FC):
            continue
        n = o.GetNetname()
        if not n or n.split("/")[-1] == "DC+":
            continue
        shp = o.GetEffectiveShape(FC)
        for znet, fill, zb, zc in fills:
            r = geo.Ctx.rule(n, znet)
            if r <= zc + 1e-6 or not fill.Collide(shp, F(r - 0.01)):
                continue
            o.TransformShapeToPolygon(ps, FC, F(r + 0.08), F(0.01), pcbnew.ERROR_OUTSIDE)
    ps.Simplify()
    nk = 0
    for k in range(ps.OutlineCount()):
        ol = ps.Outline(k)
        pts = [(round(T(ol.CPoint(i).x), 3), round(-T(ol.CPoint(i).y), 3)) for i in range(ol.PointCount())]
        name = f"v6 block C HV keep-out F.Cu {k + 1}"
        rows.append(dict(kind="keepout", layer="F.Cu", tag=name + "|" + ";".join(f"{x:.3f} {y:.3f}" for x, y in pts)))
        z = pcbnew.ZONE(b)
        z.SetIsRuleArea(True)
        z.SetLayer(FC)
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
    D.say(f"fill keep-outs: {nk} (F.Cu, DC+ pour 5)")

    # -- CSV ----------------------------------------------------------------------------------------------------
    pre = []
    for tag in PADS:
        ref, num = tag.rsplit("-", 1)
        p = geo.pad(b, ref, num)
        x, y = xy(p.GetPosition())
        pre.append(dict(kind="pad", net=p.GetNetname(), x1=x, y1=y, tag=tag))
    for n, L, a, c in NEED:      # written with the exact ends of the board's track
        hit = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and t.GetNetname() == full(n)
               and b.GetLayerName(t.GetLayer()) == L and sorted([xy(t.GetStart()), xy(t.GetEnd())]) and
               any(math.dist(xy(t.GetStart()), p) < 0.006 and math.dist(xy(t.GetEnd()), q) < 0.006
                   for p, q in ((a, c), (c, a)))]
        need(len(hit) == 1, f"kept track {n} {L} {a} {c}: {len(hit)} found")
        a, c = xy(hit[0].GetStart()), xy(hit[0].GetEnd())
        pre.append(dict(kind="needtrack", net=full(n), layer=L, x1=a[0], y1=a[1], x2=c[0], y2=c[1]))
    for n, p in NEEDVIA:
        hit = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == full(n)
               and math.dist(xy(t.GetPosition()), p) < 0.006]
        need(len(hit) == 1, f"kept via {n} {p}: {len(hit)} found")
        p = xy(hit[0].GetPosition())
        pre.append(dict(kind="needvia", net=full(n), x1=p[0], y1=p[1]))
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
    order = {"pad": 0, "needtrack": 1, "needvia": 2, "needzone": 3, "deadtrack": 4, "track": 5, "via": 6,
             "keepout": 8}
    allr = sorted(pre + rows, key=lambda r: order[r["kind"]])

    def f6(v):
        return f"{v:.6f}" if isinstance(v, float) else ("" if v is None else str(v))
    with open(CSV, "w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        for r in allr:
            w.writerow({k: f6(r.get(k)) for k in FIELDS})
    D.say(f"block_C_make: {dict(collections.Counter(r['kind'] for r in allr))} -> {CSV}")
    if out_board:
        pcbnew.SaveBoard(out_board, b)
        D.say(f"block_C_make: dev board {out_board}")


if __name__ == "__main__":
    main()
