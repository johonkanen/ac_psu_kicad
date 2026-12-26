"""ngspice decks of the measurement circuits, built from the KiCad netlist (so they follow the schematic).

Deck("pri")  U1 (ADA2 mains, ADA3 filter voltage), U14 (ADA1 DC+), REF1
Deck("iso")  U7 (ISOADA1 filter voltage, ISOADA2 output voltage), U2 (ISOADA3 ISODC+), REF2, the isolation amplifiers
             U22-U24 and U25 / U26

Every R and C on the way comes from the schematic; the strays from strays_*.csv (strays.py). Assumed: 0.04 pF across
each 1206 resistor. The op-amps are the macro models of opamps.lib. U22-U24 (AMC1311B) are a clipped gain of 1 with 275 kHz bandwidth.
The reference is not ideal: 0.09 Ohm (50 ppm/mA) at DC rising to 5.5 Ohm, as TI draws it for the REF33 at 1 mA load.
Ground is GND = PGND (R96) or ISOGND = ISOPGND (R97), and the control side's ground, which is quiet here.
"""
import csv
import os
import re
import subprocess
import xml.etree.ElementTree as ET
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BUILD = os.path.join(HERE, "build")
E = re.compile(r"^([\d.]+)\s*([RrkKMmunpf]?)([\d]*)")
MULT = {"R": 1, "r": 1, "": 1, "k": 1e3, "K": 1e3, "M": 1e6, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}
TOP = [f"R{i}" for i in (2, 3, 4, 5, 6, 11, 12, 13, 14, 15, 16, 27, 28, 35, 36, 41, 42, 60, 61, 62, 63, 65, 66, 67, 68, 69,
                         70, 71, 80, 81, 82, 83, 84, 85, 95, 256)]
LEG = "R1 R7 R8 R17 R21 R37 R38 R46 R51 R52 R53 R76".split()
SIDE = {
    "pri": dict(amps={"U1": "2", "U14": "1"}, ref="REF1", rail="VCC", gnd={"GND", "PGND"},
                src={"DC+": "dcp", "AC_IN_1": "ac1", "AC_IN2": "ac2", "/01 afe/LEMOUT": "lem", "/01 afe/FILTER_INPUT": "fil"}),
    "iso": dict(amps={"U7": "2", "U2": "1", "U25": "2c", "U26": "2c"}, ref="REF2", rail="3V3_ISO",
                gnd={"ISOGND", "ISOPGND", "CTRLGND_A"},
                src={"ISODC+": "dcp", "AC_OUT_1": "ac1", "AC_OUT_2": "ac2", "/05 VSI/INDUCTOR_OUTPUT": "lem",
                     "/05 VSI/INU_FILTER_INPUT": "fil"}),
}
VREF = {"REF3318": 1.8, "REF3025": 2.5}
QUIET = {"VCC", "3V3_ISO", "5V", "15V", "5V_ISOL", "15V_ISO", "3V3_CTRL"}


def num(v):
    m = E.match(v)
    return float(m.group(1) + ("." + m.group(3) if m.group(3) else "")) * MULT[m.group(2)]


_net = None


def netlist():
    global _net
    if _net is None:
        os.makedirs(BUILD, exist_ok=True)
        xml = os.path.join(BUILD, "net.xml")
        sch = os.path.join(ROOT, "kicad", "ac_psu.kicad_sch")
        if not os.path.exists(xml) or any(os.path.getmtime(os.path.join(ROOT, "kicad", f)) > os.path.getmtime(xml)
                                          for f in os.listdir(os.path.join(ROOT, "kicad")) if f.endswith(".kicad_sch")):
            subprocess.run([os.path.join(ROOT, "tools/p2k/bin/kicad-cli"), "sch", "export", "netlist", "--format", "kicadxml",
                            "-o", xml, sch], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        r = ET.parse(xml).getroot()
        val = {c.get("ref"): c.findtext("value") for c in r.iter("comp")}
        pins, nets = defaultdict(dict), defaultdict(list)
        for n in r.iter("net"):
            for q in n.iter("node"):
                pins[q.get("ref")][q.get("pin")] = n.get("name")
                nets[n.get("name")].append(q.get("ref"))
        _net = val, pins, nets
    return _net


class Deck:
    """parts: {name: value} of every R and C, changed freely before text(); aggr: aggressor nets that got a source."""

    def __init__(self, side, strays="strays_v6.csv", scale=1.0, body=0.04e-12, values=None):
        self.side, s = side, SIDE[side]
        val, pins, nets = netlist()
        self.gnd, self.src, self.rail = s["gnd"], s["src"], s["rail"]
        self.node = {}
        stop = self.gnd | set(self.src) | QUIET
        self.lines, self.parts, seen, todo = [], {}, set(), []

        def follow(net):
            if net in stop or net.startswith("unconnected"):
                return
            for ref in nets[net]:
                if ref not in seen and re.match(r"^[RC]\d+$", ref):
                    seen.add(ref)
                    todo.append(ref)
        for u, kind in s["amps"].items():
            for net in pins[u].values():
                follow(net)
        refnet = pins[s["ref"]]["3"]
        follow(refnet)
        if side == "iso":
            for u in ("U22", "U23", "U24"):
                follow(pins[u]["2"])
        while todo:
            ref = todo.pop()
            v = (values or {}).get(ref, num(val[ref])) or 0.05          # 0R
            a, b = pins[ref]["1"], pins[ref]["2"]
            self.parts[ref] = v
            self.lines.append((ref, self.n(a), self.n(b)))
            follow(a)
            follow(b)
            if ref in TOP and body:
                self.parts["Cb" + ref] = body
                self.lines.append(("Cb" + ref, self.n(a), self.n(b)))
        x = []
        for u, kind in s["amps"].items():
            p, sup = pins[u], "vdd" if not kind.endswith("c") else "vddc"
            sub = "opa2350" if kind[0] == "2" else "tlv316"
            amps = [("a", "3", "2", "1"), ("b", "5", "6", "7")] if kind[0] == "2" else [("", "3", "4", "1")]
            for k, ip, im, o in amps:
                if self.n(p[ip]) == "0" and kind.endswith("c"):
                    continue                                       # spare half of U26
                x.append(f"Vos{u}{k} {self.n(p[ip])} {u}{k}_ip 0")
                x.append(f"X{u}{k} {u}{k}_ip {self.n(p[im])} {sup} 0 {self.n(p[o])} {sub}")
        if side == "iso":
            for u in ("U22", "U23", "U24"):
                p = pins[u]
                i, op, om = self.n(p["2"]), self.n(p["7"]), self.n(p["6"])
                x += [f"R{u}in {i} 0 1g", f"B{u} {u}c 0 V=max(-0.1,min(2.516,V({i})))", f"R{u}f {u}c {u}f 1k", f"C{u}f {u}f 0 579p",
                      f"E{u}p {op} {u}cm {u}f 0 0.5", f"E{u}m {om} {u}cm {u}f 0 -0.5", f"V{u}cm {u}cm 0 1.44"]
        self.vref = VREF[val[s["ref"]]]
        self.x = x + [f"Vref vrefi 0 {self.vref}", "Rrefo vrefi vrefo 0.09", f"Lrefo vrefo {self.n(refnet)} 1m",
                      f"Rrefp vrefo {self.n(refnet)} 5.5", "Vdd vdd 0 3.3", "Vddc vddc 0 3.3"]
        self.aggr = {}
        self.known = set(self.node.values())
        if strays and scale:
            acc = defaultdict(float)
            for r in csv.DictReader(open(os.path.join(HERE, strays))):
                a, b, c = r["node"], r["other_net"], float(r["fF"]) * 1e-15
                if a not in self.node:
                    continue
                both = b in self.node and re.match(r"^Net-\((R\d+-Pad|U\d+[AB]?-[+-])", b)
                acc[tuple(sorted((a, b)))] += c / (2 if both else 1)
            for k, ((a, b), c) in enumerate(sorted(acc.items())):
                na, nb = (self.node[z] if z in self.node else self.agg(z) for z in (a, b))
                if na != nb:
                    self.parts[f"Cs{k}"] = c * scale
                    self.lines.append((f"Cs{k}", na, nb))

    def n(self, net):
        if net in self.gnd:
            return "0"
        if net in self.src:
            self.node[net] = self.src[net]
            return self.src[net]
        if net in (self.rail,):
            return "vdd"
        return self.node.setdefault(net, "n" + re.sub(r"[^A-Za-z0-9]", lambda m: {"+": "p", "-": "m"}.get(m.group(0), "_"),
                                                      net.replace("Net-(", "").replace(")", "")).lower())

    def agg(self, net):
        """node of a stray's far end that is not part of the circuit"""
        if net in self.gnd or not net:
            return "0"
        if net in self.src:
            return self.src[net]
        if net == self.rail:
            return "vdd"
        if net in QUIET:
            return "0"                                             # a bypassed rail: quiet at the frequencies of interest
        name = "g_" + re.sub(r"[^A-Za-z0-9]", "_", net).lower()
        self.aggr[net] = name
        return name

    def set_ref(self, volts, top):
        """another reference voltage and series resistor (R19 / R32)"""
        self.vref = volts
        self.x = [f"Vref vrefi 0 {volts}" if l.startswith("Vref ") else l for l in self.x]
        self.parts["R19" if self.side == "pri" else "R32"] = top

    def set_top(self, top, leg):
        for r in TOP:
            if r in self.parts:
                self.parts[r] = top
        for r in LEG:
            if r in self.parts:
                self.parts[r] = leg

    def text(self, title, sources, extra="", control=""):
        """sources: {node: ngspice source text} for dcp, ac1, ac2, lem, fil and any aggressor node; the rest 0 V."""
        out = [f"* {title} (generated by sim/measurement, do not edit)",
               f".include {HERE}/opamps.lib"]
        out += [f"{'' if r[0] in 'RC' else 'C'}{r} {a} {b} {self.parts[r]:.6g}" for r, a, b in self.lines]
        out += self.x
        for n in ["dcp", "ac1", "ac2", "lem", "fil"] + sorted(set(self.aggr.values())):
            out.append(f"V_{n} {n} 0 {sources.get(n, '0')}")
        return "\n".join(out + [extra, ".control", "set noaskquit", control, "quit", ".endc", ".end", ""])


def run(name, text, timeout=110):
    """Run one deck in its own directory; returns ngspice's output."""
    d = os.path.join(BUILD, name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, ".spiceinit"), "w").write("set ngbehavior=psa\nset num_threads=1\n")
    open(os.path.join(d, "deck.cir"), "w").write(text)
    p = subprocess.run(["ngspice", "-b", "deck.cir"], cwd=d, capture_output=True, text=True, timeout=timeout)
    out = p.stdout + p.stderr
    open(os.path.join(d, "log.txt"), "w").write(out)
    bad = [l for l in out.splitlines() if re.search(r"too small|fatal|unknown|no such vector|aborted|can't|error|did not converge|no convergence", l, re.I)
           and "singular" not in l]                              # singular: a warning of the first try, gmin stepping follows
    if bad:
        raise RuntimeError(f"{name}: {bad[:4]} (build/{name}/log.txt)")
    return out
