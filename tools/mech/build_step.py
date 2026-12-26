#!/usr/bin/env python3
"""STEP assembly of the unit: exact board models from KiCad, the chassis and the parts KiCad has no body for.

  tools/mech/make_step.sh                                     runs everything (exports, box model, this script)
  ~/.venvs/cq/bin/python tools/mech/build_step.py build/mech  this step alone (needs CadQuery)

Reads base / card / ctrl .json (export_parts.py) and .step (kicad-cli), and scene.json (build_scene.py). Writes
ac_psu_assembly.step and clash_report.txt.

Frame (mm): the box model's. x along the unit, y across it (both as the baseboard's IPC frame), z up, z = 0 at the
baseboard's top face. All placements and assumed sizes come from build_scene.py: change them there. Names ending in
"(est)" have an estimated size or place. The chassis parts are blanks, except for the DAB
transformer's threaded hole.
"""
import itertools
import json
import os
import sys
import time

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_scene as S  # noqa: E402
import kicad_step  # noqa: E402

# KiCad library bodies that are lower than the real part (or than the height build_scene.py assumes): own body instead
REPLACE = ("CP_Radial_D35.0mm", "C_Rect_L33.0mm", "C_Disc_D12.5mm", "Wuerth_REDCUBE-THR", "Converter_DCDC_RECOM",
           "PinHeader_2x19_P1.27mm", "PinHeader_2x03_P1.27mm")
NO_BODY = ("Fiducial", "WireHole", "WirePigtail", "ClampHole", "CTRL_Winding_Leads")
SCREW = "Terminal_D4.0mm_Drill3.2mm"         # H1-H4, PE1-PE8, PEC1-PEC2: M3 pan head on top, standoff below
DISC_D = 8.0                                 # TDK CS45-E2GA222M-NKA (fab/hand_fit.csv)
HEAD_D, STANDOFF_AF, STANDOFF_CLEAR = 6.0, 5.5, 7.0
SKIP_BASE = ("U8", "J13", "J14")            # U8 is added leaning; J13 / J14: cable soldered from below, no headers (user, STATUS.md)
MATED = {frozenset(("J11", "J3")), frozenset(("J12", "J6"))}      # baseboard headers in the control card's sockets
GAP = 1.0                                    # report gaps between assemblies below this
MIN_VOL = 0.05                               # mm3; less is touching


def rgb(c):
    return cq.Color(*(int(c[k:k + 2], 16) / 255 for k in (1, 3, 5)))


def block(lo, hi):
    return cq.Solid.makeBox(*(hi[k] - lo[k] for k in range(3)), cq.Vector(*lo))


def cyl(x, y, z0, z1, d):
    return cq.Solid.makeCylinder(d / 2, z1 - z0, cq.Vector(x, y, z0))


def own_body(p, h):
    """Body in the board file's frame, seated on z = 0 (F, going up) or z = -PCB (B, going down)."""
    b = list(p["fab"] or [p["box"][0] + 0.25, p["box"][1] + 0.25, p["box"][2] - 0.25, p["box"][3] - 0.25])
    if p["fp"].startswith("C_Disc"):                     # footprint for 12.5 mm discs; the part is 8.0 x 5.0 mm at most
        k = 0 if b[2] - b[0] > b[3] - b[1] else 1
        c = (b[k] + b[k + 2]) / 2
        b[k], b[k + 2] = c - DISC_D / 2, c + DISC_D / 2
    z0, z1 = (0.0, h) if p["side"] == "F" else (-S.PCB - h, -S.PCB)
    if p["fp"].startswith(S.ROUND):
        return cyl((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, z0, z1, min(b[2] - b[0], b[3] - b[1]))
    return block((b[0], b[1], z0), (b[2], b[3], z1))


def board(path, src, name, skip=()):
    """-> list of (ref, shape in the board frame with z = 0 at the top face, Assembly node, estimated?)"""
    comps = kicad_step.read(path)
    parts = {p["ref"]: p for p in src["parts"]}
    seats = sorted(loc.toTuple()[0][2] for r, _, loc, _ in comps if r in parts and parts[r]["side"] == "F")
    down = cq.Location(cq.Vector(0, 0, -seats[len(seats) // 2]))        # KiCad's z = 0 is the underside
    out, have = [], set()
    for r, shape, loc, cols in comps:
        pcb = r not in parts
        if not pcb and (r in skip or parts[r]["fp"].startswith(REPLACE) or not shape.Solids()):
            continue
        label = "PCB" if pcb else r
        node = cq.Assembly(shape, name=label, loc=down * loc, color=rgb(S.COL[name if name != "base" else "board"]) if pcb else None)
        if not pcb:
            have.add(r)
            for sub, col in cols:
                node._subshape_colors[sub] = col
        out.append((label, shape.moved(node.loc), node, False))
    own = []
    for r, p in parts.items():
        if r in have or r in skip or p["fp"].startswith(NO_BODY) or p["fp"] == SCREW:
            continue
        h = S.height(p["fp"]) or ((5.0 if p["th"] else 0.8), True)
        if h[0] <= 0:
            continue
        s = own_body(p, h[0])
        out.append((r, s, cq.Assembly(s, name=r + (" (est)" if h[1] else ""), color=rgb(S.colour(p["fp"]))), h[1]))
        own.append(p["fp"])
    if sum(1 for o in out if o[0] == "PCB") != 1:
        sys.exit(f"step: {path}: expected one board body")
    print(f"step: {name}: {len(have)} KiCad bodies, {len(own)} own bodies: {', '.join(sorted(set(own)))}")
    return out


def main(d):
    t0 = time.time()
    J = {n: json.load(open(os.path.join(d, n + ".json"))) for n in ("base", "card", "ctrl", "scene")}
    items = J["scene"]["items"]
    by = {(i["g"], i["n"]): i for i in items}
    B = {n: board(os.path.join(d, n + ".step"), J[n], n, skip) for n, skip in (("base", SKIP_BASE), ("card", ()), ("ctrl", ()))}
    root = cq.Assembly(name="AC PSU")
    world = []                                           # (group, name, shape in the world frame, estimated?)

    def group(name, loc, parts):
        g = cq.Assembly(name=name, loc=loc)
        for label, shape, node, est in parts:
            g.add(node, name=node.name, loc=node.loc)
            world.append((name, label, shape.moved(loc), est))
        root.add(g)

    # ---- baseboard, with U8 leaning and the screws
    u8 = by[("Baseboard parts", "U8")]
    w, t, h = u8["size"]
    s = cq.Workplane("XY").box(w, t, h).val().moved(cq.Location(cq.Vector(*u8["c"]), cq.Vector(1, 0, 0), u8["rx"]))
    base = B["base"] + [("U8", s, cq.Assembly(s, name="U8 (est)", color=rgb(u8["col"])), True)]
    screws = [p for p in J["base"]["parts"] if p["fp"] == SCREW]
    for p in screws:
        s = cyl(*p["pos"], 0.0, S.height(SCREW)[0], HEAD_D)
        base.append((p["ref"] + " screw head", s, cq.Assembly(s, name=p["ref"] + " screw head (est)", color=rgb(S.COL["term"])), True))
    group("Baseboard", cq.Location(), base)
    # ---- control card
    group("Control card", cq.Location(cq.Vector(*S.CTRL_OFF, S.CTRL_GAP + S.PCB)), B["ctrl"])
    # ---- power cards: file x along the wall, file y up, side A (file z up) towards the heatsink
    wall = {1: J["base"]["edge"][1] - J["scene"]["facts"]["wall_gap"], -1: J["base"]["edge"][3] + J["scene"]["facts"]["wall_gap"]}
    for sgn, names in ((1, S.CARDS_P), (-1, S.CARDS_I)):
        for i, name in enumerate(names):
            cx = S.CARD_X0 + S.CARD_DX[sgn] + S.CARD_PITCH * (i + 0.5)
            loc = cq.Location(cq.Plane(origin=(cx - sgn * S.CARD_W / 2, wall[sgn] + sgn * S.CARD_A, S.CARD_BOT + S.CARD_H),
                                       xDir=(sgn, 0, 0), normal=(0, -sgn, 0)))
            group(f"Card {name}", loc, B["card"])
    bars = [i for i in items if "press bar" in i["n"]]
    group("Press bars", cq.Location(), [(i["n"], s, cq.Assembly(s, name=i["n"] + " (est)", color=rgb(i["col"])), True)
                                        for i in bars for s in [block(i["lo"], i["hi"])]])
    # ---- toroids
    mags = []
    for i in (i for i in items if i["t"] == "ring"):
        c = cq.Vector(i["c"][0], i["lo"][1], i["c"][2])
        s = cq.Solid.makeCylinder(i["ro"], i["h"], c, cq.Vector(0, 1, 0)).cut(cq.Solid.makeCylinder(i["ri"], i["h"], c, cq.Vector(0, 1, 0)))
        mags.append((i["n"], s, cq.Assembly(s, name=i["n"] + (" (est)" if i["est"] else ""), color=rgb(i["col"])), i["est"]))
    dt = S.EST["dab"]
    for i in (i for i in items if i["g"] == "Magnetics" and i["t"] != "ring"):       # wall pad, plate and bolt of the DAB transformer
        yc = cq.Vector(dt["x"], i["lo"][1], dt["zc"])
        along = cq.Vector(0, 1, 0)
        if i["t"] == "cyl":                              # countersunk head: 90 degrees, twice the bolt's diameter
            s = cq.Solid.makeCylinder(i["r"], i["h"], yc, along).fuse(cq.Solid.makeCone(2 * i["r"], i["r"], i["r"], yc, along))
        else:
            s = block(i["lo"], i["hi"]).cut(cq.Solid.makeCylinder(dt["bolt"] / 2 + 0.25, i["hi"][1] - i["lo"][1], yc, along))
            if i["n"].endswith("plate"):
                s = s.cut(cq.Solid.makeCone(dt["bolt"], dt["bolt"] / 2, dt["bolt"] / 2, yc, along))
        mags.append((i["n"], s, cq.Assembly(s, name=i["n"] + " (est)", color=rgb(i["col"])), True))
    group("Magnetics", cq.Location(), mags)
    # ---- chassis
    ch = []
    for i in (i for i in items if i["g"] in ("Floor", "Lid", "Panels") or (i["g"] == "Heatsinks" and not i["n"].endswith("fin"))):
        s = block(i["lo"], i["hi"])
        if i["n"] == "Floor insulation sheet":
            for p in screws:
                s = s.cut(cyl(*p["pos"], i["lo"][2] - 1, i["hi"][2] + 1, STANDOFF_CLEAR))
        if i["n"] == "ISO heatsink":                     # threaded hole for the DAB transformer's bolt, drawn at the tap drill size
            s = s.cut(cq.Solid.makeCylinder(dt["tap"] / 2, dt["thread"], cq.Vector(dt["x"], i["lo"][1], dt["zc"]), cq.Vector(0, 1, 0)))
        fins = [block(f["lo"], f["hi"]) for f in items if f["n"] == i["n"] + " fin"]
        drawn = s.fuse(*fins).clean() if fins else s     # the clash check needs only the base plate
        ch.append((i["n"], s, cq.Assembly(drawn, name=i["n"] + (" (est)" if i["est"] else ""), color=rgb(i["col"])), i["est"]))
    zf = -S.PCB - S.STANDOFF
    for p in screws:
        s = cq.Workplane("XY", origin=(*p["pos"], zf)).polygon(6, STANDOFF_AF / 0.8660254).extrude(S.STANDOFF).val()
        ch.append((p["ref"] + " standoff", s, cq.Assembly(s, name=p["ref"] + " standoff", color=rgb(S.COL["term"])), False))
    group("Chassis", cq.Location(), ch)
    # ---- wires: illustrative, not checked
    wires = cq.Assembly(name="Wires (illustrative)")
    for i in (i for i in items if i["t"] == "wire"):
        P = [cq.Vector(*q) for q in i["pts"]]
        segs = [cq.Solid.makeCylinder(i["r"], (b - a).Length, a, b - a) for a, b in zip(P, P[1:]) if (b - a).Length > 0.01]
        wires.add(cq.Compound.makeCompound(segs + [cq.Solid.makeSphere(i["r"], q, angleDegrees1=-90) for q in P[1:-1]]), name=i["n"], color=rgb(i["col"]))
    root.add(wires)

    ok = check_places(world, items)
    clashes(world, d)
    out = os.path.join(d, "ac_psu_assembly.step")
    root.export(out)
    print(f"step: wrote {out}, {os.path.getsize(out) / 1e6:.1f} MB, {len(world)} checked bodies, {time.time() - t0:.0f} s")
    if not ok:
        sys.exit("step: some bodies are not where the box model has them (see above)")


def bb(s):
    b = s.BoundingBox()
    return (b.xmin, b.ymin, b.zmin), (b.xmax, b.ymax, b.zmax)


def check_places(world, items):
    """Every body must lie inside its box of build_scene.py (courtyard x height) to 1 mm: catches a wrong transform."""
    box = {}
    for i in items:
        g, n = i["g"], i["n"]
        if g.startswith("Card: "):
            g, n = "Card " + g[6:], n[len(g) - 5:]
        box[({"Baseboard parts": "Baseboard"}.get(g, g), n)] = i
    bad = seen = 0
    for g, n, s, _ in world:
        i = box.get((g, n))
        if i is None:
            continue
        seen += 1
        lo, hi = bb(s)
        # through-hole pins pass the board, so only the side the body stands on counts along the board normal
        mid = [(lo[k] + hi[k]) / 2 - (i["lo"][k] + i["hi"][k]) / 2 for k in range(3)]
        norm = 1 if g.startswith("Card ") else 2
        off = [abs(mid[k]) for k in range(3) if k != norm]
        out = min(hi[norm] - i["hi"][norm], i["lo"][norm] - lo[norm])
        on_board = g in ("Baseboard", "Control card") or g.startswith("Card ")
        if max(off) > 3.0 or (on_board and out > 1.0):
            bad += 1
            print(f"step: PLACE {g} {n}: centre off {[round(v, 2) for v in mid]}")
    print(f"step: {seen} bodies compared with the box model, {bad} out of place")
    return not bad


def allowed(a, b):
    """Contacts that are meant to be there."""
    ga, na, gb, nb = a[0], a[1], b[0], b[1]
    if ga == gb and ("PCB" in (na, nb) or ga in ("Chassis", "Magnetics", "Press bars")):
        return True                                      # a part on its own board; the chassis parts meet each other
    if frozenset((na, nb)) in MATED and {ga, gb} == {"Baseboard", "Control card"}:
        return True
    if "Press bars" in (ga, gb) and any(x.startswith("Card ") and y == "PCB" for x, y in ((ga, na), (gb, nb))):
        return True
    if {na, nb} == {"DAB transformer bolt", "ISO heatsink"}:
        return True                                      # the thread
    return any(x == "Chassis" and "standoff" in y for x, y in ((ga, na), (gb, nb))) and "PCB" in (na, nb)


def clashes(world, d):
    boxes = [bb(w[2]) for w in world]
    hits, gaps, seen = [], [], {}
    for i, j in itertools.combinations(range(len(world)), 2):
        a, b = world[i], world[j]
        (la, ha), (lb, hb) = boxes[i], boxes[j]
        sep = max(max(la[k] - hb[k], lb[k] - ha[k]) for k in range(3))
        if sep > (GAP if a[0] != b[0] else 0) or allowed(a, b):
            continue
        if a[0] == b[0] and a[0].startswith("Card ") and a[0] != f"Card {S.CARDS_P[0]}":
            continue                                     # the six cards are the same: inside one card, check one
        est = a[3] or b[3]
        if sep < 0:
            v = sum(s.Volume() for s in a[2].intersect(b[2]).Solids())
            if v > MIN_VOL:
                ov = [round(min(ha[k], hb[k]) - max(la[k], lb[k]), 2) for k in range(3)]
                hits.append((a[0], a[1], b[0], b[1], v, ov, est))
                continue
        if a[0] != b[0]:
            g = a[2].distance(b[2])
            if g < GAP:
                gaps.append((g, a[0], a[1], b[0], b[1], est))
    tag = lambda e: "  [estimated size or place]" if e else ""   # noqa: E731
    L = [f"{len(hits)} overlaps (box = overlap of the bounding boxes, mm)"]
    L += [f"  {a} {b} x {c} {e}: {v:.1f} mm3, box {ov}{tag(x)}" for a, b, c, e, v, ov, x in sorted(hits)]
    L += [f"{len(gaps)} gaps under {GAP:g} mm between assemblies"]
    L += [f"  {g:.2f} mm  {a} {b} - {c} {e}{tag(x)}" for g, a, b, c, e, x in sorted(gaps)]
    open(os.path.join(d, "clash_report.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1])
