#!/usr/bin/env python3
"""Simulations of the voltage and current measurement (ngspice): every analysis below, in parallel (under a minute).

  sim/measurement/fetch_models.sh          once: TI's models for the comparison
  python3 sim/measurement/run.py [NAME..]  writes results.txt and plots/*.png; NAME picks analyses (gain, ac, cm, ...)

Errors are in volts at the board's terminals (the reading's error), 1 count = 0.0604 V.
"""
import os
import random
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import circuit as c  # noqa: E402

KIN = 300.0                       # nominal volts at the terminals per volt at ADAx
F1, F2 = 40e3, 150e3              # bridges (AFE, inverter) and DAB, as the FPGA runs them on the first board
OUT = {"pri": ("nada1", "nada2", "nada3"), "iso": ("nisoada3_ctrl", "nisoada1_ctrl", "nisoada2_ctrl")}
NAME = {"pri": ("ADA1 DC+", "ADA2 mains", "ADA3 AFE filter"), "iso": ("ISOADA3 ISODC+", "ISOADA1 inverter filter", "ISOADA2 output")}
ISO_GAIN = 10e3 / 25e3 * 2.49     # 8.2k + 6.8k over 10k, isolation amplifier, difference amplifier
# common mode: which nodes move together, and the channel that measures the difference
CM = {"pri": {"mains": ("ac1", "ac2"), "filter": ("lem", "fil")}, "iso": {"filter": ("lem", "fil"), "output": ("ac1", "ac2")}}
VARIANTS = {"1M : 10k": (1e6, 10e3, None), "1M : 10k, 1.8 V ref": (1e6, 10e3, 1.8), "220k : 2.2k": (220e3, 2.2e3, None),
            "91k : 10k": (91e3, 10e3, None)}


def deck(side, var="1M : 10k", **kw):
    d = c.Deck(side, **kw)
    top, leg, ref = VARIANTS[var]
    d.set_top(top, leg)
    if ref:                       # a 1.8 V reference straight on REF_1V65: R19 / R32 0R, R30 / R40 stay as its load
        d.parts["R19" if side == "pri" else "R32"] = 0.2
        d.x = [l.replace("0 2.5", f"0 {ref}") if l.startswith("Vref") else l for l in d.x]
    return d


def vals(out, tag):
    return [float(x) for x in re.findall(rf"^{tag} = ([-+\deE.]+)", out, re.M)]


def op(name, d, points):
    """DC operating points; points: list of {source: volts}. Returns an array [point][output]."""
    side, ctl = d.side, []
    for p in points:
        ctl += [f"alter v_{s} dc = {p.get(s, 0)}" for s in ("dcp", "ac1", "ac2", "lem", "fil")] + ["op"]
        ctl += [f"let r{i} = v({o})\nprint r{i}" for i, o in enumerate(OUT[side])]
    o = c.run(name, d.text(name, {}, control="\n".join(ctl)))
    return np.array([vals(o, f"r{i}") for i in range(3)]).T


def ac(name, d, cases, freqs, alters=None):
    """|output| in terminal volts for each case {source: amplitude}; returns complex [alter][case][freq][output]."""
    side, ctl = d.side, []
    k = KIN / (ISO_GAIN if side == "iso" else 1)
    srcs = ["dcp", "ac1", "ac2", "lem", "fil"] + sorted(set(d.aggr.values()))
    used = {s for cs in cases for s in cs}
    for a in alters or [{}]:
        ctl += [f"alter {n if n[0] in 'RC' else 'C' + n} = {v:.6g}" for n, v in a.items()]
        for cs in cases:
            ctl += [f"alter v_{s} ac = {cs.get(s, 0)}" for s in srcs if s in used]
            for f in freqs:
                ctl += [f"ac lin 1 {f} {f}"] + [f"let a{i} = real(v({o}))\nlet b{i} = imag(v({o}))\nprint a{i} b{i}" for i, o in enumerate(OUT[side])]
    o = c.run(name, d.text(name, {}, control="\n".join(ctl)))
    r = np.array([np.array(vals(o, f"a{i}")) + 1j * np.array(vals(o, f"b{i}")) for i in range(3)]).T
    return r.reshape(len(alters or [1]), len(cases), len(freqs), 3) * k


# ---------------------------------------------------------------- analyses, each returns text lines
def gain():
    L = ["DC gain and range. counts/V at the ADC (14 bit, 3.3 V); range: where the reading is 1 % off", ""]
    for var in VARIANTS:
        for side in ("pri", "iso"):
            d = deck(side, var)
            k = KIN / (ISO_GAIN if side == "iso" else 1)
            v = np.arange(0, 521, 10.0)
            z = op(f"gain_{side}", d, [dict(dcp=x) for x in v] + [dict(ac2=x) for x in v] + [dict(ac1=x) for x in v]
                   + [dict(lem=x) for x in v] + [dict(fil=x) for x in v])
            z = z.reshape(5, len(v), 3)
            for i, ch, sw in ((0, 0, 0), (1, 1 if side == "pri" else 2, 1), (1, 1 if side == "pri" else 2, 2),
                              (2, 2 if side == "pri" else 1, 3), (2, 2 if side == "pri" else 1, 4)):
                y = z[sw, :, ch]
                g = (y[3] - y[1]) / 20
                lin = y[1] + g * (v - 10)
                off = np.abs(y - lin) > abs(g) * np.maximum(4, 0.01 * v)
                rng = v[np.argmax(off[2:]) + 2] - 10 if off[2:].any() else 520
                pol = ["", "+", "-", "+", "-"][sw]
                L.append(f"  {var:20s} {NAME[side][ch]:24s} {pol:1s} {g * 16384 / 3.3:8.2f} counts/V, linear to {pol or '+'}{rng:.0f} V")
    return L


def freq():
    L = ["Response to the wanted signal: -3 dB, lag at 50 Hz, attenuation at the switching frequencies", ""]
    dm = {"pri": [("dcp", 0), ("ac2", 1), ("lem", 2)], "iso": [("dcp", 0), ("lem", 1), ("ac1", 2)]}
    fr = np.logspace(1, 6, 61)
    keep = {}
    for var, sc in (("1M : 10k", 0), ("1M : 10k", 1), ("1M : 10k", 2), ("220k : 2.2k", 1)):
        for side in ("pri", "iso"):
            d = deck(side, var, scale=sc)
            r = ac(f"freq_{side}", d, [{s: 1} for s, _ in dm[side]], [50, F1, F2] + list(fr))[0]
            for ci, (s, ch) in enumerate(dm[side]):
                h = np.abs(r[ci, :, ch]) / abs(r[ci, 0, ch])
                keep[var, sc, side, ch] = h[3:]
                f3 = fr[np.argmax(h[3:] < 0.7071)]
                f3 = np.interp(-0.7071, -h[3:], fr)
                ph = np.degrees(np.angle(r[ci, 0, ch]))
                ph = (ph + 90) % 180 - 90
                L.append(f"  {var:12s} strays x{sc}  {NAME[side][ch]:24s} {f3 / 1e3:5.2f} kHz  {-ph:5.2f} deg = {-ph / 360 / 50 * 1e6:4.0f} us   "
                         f"40 kHz {20 * np.log10(h[1]):6.1f} dB  150 kHz {20 * np.log10(h[2]):6.1f} dB")
    np.savez(os.path.join(c.BUILD, "freq.npz"), f=fr, **{f"{v}|{s}|{a}|{ch}": h for (v, s, a, ch), h in keep.items()})
    return L


def tolerance(side, n, seed, d):
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        a = {}
        for p, v in d.parts.items():
            if p.startswith("Cs"):
                continue
            tol = 0.001 if p in PREC else 0.01 if p[0] == "R" else 0.05
            if p.startswith("Cb"):
                a[p] = v * rnd.uniform(0.5, 1.5)
            elif p[0] in "RC":
                a[p] = v * (1 + rnd.uniform(-tol, tol))
        out.append(a)
    return out


PREC = {f"R{i}" for i in range(110, 128)}


def cm_job(a):
    side, var, sc, n, seed = a
    d = deck(side, var, scale=sc)
    alt = tolerance(side, n, seed, d) if n else None
    return np.abs(ac(f"cm_{side}_{list(VARIANTS).index(var)}_{sc}_{seed}", d, [{s: 1 for s in g} for g in CM[side].values()], [50, F1, F2], alt))


def cm():
    L = ["Common mode: reading error in V per 100 V that both measured nodes move together against DC-",
         "nominal, then the 95 % and largest of 200 boards (R 1 %, C 5 %, uniform)", ""]
    jobs = [(s, v, 1, 0, 0) for v in VARIANTS for s in ("pri", "iso")]
    jobs += [(s, v, 1, 40, k + 1) for v in list(VARIANTS)[:3] for s in ("pri", "iso") for k in range(5)]
    jobs += [(s, "1M : 10k", x, 0, 0) for x in (0, 2) for s in ("pri", "iso")]
    with ProcessPoolExecutor(3) as ex:
        res = dict(zip(jobs, ex.map(cm_job, jobs)))
    for side in ("pri", "iso"):
        for gi, g in enumerate(CM[side]):
            for ch in (1, 2):
                own = (side == "pri") == ((g == "filter") == (ch == 2))
                L.append(f"  {NAME[side][ch]} ({'own' if own else 'the other'} pair, {g}, moves)")
                for var in VARIANTS:
                    r0 = res[side, var, 1, 0, 0][0, gi, :, ch] * 100
                    t = f"    {var:20s} 50 Hz {r0[0]:6.2f}   40 kHz {r0[1]:7.3f}   150 kHz {r0[2]:7.4f}"
                    if (side, var, 1, 40, 1) in res:
                        m = np.concatenate([res[side, var, 1, 40, k + 1] for k in range(5)])[:, gi, :, ch] * 100
                        q = np.percentile(m, 95, axis=0)
                        t += "   | 200 boards 95 % / max: " + "  ".join(f"{a:.3g} / {b:.3g}" for a, b in zip(q, m.max(axis=0)))
                    L.append(t)
                s0, s2 = (res[side, "1M : 10k", x, 0, 0][0, gi, 1, ch] * 100 for x in (0, 2))
                L.append(f"    {'':20s} 40 kHz without strays {s0:.3f}, with doubled strays {s2:.3f}")
    return L


def offset():
    L = ["DC accuracy over 200 boards: R 1 % (0.1 % where fitted), op-amp offset within its maximum, reference 0.2 %",
         "zero: reading at 0 V; gain error of the reading; both before any calibration", ""]
    for var in ("1M : 10k", "220k : 2.2k"):
        for side in ("pri", "iso"):
            d = deck(side, var, scale=0)
            rnd = random.Random(7)
            ctl = []
            sig = {"pri": ["dcp", "ac1", "fil"], "iso": ["dcp", "fil", "ac2"]}[side]
            vos = [l.split()[0] for l in d.x if l.startswith("Vos")]
            for a in tolerance(side, 200, 11, d):
                ctl += [f"alter {n} = {v:.6g}" for n, v in a.items() if n[0] == "R"]
                ctl += [f"alter {v} dc = {rnd.uniform(-1, 1) * (0.5e-3 if 'U1' == v[3:5] and v[5:6] in 'ab' or 'U7' in v or 'U2' in v and v[5:6].isdigit() else 3e-3):.4g}" for v in vos]
                ctl += [f"alter vref dc = {2.5 * (1 + rnd.uniform(-1, 1) * 0.002):.6g}"]
                for x in (0, 1):
                    ctl += [f"alter v_{s} dc = {(20 if s == 'dcp' else 0) + 200 * x}" for s in sig] + ["op"]
                    ctl += [f"let r{i} = v({o})\nprint r{i}" for i, o in enumerate(OUT[side])]
            o = c.run(f"offset_{side}", d.text("offset", {}, control="\n".join(ctl)))
            r = np.array([vals(o, f"r{i}") for i in range(3)]).reshape(3, 200, 2) * KIN / (ISO_GAIN if side == "iso" else 1)
            for ch in range(3):
                g = np.abs(r[ch, :, 1] - r[ch, :, 0]) / 200
                z0 = np.abs(r[ch, :, 0]) - (20 * g if ch == 0 else np.median(np.abs(r[ch, :, 0])))
                L.append(f"  {var:12s} {NAME[side][ch]:24s} zero {np.percentile(np.abs(z0), 95):5.2f} V (95 %), {np.abs(z0).max():5.2f} V (max)   "
                         f"gain {np.percentile(np.abs(g / np.median(g) - 1), 95) * 100:4.2f} % (95 %), {np.abs(g / np.median(g) - 1).max() * 100:4.2f} % (max)")
    return L


# signals beside the sense nodes: fundamental of a square wave of this swing at this frequency
def aggressor(net):
    n = net.upper()
    if "ADCLK" in n or "MDATA" in n or "U15-B5" in n:
        return 3.3, 5e6                      # bit streams: the part of their spectrum at 5 MHz and below is what passes
    if "DAB_PWM" in n or "TRANS3" in n or "TRANS4" in n:
        return 5.0, F2
    if "PWM" in n:
        return 5.0, F1
    if "ADASEL" in n:
        return 3.3, F1
    return None


def pickup():
    L = ["Pickup through the board's stray capacitances: amplitude of the reading's error in V", ""]
    for var in ("1M : 10k", "220k : 2.2k"):
        for side in ("pri", "iso"):
            d = deck(side, var)
            ag = [(net, node, *aggressor(net)) for net, node in d.aggr.items() if aggressor(net)]
            r = np.abs(ac(f"pickup_{side}", d, [{node: 2 / np.pi * sw} for _, node, sw, f in ag] + [{"dcp": 5}], [F1, F2, 5e6])[0])
            tot = np.zeros(3)
            rows = []
            for i, (net, node, sw, f) in enumerate(ag):
                e = r[i, [F1, F2, 5e6].index(f)]
                tot += e
                rows.append((e.max(), net, e))
            rows.sort(reverse=True)
            L.append(f"  {var}, {side}: all logic signals added " + ", ".join(f"{NAME[side][k]} {tot[k]:.3f}" for k in range(3))
                     + "; worst " + ", ".join(f"{n} {e:.3f}" for e, n, _ in rows[:3]))
            L.append(f"  {'':{len(var)}s}  {'':3s}  10 Vpp ripple of the DC link at 150 kHz: " + ", ".join(f"{NAME[side][k]} {r[-1, 1, k]:.3f}" for k in range(3)))
    return L


def tran_job(a):
    side, var, sc = a
    d = deck(side, var, scale=sc)
    T1, T2 = 1 / F1, 1 / F2
    sw = f"pulse(0 400 1u 10n 10n {0.4 * T1:.4g} {T1:.4g})"
    s = {"dcp": f"sin(400 5 {F2:g})", "fil": sw, "lem": sw, "ac1": "0", "ac2": "0"}
    if side == "iso":                        # leg B at half duty: the choke's side of the filter follows leg A
        s["ac1"] = s["ac2"] = sw
    for net, node in d.aggr.items():
        g = aggressor(net)
        if g and g[1] in (F1, F2):
            T = 1 / g[1]
            s[node] = f"pulse(0 {g[0]} {1e-6 + 0.07 * T:.4g} 5n 5n {0.45 * T:.4g} {T:.4g})"
        elif g:
            s[node] = f"pulse(0 {g[0]} 0 2n 2n 48n 100n)"
    nm = f"tran_{side}_{list(VARIANTS).index(var)}_{sc}"
    n1 = {"pri": "nu1bmp nr5mpad1 nc98mpad1", "iso": "nu7amp nr61mpad1 nc104mpad1"}[side].split()
    c.run(nm, d.text("everything switching", s, control="save " + " ".join(f"v({x})" for x in OUT[side] + tuple(n1))
                     + f"\ntran 10n 1.2m 1.0m 20n\nwrdata out.txt " + " ".join(f"v({x})" for x in OUT[side] + tuple(n1))))
    w = np.loadtxt(os.path.join(c.BUILD, nm, "out.txt"))
    return w[:, 0], w[:, 1::2]


def tran():
    L = ["Everything switching at once: the measured nodes jump 0-400 V together at 40 kHz (10 ns edges, 40 % duty), DC link",
         "ripple 10 Vpp at 150 kHz, every gate, clock and data signal. The true difference voltages are 0.", ""]
    jobs = [(s, v, 1) for v in ("1M : 10k", "1M : 10k, 1.8 V ref", "220k : 2.2k") for s in ("pri", "iso")] + [("pri", "1M : 10k", 2)]
    with ProcessPoolExecutor(4) as ex:
        res = dict(zip(jobs, ex.map(tran_job, jobs)))
    z = {}
    for v in VARIANTS:
        for s in ("pri", "iso"):
            z[v, s] = op(f"tranz_{s}", deck(s, v), [dict(dcp=400)])[0]
    sel = {}
    for (side, var, sc), (t, y) in res.items():
        k = KIN / (ISO_GAIN if side == "iso" else 1)
        e = (y[:, :3] - z[var, side]) * k
        sel[f"{side}|{var}|{sc}"] = np.column_stack([t, e])
        L.append(f"  {side} {var:20s} strays x{sc}: " + "; ".join(
            f"{NAME[side][ch]} mean {np.trapezoid(e[:, ch], t) / (t[-1] - t[0]):+6.2f} V, ripple {np.ptp(e[:, ch]):5.2f} Vpp" for ch in range(3)))
    np.savez(os.path.join(c.BUILD, "tran.npz"), **sel)
    return L


def mux():
    L = ["Multiplexer U11: charge carried from one position to the next (23 pF common terminal, 6 pF U12, strays from the board).",
         "All eight positions in turn; Y4, Y6, Y7 and Y2 open, Y5 grounded. ADA1 = 400 V, ADA2 = ADA3 = 0 V true.", ""]
    val, pins, _ = c.netlist()
    pos = {"Y0": "nada2", "Y1": "nada1", "Y2": None, "Y3": "nada3", "Y4": None, "Y5": "0", "Y6": None, "Y7": None}
    for label, step, only, change in (("2.1 us a position (FPGA default)", 2.1e-6, None, {}), ("1.17 us a position (as measured 2026-12-08)", 1.17e-6, None, {}),
                                      ("2.1 us, only Y0, Y1, Y3 scanned", 2.1e-6, ("Y0", "Y1", "Y3"), {}),
                                      ("2.1 us, 820R + 47 nF (ADA1 100 nF) after the op-amps", 2.1e-6, None, {"R18": 820, "R9": 820, "R39": 820, "C88": 47e-9, "C89": 47e-9, "C42": 100e-9}),
                                      ("the same at 1.17 us", 1.17e-6, None, {"R18": 820, "R9": 820, "R39": 820, "C88": 47e-9, "C89": 47e-9, "C42": 100e-9})):
        d = deck("pri", scale=0)
        d.parts.update(change)
        seq = [p for p in pos if only is None or p in only]
        T = step * len(seq)
        x = ["Cmux mx 0 30p", "Rmux mx 0 1g", ".model sw1 sw(vt=0.5 vh=0.1 ron=60 roff=1g)"]
        for i, p in enumerate(seq):
            n = pos[p] or f"open_{p}"
            if pos[p] is None:
                x += [f"C{n} {n} 0 5p", f"R{n} {n} 0 1g"]
            x += [f"S{p} {n} mx c{p} 0 sw1", f"Vc{p} c{p} 0 pulse(0 1 {i * step:.5g} 2n 2n {step - 8e-9:.5g} {T:.5g})"]
        ctl = ["save v(mx) v(nada1) v(nada2) v(nada3)", "tran 20n 1.5m 0 20n"]
        t0 = 1.5e-3 // T * T - T
        for i, p in enumerate(seq):
            if pos[p] and pos[p] != "0":
                ctl.append(f"meas tran m_{pos[p]} find v(mx) at={t0 + (i + 1) * step - 0.05e-6:.7g}")
        o = c.run("mux", d.text("mux", {"dcp": "400"}, "\n".join(x), "\n".join(ctl)))
        z = op("muxz", deck("pri", scale=0), [dict(dcp=400)])[0]
        e = [(float(re.search(rf"m_{n}\s*=\s*([-\deE.+]+)", o).group(1)) - z[i]) * KIN for i, n in enumerate(OUT["pri"])]
        L.append(f"  {label:55s} " + "  ".join(f"{n.split()[0]} {x:+6.2f} V" for n, x in zip(NAME["pri"], e)))
    return L


def current():
    L = ["Current channels: 2 mOhm shunt (inductance assumed), 2 x 12.4R + 100 nF, AMC1306M05 (linear +-50 mV = +-25 A, clips at +-64 mV = +-32 A)", ""]

    def job(label, ish, lsh, tstop, tr, rin=True):
        t = f"""* current channel
Is 0 a {ish}
Rs a b 2m
Ls b 0 {lsh:g}
Rk a 0 1meg
R57 a p 12.4
R58 0 n 12.4
C91 p n 100n
C53 p 0 220p
C52 n 0 220p
Rinp p 0 4.75k
Rinn n 0 4.75k
Rind p n 4.9k
Ibp p 0 -36u
Ibn n 0 -36u
Rl c 0 1k
.option method=gear
.control
save v(p) v(n)
tran 2n {tstop:g} 0 4n
let d = v(p) - v(n)
wrdata out.txt d
quit
.endc
.end
"""
        c.run("cur_" + label, t)
        w = np.loadtxt(os.path.join(c.BUILD, "cur_" + label, "out.txt"))
        return w[:, 0], w[:, 1] / 2e-3
    for lsh in (0.5e-9, 2e-9, 5e-9, 10e-9):
        t, i = job("step", "pwl(0 0 1u 0 1.05u 20)", lsh, 20e-6, 0)
        over = (i.max() / i[-1] - 1) * 100
        late = np.interp(0.9 * i[-1], i[:np.argmax(i >= 0.9 * i[-1]) + 1], t[:np.argmax(i >= 0.9 * i[-1]) + 1]) - 1.05e-6
        # DAB: trapezoid of +-31.5 A peak, reversal at 63 A/us (6.3 uH, 200 + 200 V), 150 kHz
        T, tr = 1 / F2, 63 / 63e6
        t2, i2 = job("dab", f"pulse(-31.5 31.5 0 {tr:.4g} {tr:.4g} {T / 2 - tr:.6g} {T:.6g})", lsh, 12 * T, 0)
        m = t2 > 10 * T
        real = np.interp(t2[m] % T, [0, tr, T / 2, T / 2 + tr, T], [-31.5, 31.5, 31.5, -31.5, -31.5])
        clip = np.trapezoid((np.abs(i2[m]) > 32).astype(float), t2[m]) / (2 * T) * 100
        # edge spike: 3 A for 10 ns through the shunt on top of 0 A
        t3, i3 = job("spike", "pulse(0 3 1u 3n 3n 10n 1)", lsh, 6e-6, 0)
        L.append(f"  L {lsh * 1e9:4.1f} nH: 20 A step overshoot {over:4.0f} %, 90 % after {late * 1e6:4.1f} us; DAB +-31.5 A at 150 kHz reads up to {np.abs(i2[m]).max():5.1f} A, "
                 f"clipped {clip:3.0f} % of the time, largest error {np.abs(i2[m] - real).max():4.1f} A; 3 A / 10 ns edge spike reads {np.abs(i3).max():4.2f} A")
    t, i = job("zero", "0", 2e-9, 5e-6, 0)
    L.append(f"  bias current of the modulator's inputs through 12.4R, balanced: offset {i[-1] * 1e3:.2f} mA; with 1 % unequal resistors {36e-6 * 0.124 * 2 / 2e-3 * 1e3:.1f} mA")
    return L


def first_board():
    L = ["The first board (Proteus layout, 220k : 2.2k, no capacitors at the op-amps) against the measurement of 2026-12-08",
         "(vac_in's readings moved +-19 V over the DAB's 150 kHz period, vfilt_in's +-2.4 V, vdc_in's +-0.5 V)", ""]
    d = deck("pri", "220k : 2.2k", strays="strays_first_board.csv")
    for r in ("C95", "C96", "C97", "C98", "C99", "C100", "C109"):
        d.parts[r] = 1e-18
    new = deck("pri", "1M : 10k")
    for lab, r18, c88 in (("100R + 1 nF after the op-amps", 100.0, 1e-9), ("8.2k + 1 nF after the op-amps", 8200.0, 1e-9)):
        d.parts.update(R18=r18, R9=r18, C88=c88, C89=c88, C42=1e-9)
        for what, src in (("DC link ripple 1 V amplitude", {"dcp": 1}), ("mains nodes 1 V common mode", {"ac1": 1, "ac2": 1}), ("filter nodes 1 V common mode", {"lem": 1, "fil": 1}),
                          ("all four 1 V common mode", {"ac1": 1, "ac2": 1, "lem": 1, "fil": 1}), ("mains nodes 1 V difference", {"ac2": 1})):
            a, b = (np.abs(ac("first", x, [src], [F2])[0, 0, 0]) for x in (d, new))
            L.append(f"  {lab:32s} {what:30s} error V: " + "  ".join(f"{NAME['pri'][k].split()[0]} {a[k]:6.3f}" for k in range(3))
                     + "   | new board " + "  ".join(f"{NAME['pri'][k].split()[0]} {b[k]:6.4f}" for k in range(3)))
    return L


def models():
    L = ["Op-amp models of opamps.lib against TI's (one difference amplifier, gain 1 : 300, 300 V step in)", ""]
    if not os.path.exists(os.path.join(c.HERE, "models", "OPAx350.LIB")):
        return L + ["  skipped: run fetch_models.sh first"]
    for lab, inc, sub in (("TI OPAx350", "models/OPAx350.LIB", "OPAx350"), ("ours opa2350", "opamps.lib", "opa2350"),
                          ("TI TLV316", "models/TLV316.LIB", "TLV316"), ("ours tlv316", "opamps.lib", "tlv316")):
        o = c.run("models", f"""* one difference amplifier
.include {c.HERE}/{inc}
Vdd vdd 0 3.3
Vr ref 0 1.65
Vi in 0 dc 0 ac 1 pulse(0 300 20u 10n 10n 200u 1m)
Ra in p 1meg
Rb ref p 3.3333k
Rc 0 n 1meg
Rd n o 3.3333k
X1 p n vdd 0 o {sub}
Rl o 0 10k
.control
""" + "".join(f"ac lin 1 {f} {f}\nlet g = vm(o)*300\nprint g\n" for f in ("100k", "1meg")) + """tran 20n 60u
meas tran t10 when v(o)=1.75 rise=1
meas tran t90 when v(o)=2.55 rise=1
quit
.endc
.end
""")
        g = vals(o, "g")
        t = [float(re.search(rf"^t{x}\s*=\s*([\deE.+-]+)", o, re.M).group(1)) * 1e6 - 20 for x in ("10", "90")]
        L.append(f"  {lab:14s} gain at 100 kHz {g[0]:.4f}, 1 MHz {g[1]:.4f}; step 10 % at {t[0]:.3f} us, 90 % at {t[1]:.3f} us")
    return L


ALL = [gain, freq, cm, offset, pickup, tran, mux, current, first_board, models]


def timed(f):
    t = time.time()
    try:
        return f.__name__, f(), time.time() - t
    except Exception as e:                                       # noqa: BLE001  shown and counted below
        return f.__name__, [f"FAILED: {type(e).__name__}: {e}"], time.time() - t


if __name__ == "__main__":
    c.netlist()
    pick = [f for f in ALL if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]]
    from concurrent.futures import ThreadPoolExecutor
    bad = 0
    text = []
    with ThreadPoolExecutor(4) as ex:
        for name, lines, dt in ex.map(timed, pick):
            bad += lines[0].startswith("FAILED")
            text += [f"== {name}", *lines, ""]
            print(f"{name}: {dt:.1f} s", file=sys.stderr)
    print("\n".join(text))
    if len(pick) == len(ALL) and not bad:
        open(os.path.join(c.HERE, "results.txt"), "w").write("Generated by sim/measurement/run.py. What it means: README.md\n\n" + "\n".join(text))
    sys.exit(bool(bad))
