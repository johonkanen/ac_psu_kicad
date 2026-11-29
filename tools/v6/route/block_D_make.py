#!/usr/bin/env python3
"""Makes tools/v6/route/block_D_copper.csv from the drawn design below (kipy; development tool of block_D_chain.sh).

  kipy block_D_make.py BASE_FILLED.kicad_pcb [OUT.kicad_pcb] [--keep-going]

BASE_FILLED is the cd77700 board refilled (geo.Ctx reads the pour fills). Every piece is drawn by script and tested
by geo.Ctx before it is added: 2.5 mm between a high-voltage net (hv.py: here ISODC+ and INDUCTOR_OUTPUT) and any
other net on a layer, the domain gaps, other nets' pours (the E card planes on In1 / In2 / In4, the In4 ISOGND strip,
the bus band) and keep-outs. Explicit lanes where the geometry is known (the sigma-delta link, short stubs);
block_D_maze.py (A* over several layers with through vias, on geo.Grid rasters) for the rest.

What block D adds (block_D.md):
  - the five sdm reserve rule areas of 05_sdm (their room is used by the link drawn here) are deleted;
  - the ISO sigma-delta link from B's ports (x -38, In4) to E's ports (73.5 / 74.0, y 46, B.Cu): In4 west, In3 north
    of J38, the column x 28.75, In2 past J37 and north of J25, B.Cu east and down to the ports; 3V3_ISO beside it into
    E's In2 3V3 plane; ISOGND beside it from J24 to the In4 strip (joins J24's / B's ISOGND to E's);
  - J24 (inverter leg B header, D2): ISOGND from F's port and to C154 / C155, 15V_ISO from F's port and C154,
    5V_ISOL from B's port and C155; PWM_Q8 from E's port through the corridor under J37 (In1), PWM_Q7 north of J38;
  - 5V_ISOL J24 -> E's 5V F.Cu link J25 -> J26 (the corridor's F.Cu lane), the J25 -> J26 15V_ISO link redrawn on In2;
  - the divider taps U7B-- / U2-+ / U2-- from F's ports up the J24 / J38 gap (B.Cu) to the column, U7A-- / U7A+ from
    R256 / R71 to the column (In1);
  - INDUCTOR_OUTPUT from B's port to R62;
  - J26: PWM_TRANS4, DAB_PWM_LO_SEC / HI_SEC from E's ports; 15V_ISO E port 95.0 joined;
  - ISOPGND: J38's south pins to its north pins and into pour 8, pour 8 part 2 to J40;
  - fill keep-outs: round J24 / C154 / C155 in the ISODC+ F.Cu pour 11 (they stand in it with 0.15 mm), and the pour 8
    piece cut off by 5V_ISOL's F.Cu corridor run.
"""
import collections
import csv
import math
import os
import sys
import time

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geo  # noqa: E402
import drawlib as D  # noqa: E402
from blocks import block_of  # noqa: E402
from geo import F, T, xy  # noqa: E402
from hv import is_hv  # noqa: E402
import block_D_maze as M  # noqa: E402

FC, IN1, IN2, IN3, IN4, BC = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu
FIELDS = ["kind", "net", "layer", "x1", "y1", "x2", "y2", "w", "tag"]
CSV = os.path.join(HERE, "block_D_copper.csv")
KEEP_GOING = "--keep-going" in sys.argv

POUR8 = "Proteus F.Cu pour 8 (fix 14)"
POUR8B = "Proteus F.Cu pour 8 (fix 14) (part 2) (part 2)"
POUR11 = "Proteus F.Cu pour 11"
SIG, PWR = 0.2, 0.3
RESERVES = ["v6 route reserve sdm column and In2 north of J37", "v6 route reserve sdm corridor In3",
            "v6 route reserve sdm north of J38 In3", "v6 route reserve sdm U21 to the corridor In3",
            "v6 route reserve sdm west run In3"]

# dead / replaced pass-1 copper (net short name, layer, a, b), matched within 0.006 mm
DEAD = [
    # U2+ / U2- In1 stubs west of the column (the taps now land on B.Cu)
    ("Net-(U2-+)", "In1.Cu", (28.75, 58.498), (27.4, 58.498)), ("Net-(U2-+)", "In1.Cu", (27.4, 58.498), (27.4, 58.5)),
    ("Net-(U2--)", "In1.Cu", (28.75, 57.886), (27.4, 57.886)), ("Net-(U2--)", "In1.Cu", (27.4, 57.886), (27.4, 57.9)),
    # dangling pass-1 bits: a doubled 15V In3 piece at J24-6, the 0.01 mm ends of the U7A / U7B-- column stubs,
    # GPIO's doubled In2 spur at (25.65, 41.05)
    ("15V_ISO", "In3.Cu", (14.6, 44.8), (15.45, 43.95)),
    ("Net-(U7A--)", "In1.Cu", (27.4, 56.662), (27.4, 56.65)), ("Net-(U7A-+)", "In1.Cu", (27.4, 57.274), (27.4, 57.25)),
    ("Net-(U7B--)", "In3.Cu", (60.0, 55.45), (60.0, 55.438)),
    ("GPIO_BYPASS_RLY_ISO", "In2.Cu", (25.259, 40.659), (25.65, 41.05)),
    ("GPIO_BYPASS_RLY_ISO", "In2.Cu", (25.65, 41.05), (25.259, 40.659)),
    # J26: pass-1 stubs to the old E port points (E's ports are 86.19 / 88.72 now)
    ("DAB_PWM_HI_SEC", "B.Cu", (91.65, 49.15), (91.65, 47.7)), ("DAB_PWM_HI_SEC", "B.Cu", (91.65, 47.7), (92.85, 46.5)),
    ("DAB_PWM_HI_SEC", "B.Cu", (92.85, 46.5), (92.85, 46.0)),
    ("PWM_TRANS4", "B.Cu", (94.7, 49.65), (93.7, 48.65)), ("PWM_TRANS4", "B.Cu", (93.7, 48.65), (93.7, 46.0)),
    # GPIO_BYPASS_RLY_ISO's B.Cu lane into its corridor via, moved from y 53.05 to 53.12 (PWM_Q8's via fits under it)
    ("GPIO_BYPASS_RLY_ISO", "B.Cu", (55.2, 53.0), (55.2, 53.05)),
    ("GPIO_BYPASS_RLY_ISO", "B.Cu", (55.2, 53.05), (42.5, 53.05)), ("GPIO_BYPASS_RLY_ISO", "B.Cu", (42.5, 53.05), (42.5, 51.4)),
]
DEADVIA = [("15V_ISO", (69.8, 51.05))]
DEADBOX = [
    # the 15V_ISO B.Cu link J25 -> J26 (y 49.95) and its dangling end at (92.2, 46): it closed E's sigma-delta
    # ports (73.5 / 74.0) in on B.Cu (with the TRANS6 B.Cu diagonal west of them); redrawn on In1
    ("15V_ISO", "B.Cu", (69.7, 46.0, 95.0, 52.0)),
    # its F.Cu part east of J25-6 to the via (69.8, 51.05)
    ("15V_ISO", "F.Cu", (62.45, 50.95, 70.0, 52.0)),
]

# zones the new copper relies on (must exist): the planes and pours it joins or that bound it
NEEDZONE = ["v6 strip In4 ISOGND", "v5 card I In1.Cu ISOGND", "v5 card I In2.Cu 3V3_ISO", "v5 card I In4.Cu ISOGND",
            "v6 bus ISOPGND F", "v6 bus ISOPGND In2", "v6 bus ISOPGND In4", "v6 bus ISODC+ B", "v6 bus ISODC+ In1",
            "v6 bus ISODC+ In3", POUR8, POUR8B, POUR11]

# the pour 8 piece north of 5V_ISOL's F.Cu corridor run (bounded by the run, J38's bus tongue and the barrier)
POUR8_CUT = [(25.9, 42.62), (36.62, 42.62), (39.1, 45.1), (39.1, 49.4), (25.9, 49.4)]

FAIL = []


def say(s):
    D.say(s)


def need(cond, msg):
    if not cond:
        say("block_D_make: FAILED: " + msg)
        if KEEP_GOING:
            FAIL.append(msg)
            return False
        sys.exit(1)
    return True


class Ctx(geo.Ctx):
    """geo.Ctx with the pours remembered by name: skip(names) leaves those pours out of the tests"""

    def __init__(self, b):
        super().__init__(b)
        # copper graphic shapes are obstacles too (one ISOGND F.Cu line east of J25-9, 65.3 .. 68.3 at y 50)
        for d in b.GetDrawings():
            if pcbnew.IsCopperLayer(d.GetLayer()) and d.GetLayer() in self.items:
                self.items[d.GetLayer()].append((d.GetNetname(), d.GetEffectiveShape(d.GetLayer()), d.GetBoundingBox(),
                                                 "shape", 0.0))
        self.named = {l: [] for l in self.layers}
        for z in b.Zones():
            for l in self.layers:
                if z.IsOnLayer(l) and not z.GetIsRuleArea():
                    self.named[l].append(z.GetZoneName())
        self.all_zones = {l: list(self.zones[l]) for l in self.layers}

    def skip(self, names=()):
        names = set(names)
        for l in self.layers:
            self.zones[l] = [z for n, z in zip(self.named[l], self.all_zones[l]) if n not in names]


class Board:
    def __init__(self, b):
        self.b = b
        self.cx = Ctx(b)
        self.cx.via_pierce = {"ISOGND", "3V3_ISO", "ISOPGND"}
        self.made = []
        self.nets = {}
        for code, ni in b.GetNetsByNetcode().items():
            self.nets.setdefault(ni.GetNetname().split("/")[-1], ni.GetNetname())

    def full(self, n):
        need(n in self.nets, f"net {n} not on the board")
        return self.nets[n]

    def pad(self, ref, num):
        return geo.pad_xy(self.b, ref, num)

    def via(self, net, x, y, skip=(), what="", margin=None):
        self.cx.skip(skip)
        why = []
        v = self.cx.via_ok(self.full(net), x, y, why=why, margin=margin)
        self.cx.skip()
        if not need(v is not None, f"via {net} {what} at ({x}, {y}): {why}"):
            return (x, y)
        self.cx.commit(v)
        self.made.append(v)
        return (x, y)

    def line(self, net, layer, pts, w, what="", skip=()):
        self.cx.skip(skip)
        err = self.cx.poly(self.full(net), layer, pts, w)
        self.cx.skip()
        if not need(err is None, f"{net} {what} on {self.b.GetLayerName(layer)}: {err}"):
            return False
        self.made.extend(self.cx.last)
        say(f"{net} {what}: {geo.plen(pts):.1f} mm on {self.b.GetLayerName(layer)}")
        return True

    def maze(self, net, a, c, layers, w, box, what="", la=None, lb=None, tha=False, thc=False, skip=(),
             via_cost=2.0, layer_cost=None, step=0.1, walls=None, vwalls=(), no_via=False):
        t0 = time.time()
        fn = self.full(net)
        self.cx.skip(skip)
        try:
            m = M.Maze(self.cx, fn, box, layers, w, step=step, via_cost=via_cost, layer_cost=layer_cost,
                       walls=walls, vwalls=vwalls, no_via=no_via)
            path = m.route(a, c, la=la, lb=lb, tha=tha, thc=thc)
            objs = m.draw(path)
        except M.Blocked as e:
            self.cx.skip()
            need(False, f"{net} {what}: {e}")
            return None
        self.cx.skip()
        self.made.extend(objs)
        L = sum(geo.plen(p) for _, p in m.runs)
        nv = sum(1 for o in objs if o.Type() == pcbnew.PCB_VIA_T)
        say(f"{net} {what}: {L:.1f} mm, {nv} vias, " + " | ".join(
            f"{self.b.GetLayerName(l)} " + " ".join(f"({x:.2f},{y:.2f})" for x, y in p) for l, p in m.runs)
            + f" [{time.time() - t0:.0f} s]")
        return m.runs


# ---- the sigma-delta link (explicit lanes) ----------------------------------------------------------------------
COL_X = 28.75
SLOT = {"ISOGND": 52.99, "3V3_ISO": 53.602, "MDATA_INU": 54.214, "INU_ADCLK": 54.826}
PAIR_VIA = {"MDATA_INU": (60.0, 54.214), "INU_ADCLK": (60.6, 54.826)}
LV3 = {"ISOGND": 53.055, "3V3_ISO": 53.667, "MDATA_INU": 54.279, "INU_ADCLK": 54.891}   # In3 levels over J38


def sdm(B):
    b = B.b
    # west: B's ports on In4 (MDATA 55.9, INU_ADCLK 56.4, 3V3 56.9). 3V3 drops to In3 right at the port and crosses
    # over the pair to its south side; MDATA / CLK drop to In3 east of the ISODC+ B.Cu tongue (x 5.4 .. 10.2)
    y3 = LV3["3V3_ISO"]
    v3 = B.via("3V3_ISO", -5.0, 56.9, what="In4 -> In3 (east of INDUCTOR_OUTPUT, west of the B.Cu tongue)")
    B.line("3V3_ISO", IN4, [(-38.0, 56.9), v3], PWR, "B port -> its via")
    vm = B.via("MDATA_INU", 13.0, 55.9, what="In4 -> In3 (west)")
    vc = B.via("INU_ADCLK", 13.8, 56.4, what="In4 -> In3 (west)")
    B.line("MDATA_INU", IN4, [(-38.0, 55.9), vm], SIG, "B port -> west via")
    B.line("INU_ADCLK", IN4, [(-38.0, 56.4), vc], SIG, "B port -> west via")
    B.line("MDATA_INU", IN3, [vm, (vm[0] + 55.9 - LV3["MDATA_INU"], LV3["MDATA_INU"]), (COL_X - 0.6, LV3["MDATA_INU"]),
                              (COL_X, SLOT["MDATA_INU"])], SIG, "In3 north of J38 to the column")
    B.line("INU_ADCLK", IN3, [vc, (vc[0] + 56.4 - LV3["INU_ADCLK"], LV3["INU_ADCLK"]),
                              (COL_X - 0.6, LV3["INU_ADCLK"]), (COL_X, SLOT["INU_ADCLK"])], SIG,
           "In3 north of J38 to the column")
    B.line("3V3_ISO", IN3, [v3, (v3[0] + 56.9 - y3, y3), (COL_X - 0.6, y3), (COL_X, SLOT["3V3_ISO"])], PWR,
           "In3 over the pair (In4) and north of J38 to the column")
    # ISOGND beside the pair: from J24-2 north on In3, east at 53.055 to the column via (In4 strip)
    j2 = B.pad("J24", "2")
    B.line("ISOGND", IN3, [j2, (j2[0], LV3["ISOGND"]), (COL_X - 0.6, LV3["ISOGND"]), (COL_X, SLOT["ISOGND"])], 0.2,
           "J24-2 north and east beside the pair to the column")
    for n in ("ISOGND", "3V3_ISO", "MDATA_INU", "INU_ADCLK"):
        B.via(n, COL_X, SLOT[n], what="column", margin=0.003)
    # east: In2 past J37 and north of J25 to vias at x 60 / 60.6, then B.Cu east above the pass-1 TRANS6 lane (53.5)
    # and down parallel to its diagonal (x + y = 117.2) to E's ports (73.5 / 74.0, 46): north of TRANS6, west of
    # J39 (the In3 tap bundle and the In1 / In2 / In4 planes leave no via room nearer the ports).
    # 3V3 drops into E's In2 3V3 plane west of J25; an ISOGND guard runs south of the pair past J37 (to a stitch via
    # into the In4 strip at x 40; further east the B.Cu lanes of TRANS6 / GPIO / Q8 / 15V leave no via room)
    yg = 53.02
    B.line("ISOGND", IN2, [(COL_X, SLOT["ISOGND"]), (COL_X + 0.03, yg), (40.0, yg)], 0.15,
           "guard south of the pair, In2 past J37")
    B.via("ISOGND", 40.0, yg, what="guard stitch to the In4 strip")
    B.line("3V3_ISO", IN2, [(COL_X, SLOT["3V3_ISO"]), (57.0, SLOT["3V3_ISO"]), (58.9, 51.7), (59.1, 51.5),
                            (59.1, 48.4)], PWR, "In2 past J37, down west of J25 into the 3V3 plane")
    ym, yc = SLOT["MDATA_INU"], SLOT["INU_ADCLK"]
    pm, pc = PAIR_VIA["MDATA_INU"], PAIR_VIA["INU_ADCLK"]
    B.line("MDATA_INU", IN2, [(COL_X, ym), pm], SIG, "In2 east to its via")
    B.line("INU_ADCLK", IN2, [(COL_X, yc), pc], SIG, "In2 east to its via")
    B.via("MDATA_INU", *pm, what="In2 -> B.Cu")
    B.via("INU_ADCLK", *pc, what="In2 -> B.Cu")
    cm, cc = 119.5, 120.1          # the B.Cu diagonals x + y = c (TRANS6's is 117.2)
    B.line("MDATA_INU", BC, [pm, (cm - ym, ym), (73.5, 46.0)], SIG, "B.Cu east and down to E's port 73.5")
    B.line("INU_ADCLK", BC, [pc, (cc - yc, yc), (cc - 46.1, 46.1), (74.0, 46.0)], SIG,
           "B.Cu east and down to E's port 74.0")


def west(B):
    """D2 / D west: INDUCTOR_OUTPUT, J24 supplies and grounds, C154 / C155"""
    # INDUCTOR_OUTPUT (high voltage): B's port (-38, 57.6) B.Cu -> R62-2
    # (ends on R62-2's west half: its east half is within 2.5 mm of R62-1's net, an old pair)
    B.maze("INDUCTOR_OUTPUT", (-38.0, 57.6), (-20.55, 48.0), [BC], PWR, (-39.0, 44.0, -15.0, 60.0),
           "B port -> R62-2", la=[BC], lb=[BC], no_via=True)
    # 15V_ISO: F's port (16.4, 38) In3 straight north to the pass-1 In3 run at (16.4, 43)
    B.line("15V_ISO", IN3, [(16.4, 38.0), (16.4, 43.0)], 0.4, "F port -> J24's In3 run")
    # ISOGND: F's port (13.27, 38) In1 -> via -> B.Cu J24-9 (In1 around J24 is PWM_Q8's); J24-9 / -4 / -2 on B.Cu
    j9, j4, j2 = B.pad("J24", "9"), B.pad("J24", "4"), B.pad("J24", "2")
    gv = B.via("ISOGND", 13.27, 38.75, skip=[POUR11], what="F port -> B.Cu")
    B.line("ISOGND", IN1, [(13.27, 38.0), gv], PWR, "F port -> its via")
    B.line("ISOGND", BC, [gv, j9, (j9[0], 41.4), (15.55, 41.4), (15.55, j4[1]), j4, j2], 0.25,
           "via -> J24-9, round the even column to J24-4 / J24-2")
    # C154 / C155 (J24's 100 nF) on F.Cu inside pour 11 (cut back by the keep-out below)
    c154_1, c154_2 = B.pad("C154", "1"), B.pad("C154", "2")
    c155_1, c155_2 = B.pad("C155", "1"), B.pad("C155", "2")
    B.line("ISOGND", FC, [c154_2, j9], PWR, "C154-2 -> J24-9", skip=[POUR11, POUR8])
    B.line("ISOGND", FC, [c155_2, (7.4, c155_2[1]), (7.4, c154_2[1]), c154_2], PWR, "C155-2 west round -> C154-2",
           skip=[POUR11, POUR8])
    B.maze("15V_ISO", c154_1, (16.4, 40.2), [FC, IN3], PWR, (7.0, 38.0, 17.0, 41.6), "C154-1 -> F port run",
           la=[FC], lb=[IN3], skip=[POUR11, POUR8])
    # 5V_ISOL: B's port (-38, 40.6) In4 -> C155-1, C155-1 -> J24-7
    B.maze("5V_ISOL", (-38.0, 40.6), c155_1, [IN4, FC], PWR, (-39.0, 38.0, 12.0, 47.0), "B port -> C155-1",
           la=[IN4], lb=[FC], skip=[POUR11, POUR8])
    B.maze("5V_ISOL", c155_1, B.pad("J24", "7"), [FC, IN2], PWR, (7.0, 40.5, 14.0, 46.0), "C155-1 -> J24-7",
           la=[FC], thc=True, skip=[POUR11, POUR8])


def taps(B):
    """divider taps: U7B-- / U2-- / U2-+ from F's ports (In1, y 38) up the J24 / J38 gap on B.Cu to the column;
    U7B--'s column via and its F.Cu / In3 run to its pass-1 end (60, 55.45); U7A-- / U7A-+ from R256 / R71 (In1)"""
    y = 55.438
    B.via("Net-(U7B--)", COL_X, y, what="column", margin=0.003)
    B.via("Net-(U7B--)", 41.6, y, what="corridor", margin=0.003)
    B.line("Net-(U7B--)", FC, [(COL_X, y), (41.6, y)], SIG, "column -> corridor via")
    B.line("Net-(U7B--)", IN3, [(41.6, y), (60.0, 55.45)], SIG, "corridor via -> pass-1 end")
    # F's three In1 ports go north and west below J38 to vias west of it (the GPIO In2 run and the ISODC+ B.Cu pour
    # leave no via room at the ports); port order W -> E (U7B--, U2-+, U2--) gives the lanes S -> N; the B.Cu risers
    # then stand W -> E U2-+, U2--, U7B-- (outer -> inner of the column order)
    # risers x 17.0 / 17.5 / 18.0, parallel 45-degree diagonals (x - y = -34.1 / -33.5 / -32.9) to the column rows
    for net, x, yv, xv, ycol, c in [("Net-(U7B--)", 26.0, 39.6, 18.0, 55.438, -32.9),
                                    ("Net-(U2-+)", 26.6, 40.15, 17.0, 58.498, -34.1),
                                    ("Net-(U2--)", 27.2, 40.7, 17.5, 57.886, -33.5)]:
        v = B.via(net, xv, yv, skip=[POUR11], what="F port -> B.Cu west of J38")
        B.line(net, IN1, [(x, 38.0), (x, yv), v], SIG, "F port -> its via")
        B.line(net, BC, [v, (xv, xv - c), (ycol + c, ycol), (COL_X, ycol)], SIG, "B.Cu riser west of J38 -> column")
    box = (-3.0, 43.0, 28.0, 59.0)
    B.maze("Net-(U7A--)", (-1.3, 48.0), (27.4, 56.662), [BC, IN1], SIG, box, "R256 stub -> column stub", la=[BC],
           lb=[IN1])
    B.maze("Net-(U7A-+)", (-0.55, 44.15), (27.4, 57.274), [BC, IN1], SIG, box, "R71 stub -> column stub", la=[BC],
           lb=[IN1])


def east(B):
    """E's north ports: the corridor nets (Q8, 5V_ISOL, Q7) to J24, the 15V_ISO links, J26. The pass-1 B.Cu lanes of
    TRANS6 / GPIO / 15V (y 53.5 / 53.05 / 52.0 into the corridor vias at y 51.4) stay."""
    L5 = [FC, IN1, IN2, IN3, BC]
    j24 = {n: B.pad("J24", n) for n in ("1", "3", "7")}
    sk = [POUR8, POUR8B]
    nof = (19.0, 38.0, 40.6, 50.6)          # F.Cu round J37 / J38: an F.Cu run there cuts pour 8 into islands
    nof8 = (66.0, 45.9, 86.6, 50.2)         # F.Cu over pour 8 part 2 (E's ISOPGND pour reaching y 49.5)
    eb = (40.05, 30.0, 120.0, 45.95)        # E: the routes stay in D
    col = (26.3, 43.0, 31.3, 52.95)         # the J38 / J37 gap: its one lane per layer; vias there split the strip

    def W(extra):
        w = {l: [eb, col] for l in (FC, IN1, IN2, IN3, IN4, BC)}
        for l, r in extra.items():
            w[l] = w[l] + r
        return w
    # GPIO_BYPASS_RLY_ISO's pass-1 lane into its corridor via (42.5, 51.4), 0.07 mm higher
    B.line("GPIO_BYPASS_RLY_ISO", BC, [(55.2, 53.0), (55.08, 53.12), (42.5, 53.12), (42.5, 51.4)], SIG,
           "pass-1 lane redrawn at y 53.12")
    # PWM_Q8: B.Cu NW between TRANS5 and GPIO's diagonal (x + y = 107.5, parallel to GPIO's 108.2 and 15V's 106.7),
    # west at 52.61 between the 15V (52.0) and GPIO (53.12) lanes to a via between their corridor verticals (the
    # B.Cu channel leaves no via room earlier), then In1 down the corridor to J24-3
    qv = (43.15, 52.61)
    B.line("PWM_Q8", BC, [(61.3, 46.0), (61.3, 46.2), (107.5 - qv[1], qv[1]), qv], 0.15, "E port -> B.Cu -> its via")
    B.via("PWM_Q8", *qv, what="B.Cu -> In1 at the corridor mouth", margin=0.005)
    # PWM_Q8 In1 down the corridor's east lane (x >= 39.22 at the pinch beside J37; fine grid, the pinch holds two
    # 0.15 mm lanes only at 0.05 mm resolution) to J24-3
    B.maze("PWM_Q8", qv, j24["3"], [IN1, IN2, IN3, BC], 0.15, (11.0, 38.0, 46.0, 56.5), "via -> corridor -> J24-3",
           tha=True, thc=True, skip=sk, walls=W({IN1: [(38.3, 44.3, 39.18, 48.6)]}), vwalls=[col], step=0.05)
    # 5V_ISOL: In1 holds one corridor lane only above y 48 (J37's ISODC+ tongue), so 5V takes the corridor's F.Cu
    # lane (pour 8 is cut back there; see the keep-out), round PWM_Q8's via at the mouth, then east on In1 to E's 5V
    # F.Cu link J25 -> J26 at (66.5, 48.7) (west of the In3 tap bundle: a via fits there)
    w5 = (45.0, 53.25)
    B.maze("5V_ISOL", j24["7"], w5, L5, 0.2, (11.0, 38.0, 46.0, 56.5), "J24-7 -> corridor (F.Cu lane)",
           tha=True, lb=[IN1], skip=sk, walls=W({}), vwalls=[col], step=0.05)
    B.maze("5V_ISOL", w5, (66.5, 48.7), L5, 0.2, (44.5, 46.0, 72.0, 56.5), "corridor top -> 5V F.Cu link", la=[IN1],
           lb=[FC], skip=sk, walls=W({}))
    # PWM_Q7: north of the pair on B.Cu, west on F.Cu above J37 to a via under the column (28.75, 52.378: the slot
    # below ISOGND's), then In1 north of J38 to J24-1 (the corridor is full)
    q7v = (COL_X, 52.378)
    B.maze("PWM_Q7", (83.64, 46.0), q7v, [BC, FC, IN1, IN2, IN3], 0.15, (27.0, 46.0, 86.0, 58.0),
           "E port -> above J37 -> column via", la=[BC], lb=[FC], skip=sk,
           walls={l: [eb] + ([nof, nof8] if l == FC else []) for l in (FC, IN1, IN2, IN3, BC)})
    B.via("PWM_Q7", *q7v, what="under the column", margin=0.003)
    B.maze("PWM_Q7", q7v, j24["1"], [IN1], 0.15, (11.0, 44.0, 29.2, 56.0), "column via -> In1 north of J38 -> J24-1",
           la=[IN1], thc=True, skip=sk, no_via=True, step=0.05)
    B.maze("15V_ISO", B.pad("J25", "6"), B.pad("J26", "6"), [IN1, IN2, IN3, BC], 0.4, (60.0, 46.0, 98.0, 58.8),
           "J25-6 -> J26-6", tha=True, thc=True, skip=sk,
           walls=W({}))
    B.maze("15V_ISO", (95.0, 46.0), B.pad("J26", "6"), [BC, FC, IN3], 0.4, (90.0, 46.0, 99.0, 53.0),
           "E port -> J26-6", la=[BC], thc=True, skip=sk)
    for net, x, pin in [("DAB_PWM_HI_SEC", 88.72, "1"), ("DAB_PWM_LO_SEC", 87.45, "3"), ("PWM_TRANS4", 86.19, "5")]:
        B.maze(net, (x, 46.0), B.pad("J26", pin), [BC, FC, IN3], SIG, (84.0, 46.0, 99.0, 53.0), f"E port -> J26-{pin}",
               la=[BC], thc=True, skip=sk, walls={FC: [(66.0, 45.9, 108.0, 48.45)]})


def isopgnd(B):
    """J38's south pins to its north pins (the bus tongues reach only the north pair); pour 8 part 2 -> J40 tongue"""
    for x in (22.23, 24.77):
        for L in (IN2, IN4):
            B.line("ISOPGND", L, [(x, 46.73), (x, 49.27)], 1.5, f"J38 south pin -> north pin x {x}")
    # pour 8 (the ISOPGND F.Cu pour of F) reached the bus only through the J38 / J37 gap, which 5V_ISOL's F.Cu
    # corridor run cuts off (and the keep-out empties): J38's south-east pin down into pour 8 instead
    B.line("ISOPGND", FC, [(24.77, 46.73), (24.77, 42.6)], 1.2, "J38 south pin -> pour 8", skip=[POUR8])
    B.line("ISOPGND", FC, [(24.77, 42.6), (24.77, 41.9), (25.17, 41.5), (29.4, 41.5)], 0.6, "... east under 5V's via",
           skip=[POUR8])
    # (a via in pour 8 part 2 below the In3 tap bundle, B.Cu up into J40's pad: E's 5V F.Cu link at y 49.55 closes
    # the F.Cu way)
    v = B.via("ISOPGND", 85.0, 46.5, skip=[POUR8B], what="in pour 8 part 2")
    B.line("ISOPGND", BC, [v, (85.0, 53.2)], 0.8, "pour 8 part 2 via -> J40 pad (B.Cu)")


def main():
    src = sys.argv[1]
    out_board = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else None
    b = pcbnew.LoadBoard(src)
    rows = []

    # -- dead copper and the sdm reserves ------------------------------------------------------------------------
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
        else:
            for dn, dl, (bx0, by0, bx1, by1) in DEADBOX:
                if dn == n and dl == L and all(bx0 <= p[0] <= bx1 and by0 <= p[1] <= by1 for p in (a, c)):
                    dead.append(t)
    need(not left, f"dead pieces not found: {left}")
    for t in dead:
        a, c = xy(t.GetStart()), xy(t.GetEnd())
        rows.append(dict(kind="deadtrack", net=t.GetNetname(), layer=b.GetLayerName(t.GetLayer()), x1=a[0], y1=a[1],
                         x2=c[0], y2=c[1]))
        b.Delete(t)
    vleft = list(DEADVIA)
    for t in list(b.GetTracks()):
        if t.Type() != pcbnew.PCB_VIA_T:
            continue
        p = xy(t.GetPosition())
        for k, (dn, dp) in enumerate(vleft):
            if t.GetNetname().split("/")[-1] == dn and math.dist(p, dp) < 0.006:
                rows.append(dict(kind="deadvia", net=t.GetNetname(), x1=p[0], y1=p[1]))
                b.Delete(t)
                vleft.pop(k)
                break
    need(not vleft, f"dead vias not found: {vleft}")
    zs = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() in RESERVES]
    need(len(zs) == len(RESERVES), f"sdm reserves: {len(zs)} of {len(RESERVES)} found")
    for z in zs:
        bb = z.GetBoundingBox()
        rows.append(dict(kind="deadrule", layer=",".join(b.GetLayerName(l) for l in z.GetLayerSet().Seq()),
                         x1=T(bb.GetLeft()), y1=-T(bb.GetBottom()), x2=T(bb.GetRight()), y2=-T(bb.GetTop()),
                         tag=z.GetZoneName()))
        b.Delete(z)
    say(f"dead copper: {len(dead)} tracks, {len(DEADVIA)} vias; {len(zs)} sdm reserve rule areas removed")

    B = Board(b)
    sections = [s for s in sys.argv[3:] if not s.startswith("--")] if out_board else []
    secs = sections or ["west", "sdm", "taps", "isopgnd", "east"]
    for sec in secs:
        say(f"== {sec}")
        globals()[sec](B)

    # -- fill keep-outs: the ISODC+ F.Cu pour 11 cut back 2.5 mm from J24 / C154 / C155 and the new copper in it ----
    cx = B.cx
    import block_D as BD
    made_ids = {BD.item_key(b, o) for o in B.made}
    objs = [p for fp in b.GetFootprints() for p in fp.Pads() if block_of(*xy(p.GetPosition())) == "D"] + B.made
    ps = pcbnew.SHAPE_POLY_SET()
    fills = [z for n, z in zip(cx.named[FC], cx.all_zones[FC]) if n == POUR11]
    for o in objs:
        if not o.IsOnLayer(FC):
            continue
        n = o.GetNetname()
        if not n or is_hv(n):
            continue
        shp = o.GetEffectiveShape(FC)
        for znet, fill, zb, zc in fills:
            r = geo.Ctx.rule(n, znet)
            if r <= zc + 1e-6 or not fill.Collide(shp, F(r - 0.01)):
                continue
            o.TransformShapeToPolygon(ps, FC, F(r + 0.08), F(0.01), pcbnew.ERROR_OUTSIDE)
    ps.Simplify()

    def keepout(name, pts):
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
    for k in range(ps.OutlineCount()):
        ol = ps.Outline(k)
        keepout(f"v6 block D HV keep-out F.Cu {k + 1}",
                [(round(T(ol.CPoint(i).x), 3), round(-T(ol.CPoint(i).y), 3)) for i in range(ol.PointCount())])
    # pour 8 (ISOPGND F.Cu) north of 5V_ISOL's F.Cu corridor run (the J38 / J37 gap, south and east of J37): cut off
    # from the rest of pour 8 by that run, it would be an island; this keep-out leaves it empty
    keepout("v6 block D fill keep-out F.Cu pour 8 J37", POUR8_CUT)
    say(f"fill keep-outs: {ps.OutlineCount()} (F.Cu, ISODC+ pour 11) + 1 (pour 8 at J37)")

    # -- CSV: pads touched, kept copper touched (must exist), dead rows, new copper, keep-outs -------------------
    pre, seen = [], set()
    new_pts = []
    for o in B.made:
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
                if p.GetEffectiveShape(L if L is not None else FC).Collide(geo.P(*q), F(hw + 0.001)):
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
    order = {"pad": 0, "needtrack": 1, "needvia": 2, "needzone": 3, "deadtrack": 4, "deadvia": 5, "deadrule": 6,
             "track": 7, "via": 8, "keepout": 9}
    allr = sorted(pre + rows, key=lambda r: order[r["kind"]])

    def f6(v):
        return f"{v:.6f}" if isinstance(v, float) else ("" if v is None else str(v))
    if not FAIL:
        with open(CSV, "w", newline="") as fh:
            w = csv.DictWriter(fh, FIELDS)
            w.writeheader()
            for r in allr:
                w.writerow({k: f6(r.get(k)) for k in FIELDS})
        say(f"block_D_make: {dict(collections.Counter(r['kind'] for r in allr))} -> {CSV}")
    say(f"block_D_make: {len(B.made)} new items; failures: {len(FAIL)}")
    for f in FAIL:
        say("   " + f)
    if out_board:
        pcbnew.SaveBoard(out_board, b)
        say(f"block_D_make: dev board {out_board}")


if __name__ == "__main__":
    main()
