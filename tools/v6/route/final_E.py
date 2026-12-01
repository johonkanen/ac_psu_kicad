#!/usr/bin/env python3
"""Final pass of block E (control-card area, V6_PLAN.md section 16) as one replay step: the copper of
tools/v6/route/final_E_copper.csv, and on request the two proposals (run under tools/p2k/bin/kipy, fixed seed 7100).

  tools/p2k/bin/kipy tools/v6/route/final_E.py [--board IN] [--out OUT] [--dry] [--with p5,p10]

Default IN = OUT = kicad/ac_psu.kicad_pcb (v6-baseboard 055bd19: all blocks integrated, 14 open). Zones are not
filled here: refill afterwards with `kicad-cli pcb drc --refill-zones --save-board` (memory rule, V6_PLAN 10a).

  final_E_copper.csv      always: E's open connections that close without touching other nets' copper, parts or
                          keep-outs (final_E.md: GND x2, CTRLGND_A, ADA3, GPIO_BYPASS_RLY, ADCLK, PWM_TRANS3,
                          GPIO_BYPASS_RLY_ISO)
  final_E_p5_copper.csv   --with p5: proposal 1, CLK1 (SDATA1's B.Cu lane north of R87 redrawn)
  final_E_p10_copper.csv  --with p10: proposal 2, the J26 port swap (needs E's 15V_ISO link to J26-6 redrawn)

Rows of each CSV, in order of use:
  pad        tag REF-PAD, net, x1 y1: must exist with that net within 0.01 mm
  needtrack  net, layer, ends / needvia (net, x1 y1) / needzone (tag = zone name): kept copper the new copper
             joins or keeps; must exist
  deadtrack  net, layer, ends / deadvia (net, x1 y1): copper that is dead or re-planned; deleted
  track / via (x2 = drill, w = diameter): added, locked
Any pad that differs or any listed item that is missing -> exit 1, nothing saved. Fence: no new track end or via
in block G; a point in block C only for PWM_TRANS3 (C's In3 run, redrawn on In2); in block D only on the E / D edge
y = 46 (and, with p10, D's three J26 runs and the 15V_ISO link); no new track on In1 / In4 inside the card outline.
"""
import csv
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
from blocks import BLOCKS, block_of  # noqa: E402

CSVS = {"main": os.path.join(HERE, "final_E_copper.csv"), "p5": os.path.join(HERE, "final_E_p5_copper.csv"),
        "p10": os.path.join(HERE, "final_E_p10_copper.csv")}
CARD = (42.599, -18.766, 118.599, 46.361)      # tools/v5/card_layout_r1.CARD
F, T = pcbnew.FromMM, pcbnew.ToMM
SEED = 7100
VIA, DRILL = 0.4572, 0.3


def P(x, y):
    return pcbnew.VECTOR2I(F(x), F(-y))


def xy(v):
    return T(v.x), -T(v.y)


_ROWS = []
GROUP = ["main"]


def rows(kind=None):
    return [r for r in _ROWS if kind is None or r["kind"] == kind]


def load(group):
    GROUP[0] = group
    _ROWS.clear()
    with open(CSVS[group]) as fh:
        _ROWS.extend(csv.DictReader(fh))


def check_pads(b, pads):
    bad = []
    for r in pads:
        ref, num = r["tag"].rsplit("-", 1)
        fp = b.FindFootprintByReference(ref)
        if fp is None:
            bad.append(f"{ref}: footprint missing")
            continue
        cand = [p for p in fp.Pads() if p.GetNumber() == num]
        if not cand:
            bad.append(f"{ref}-{num}: pad missing")
            continue
        want = (float(r["x1"]), float(r["y1"]))
        if not any(p.GetNetname() == r["net"] and math.dist(xy(p.GetPosition()), want) <= 0.01 for p in cand):
            x, y = xy(cand[0].GetPosition())
            bad.append(f"{ref}-{num}: expected [{r['net']}] at ({want[0]:.3f}, {want[1]:.3f}), "
                       f"found [{cand[0].GetNetname()}] at ({x:.3f}, {y:.3f})")
    return bad


def r3(v):
    return round(v + 0.0, 3)


def tkey(net, layer, a, c):
    a, c = (r3(a[0]), r3(a[1])), (r3(c[0]), r3(c[1]))
    return ("t", net, layer) + tuple(sorted([a, c]))


def vkey(net, p):
    return ("v", net, r3(p[0]), r3(p[1]))


def item_key(b, t):
    if t.Type() == pcbnew.PCB_VIA_T:
        return vkey(t.GetNetname(), xy(t.GetPosition()))
    return tkey(t.GetNetname(), b.GetLayerName(t.GetLayer()), xy(t.GetStart()), xy(t.GetEnd()))


def row_key(r):
    if r["kind"] in ("needvia", "deadvia", "via"):
        return vkey(r["net"], (float(r["x1"]), float(r["y1"])))
    if r["kind"] == "cuttrack":
        o = [float(v) for v in r["tag"].split()]
        return tkey(r["net"], r["layer"], (o[0], o[1]), (o[2], o[3]))
    return tkey(r["net"], r["layer"], (float(r["x1"]), float(r["y1"])), (float(r["x2"]), float(r["y2"])))


def fmt(r):
    return f"{r['kind']} {r['net']} {r['layer']} {r['x1']} {r['y1']} {r['x2']} {r['y2']} {r['tag'][:60]}"


def find_items(b):
    """needed / dead / cut items on the board: all or nothing (returns (todo, missing))"""
    index = {}
    for t in b.GetTracks():
        index.setdefault(item_key(b, t), []).append(t)
    todo, missing = [], []
    for r in rows("needtrack") + rows("needvia"):
        if not index.get(row_key(r)):
            missing.append(fmt(r))
    names = {z.GetZoneName() for z in b.Zones()}
    for r in rows("needzone"):
        if r["tag"] not in names:
            missing.append(fmt(r))
    for r in rows("zone") + rows("keepout"):
        if r["tag"].split("|")[0] in names:
            missing.append("already on the board: " + fmt(r))
    for r in rows("deadrule"):
        zs = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == r["tag"]]
        if len(zs) != 1:
            missing.append(f"rule area {r['tag']!r}: found {len(zs)}")
            continue
        bb = zs[0].GetBoundingBox()
        got = (T(bb.GetLeft()), -T(bb.GetBottom()), T(bb.GetRight()), -T(bb.GetTop()))
        want = tuple(float(r[k]) for k in ("x1", "y1", "x2", "y2"))
        if max(abs(u - v) for u, v in zip(got, want)) > 0.01:
            missing.append(f"rule area {r['tag']!r} is {got}, expected {want}")
            continue
        todo.append((r, zs[0]))
    for r in rows("deadtrack") + rows("deadvia") + rows("cuttrack"):
        lst = index.get(row_key(r))
        if not lst:
            missing.append(fmt(r))
            continue
        todo.append((r, lst.pop()))
    return todo, missing


def fenced(r):
    """the fence of the docstring"""
    pts = [(float(r["x1"]), float(r["y1"]))]
    if r["kind"] == "track":
        pts.append((float(r["x2"]), float(r["y2"])))
        if r["layer"] in ("In1.Cu", "In4.Cu") and any(CARD[0] < x < CARD[2] and CARD[1] < y < CARD[3] for x, y in pts):
            return False
    for x, y in pts:
        k = block_of(x, y)
        if k == "E":
            continue
        if k == "C" and r["net"].split("/")[-1] == "PWM_TRANS3":
            continue
        if k == "D" and (abs(y - 46.0) < 1e-3 or GROUP[0] == "p10"):
            continue
        return False
    return True


def mktrack(b, r):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(P(float(r["x1"]), float(r["y1"])))
    t.SetEnd(P(float(r["x2"]), float(r["y2"])))
    t.SetWidth(F(float(r["w"])))
    t.SetLayer(b.GetLayerID(r["layer"]))
    t.SetNetCode(b.GetNetcodeFromNetname(r["net"]))
    t.SetLocked(True)
    return t


def mkvia(b, r):
    v = pcbnew.PCB_VIA(b)
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetPosition(P(float(r["x1"]), float(r["y1"])))
    v.SetWidth(pcbnew.F_Cu, F(float(r["w"] or VIA)))
    v.SetDrill(F(float(r["x2"] or DRILL)))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNetCode(b.GetNetcodeFromNetname(r["net"]))
    v.SetLocked(True)
    return v


def chain(pts):
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in pts:
        ch.Append(F(x), F(-y))
    ch.SetClosed(True)
    return ch


def mkzone(b, r):
    z = pcbnew.ZONE(b)
    z.SetLayer(b.GetLayerID(r["layer"]))
    z.SetNetCode(b.GetNetcodeFromNetname(r["net"]))
    z.Outline().AddOutline(chain(pts_of(r)))
    z.SetZoneName(r["tag"].split("|")[0])
    z.SetAssignedPriority(int(float(r["x1"])))
    z.SetLocalClearance(F(float(r["y1"])))
    z.SetMinThickness(F(float(r["x2"])))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetFillMode(pcbnew.ZONE_FILL_MODE_POLYGONS)
    z.SetLocked(True)
    return z


def mkkeepout(b, r):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetLayer(b.GetLayerID(r["layer"]))
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowTracks(False)
    z.SetDoNotAllowVias(False)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.Outline().AddOutline(chain(pts_of(r)))
    z.SetZoneName(r["tag"].split("|")[0])
    z.SetLocked(True)
    return z


def replay(b, log):
    pads = rows("pad")
    bad = check_pads(b, pads)
    if bad:
        for m in bad:
            print("final_E: PAD MOVED OR CHANGED:", m, file=sys.stderr)
        sys.exit(f"final_E: {len(bad)} pad(s) differ from the table ({GROUP[0]}); nothing saved (redraw with final_E_make.py)")
    log.append(f"[{GROUP[0]}] {len(pads)} pads checked: all at their positions with their nets")
    for r in rows("track") + rows("via") + rows("zone"):
        if b.FindNet(r["net"]) is None:
            sys.exit(f"final_E: net {r['net']} missing on the board; nothing saved")
    for r in rows("track") + rows("via") + rows("zone") + rows("keepout"):
        if not fenced(r):
            sys.exit(f"final_E: row outside the fence ({GROUP[0]}): {fmt(r)}; nothing saved")
    todo, missing = find_items(b)
    if missing:
        for m in missing[:20]:
            print("final_E: NOT ON THE BOARD:", m, file=sys.stderr)
        sys.exit(f"final_E: {len(missing)} listed item(s) not found ({GROUP[0]}: not the 055bd19 board, or "
                 "applied already); "
                 "nothing saved")
    log.append(f"{len(rows('needtrack')) + len(rows('needvia')) + len(rows('needzone'))} kept items (tracks, vias, "
               "zones) the new copper joins or keeps: all present")
    n = {"deadtrack": 0, "deadvia": 0, "cuttrack": 0, "deadrule": 0}
    for r, t in todo:
        n[r["kind"]] += 1
        if r["kind"] == "cuttrack":
            t.SetStart(P(float(r["x1"]), float(r["y1"])))
            t.SetEnd(P(float(r["x2"]), float(r["y2"])))
        else:
            b.Delete(t)
    log.append(f"dead / re-planned copper deleted: {n['deadtrack']} tracks, {n['deadvia']} vias")
    k = {"track": 0, "via": 0, "zone": 0, "keepout": 0}
    for r in rows():
        maker = {"track": mktrack, "via": mkvia, "zone": mkzone, "keepout": mkkeepout}.get(r["kind"])
        if maker is None:
            continue
        o = maker(b, r)
        b.Add(o)
        if r["kind"] in ("zone", "keepout"):
            o.thisown = False
        k[r["kind"]] += 1
    log.append(f"added {k['track']} tracks, {k['via']} vias (locked); no zones, no keep-outs, no part moves")
    bad = check_pads(b, pads)
    if bad:
        sys.exit("final_E: pads moved during the replay: " + "; ".join(bad) + "; nothing saved")


def main():
    args = sys.argv[1:]
    board = os.path.join(ROOT, "kicad", "ac_psu.kicad_pcb")
    out = None
    if "--board" in args:
        board = args[args.index("--board") + 1]
    if "--out" in args:
        out = args[args.index("--out") + 1]
    out = out or board
    pcbnew.KIID.SeedGenerator(SEED)
    groups = ["main"]
    if "--with" in args:
        groups += [g for g in args[args.index("--with") + 1].split(",") if g]
    for g in groups:
        if g not in CSVS:
            sys.exit(f"final_E: unknown group {g} (main, p5, p10)")
    b = pcbnew.LoadBoard(board)
    for g in groups:
        load(g)
        log = []
        replay(b, log)
        for line in log:
            print("final_E:", line)
    if "--dry" in args:
        print("final_E: --dry, not saved")
        return
    pcbnew.SaveBoard(out, b)
    print("final_E: saved", out)


if __name__ == "__main__":
    main()
