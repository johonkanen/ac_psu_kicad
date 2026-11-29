#!/usr/bin/env python3
"""Makes the CSVs of tools/v6/route/final_E.py from the drawn design below (kipy; development tool of
final_E_chain.sh).

  kipy final_E_make.py BASE_FILLED.kicad_pcb [OUT.kicad_pcb] [--keep-going] [--only GROUP]

BASE_FILLED is the 055bd19 board refilled (geo.Ctx reads the pour fills). The final pass of block E (control-card
area, V6_PLAN.md section 16). Three groups, each drawn on the board the group before it left and written to its own
CSV:
  main  final_E_copper.csv      the open connections of E that close without touching other nets' copper, parts
                                or keep-outs: GND (U11-5, pour 19 -> U9-2), CTRLGND_A (U19-3 / -4), ADA3,
                                GPIO_BYPASS_RLY, ADCLK, PWM_TRANS3, GPIO_BYPASS_RLY_ISO
  p5    final_E_p5_copper.csv   proposal 1 (CLK1): SDATA1's B.Cu lane north of R87 redrawn west + In3, CLK1 takes
                                the lane
  p10   final_E_p10_copper.csv  proposal 2 (the J26 port swap): PWM_TRANS4 / DAB_PWM_LO_SEC / DAB_PWM_HI_SEC ports
                                in J26's order, D's three runs straight; needs E's 15V_ISO link to J26-6 redrawn
                                (In3 round J26's east side)
Every piece is drawn by script and tested by geo.Ctx before it is added (2.5 mm high-voltage rule, domain gaps,
other nets' pours and planes, keep-outs), with the classes of block_D_make.py and its maze router block_D_maze.py.
Block G (another helper's) is a wall for every maze; In1 / In4 are walls inside the card outline. final_E.md lists
what is drawn and why.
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
import drawlib as DL  # noqa: E402
import block_D_make as DM  # noqa: E402
from geo import T, xy  # noqa: E402

FC, IN1, IN2, IN3, IN4, BC = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu
FIELDS = DM.FIELDS
DM.KEEP_GOING = "--keep-going" in sys.argv
SIG = 0.2
CARD = (42.599, -18.766, 118.599, 46.361)      # tools/v5/card_layout_r1.CARD: no tracks on In1 / In4 inside
G_BOX = (67.0, -54.6, 97.5, -4.0)              # block G: another helper's, not touched
WALL_G = (G_BOX[0] - 0.3, G_BOX[1] - 0.3, G_BOX[2] + 0.3, G_BOX[3] + 0.3)
WALL_CARD = (CARD[0] - 0.3, CARD[1] - 0.3, CARD[2] + 0.3, CARD[3] + 0.3)


def walls(extra=None):
    w = {l: [WALL_G] for l in (FC, IN1, IN2, IN3, IN4, BC)}
    w[IN1] = w[IN1] + [WALL_CARD]
    w[IN4] = w[IN4] + [WALL_CARD]
    for l, r in (extra or {}).items():
        w[l] = w[l] + r
    return w


def say(s):
    DL.say(s)


class Board(DM.Board):
    def __init__(self, b):
        super().__init__(b)
        # planes a new via may perforate (the refill makes the antipad)
        self.cx.via_pierce = {"GND", "VCC", "CTRLGND_A", "3V3_CTRL", "ISOGND", "3V3_ISO", "CTRLGND", "5V_CTRL",
                              "ISOPGND"}

    def via_in_pad(self, ref, nums, what="", step=0.025):
        """a via inside one of the SMD pads ref-nums (via-in-pad, allowed by the user 2026-11-27, not preferred):
        the legal point nearest the pad centre (the pads of the same net are left out of the test), tied to the pad
        centre by a short track"""
        cx = self.cx
        best = None
        for num in nums:
            p = geo.pad(self.b, ref, num)
            net = p.GetNetname()
            x0, y0 = xy(p.GetPosition())
            bb = p.GetBoundingBox()
            hx, hy = T(bb.GetWidth()) / 2 - geo.VIA / 2, T(bb.GetHeight()) / 2 - geo.VIA / 2
            saved = {l: cx.items[l] for l in cx.layers}
            for l in cx.layers:
                cx.items[l] = [o for o in cx.items[l] if not (o[0] == net and o[3] == "pad")]
            try:
                n = int(max(hx, hy) / step) + 1
                for i in range(-n, n + 1):
                    for j in range(-n, n + 1):
                        dx, dy = i * step, j * step
                        if abs(dx) > hx + 1e-9 or abs(dy) > hy + 1e-9:
                            continue
                        d = math.hypot(dx, dy)
                        if best and d >= best[0]:
                            continue
                        if cx.via_ok(net, x0 + dx, y0 + dy) is not None:
                            best = (d, round(x0 + dx, 3), round(y0 + dy, 3), net, f"{ref}-{num}", (x0, y0), p)
            finally:
                for l in cx.layers:
                    cx.items[l] = saved[l]
        if not DM.need(best is not None, f"via in pad {ref}-{nums} {what}: no legal point"):
            return None
        d, x, y, net, tag, c, p = best
        v = cx.mkvia(net, x, y)
        lay = BC if p.GetParentFootprint().IsFlipped() else FC
        t = cx.mktrack(net, lay, c, (x, y), 0.25)
        cx.commit(v, t)
        self.made += [v, t]
        say(f"{net} {what}: via in pad {tag} at ({x}, {y}), {d:.3f} mm from its centre")
        return (x, y)


# ==== group main ==================================================================================================
MAIN_DEAD = [
    # 1. U11-5's GND F.Cu stubs (both ends dangle; U11-5 joins U11-6 now)
    ("GND", "F.Cu", (60.599, -0.182), (60.599, -0.981)), ("GND", "F.Cu", (60.599, -0.981), (60.599, -2.046)),
    ("GND", "F.Cu", (60.599, -2.046), (60.601, -2.048)),
    # 2. U9-2's GND In1 stub (its far end dangles; U9-2 joins pour 19 on B.Cu now)
    ("GND", "In1.Cu", (109.2, -41.2), (110.75, -42.75)),
    # 4. ADA3: the kept F.Cu piece from R9-1 that ends at (53.639, 1.561) (a jog there is too close to U15-B5)
    ("ADA3", "F.Cu", (51.3, 1.561), (53.639, 1.561)),
    # 7. GPIO_BYPASS_RLY: the dangling F.Cu stub on the kept v4 via
    ("GPIO_BYPASS_RLY", "F.Cu", (45.523, -22.037), (47.693, -19.867)),
    # 6. PWM_TRANS3: C's In3 run from the port (45.5, -46) to its via (46.7, -62.95). It lies under the DC+ F.Cu
    # pour 5 (no via possible) inside E's closed In3 lane fan, so no In3 run reaches it; redrawn on In2
    ("PWM_TRANS3", "In3.Cu", (45.5, -46.0), (45.5, -46.9)), ("PWM_TRANS3", "In3.Cu", (45.5, -46.9), (49.55, -46.9)),
    ("PWM_TRANS3", "In3.Cu", (49.55, -46.9), (49.55, -62.95)), ("PWM_TRANS3", "In3.Cu", (49.55, -62.95), (46.7, -62.95)),
]
MAIN_NEEDZONE = ["Proteus F.Cu pour 19", "Proteus F.Cu pour 19 (part 2)", "v5 card CA In1.Cu CTRLGND_A",
                 "v5 card CA In4.Cu CTRLGND_A"]


def gnd(B):
    """1. GND: U11-5 to U11-6 on F.Cu; 2. GND pour 19 (C67-1) to pour 19 part 2 (U9-2): a via in pour 19, B.Cu"""
    B.line("GND", FC, [B.pad("U11", "5"), B.pad("U11", "6")], 0.25, "U11-5 -> U11-6 (as U11-6 -> U11-7)")
    v = B.via("GND", 104.6, -42.2, what="in pour 19")
    B.maze("GND", v, B.pad("U9", "2"), [BC], 0.4, (100.0, -46.0, 113.0, -37.0), "pour 19 via -> U9-2 (B.Cu)",
           la=[BC], thc=True, no_via=True, walls=walls())


def ctrlgnd(B):
    """3. CTRLGND_A: U19-3 / U19-4 are joined to each other only; the bottom-fan lanes round U19's C row leave no
    via spot outside the pads, so a via in U19-4's pad into the In1 / In4 CTRLGND_A planes"""
    B.via_in_pad("U19", ["4", "3"], "into the In1 / In4 CTRLGND_A planes")


def logic(B):
    """4. ADA3: R9-1 to the kept run to U11-12 (drawn after ADCLK: the direct F.Cu diagonal would close R22-2 in,
    so ADA3 goes round the west side of U1's group with two vias)"""
    B.maze("ADA3", B.pad("R9", "1"), (55.8, -0.6), [FC, IN3, BC], 0.15, (48.0, -4.0, 70.0, 6.0),
           "R9-1 -> U11-12 run", la=[FC], lb=[FC], walls=walls(), step=0.05)


def west(B):
    """7. GPIO_BYPASS_RLY and 8. ADCLK from their kept v4 ends at the west edge to U15-12 / R22-2"""
    L = [FC, IN3, BC]
    box = (40.0, -24.0, 60.0, 7.0)
    B.maze("ADCLK", (42.033, -17.949), B.pad("R22", "2"), L + [IN2], SIG, box,
           "In2 end -> R22-2", la=[IN2], lb=[FC], walls=walls())
    B.maze("GPIO_BYPASS_RLY", (45.523, -22.037), B.pad("U15", "12"), L, SIG, box, "v4 via -> U15-12", lb=[FC],
           walls=walls())


def trans3(B):
    """6. PWM_TRANS3: U13-15's F.Cu stub end (67.15, 0.6) to C's via (46.7, -62.95): In3 beside TRANS2, a via north
    of the DC+ pour 5 edge, In2 down the free In2 band east of the four In2 port lanes and on through C (C's In3 run
    on the same path, now In2)"""
    B.maze("PWM_TRANS3", (67.15, 0.6), (46.7, -62.95), [FC, IN2, IN3, BC], SIG, (40.05, -64.0, 70.05, 5.0),
           "U13-15 stub -> C's via", la=[FC], lb=[IN2], walls=walls(),
           layer_cost={IN3: 1.0, IN2: 1.2, FC: 1.3, BC: 1.5}, via_cost=5.0)


def gpio_iso(B):
    """9. GPIO_BYPASS_RLY_ISO: U19-15 to D's end (62.2, 46) B.Cu (In3 north of U19 is free since block D removed
    the sdm reserves)"""
    B.maze("GPIO_BYPASS_RLY_ISO", B.pad("U19", "15"), (62.2, 46.0), [BC, IN3], 0.15, (57.0, 36.0, 72.0, 49.0),
           "U19-15 -> D's end", la=[BC], lb=[BC], walls=walls(), step=0.05)


# ==== group p5 (proposal 1: CLK1) =================================================================================
# R87 is a 0.5 mm resistor array: R87-2 (SDATA1) and R87-3 (CLK1) can only leave north, and the room between the
# array and the C|P barrier strip (y 5.8) holds one lane. SDATA1 takes it today (B.Cu y 5.5 east to its via at
# U13-10). The proposal gives the lane to CLK1 and sends SDATA1 west over R87-1 to a new via and In3 to its old via.
P5_DEAD = [
    ("SDATA1", "B.Cu", (59.093, 4.965), (59.093, 5.499)), ("SDATA1", "B.Cu", (59.093, 5.499), (59.1, 5.4)),
    ("SDATA1", "B.Cu", (59.1, 5.4), (59.2, 5.4)), ("SDATA1", "B.Cu", (59.2, 5.4), (59.25, 5.45)),
    ("SDATA1", "B.Cu", (59.25, 5.45), (59.3, 5.45)), ("SDATA1", "B.Cu", (59.3, 5.45), (59.35, 5.5)),
    ("SDATA1", "B.Cu", (59.35, 5.5), (61.2, 5.5)), ("SDATA1", "B.Cu", (61.2, 5.5), (61.3, 5.4)),
    ("SDATA1", "B.Cu", (61.292, 5.4), (61.292, 4.792)), ("SDATA1", "B.Cu", (61.292, 4.792), (61.316, 4.768)),
]


def p5(B):
    box = (55.0, 1.0, 66.0, 5.8)
    B.maze("CLK1", B.pad("R87", "3"), B.pad("U13", "12"), [BC, IN3, FC], 0.15, box, "R87-3 -> U13-12",
           la=[BC], lb=[FC], walls=walls(), step=0.05)
    B.maze("SDATA1", B.pad("R87", "2"), (61.316, 4.768), [BC, IN3], 0.15, box, "R87-2 -> its via at U13-10",
           la=[BC], walls=walls(), step=0.05)


# ==== group p10 (proposal 2: J26 port swap) =======================================================================
P10_BOX = (83.5, 40.9, 99.0, 53.0)      # all copper of the three nets in here goes, except the U20 in-pad vias
P10_NETS = ["PWM_TRANS4", "DAB_PWM_LO_SEC", "DAB_PWM_HI_SEC"]
P10_KEEPVIA = [(86.2, 40.95), (87.45, 40.95), (88.7, 40.95)]
P10_DEAD = [
    # E's 15V_ISO link from its port (95.0, 46) to J26-6: it walls J26-1 / -3 / -5 in (with 5V_ISOL's B.Cu run)
    ("15V_ISO", "B.Cu", (95.0, 46.0), (94.1, 46.0)), ("15V_ISO", "B.Cu", (94.1, 46.0), (91.2, 48.9)),
    ("15V_ISO", "B.Cu", (91.2, 48.9), (91.2, 51.4)), ("15V_ISO", "B.Cu", (91.2, 51.4), (91.7, 51.9)),
    ("15V_ISO", "B.Cu", (91.7, 51.9), (93.9, 51.9)), ("15V_ISO", "B.Cu", (93.9, 51.9), (94.7, 51.1)),
    ("15V_ISO", "B.Cu", (94.7, 51.1), (94.7, 50.935)),
]


def p10(B):
    """ports on y = 46 (B.Cu): HI_SEC 86.19, LO_SEC 87.45, TRANS4 88.72 (J26-1 / -3 / -5 order). In E the three
    leave U20-13 / -14 / -15 on their in-pad vias (In3; B.Cu just north of the pins carries MDATA_DAB / ADCLK_DAB);
    each changes to B.Cu once: HI low (42.3) and west on B.Cu over the other two, LO in the middle (43.75), TRANS4
    high (45.4) after its In3 run east over LO."""
    B.line("DAB_PWM_HI_SEC", IN3, [(88.7, 40.95), (88.7, 42.3)], SIG, "in-pad via -> B.Cu via")
    B.via("DAB_PWM_HI_SEC", 88.7, 42.3, what="In3 -> B.Cu")
    B.line("DAB_PWM_HI_SEC", BC, [(88.7, 42.3), (88.2, 42.8), (86.69, 42.8), (86.19, 43.3), (86.19, 46.0)], SIG,
           "west over LO / TRANS4 to its port 86.19")
    B.line("DAB_PWM_LO_SEC", IN3, [(87.45, 40.95), (87.45, 43.75)], SIG, "in-pad via -> B.Cu via")
    B.via("DAB_PWM_LO_SEC", 87.45, 43.75, what="In3 -> B.Cu")
    B.line("DAB_PWM_LO_SEC", BC, [(87.45, 43.75), (87.45, 46.0)], SIG, "to its port 87.45")
    B.line("PWM_TRANS4", IN3, [(86.2, 40.95), (86.2, 44.4), (86.7, 44.9), (88.22, 44.9), (88.72, 45.4)], SIG,
           "in-pad via north and east over LO")
    B.via("PWM_TRANS4", 88.72, 45.4, what="In3 -> B.Cu")
    B.line("PWM_TRANS4", BC, [(88.72, 45.4), (88.72, 46.0)], SIG, "to its port 88.72")
    # D: three parallel B.Cu runs: 45 degrees, east, straight up into the pins
    B.line("DAB_PWM_HI_SEC", BC, [(86.19, 46.0), (88.79, 48.6), (92.16, 48.6), B.pad("J26", "1")], SIG,
           "port -> J26-1")
    B.line("DAB_PWM_LO_SEC", BC, [(87.45, 46.0), (89.35, 47.9), (93.43, 47.9), B.pad("J26", "3")], SIG,
           "port -> J26-3")
    B.line("PWM_TRANS4", BC, [(88.72, 46.0), (89.92, 47.2), (94.7, 47.2), B.pad("J26", "5")], SIG,
           "port -> J26-5")
    # 15V_ISO: E's port (95.0, 46) to J26-6, In3 round J26's east side (the room D's old LO_SEC In3 run used)
    B.maze("15V_ISO", (95.0, 46.0), B.pad("J26", "6"), [BC, IN3], 0.4, (90.0, 46.0, 100.0, 54.5),
           "E port -> In3 round J26 -> J26-6", la=[BC], thc=True, walls=walls())


# ==== the groups, CSV ===========================================================================================
GROUPS = {
    "main": dict(csv="final_E_copper.csv", dead=MAIN_DEAD, box=None, sections=[gnd, ctrlgnd, west, logic, trans3,
                                                                                  gpio_iso], zones=MAIN_NEEDZONE),
    "p5": dict(csv="final_E_p5_copper.csv", dead=P5_DEAD, box=None, sections=[p5], zones=[]),
    "p10": dict(csv="final_E_p10_copper.csv", dead=P10_DEAD, box=(P10_NETS, P10_BOX, P10_KEEPVIA), sections=[p10],
                zones=[]),
}


def delete_dead(b, dead_list, box=None):
    rows, dead, left = [], [], list(dead_list)
    for t in list(b.GetTracks()):
        n = t.GetNetname().split("/")[-1]
        if t.Type() == pcbnew.PCB_VIA_T:
            p = xy(t.GetPosition())
            if box and n in box[0] and box[1][0] <= p[0] <= box[1][2] and box[1][1] <= p[1] <= box[1][3] \
                    and not any(math.dist(p, k) < 0.006 for k in box[2]):
                dead.append(t)
            continue
        L = b.GetLayerName(t.GetLayer())
        a, c = xy(t.GetStart()), xy(t.GetEnd())
        hit = False
        for k, (dn, dl, da, dc) in enumerate(left):
            if dn == n and dl == L and ((math.dist(a, da) < 0.006 and math.dist(c, dc) < 0.006) or
                                        (math.dist(a, dc) < 0.006 and math.dist(c, da) < 0.006)):
                dead.append(t)
                left.pop(k)
                hit = True
                break
        if not hit and box and n in box[0] and all(box[1][0] <= p[0] <= box[1][2] and box[1][1] <= p[1] <= box[1][3]
                                                   for p in (a, c)):
            dead.append(t)
    DM.need(not left, f"dead pieces not found: {left}")
    for t in dead:
        if t.Type() == pcbnew.PCB_VIA_T:
            p = xy(t.GetPosition())
            rows.append(dict(kind="deadvia", net=t.GetNetname(), x1=p[0], y1=p[1]))
        else:
            a, c = xy(t.GetStart()), xy(t.GetEnd())
            rows.append(dict(kind="deadtrack", net=t.GetNetname(), layer=b.GetLayerName(t.GetLayer()), x1=a[0],
                             y1=a[1], x2=c[0], y2=c[1]))
        b.Delete(t)
    say(f"dead copper: {sum(r['kind'] == 'deadtrack' for r in rows)} tracks, "
        f"{sum(r['kind'] == 'deadvia' for r in rows)} vias deleted")
    return rows


def csv_rows(b, made, needzones):
    """pads touched, kept copper touched (must exist), needed zones, new copper (block_D_make.py's rules)"""
    import block_D as BD
    made_ids = {BD.item_key(b, o) for o in made}
    pre, rows, seen = [], [], set()
    new_pts = []
    for o in made:
        if o.Type() == pcbnew.PCB_VIA_T:
            new_pts.append((xy(o.GetPosition()), None, T(o.GetWidth(FC)) / 2, o.GetNetname()))
        else:
            for q in (o.GetStart(), o.GetEnd()):
                new_pts.append((xy(q), o.GetLayer(), T(o.GetWidth()) / 2, o.GetNetname()))
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if not p.GetNetname():
                continue
            for q, L, hw, n in new_pts:
                if n != p.GetNetname() or (L is not None and not p.IsOnLayer(L)):
                    continue
                lay = L if L is not None else (BC if p.IsOnLayer(BC) and not p.IsOnLayer(FC) else FC)
                if p.GetEffectiveShape(lay).Collide(geo.P(*q), pcbnew.FromMM(hw + 0.001)):
                    tag = f"{fp.GetReference()}-{p.GetNumber()}"
                    if tag not in seen:
                        seen.add(tag)
                        x, y = xy(p.GetPosition())
                        pre.append(dict(kind="pad", net=p.GetNetname(), x1=x, y1=y, tag=tag))
                    break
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
            if t.GetEffectiveShape(lay).Collide(geo.P(*q), pcbnew.FromMM(hw + 0.001)):
                if isvia:
                    p = xy(t.GetPosition())
                    pre.append(dict(kind="needvia", net=t.GetNetname(), x1=p[0], y1=p[1]))
                else:
                    a, c = xy(t.GetStart()), xy(t.GetEnd())
                    pre.append(dict(kind="needtrack", net=t.GetNetname(), layer=b.GetLayerName(t.GetLayer()), x1=a[0],
                                    y1=a[1], x2=c[0], y2=c[1]))
                break
    for name in needzones:
        pre.append(dict(kind="needzone", tag=name))
    for o in made:
        if o.Type() == pcbnew.PCB_VIA_T:
            x, y = xy(o.GetPosition())
            rows.append(dict(kind="via", net=o.GetNetname(), x1=x, y1=y, x2=T(o.GetDrillValue()), w=T(o.GetWidth(FC))))
        else:
            a, c = xy(o.GetStart()), xy(o.GetEnd())
            rows.append(dict(kind="track", net=o.GetNetname(), layer=b.GetLayerName(o.GetLayer()), x1=a[0], y1=a[1],
                             x2=c[0], y2=c[1], w=T(o.GetWidth())))
    return pre, rows


ORDER = {"pad": 0, "needtrack": 1, "needvia": 2, "needzone": 3, "deadtrack": 4, "deadvia": 5, "track": 7, "via": 8}


def f6(v):
    return f"{v:.6f}" if isinstance(v, float) else ("" if v is None else str(v))


def main():
    src = sys.argv[1]
    out_board = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else None
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else list(GROUPS)
    b = pcbnew.LoadBoard(src)
    for name in only:
        g = GROUPS[name]
        say(f"==== group {name}")
        nfail = len(DM.FAIL)
        dead = delete_dead(b, g["dead"], g["box"])
        B = Board(b)
        for sec in g["sections"]:
            say(f"== {sec.__name__}")
            sec(B)
        pre, rows = csv_rows(b, B.made, g["zones"])
        allr = sorted(pre + dead + rows, key=lambda r: ORDER[r["kind"]])
        path = os.path.join(HERE, g["csv"])
        if len(DM.FAIL) == nfail:
            with open(path, "w", newline="") as fh:
                w = csv.DictWriter(fh, FIELDS)
                w.writeheader()
                for r in allr:
                    w.writerow({k: f6(r.get(k)) for k in FIELDS})
            say(f"final_E_make {name}: {dict(collections.Counter(r['kind'] for r in allr))} -> {path}")
        else:
            say(f"final_E_make {name}: failures, {path} not written")
    say(f"final_E_make: failures: {len(DM.FAIL)}")
    for f in DM.FAIL:
        say("   " + f)
    if out_board:
        pcbnew.SaveBoard(out_board, b)
        say(f"final_E_make: dev board {out_board}")
    sys.exit(1 if DM.FAIL else 0)


if __name__ == "__main__":
    main()
