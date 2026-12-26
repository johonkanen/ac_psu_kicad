#!/usr/bin/env python3
"""Stray capacitances of the measurement circuits' high-impedance nodes, from the board's copper.

  python3 sim/measurement/strays.py GEOMETRY.json OUT.csv [--stack v3]

Each node's traces and pads are cut every 0.5 mm; in every cut (4 mm to either side, all layers) a 2D field solution
gives the capacitance per length to every other net, and the cuts add up. Method: charged strips of zero thickness in
a uniform dielectric (er 4.3), total charge zero. Not in it: vias, the air above the outer layers (outer traces come
out up to about 40 % high), trace thickness, everything off the board (cards, wires, chokes). Take the figures as
right within a factor of two; the simulations run them at half and double as well.
"""
import csv
import json
import math
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

EPS = 8.854e-15 * 4.3                       # F/mm
HALF, STEP = 4.0, 0.5
Z = {"v6": [0.0, 0.1346, 0.6998, 0.8238, 1.389, 1.5036],            # layer heights, JLC06161H-3313
     "v3": [0.0, 0.35, 1.9, 2.267]}                                  # first board: 2.267 mm, 4 layers, inner heights assumed
VICTIM = re.compile(r"^Net-\((U1A|U1B|U14|U2|U7A|U7B)-[+-]\)|^Net-\((U1A|U1B|U14|U2|U7A|U7B)--\)|^Net-\(U11-X\)"
                    r"|^Net-\(R(\d+)-Pad\d\)$")
CHAIN = {2, 3, 4, 5, 6, 11, 12, 13, 14, 15, 16, 27, 28, 35, 36, 41, 42, 60, 61, 62, 63, 65, 66, 67, 68, 69, 70, 71,
         80, 81, 82, 83, 84, 85, 95, 256}


def is_victim(net):
    m = VICTIM.match(net)
    return bool(m) and (m.group(3) is None or int(m.group(3)) in CHAIN)


def strips(a, b, x0):
    """Panels of the strip a..b, fine near x0."""
    out, x = [], a
    while x < b - 1e-6:
        w = min(0.5, max(0.03, 0.25 * abs(x - x0)))
        if x < x0 < x + w * 4:
            w = 0.03
        e = b if b - x < 1.4 * w else x + w
        out.append((x, e))
        x = e
    return out


def solve(cut, z, x0=0.0):
    """cut: [(layer, net, a, b)]; the victim is net None. Returns {net: C per mm}."""
    P, own = [], []
    for lay, net, a, b in cut:
        for s, e in strips(a, b, x0):
            P.append((s, e, z[lay]))
            own.append(net)
    P = np.array(P)
    a, b, h = P[:, 0], P[:, 1], P[:, 2]
    xc = (a + b) / 2

    def F(u, d):                                     # integral of ln(sqrt(u^2 + d^2))
        r2 = u * u + d * d
        return 0.5 * u * np.log(np.maximum(r2, 1e-30)) - u + d * np.arctan2(u, np.where(d == 0, 1e-12, d))
    d = np.abs(h[:, None] - h[None, :])
    A = -(F(b[None, :] - xc[:, None], d) - F(a[None, :] - xc[:, None], d)) / (2 * math.pi * EPS) / (b - a)[None, :]
    n = len(P)
    M = np.ones((n + 1, n + 1))
    M[:n, :n], M[n, n] = A * 1e-12, 0.0
    v = np.array([1.0 if o is None else 0.0 for o in own] + [0.0])
    q = np.linalg.solve(M, v)[:n] * 1e-12
    out = defaultdict(float)
    for o, c in zip(own, q):
        if o is not None:
            out[o] -= c
    return out


G = {}


def load(path, stack):
    g = json.load(open(path))
    polys = []
    for net, lay, x1, y1, x2, y2, w in g["tracks"]:
        polys.append((net, lay, LineString([(x1, y1), (x2, y2)]).buffer(w / 2, 4)))
    for net, lay, ref, num, p in g["pads"]:
        if len(p) > 2:
            polys.append((net, lay, Polygon(p).buffer(0)))
    for net, lay, p, holes in g["zones"]:
        if len(p) > 2:
            polys.append((net, lay, Polygon(p, [h for h in holes if len(h) > 2]).buffer(0)))
    G.update(g=g, polys=polys, tree=STRtree([p[2] for p in polys]), z=Z[stack])


def victim(net):
    g, polys, tree, z = G["g"], G["polys"], G["tree"], G["z"]
    ownpads = [(p[1], Polygon(p[4])) for p in g["pads"] if p[0] == net and len(p[4]) > 2]
    segs = [(l, x1, y1, x2, y2, False) for n, l, x1, y1, x2, y2, w in g["tracks"] if n == net]
    for lay, p in ownpads:
        r = p.minimum_rotated_rectangle.exterior.coords
        e = sorted([(math.dist(r[i], r[i + 1]), i) for i in range(2)], reverse=True)[0][1]
        m = [((r[(e + 3 + k) % 4][0] + r[(e + k) % 4][0]) / 2, (r[(e + 3 + k) % 4][1] + r[(e + k) % 4][1]) / 2) for k in (0, 2)]
        segs.append((lay, *m[0], *m[1], True))
    tot, length = defaultdict(float), 0.0
    for lay, x1, y1, x2, y2, pad in segs:
        L = math.hypot(x2 - x1, y2 - y1)
        if L < 0.02:
            continue
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        n = max(1, round(L / STEP))
        for k in range(n):
            t = (k + 0.5) * L / n
            cx, cy = x1 + ux * t, y1 + uy * t
            if not pad and any(l == lay and p.contains(Point(cx, cy)) for l, p in ownpads):
                continue
            line = LineString([(cx - uy * -HALF, cy + ux * -HALF), (cx - uy * HALF, cy + ux * HALF)])
            iv = defaultdict(list)
            for i in tree.query(line):
                pn, pl, poly = polys[i]
                c = line.intersection(poly)
                for part in getattr(c, "geoms", [c]):
                    if part.geom_type == "LineString" and part.length > 0.01:
                        s = [line.project(Point(q)) - HALF for q in (part.coords[0], part.coords[-1])]
                        iv[pl, None if pn == net else pn].append((min(s), max(s)))
            cut = []
            for (pl, pn), lst in iv.items():             # join overlapping pieces of one net
                lst.sort()
                cur = list(lst[0])
                for s, e in lst[1:]:
                    if s <= cur[1] + 0.005:
                        cur[1] = max(cur[1], e)
                    else:
                        cut.append((pl, pn, *cur)); cur = [s, e]
                cut.append((pl, pn, *cur))
            if not any(c[1] is None for c in cut) or all(c[1] is None for c in cut):
                continue
            length += L / n
            for o, c in solve(cut, z).items():
                tot[o] += c * L / n
    return net, length, dict(tot)


def main():
    stack = sys.argv[sys.argv.index("--stack") + 1] if "--stack" in sys.argv else "v6"
    load(sys.argv[1], stack)
    nets = sorted({t[0] for t in G["g"]["tracks"]} | {p[0] for p in G["g"]["pads"]})
    vic = [n for n in nets if is_victim(n)]
    with ProcessPoolExecutor(6) as ex, open(sys.argv[2], "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["node", "other_net", "fF"])
        for net, length, c in ex.map(victim, vic):
            tot = sum(c.values())
            for o, v in sorted(c.items(), key=lambda kv: -kv[1]):
                if v > 0.5e-15:
                    w.writerow([net, o, round(v * 1e15, 1)])
            print(f"{net:20s} {length:6.1f} mm  {tot * 1e12:6.2f} pF")


if __name__ == "__main__":
    main()
