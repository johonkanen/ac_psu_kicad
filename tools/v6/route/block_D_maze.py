"""Multi-layer grid router of block D (kipy; used by block_D_make.py): A* over the copper layers of a box, with
through vias, on the cell rasters of geo.Grid (so every rule of geo.Ctx holds: 2.5 mm high-voltage rule, domain gaps,
other nets' pours, keep-outs). The path is straightened at 45-degree multiples and every piece is checked again by
geo.Ctx before it is drawn (Maze.draw); a via cell needs a free disc of the via's diameter on all six layers.

  m = Maze(cx, net, box, layers, w, step=0.1, via_cost=2.0, layer_cost={layer: factor})
  path = m.route(a, b, la=None, lb=None)         a / b: (x, y); la / lb: allowed start / end layers (None: any)
  objs = m.draw(path)                             adds tracks / vias (locked) through cx, or raises Blocked
"""
import heapq
import math
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo  # noqa: E402
from geo import F, T  # noqa: E402


class Blocked(Exception):
    pass


def octo(p, q):
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) % 45.0
    return min(ang, 45.0 - ang) < 0.5


def simplify(pts):
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) < 1e-6:
            continue
        if len(out) >= 2:
            (ax, ay), (bx, by) = out[-2], out[-1]
            if abs((bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)) < 1e-6:
                out[-1] = p
                continue
        out.append(p)
    return out


class Maze:
    def __init__(self, cx, net, box, layers, w, step=0.1, via_cost=2.0, layer_cost=None, walls=None, vwalls=(),
                 no_via=False):
        self.cx, self.net, self.box, self.layers, self.w, self.step = cx, net, box, list(layers), w, step
        self.via_cost, self.no_via = via_cost, no_via
        self.layer_cost = layer_cost or {}
        self.grids = {}
        for l in self.layers:
            g = geo.Grid(cx, l, box, w, net, step=step)
            for r in (walls or {}).get(l, ()):
                if isinstance(r[0], (list, tuple)):
                    g.block_poly(r[0], r[1])
                else:
                    g.wall(*r)
            self.grids[l] = g
        g0 = self.grids[self.layers[0]]
        self.nx, self.ny, self.x0, self.y0 = g0.nx, g0.ny, g0.x0, g0.y0
        self.vblk = bytearray(self.nx * self.ny) if not no_via else bytearray(b"\x01" * (self.nx * self.ny))
        if not no_via:
            self._vias(vwalls)

    def _vias(self, vwalls):
        """a via cell: a disc of the via diameter is free on every copper layer (other nets, the rules), no via
        keep-out, and no pad / via of the net itself within the rule (no via in a pad)"""
        cx, net = self.cx, self.net
        keep = cx.pierce
        cx.pierce = set(keep) | set(cx.via_pierce)        # planes a via may perforate (the refill makes the antipad)
        try:
            self._vias2(vwalls)
        finally:
            cx.pierce = keep

    def _vias2(self, vwalls):
        cx, net = self.cx, self.net
        for l in cx.layers:
            g = geo.Grid(cx, l, self.box, geo.VIA, net, step=self.step)
            for k in range(len(g.blk)):
                if g.blk[k]:
                    self.vblk[k] = 1
            # via keep-outs
            box = pcbnew.BOX2I(geo.P(self.x0, self.y0 + self.ny * self.step),
                               pcbnew.VECTOR2L(F(self.nx * self.step), F(self.ny * self.step)))
            for o, kb, notr, novia in cx.keep[l]:
                if not novia or not box.Intersects(kb):
                    continue
                rr = geo.VIA / 2 + 0.05
                self._raster(kb, rr, lambda x, y, o=o, rr=rr: o.Contains(geo.P(x, y)) or o.Collide(geo.P(x, y), F(rr)))
            # the net's own pads and vias
            for o in cx.items[l]:
                if o[0] == net and o[3] in ("pad", "via"):
                    rr = geo.VIA / 2 + geo.CLR + 0.02
                    self._raster(o[2], rr, lambda x, y, s=o[1], rr=rr: s.Collide(geo.P(x, y), F(rr)))
        for r in vwalls:
            ia, ja = self.ij(r[0], r[1])
            ib, jb = self.ij(r[2], r[3])
            for j in range(max(0, ja), min(self.ny, jb + 1)):
                for i in range(max(0, ia), min(self.nx, ib + 1)):
                    self.vblk[j * self.nx + i] = 1

    def _raster(self, bb, rr, hit):
        xa, xb = T(bb.GetLeft()) - rr, T(bb.GetRight()) + rr
        ya, yb = -T(bb.GetBottom()) - rr, -T(bb.GetTop()) + rr
        ia, ja = self.ij(xa, ya)
        ib, jb = self.ij(xb, yb)
        for j in range(max(0, ja), min(self.ny, jb + 1)):
            for i in range(max(0, ia), min(self.nx, ib + 1)):
                k = j * self.nx + i
                if not self.vblk[k] and hit(*self.xy(i, j)):
                    self.vblk[k] = 1

    def ij(self, x, y):
        return int(round((x - self.x0) / self.step)), int(round((y - self.y0) / self.step))

    def xy(self, i, j):
        return self.x0 + i * self.step, self.y0 + j * self.step

    def block_poly(self, pts, r, layers=None):
        for l in (layers or self.layers):
            self.grids[l].block_poly(pts, r)

    def route(self, a, c, la=None, lb=None, turn=0.3, maxn=6000000, tha=False, thc=False):
        """tha / thc: the end is a through-hole pad (layer change there without a via)"""
        self.tha, self.thc, self.a, self.c = tha, thc, a, c
        nx, ny, L = self.nx, self.ny, len(self.layers)
        N = nx * ny
        blk = [bytearray(self.grids[l].blk) for l in self.layers]
        ia, ja = self.ij(*a)
        ic, jc = self.ij(*c)
        if not (0 <= ia < nx and 0 <= ja < ny and 0 <= ic < nx and 0 <= jc < ny):
            raise Blocked(f"end outside the box: {a} {c}")
        sa = [k for k, l in enumerate(self.layers) if la is None or l in la]
        sc = {k for k, l in enumerate(self.layers) if lb is None or l in lb}
        for k in range(L):
            for (i, j) in ((ia, ja), (ic, jc)):
                # clear a small disc at the ends (they sit on pads / track ends of the net)
                for dj in (-1, 0, 1):
                    for di in (-1, 0, 1):
                        if 0 <= i + di < nx and 0 <= j + dj < ny and (di == 0 and dj == 0):
                            blk[k][(j + dj) * nx + i + di] = 0
        lc = [self.layer_cost.get(l, 1.0) for l in self.layers]
        goal = jc * nx + ic
        moves = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.4142), (1, -1, 1.4142),
                 (-1, 1, 1.4142), (-1, -1, 1.4142)]
        vc = self.via_cost / self.step
        start = ja * nx + ia
        best = {}
        came = {}
        heap = []
        for k in sa:
            s = (k * N + start, -1)
            best[s] = 0.0
            heapq.heappush(heap, (0.0, 0.0, k * N + start, -1))
        end = None
        n = 0
        while heap:
            f, g, node, d = heapq.heappop(heap)
            n += 1
            if n > maxn:
                break
            k, cell = divmod(node, N)
            if cell == goal and k in sc:
                end = (node, d)
                break
            if best.get((node, d), 1e18) < g:
                continue
            i, j = cell % nx, cell // nx
            bk = blk[k]
            for dd, (di, dj, cst) in enumerate(moves):
                i2, j2 = i + di, j + dj
                if not (0 <= i2 < nx and 0 <= j2 < ny):
                    continue
                c2 = j2 * nx + i2
                if bk[c2] and c2 != goal:
                    continue
                if di and dj and (bk[j * nx + i2] or bk[j2 * nx + i]):
                    continue
                g2 = g + cst * lc[k] + (0.0 if dd == d or d < 0 else turn)
                st = (k * N + c2, dd)
                if g2 < best.get(st, 1e18):
                    best[st] = g2
                    came[st] = (node, d)
                    dx, dy = abs(i2 - ic), abs(j2 - jc)
                    heapq.heappush(heap, (g2 + max(dx, dy) + 0.4142 * min(dx, dy), g2, k * N + c2, dd))
            free_switch = (cell == start and self.tha) or (cell == goal and self.thc)
            if self.vblk[cell] and not free_switch:
                continue
            for k2 in range(L):
                if k2 == k or (blk[k2][cell] and not free_switch):
                    continue
                g2 = g + (0.0 if free_switch else vc)
                st = (k2 * N + cell, -1)
                if g2 < best.get(st, 1e18):
                    best[st] = g2
                    came[st] = (node, d)
                    dx, dy = abs(i - ic), abs(j - jc)
                    heapq.heappush(heap, (g2 + max(dx, dy) + 0.4142 * min(dx, dy), g2, k2 * N + cell, -1))
        if end is None:
            raise Blocked(f"{self.net}: no path from ({a[0]:.2f}, {a[1]:.2f}) to ({c[0]:.2f}, {c[1]:.2f}) [{n} states]")
        seq = []
        cur = end
        while True:
            seq.append(cur[0])
            if cur not in came:
                break
            cur = came[cur]
        seq.reverse()
        # split into layer runs
        runs = []
        for node in seq:
            k, cell = divmod(node, N)
            p = self.xy(cell % nx, cell // nx)
            if runs and runs[-1][0] == k:
                runs[-1][1].append(p)
            else:
                runs.append([k, [p]])
        out = []
        for idx, (k, pts) in enumerate(runs):
            if idx == 0:
                pts[0] = a
            if idx == len(runs) - 1:
                pts[-1] = c
            out.append((self.layers[k], simplify(pts)))
        return out

    def straighten(self, layer, pts):
        cx, net, w = self.cx, self.net, self.w
        out, i = [pts[0]], 0
        while i < len(pts) - 1:
            for j in range(len(pts) - 1, i, -1):
                if j == i + 1 or (octo(pts[i], pts[j]) and cx.poly(net, layer, [pts[i], pts[j]], w, dry=True) is None):
                    out.append(pts[j])
                    i = j
                    break
        return [(round(x, 3), round(y, 3)) for x, y in simplify(out)]

    def draw(self, path, dry=False):
        """path from route(): checks every piece with geo.Ctx and draws it (all or nothing)"""
        cx, net, w = self.cx, self.net, self.w
        runs = [(l, self.straighten(l, pts)) for l, pts in path]
        # the joints between runs are vias at the shared point
        objs = []
        for idx in range(len(runs) - 1):
            p = runs[idx][1][-1]
            q = runs[idx + 1][1][0]
            if math.dist(p, q) > 1e-6:
                raise Blocked(f"{net}: run joint mismatch {p} {q}")
            if (self.tha and math.dist(p, self.a) < 1e-6) or (self.thc and math.dist(p, self.c) < 1e-6):
                continue
            why = []
            v = cx.via_ok(net, *p, why=why)
            if v is None:
                raise Blocked(f"{net}: via at ({p[0]:.2f}, {p[1]:.2f}) refused: {why}")
            objs.append(v)
        segs = []
        for l, pts in runs:
            if len(pts) < 2:
                continue
            err = cx.poly(net, l, pts, w, dry=True)
            if err:
                raise Blocked(f"{net}: {err} on {cx.b.GetLayerName(l)}")
            segs += [cx.mktrack(net, l, a, c, w) for a, c in zip(pts, pts[1:]) if math.dist(a, c) > 1e-4]
        if not dry:
            cx.commit(*objs)
            cx.commit(*segs)
        self.runs = runs
        return objs + segs
