#!/usr/bin/env python3
"""Assemble the chassis fit model from the part boxes of tools/mech/export_parts.py (stdlib only).

  python3 tools/mech/build_scene.py build/mech        reads base.json, card.json, ctrl.json; writes scene.json

World frame (mm): x, y = the baseboard's IPC frame (x along the unit, y across it), z up, z = 0 at the baseboard's
top face. Every item is a box, a cylinder or a ring (toroid), with "est": true where a dimension is an estimate and
not from the design files or a measurement. Prints the interferences between assemblies.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(ROOT, "tools", d) for d in ("v6", "v5", "v4", "")]
import card_layout as L  # noqa: E402

PCB = 1.6
# ---- measured or decided (V6_PLAN 2a / 14, hb_power_card CONCEPT / BASEBOARD / CARD_REV1_PLAN, efinix MECHANICAL.md)
# chassis (former "WA135"): inside 157 mm between the heatsinks x 249 mm deep x 84 mm high (user, measured
# 2026-12-05; the manufacturer states 158 x 250 x 84), outside 230 x 90 x 260 mm (listing); 12 mm standoffs (user
# 2026-12-05)
CH_IN, CH_OUT, STANDOFF = (157.0, 249.0, 84.0), (230.0, 260.0, 90.0), 12.0
LID = CH_IN[2] - STANDOFF - PCB  # baseboard top to the lid: 70.4 mm
CARD_W, CARD_H, CARD_BOT = 33.0, 58.0, 4.0
CARD_A = 2.55                    # card side A from the heatsink face (TIM 0.25 + TOLT 2.3)
CARD_X0, CARD_PITCH = 15.2, 34.0
CARD_DX = {1: 0.0, -1: 2.0}      # shift of a wall's card row (1 primary, -1 ISO): the ISO row 2 mm towards the front panel
                                 # and the inverter inductor 2 mm the other way make room for the DAB transformer (user 2026-12-23)
CARDS_P = ["AFE leg 1", "AFE leg 2", "DAB primary"]              # primary wall (y min), west to east
CARDS_I = ["Inverter leg B", "Inverter leg A", "DAB secondary"]  # ISO wall (y max)
LS_C, HS_C = 23.2, 40.2          # package centres above the card's bottom edge = press bar heights
CTRL_GAP = 5.3                   # control card above the baseboard
U8_TILT = 18.0                   # degrees U8 leans away from the control card (assembly, not measured)
CTRL_OFF = (-88.932, 98.054)     # control card file frame -> baseboard frame
INDUCTORS = {"AFE choke": (-17.0, -63.85), "Inverter inductor": (-74.0, 57.0)}
IND_R, IND_T, IND_SPACER = 26.6, 27.9, 5.0
# ---- estimates (not in the design files; change here)
EST = dict(
    sheet=(CH_OUT[2] - CH_IN[2]) / 2,                             # floor and lid thickness: the 6 mm split evenly
    hs_base=8.0, hs_fin_t=1.5, hs_fin_pitch=6.5,                  # heatsink: 36.5 mm deep in all; base plate and fins assumed
    panel=(CH_OUT[1] - CH_IN[1]) / 2,                             # front / rear panel: the 11 mm split evenly
    insul=0.5,                   # insulating sheet on the floor (suggested 2026-12-05: C116 and U29 / U30 are 2 mm from it)
    bar=(CARD_W, 3.0, 6.0),      # press bar: along the wall, thickness, height
    # DAB transformer: 2 x MP7109 (57.2 mm OD, 37.4 mm ID, 30.6 mm stack) with 3.4 mm litz: one layer outside, three
    # inside (DAB_4KW.md 2), and tape. Not on the baseboard: flat against the ISO wall, pressed there by a fibreglass
    # plate and one bolt through its middle into a threaded hole in the wall (user 2026-12-23). Assumed, not measured:
    # which wall, the bolt's place (x, zc = height above the baseboard's top; chosen for the most room), pad, plate and
    # bolt size. The plate stays inside the transformer's outline; the head is countersunk because C72 is behind it.
    dab=dict(x=-15.0, zc=37.25, ro=32.3, ri=9.0, t=40.0, pad=1.0, plate=(42.0, 4.0), bolt=6.0, tap=5.0, thread=8.0),
)
# part heights that the layout checks do not carry: (height, estimate?)
# C_Disc: TDK CS45-E2GA222M-NKA (fab/hand_fit.csv), 8.0 mm diameter at most (TDK product page); 4 mm of leads assumed
H_EXTRA = {
    "CP_Radial_D35.0mm_P10.00mm_SnapIn_Proteus": (50.0, True), "C_Disc_D12.5mm_W5.0mm_P7.50mm": (12.0, True),
    "C_Rect_L33.0mm_W20.0mm_P27.50mm_MKS4": (39.5, True), "C_Rect_L33.0mm_W20.0mm_P27.50mm_MKS4_Proteus": (39.5, True),
    "Converter_DCDC_B05xxLS-1WR3_SIP-4": (10.1, False), "Converter_DCDC_RECOM_R-78E-0.5_THT_Proteus": (10.4, True),
    "L_CommonMode_WE-CMBNC": (27.0, True), "Relay_SLA-12VDC-SL-A": (27.9, True),
    "R_Radial_Power_L13.0mm_W9.0mm_P5.00mm": (25.0, True), "Samtec_SHF-105-01-L-D-TH": (5.33, False),
    "Wuerth_REDCUBE-PressFit_7462810_M3": (7.0, False), "Wuerth_REDCUBE-THR_74650074_M4_PTH": (11.0, False),
    "PinHeader_2x19_P1.27mm_Vertical_Proteus": (CTRL_GAP, False), "PinHeader_2x03_P1.27mm_Vertical_Pins43-48": (CTRL_GAP, False),
    "Terminal_D4.0mm_Drill3.2mm": (3.0, True), "Terminal_2x1_P5.00mm_D2.0mm_Drill1.4mm": (3.0, True),
    # card
    "C_2220_5750Metric": (2.5, False), "Infineon_PG-HDSOP-16_TOLT": (2.3, False), "SOIC-8_3.9x4.9mm_P1.27mm": (1.75, False),
    "Transformer_EE10_THT7_P2.5mm_Row10.4mm": (12.0, True), "D_SOD-323": (1.1, False), "D_0603_1608Metric": (0.9, False),
    # control card
    "RJ45_Hanrun_HR911130A_Horizontal": (13.4, True), "PinSocket_2x19_P1.27mm_Vertical_Drill0.6": (4.3, False),
    "PinSocket_2x03_P1.27mm_Vertical": (4.3, False), "LFBGA-484_18x18mm_Layout22x22_P0.8mm": (1.5, True),
    "BGA-200_10x15mm_Layout12x22_P0.8x0.65mm": (1.2, True), "LFBGA-153_11.5x13mm_Layout14x14_P0.5mm": (1.2, True),
}
SKIP = ("Fiducial", "WireHole", "WirePigtail", "ClampHole", "CTRL_Winding_Leads", "PinHeader_1x")   # nothing stands on these
ROUND = ("CP_Radial", "CP_Elec")

COL = dict(board="#2f6b4f", card="#3b7a8c", ctrl="#8a7a2c", part="#5c6470", cap="#23262b", film="#4d7fb3", mag="#b0763a",
           term="#c9ccd1", hs="#3a3d42", sheet="#8f959e", bar="#c9ccd1", conn="#1d1f23", tolt="#17191c", ic="#30343a")


def height(fp):
    if fp in L.HEIGHT:
        return L.HEIGHT[fp], False
    if fp in H_EXTRA:
        return H_EXTRA[fp]
    return None


def colour(fp):
    for key, c in (("CP_", "cap"), ("C_Rect", "film"), ("C_Disc", "film"), ("L_Common", "mag"), ("Transformer", "mag"),
                   ("REDCUBE", "term"), ("Terminal", "term"), ("SHF", "conn"), ("Pin", "conn"), ("RJ45", "term"),
                   ("TOLT", "tolt"), ("SOIC", "ic"), ("BGA", "ic"), ("TSSOP", "ic"), ("QFN", "ic")):
        if key in fp:
            return COL[c]
    return COL["part"]


def box(group, name, x0, y0, z0, x1, y1, z1, col, est=False, note=""):
    lo, hi = [min(x0, x1), min(y0, y1), min(z0, z1)], [max(x0, x1), max(y0, y1), max(z0, z1)]
    return dict(g=group, n=name, t="box", lo=[round(v, 3) for v in lo], hi=[round(v, 3) for v in hi], col=col, est=est, note=note)


def u8_tilted():
    """U8, Mornsun K7805-2000R3 (datasheet 2025.09.29-A/9: body 11.5 x 9.0 x 17.5 mm, pin row 2.15 mm from the back
    face), fitted leaning away from the control card (user 2026-12-05: the pins are bent at assembly). Upright, its
    back face is 0.8 mm under the card's edge. The body is turned by U8_TILT about its front bottom edge, which sits
    on the board next to T1's base; the pin row then still meets the holes at y -20.1 (the pins go in at the angle)."""
    th = math.radians(U8_TILT)
    c, s_ = math.cos(th), math.sin(th)
    w, t, h = 11.5, 9.0, 17.5
    xc, y_pin, front = 93.54, -20.1, 6.85              # pin 2, hole row, pin row to the front face
    zp = 0.3
    yp = y_pin - (zp + front * s_) * math.tan(th) - front * c      # pivot: the pin leaves the body at v = front and runs down at the tilt
    def pt(v, u):                                      # v: from the front face towards the card, u: up the body
        return yp + v * c - u * s_, zp + v * s_ + u * c
    cy, cz = pt(t / 2, h / 2)
    corners = [pt(v, u) for v in (0, t) for u in (0, h)]
    lo = [xc - w / 2, min(q[0] for q in corners), min(q[1] for q in corners)]
    hi = [xc + w / 2, max(q[0] for q in corners), max(q[1] for q in corners)]
    return dict(g="Baseboard parts", n="U8", t="box", lo=[round(v, 3) for v in lo], hi=[round(v, 3) for v in hi], col=COL["part"], est=True,
                c=[xc, round(cy, 3), round(cz, 3)], size=[w, t, h], rx=U8_TILT, quad=[[round(a, 3), round(b, 3)] for a, b in (pt(0, 0), pt(t, 0), pt(t, h), pt(0, h))],
                note=f"K7805-2000R3 · 11.5 x 9.0 x 17.5 mm · leaning {U8_TILT:g} deg away from the control card (pins bent at assembly); "
                     f"the angle and T1's shape above its base are not measured")


def quad_hits_box(quad, lo, hi, tol):
    """Separating-axis test in the y-z plane: a turned rectangle (4 corners) against an axis-parallel box shrunk by tol."""
    box = [(lo[0] + tol, lo[1] + tol), (hi[0] - tol, lo[1] + tol), (hi[0] - tol, hi[1] - tol), (lo[0] + tol, hi[1] - tol)]
    if box[0][0] >= box[1][0] or box[0][1] >= box[3][1]:
        return False
    axes = [(1, 0), (0, 1)] + [(quad[1][1] - quad[0][1], quad[0][0] - quad[1][0]), (quad[3][1] - quad[0][1], quad[0][0] - quad[3][0])]
    for ax in axes:
        a = [q[0] * ax[0] + q[1] * ax[1] for q in quad]
        b = [q[0] * ax[0] + q[1] * ax[1] for q in box]
        if max(a) <= min(b) or max(b) <= min(a):
            return False
    return True


def flat_parts(src, group, tf, z_top, z_bot, items, missing, skip_refs=()):
    """Parts of a horizontal board: tf maps the file's (x, y) to the world; z_top / z_bot are its faces."""
    for p in src["parts"]:
        fp = p["fp"]
        if fp.startswith(SKIP) or p["ref"] in skip_refs:
            continue
        h = height(fp)
        if h is None:
            missing.setdefault(group, set()).add(fp)
            h = (5.0 if p["th"] else 0.8, True)
        if h[0] <= 0:
            continue
        (x0, y0), (x1, y1) = tf(p["box"][0], p["box"][1]), tf(p["box"][2], p["box"][3])
        z0, z1 = (z_top, z_top + h[0]) if p["side"] == "F" else (z_bot - h[0], z_bot)
        note = f"{p['value']} · {fp} · {h[0]:g} mm tall"
        if fp.startswith(ROUND):
            r = min(abs(x1 - x0), abs(y1 - y0)) / 2 - 0.3      # courtyard -> body
            x0, y0, x1, y1 = min(x0, x1) + 0.3, min(y0, y1) + 0.3, max(x0, x1) - 0.3, max(y0, y1) - 0.3
            items.append(dict(g=group, n=p["ref"], t="cyl", c=[round((x0 + x1) / 2, 3), round((y0 + y1) / 2, 3), round((z0 + z1) / 2, 3)],
                              r=round(r, 3), h=h[0], axis="z", col=colour(fp), est=h[1], note=note,
                              lo=[round(min(x0, x1), 3), round(min(y0, y1), 3), z0], hi=[round(max(x0, x1), 3), round(max(y0, y1), 3), z1]))
        else:
            items.append(box(group, p["ref"], x0, y0, z0, x1, y1, z1, colour(fp), h[1], note))


def main(d):
    base, card, ctrl = (json.load(open(os.path.join(d, f"{n}.json"))) for n in ("base", "card", "ctrl"))
    ex0, ey0, ex1, ey1 = base["edge"]
    WALL_GAP = (CH_IN[0] - (ey1 - ey0)) / 2                  # board edge to heatsink face, board centred: 1.1 mm
    wall_p, wall_i = ey0 - WALL_GAP, ey1 + WALL_GAP          # heatsink faces
    items, missing, term = [], {}, {}
    E = EST
    E["floor_gap"], E["end_gap"], E["hs_fin"] = STANDOFF, (CH_IN[1] - (ex1 - ex0)) / 2, (CH_OUT[0] - CH_IN[0]) / 2 - E["hs_base"]
    # ---- baseboard
    items.append(box("Baseboard", "Baseboard PCB", ex0, ey0, -PCB, ex1, ey1, 0, COL["board"], note=f"{ex1 - ex0:.1f} x {ey1 - ey0:.1f} x {PCB} mm, 6 layers"))
    flat_parts(base, "Baseboard parts", lambda x, y: (x, y), 0.0, -PCB, items, missing, skip_refs=("U8",))
    items.append(u8_tilted())
    # ---- control card
    cx0, cy0, cx1, cy1 = ctrl["edge"]
    tf = lambda x, y: (x + CTRL_OFF[0], y + CTRL_OFF[1])     # noqa: E731
    (a0, b0), (a1, b1) = tf(cx0, cy0), tf(cx1, cy1)
    items.append(box("Control card", "Control card PCB", a0, b0, CTRL_GAP, a1, b1, CTRL_GAP + PCB, COL["ctrl"],
                     note=f"Ti135 card, {a1 - a0:.1f} x {b1 - b0:.1f} mm, {CTRL_GAP} mm above the baseboard"))
    flat_parts(ctrl, "Control card", tf, CTRL_GAP + PCB, CTRL_GAP, items, missing, skip_refs=("J3", "J6"))   # sockets = the baseboard headers
    # ---- power cards
    kx0, ky0, kx1, ky1 = card["edge"]
    for wall, names, sgn in ((wall_p, CARDS_P, 1), (wall_i, CARDS_I, -1)):       # sgn: direction from the wall into the unit
        for i, name in enumerate(names):
            cx = CARD_X0 + CARD_DX[sgn] + CARD_PITCH * i + CARD_PITCH / 2
            g = f"Card: {name}"
            ya, yb = wall + sgn * CARD_A, wall + sgn * (CARD_A + PCB)
            wx = (lambda u, cx=cx, sgn=sgn: cx - sgn * CARD_W / 2 + sgn * u)       # card file x (0 ... 33) -> world x
            wz = (lambda y: CARD_BOT + CARD_H + y)                                # card file y (-58 ... 0) -> world z
            items.append(box(g, f"{name} card PCB", wx(0), ya, CARD_BOT, wx(CARD_W), yb, CARD_BOT + CARD_H, COL["card"],
                             note=f"{CARD_W:g} x {CARD_H:g} mm, 4 layers, bottom edge {CARD_BOT:g} mm above the baseboard"))
            for p in card["parts"]:
                fp = p["fp"]
                if p["ref"] in ("J1", "J2", "J3", "J4", "J5"):       # wire ends: tip of the terminal (J4: the hole) on side B
                    tip = (height(fp) or (0.0,))[0]
                    term[(name, p["ref"])] = (wx(p["pos"][0]), yb + sgn * tip, wz(p["pos"][1]), sgn)
                if fp.startswith(SKIP):
                    continue
                h = height(fp) or (1.0, True)
                x0, y0, x1, y1 = p["box"]
                if p["side"] == "F":
                    f0, f1 = ya, ya - sgn * h[0]          # side A parts point at the heatsink
                else:
                    f0, f1 = yb, yb + sgn * h[0]
                items.append(box(g, f"{name} {p['ref']}", wx(x0), f0, wz(y0), wx(x1), f1, wz(y1), colour(fp), h[1],
                                 f"{p['value']} · {fp} · {h[0]:g} mm"))
            for hc, what in ((LS_C, "low-side"), (HS_C, "high-side")):
                bw, bt, bh = E["bar"]
                items.append(box(g, f"{name} press bar ({what})", cx - bw / 2, yb, CARD_BOT + hc - bh / 2, cx + bw / 2, yb + sgn * bt,
                                 CARD_BOT + hc + bh / 2, COL["bar"], True, "press bar behind the TOLT, two M2.5 screws into the heatsink; section assumed"))
    # ---- magnetics off the board
    for name, (x, y) in INDUCTORS.items():
        items.append(dict(g="Magnetics", n=name, t="ring", c=[x, y, IND_SPACER + IND_R], ro=IND_R, ri=9.0, h=IND_T, axis="y", col=COL["mag"], est=False,
                          note=f"upright toroid, 53.2 mm diameter x {IND_T} mm, on a {IND_SPACER:g} mm spacer",
                          lo=[x - IND_R, y - IND_T / 2, IND_SPACER], hi=[x + IND_R, y + IND_T / 2, IND_SPACER + 2 * IND_R]))
    dt = E["dab"]
    dy = wall_i - dt["pad"] - dt["t"] / 2
    items.append(dict(g="Magnetics", n="DAB transformer", t="ring", c=[dt["x"], dy, dt["zc"]], ro=dt["ro"], ri=dt["ri"], h=dt["t"], axis="y",
                      col="#d8d2c4", est=True, note=f"two stacked MP7109 cores with the winding, {2 * dt['ro']:g} mm across, bolted flat against the ISO wall; place and size assumed",
                      lo=[dt["x"] - dt["ro"], dy - dt["t"] / 2, dt["zc"] - dt["ro"]], hi=[dt["x"] + dt["ro"], dy + dt["t"] / 2, dt["zc"] + dt["ro"]]))
    yf, (pw, pt) = dy - dt["t"] / 2, dt["plate"]             # transformer's inner face; plate width and thickness
    items.append(box("Magnetics", "DAB transformer wall pad", dt["x"] - pw / 2, wall_i - dt["pad"], dt["zc"] - pw / 2, dt["x"] + pw / 2, wall_i, dt["zc"] + pw / 2,
                     "#c9b458", True, "insulation between the winding and the earthed wall; thickness and size assumed"))
    items.append(box("Magnetics", "DAB transformer plate", dt["x"] - pw / 2, yf - pt, dt["zc"] - pw / 2, dt["x"] + pw / 2, yf, dt["zc"] + pw / 2,
                     "#b9c98a", True, "fibreglass plate that presses the transformer against the wall (user); size assumed"))
    ya, yb, br = yf - pt, wall_i + dt["thread"], dt["bolt"] / 2
    items.append(dict(g="Magnetics", n="DAB transformer bolt", t="cyl", c=[dt["x"], round((ya + yb) / 2, 3), dt["zc"]], r=br, h=round(yb - ya, 3), axis="y", col=COL["term"], est=True,
                      note=f"M{dt['bolt']:g} countersunk, into a threaded hole in the ISO wall {dt['zc'] + PCB + STANDOFF:g} mm above the floor; {yb - ya:g} mm long; size and place assumed",
                      lo=[dt["x"] - br, ya, dt["zc"] - br], hi=[dt["x"] + br, yb, dt["zc"] + br]))
    # ---- wires (STATUS.md "Wiring list" with the step 5 / 5c landings); the routes are illustrative, not a harness drawing
    bpos = {p["ref"]: p for p in base["parts"]}
    WCOL = {"DC+": "#d0342c", "DC-": "#2a4fa8", "SW": "#e58a1f", "MID": "#8a4fc0", "lead": "#b0763a", "ribbon": "#9aa0a8"}

    def land(ref):
        p = bpos[ref]
        h = height(p["fp"])
        return (p["pos"][0], p["pos"][1], h[0] if h else 0.0)

    def wire(group, name, kind, a, b, r, note, lane=None):
        """a = (x, y, z, sgn) card terminal tip, b = (x, y, z) landing; lane = height of a run along the wall for long wires."""
        ax, ay, az, sgn = a
        pts = [(ax, ay, az), (ax, ay + sgn * 6, az)]
        if lane is None:
            pts += [((ax + b[0]) / 2, (ay + sgn * 6 + b[1]) / 2, max(az, b[2] + 14)), (b[0], b[1], b[2] + 10)]
        else:
            yl = ay + sgn * 12
            pts += [(ax - 8 * (1 if b[0] < ax else -1), yl, lane), (b[0] + 14 * (1 if b[0] < ax else -1), yl, lane), (b[0], b[1], b[2] + 14)]
        pts.append((b[0], b[1], b[2]))
        ln = sum(math.dist(pts[k], pts[k + 1]) for k in range(len(pts) - 1))
        items.append(dict(g=group, n=name, t="wire", pts=[[round(v, 2) for v in q] for q in pts], r=r, col=WCOL[kind], est=True,
                          note=f"{note} · about {ln:.0f} mm along this route (route illustrative)",
                          lo=[min(q[k] for q in pts) - r for k in range(3)], hi=[max(q[k] for q in pts) + r for k in range(3)]))
        return ln

    WIRES = [("AFE leg 1", "J1", "DC+", "J31", None), ("AFE leg 1", "J2", "DC-", "J32", None), ("AFE leg 1", "J3", "SW", "J5S", None),
             ("AFE leg 2", "J1", "DC+", "J33", None), ("AFE leg 2", "J2", "DC-", "J34", None), ("AFE leg 2", "J3", "SW", "FILTER_IN1", 52.0),
             ("DAB primary", "J1", "DC+", "J35", None), ("DAB primary", "J2", "DC-", "J36", None),
             ("Inverter leg B", "J1", "DC+", "J37", None), ("Inverter leg B", "J2", "DC-", "J38", None), ("Inverter leg B", "J3", "SW", "J7S", 52.0),
             ("Inverter leg A", "J1", "DC+", "J39", None), ("Inverter leg A", "J2", "DC-", "J40", None), ("Inverter leg A", "J3", "SW", "J10", 58.0),
             ("DAB secondary", "J1", "DC+", "J41", None), ("DAB secondary", "J2", "DC-", "J42", None)]
    lengths = []
    for cardname, t, kind, ref, lane in WIRES:
        ln = wire("Power wires", f"{cardname} {kind} wire", kind, term[(cardname, t)], land(ref), 2.0, f"card {t} to baseboard {ref}", lane)
        lengths.append((cardname, kind, ref, ln))
    dt = E["dab"]
    dcy, dcz = wall_i - dt["pad"] - dt["t"] / 2, dt["zc"]
    for cardname, face in (("DAB primary", -1), ("DAB secondary", 1)):
        for t, kind, dx in (("J3", "SW", 10.0), ("J4", "MID", 22.0)):
            b = (dt["x"] + dx, dcy + face * (dt["t"] / 2 - 2), dcz + 8)
            ln = wire("Power wires", f"{cardname} {kind} wire", kind, term[(cardname, t)], b, 2.0, f"card {t} to the DAB transformer winding (place assumed)", 60.0)
            lengths.append((cardname, kind, "DAB transformer", ln))
    for name, (x, y) in INDUCTORS.items():
        for ref in {"AFE choke": ("J5", "FILTER_OUT1"), "Inverter inductor": ("J7", "J9")}[name]:
            bx, by, _ = land(ref)
            pts = [(bx, by, 0.0), (bx, by, IND_SPACER + 4), (x + (bx - x) * 0.5, y + (by - y) * 0.6, IND_SPACER + 9)]
            items.append(dict(g="Power wires", n=f"{name} lead to {ref}", t="wire", pts=[[round(v, 2) for v in q] for q in pts], r=1.0, col=WCOL["lead"], est=True,
                              note="2.0 mm winding lead soldered into the board", lo=[min(q[k] for q in pts) - 1 for k in range(3)], hi=[max(q[k] for q in pts) + 1 for k in range(3)]))
    for (cardname, hdr) in zip(CARDS_P + CARDS_I, ("J21", "J22", "J23", "J24", "J25", "J26")):
        wire("Gate ribbon cables", f"{cardname} ribbon", "ribbon", term[(cardname, "J5")], land(hdr), 1.6, f"10-way 1.27 mm ribbon, card J5 to baseboard {hdr}")
    # ---- chassis
    zf = -PCB - E["floor_gap"]
    xa, xb = ex0 - E["end_gap"], ex1 + E["end_gap"]
    yo_p, yo_i = wall_p - E["hs_base"] - E["hs_fin"], wall_i + E["hs_base"] + E["hs_fin"]
    items.append(box("Floor", "Chassis floor", xa, wall_p, zf - E["sheet"], xb, wall_i, zf, COL["sheet"], True, f"{E['floor_gap']:g} mm under the baseboard (12 mm standoffs); inside {CH_IN[0]:g} x {CH_IN[1]:g} x {CH_IN[2]:g} mm (measured)"))
    items.append(box("Floor", "Floor insulation sheet", xa, wall_p, zf, xb, wall_i, zf + E["insul"], "#c9b458", True, "suggested: the deepest underside parts are 1.8-2.0 mm from the earthed floor"))
    items.append(box("Lid", "Lid", xa - E["panel"], yo_p, LID, xb + E["panel"], yo_i, LID + E["sheet"], COL["sheet"], False, f"{LID:g} mm above the baseboard (PE): {CH_IN[2]:g} mm inside, 12 mm standoffs"))
    for wall, sgn, nm in ((wall_p, -1, "Primary heatsink"), (wall_i, 1, "ISO heatsink")):
        items.append(box("Heatsinks", nm, xa, wall, zf - E["sheet"], xb, wall + sgn * E["hs_base"], LID, COL["hs"], True,
                         f"face {WALL_GAP:.1f} mm from the board edge ({CH_IN[0]:g} mm between the faces, measured); {E['hs_base'] + E['hs_fin']:g} mm deep, base and fins assumed"))
        n = int((xb - xa) // E["hs_fin_pitch"])
        for k in range(n + 1):
            fx = xa + k * (xb - xa - E["hs_fin_t"]) / n
            items.append(box("Heatsinks", f"{nm} fin", fx, wall + sgn * E["hs_base"], zf - E["sheet"], fx + E["hs_fin_t"], wall + sgn * (E["hs_base"] + E["hs_fin"]),
                             LID, COL["hs"], True, "fin count and section assumed"))
    items.append(box("Panels", "Front panel", xb, yo_p, zf - E["sheet"], xb + E["panel"], yo_i, LID, COL["sheet"], False, f"{E['end_gap']:.2f} mm from the board end ({CH_IN[1]:g} mm inside, measured)"))
    items.append(box("Panels", "Rear panel", xa - E["panel"], yo_p, zf - E["sheet"], xa, yo_i, LID, COL["sheet"], False, f"{E['end_gap']:.2f} mm from the board end ({CH_IN[1]:g} mm inside, measured)"))

    # ---- interference between assemblies
    def asm(it):
        return it["g"]

    def hit(a, b, tol=0.3):
        if "ring" in (a["t"], b["t"]):
            tol = 1.0                                    # as the layout check: under 1 mm into a toroid's strip is tangent
        if not all(min(a["hi"][k], b["hi"][k]) - max(a["lo"][k], b["lo"][k]) > tol for k in range(3)):
            return False
        for r, o in ((a, b), (b, a)):
            if "quad" in r and not quad_hits_box(r["quad"], o["lo"][1:], o["hi"][1:], tol):
                return False                             # a turned box: exact test in the y-z plane
        for r, o in ((a, b), (b, a)):
            if r["t"] == "ring":                         # disc test in the ring's plane (the hole is ignored)
                ax = "xyz".index(r["axis"])
                u, v = [k for k in range(3) if k != ax]
                du = max(o["lo"][u] - r["c"][u], 0, r["c"][u] - o["hi"][u])
                dv = max(o["lo"][v] - r["c"][v], 0, r["c"][v] - o["hi"][v])
                if math.hypot(du, dv) > r["ro"] - tol:
                    return False
        return True

    solids = [it for it in items if not it["n"].endswith(" fin") and it["t"] != "wire"]
    found = []
    for i, a in enumerate(solids):
        for b in solids[i + 1:]:
            if asm(a) != asm(b) and not {asm(a), asm(b)} <= {"Baseboard", "Baseboard parts"} and hit(a, b):
                if {a["n"], b["n"]} & {"Control card J3", "Control card J6"} or {a["n"], b["n"]} == {"DAB transformer bolt", "ISO heatsink"}:
                    continue
                ov = [round(min(a["hi"][k], b["hi"][k]) - max(a["lo"][k], b["lo"][k]), 2) for k in range(3)]
                found.append(dict(a=a["n"], ga=a["g"], b=b["n"], gb=b["g"], overlap=ov, est=bool(a["est"] or b["est"])))
    u8, t1 = (next(it for it in items if it["n"] == r and it["g"] == "Baseboard parts") for r in ("U8", "T1"))
    card_pcb = next(it for it in items if it["n"] == "Control card PCB")
    back = [u8["quad"][1], u8["quad"][2]]              # the face towards the card, bottom and top corner
    yb = back[0][0] + (card_pcb["lo"][2] - back[0][1]) / (back[1][1] - back[0][1]) * (back[1][0] - back[0][0])
    print(f"scene: U8 leaning {U8_TILT:g} deg: back face {card_pcb['lo'][1] - yb:.2f} mm from the control card's edge at the card's underside; "
          f"front face {t1['hi'][1] - u8['quad'][0][0]:+.2f} mm into T1's outline at the board and {t1['hi'][1] - u8['quad'][3][0]:+.2f} mm at {u8['quad'][3][1]:.1f} mm height "
          f"(T1 is drawn as its courtyard up to its full height)")
    if quad_hits_box(u8["quad"], t1["lo"][1:], t1["hi"][1:], 0.3):
        found.append(dict(a="U8", ga="Baseboard parts", b="T1", gb="Baseboard parts", est=True,
                          overlap=[round(min(u8["hi"][0], t1["hi"][0]) - max(u8["lo"][0], t1["lo"][0]), 2), round(t1["hi"][1] - u8["quad"][3][0], 2), round(u8["quad"][3][1], 2)]))
    print("scene: wires:", "; ".join(f"{c} {k} -> {r} {ln:.0f} mm" for c, k, r, ln in lengths))
    for it in items:
        it["hit"] = any(it["n"] in (f["a"], f["b"]) for f in found)
    lo = [min(it["lo"][k] for it in items) for k in range(3)]
    hi = [max(it["hi"][k] for it in items) for k in range(3)]
    scene = dict(items=items, hits=found, bounds=[lo, hi], lid=LID, est=E,
                 facts=dict(wall_gap=round(WALL_GAP, 2), chassis_in=CH_IN, standoff=STANDOFF, card=[CARD_W, CARD_H, CARD_BOT, CARD_A], ctrl_gap=CTRL_GAP, board=[ex1 - ex0, ey1 - ey0]))
    json.dump(scene, open(os.path.join(d, "scene.json"), "w"), separators=(",", ":"))
    print(f"scene: {len(items)} items, bounds {[round(v, 1) for v in lo]} ... {[round(v, 1) for v in hi]}")
    for g, s in missing.items():
        print(f"scene: no height for {len(s)} footprints in {g} (taken as 0.8 mm SMD / 5 mm through-hole): {' '.join(sorted(s))[:300]}")
    tall = sorted((it for it in items if it["g"] not in ("Lid", "Heatsinks", "Panels", "Floor", "Power wires", "Gate ribbon cables")), key=lambda it: -it["hi"][2])[:6]
    print("scene: tallest:", ", ".join(f"{it['n']} {it['hi'][2]:.1f}" for it in tall), f"(lid at {LID:g})")
    print(f"scene: {len(found)} interferences")
    for f in found:
        print(f"scene:   {f['a']} ({f['ga']}) x {f['b']} ({f['gb']}): overlap {f['overlap']} mm{' [estimated size or place]' if f['est'] else ''}")


if __name__ == "__main__":
    main(sys.argv[1])
