#!/usr/bin/env python3
"""DC copper loss and self-heating of the high-current paths of a board.

  python3 tools/review/copper_loss.py CASES.json [case name ...]   one process, the named cases (or all)
  tools/review/run_cases.sh CASES.json                             all cases, several processes, then --merge

Input: the geometry from copper_export.py and a case file (nets, terminals, test current, stack).
Method, per case (one net, current from the source terminals to the sink terminals):
  1. The net's copper (filled zones with their thermal spokes, tracks, pads) is rasterised per
     layer on a square grid; a cell's sheet conductance is sigma * t * coverage.
  2. Layers are joined by via barrels (plating thickness from the case file) and shorted at
     soldered through-hole pads. A terminal's pads are one equipotential (the lug or pin).
  3. The resistor network is solved for the test current: voltage drop, loss, current density.
  4. The loss map heats a whole-board thermal sheet: lateral conduction in all copper of all
     nets plus the laminate, heat leaving both faces with one film coefficient. No part, wire
     or heatsink takes heat away and no part adds any, so the result is the copper's own
     temperature rise in still air.
Coordinates are KiCad file coordinates in mm (y down).
"""
import json
import math
import os
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.csgraph as csgraph
import scipy.sparse.linalg as spla
from PIL import Image, ImageDraw

K_CU = 385.0  # W/(m K)


def raster(polys, x0, y0, nx, ny, h, ss):
    """Coverage (0..1) of cells of pitch h from polygons [[outer, hole, ...], ...]."""
    big = np.zeros((ny * ss, nx * ss), dtype=np.uint8)
    s = ss / h
    for rings in polys:
        o = np.asarray(rings[0], dtype=float)
        px, py = (o[:, 0] - x0) * s, (o[:, 1] - y0) * s
        ax, ay = int(max(0, math.floor(px.min()))), int(max(0, math.floor(py.min())))
        bx, by = int(min(nx * ss, math.ceil(px.max()) + 1)), int(min(ny * ss, math.ceil(py.max()) + 1))
        if bx <= ax or by <= ay:
            continue
        im = Image.new("L", (bx - ax, by - ay), 0)
        d = ImageDraw.Draw(im)
        d.polygon(list(zip(px - ax - 0.5, py - ay - 0.5)), fill=1)
        for hole in rings[1:]:
            q = np.asarray(hole, dtype=float)
            d.polygon(list(zip((q[:, 0] - x0) * s - ax - 0.5, (q[:, 1] - y0) * s - ay - 0.5)), fill=0)
        big[ay:by, ax:bx] |= np.asarray(im, dtype=np.uint8)
    return big.reshape(ny, ss, nx, ss).mean(axis=(1, 3))


class Board:
    def __init__(self, cfg):
        self.cfg = cfg
        self.geo = json.load(open(cfg["geometry"]))
        self.layers = self.geo["layers"]
        self.t = {l: cfg["copper_mm"][l] for l in self.layers}
        z, self.z = 0.0, {}
        for i, l in enumerate(self.layers):
            self.z[l] = z + self.t[l] / 2
            z += self.t[l] + (cfg["dielectric_mm"][i] if i < len(self.layers) - 1 else 0)
        self.thickness = z
        self.rho = cfg["rho_ohm_m"]
        self.pads = {}
        for ref, num, net, x, y, drill, layers, outlines in self.geo["pads"]:
            self.pads.setdefault((ref, net), []).append(dict(num=num, x=x, y=y, drill=drill, layers=layers, outlines=outlines))

    def terminal_pads(self, net, specs):
        out = []
        for s in specs:
            ref, _, num = s.partition(".")
            ps = [p for p in self.pads.get((ref, net), []) if not num or p["num"] == num]
            if not ps:
                raise SystemExit(f"terminal {s} has no pad on net {net}")
            out += ps
        return out

    def nearest_ref(self, x, y):
        r = min(self.geo["refs"], key=lambda r: (r[1] - x) ** 2 + (r[2] - y) ** 2)
        return f"{r[0]} ({math.hypot(r[1] - x, r[2] - y):.0f} mm)"


def solve_case(B, case, h, ss=2):
    net, I = case["net"], case.get("current", B.cfg["current"])
    polys = {l: B.geo["polys"][l].get(net, []) for l in B.layers}
    pts = np.concatenate([np.asarray(r[0]) for l in B.layers for r in polys[l]])
    x0, y0 = pts.min(axis=0) - 2 * h
    x1, y1 = pts.max(axis=0) + 2 * h
    nx, ny = int(math.ceil((x1 - x0) / h)), int(math.ceil((y1 - y0) / h))
    cov = {l: raster(polys[l], x0, y0, nx, ny, h, ss) for l in B.layers}
    nl, n_layer = len(B.layers), nx * ny
    N = nl * n_layer
    present = np.concatenate([(cov[l] >= 0.25).ravel() for l in B.layers])

    def cells_in(outline, li):
        m = raster([[outline]], x0, y0, nx, ny, h, 1) >= 0.5
        return np.flatnonzero(m.ravel() & present[li * n_layer:(li + 1) * n_layer]) + li * n_layer

    def disc(x, y, r, li):
        cx, cy = (x - x0) / h - 0.5, (y - y0) / h - 0.5
        k = int(math.ceil(r / h)) + 1
        out = []
        for j in range(max(0, int(cy) - k), min(ny, int(cy) + k + 2)):
            for i in range(max(0, int(cx) - k), min(nx, int(cx) + k + 2)):
                if (i - cx) ** 2 + (j - cy) ** 2 <= (r / h) ** 2 + 0.3 and present[li * n_layer + j * nx + i]:
                    out.append(li * n_layer + j * nx + i)
        return out

    # cells merged into one node: terminals, soldered through-hole pads, via discs
    mi, mj = [], []

    def merge(cells):
        cells = list(cells)
        mi.extend([cells[0]] * (len(cells) - 1))
        mj.extend(cells[1:])
        return cells[0] if cells else None

    term_node = {}
    for key in ("src", "snk"):
        cells = []
        for p in B.terminal_pads(net, case[key]):
            for l, o in zip(p["layers"], p["outlines"]):
                cells += list(cells_in(o, B.layers.index(l)))
        if not cells:
            raise SystemExit(f"{case['name']}: no copper at terminal {case[key]}")
        term_node[key] = merge(cells)
    for (ref, pnet), ps in B.pads.items():
        if pnet != net:
            continue
        for p in ps:
            if p["drill"] > 0:
                cells = [c for l in p["layers"] for c in disc(p["x"], p["y"], p["drill"] / 2, B.layers.index(l))]
                if len(cells) > 1:
                    merge(cells)
    gi, gj, gv = [], [], []
    tp = B.cfg["via_plating_mm"]
    n_via = 0
    for x, y, drill, top, bot, vnet in B.geo["vias"]:
        if vnet != net:
            continue
        prev = None
        for li in range(B.layers.index(top), B.layers.index(bot) + 1):
            cells = disc(x, y, drill / 2, li)
            if not cells:
                continue
            c = merge(cells)
            if prev is not None:
                L = abs(B.z[B.layers[li]] - B.z[B.layers[prev[1]]]) * 1e-3
                gi.append(prev[0]); gj.append(c)
                gv.append(math.pi * (drill + tp) * 1e-3 * tp * 1e-3 / (B.rho * L))
            prev = (c, li)
        n_via += 1

    for li, l in enumerate(B.layers):
        c = cov[l]
        gs = B.t[l] * 1e-3 / B.rho  # sheet conductance, S per square
        idx = np.arange(n_layer).reshape(ny, nx) + li * n_layer
        for a, b, ia, ib in ((c[:, :-1], c[:, 1:], idx[:, :-1], idx[:, 1:]), (c[:-1, :], c[1:, :], idx[:-1, :], idx[1:, :])):
            ok = (a >= 0.25) & (b >= 0.25)
            gi.append(ia[ok]); gj.append(ib[ok])
            gv.append(gs * 2 * a[ok] * b[ok] / (a[ok] + b[ok]))
    gi = np.concatenate([np.atleast_1d(np.asarray(v, dtype=np.int64)) for v in gi])
    gj = np.concatenate([np.atleast_1d(np.asarray(v, dtype=np.int64)) for v in gj])
    gv = np.concatenate([np.atleast_1d(np.asarray(v, dtype=float)) for v in gv])

    _, lab = csgraph.connected_components(sp.coo_matrix((np.ones(len(mi)), (mi, mj)), shape=(N, N)), directed=False)
    a, b = lab[gi], lab[gj]
    keep = a != b
    a, b, g = a[keep], b[keep], gv[keep]
    M = lab.max() + 1
    A = sp.coo_matrix((np.concatenate([g, g]), (np.concatenate([a, b]), np.concatenate([b, a]))), shape=(M, M)).tocsr()
    _, comp = csgraph.connected_components(A, directed=False)
    s, k = lab[term_node["src"]], lab[term_node["snk"]]
    if comp[s] != comp[k]:
        raise SystemExit(f"{case['name']}: source and sink are not joined by copper of net {net}")
    nodes = np.flatnonzero((comp == comp[k]) & (np.arange(M) != k))
    remap = -np.ones(M, dtype=np.int64)
    remap[nodes] = np.arange(len(nodes))
    Lap = (sp.diags(np.asarray(A.sum(axis=1)).ravel()) - A).tocsr()[nodes][:, nodes].tocsc()
    rhs = np.zeros(len(nodes))
    rhs[remap[s]] = I
    v = np.zeros(M)
    v[nodes] = spla.spsolve(Lap, rhs) if len(nodes) < 400000 else cg(Lap, rhs)
    v[comp != comp[k]] = np.nan

    # edge currents -> per-cell power and current density
    vi, vj = v[lab[gi]], v[lab[gj]]
    dv = np.nan_to_num(vi - vj)
    pe = gv * dv * dv
    pe[~keep] = 0
    pcell = np.bincount(gi, 0.5 * pe, N) + np.bincount(gj, 0.5 * pe, N)
    ie = np.abs(gv * dv)
    ie[~keep] = 0
    lateral = (gi // n_layer) == (gj // n_layer)
    horiz = lateral & (gj - gi == 1)
    vert = lateral & (gj - gi == nx)
    kx = (np.bincount(gi[horiz], ie[horiz], N) + np.bincount(gj[horiz], ie[horiz], N)) / 2
    ky = (np.bincount(gi[vert], ie[vert], N) + np.bincount(gj[vert], ie[vert], N)) / 2
    J = np.zeros(N)
    for li, l in enumerate(B.layers):
        sl = slice(li * n_layer, (li + 1) * n_layer)
        c = np.maximum(cov[l].ravel(), 0.25)
        J[sl] = np.hypot(kx[sl], ky[sl]) / (h * c * B.t[l])  # A / mm2
    V = v[s]
    return dict(name=case["name"], net=net, I=I, V=V, R=V / I, P=float(pe.sum()), P_via=float(pe[~lateral].sum()),
                x0=x0, y0=y0, nx=nx, ny=ny, h=h, cov=cov, n_via=n_via,
                p=pcell.reshape(nl, ny, nx), J=J.reshape(nl, ny, nx), cells=int(len(nodes)))


def cg(A, b):
    d = A.diagonal()
    x, info = spla.cg(A, b, rtol=1e-10, maxiter=40000, M=sp.diags(1.0 / d))
    if info:
        raise SystemExit(f"conjugate gradient did not converge ({info})")
    return x


class Thermal:
    def __init__(self, B, ht):
        self.B, self.ht = B, ht
        bx0, by0, bx1, by1 = B.geo["bbox"]
        self.x0, self.y0 = bx0, by0
        self.nx, self.ny = int(math.ceil((bx1 - bx0) / ht)), int(math.ceil((by1 - by0) / ht))
        kt = np.full((self.ny, self.nx), B.cfg["k_laminate"] * B.thickness * 1e-3)
        for l in B.layers:
            allp = [r for net in B.geo["polys"][l].values() for r in net]
            kt += K_CU * B.t[l] * 1e-3 * raster(allp, self.x0, self.y0, self.nx, self.ny, ht, 4)
        self.kt = kt
        n = self.nx * self.ny
        idx = np.arange(n).reshape(self.ny, self.nx)
        gi, gj, gv = [], [], []
        for a, b, ia, ib in ((kt[:, :-1], kt[:, 1:], idx[:, :-1], idx[:, 1:]), (kt[:-1, :], kt[1:, :], idx[:-1, :], idx[1:, :])):
            gi.append(ia.ravel()); gj.append(ib.ravel()); gv.append((2 * a * b / (a + b)).ravel())
        gi, gj, gv = map(np.concatenate, (gi, gj, gv))
        A = sp.coo_matrix((np.concatenate([gv, gv]), (np.concatenate([gi, gj]), np.concatenate([gj, gi]))), shape=(n, n)).tocsr()
        loss = 2 * B.cfg["film_w_m2k"] * (ht * 1e-3) ** 2
        self.solve = spla.factorized((sp.diags(np.asarray(A.sum(axis=1)).ravel() + loss) - A).tocsc())

    def power_map(self, res):
        p = res["p"].sum(axis=0)
        ys, xs = np.nonzero(p)
        ix = ((res["x0"] + (xs + 0.5) * res["h"] - self.x0) / self.ht).astype(int).clip(0, self.nx - 1)
        iy = ((res["y0"] + (ys + 0.5) * res["h"] - self.y0) / self.ht).astype(int).clip(0, self.ny - 1)
        return np.bincount(iy * self.nx + ix, p[ys, xs], self.nx * self.ny)

    def rise(self, pmap):
        return self.solve(pmap).reshape(self.ny, self.nx)

    def xy(self, flat_index):
        iy, ix = divmod(int(flat_index), self.nx)
        return self.x0 + (ix + 0.5) * self.ht, self.y0 + (iy + 0.5) * self.ht


def plot_case(B, th, res, T, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm
    ext = [res["x0"], res["x0"] + res["nx"] * res["h"], res["y0"] + res["ny"] * res["h"], res["y0"]]
    used = [i for i, l in enumerate(B.layers) if res["cov"][l].any()]
    w, hgt = ext[1] - ext[0], ext[2] - ext[3]
    cols = len(used) + 1
    fig, axs = plt.subplots(1, cols, figsize=(min(6 * cols, 30), max(3.5, min(9, 6 * hgt / w)) + 1), squeeze=False)
    for ax, i in zip(axs[0], used):
        J = np.where(res["cov"][B.layers[i]] >= 0.25, np.maximum(res["J"][i], 0.3), np.nan)
        im = ax.imshow(J, extent=ext, cmap="turbo", norm=LogNorm(1, 300), interpolation="nearest")
        ax.set_title(f"{B.layers[i]}: current density, A/mm2")
        fig.colorbar(im, ax=ax, shrink=0.7)
    ax = axs[0][-1]
    text = [th.x0, th.x0 + th.nx * th.ht, th.y0 + th.ny * th.ht, th.y0]
    im = ax.imshow(T, extent=text, cmap="inferno", interpolation="bilinear")
    ax.set_xlim(ext[0] - 10, ext[1] + 10); ax.set_ylim(ext[2] + 10, ext[3] - 10)
    ax.set_title("copper self-heating, K")
    fig.colorbar(im, ax=ax, shrink=0.7)
    fig.suptitle(f"{res['name']}  net {res['net']}  {res['I']:.0f} A: {res['R'] * 1e3:.2f} mOhm, {res['V'] * 1e3:.0f} mV, {res['P']:.2f} W, max rise {T.max():.0f} K")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def necks(B, res, top=4, thr_w_mm2=0.02):
    """Clusters of dense loss: [power W, x, y, extent x, extent y, layer with most of it, share of the case]."""
    import scipy.ndimage as ndi
    p = res["p"].sum(axis=0)
    k = max(1, int(round(0.5 / res["h"])))
    ny, nx = (p.shape[0] // k) * k, (p.shape[1] // k) * k
    pc = p[:ny, :nx].reshape(ny // k, k, nx // k, k).sum(axis=(1, 3))
    lab, n = ndi.label(pc / (k * res["h"]) ** 2 >= thr_w_mm2, structure=np.ones((3, 3)))
    out = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        m = lab[sl] == i
        pw = float(pc[sl][m].sum())
        ys, xs = sl[0].start * k, sl[1].start * k
        ye, xe = sl[0].stop * k, sl[1].stop * k
        per_layer = res["p"][:, ys:ye, xs:xe].sum(axis=(1, 2))
        cy, cx = ndi.center_of_mass(pc[sl] * m)
        x = res["x0"] + (sl[1].start + cx + 0.5) * k * res["h"]
        y = res["y0"] + (sl[0].start + cy + 0.5) * k * res["h"]
        out.append(dict(P_W=pw, x=round(x, 1), y=round(y, 1), dx=round((xe - xs) * res["h"], 1), dy=round((ye - ys) * res["h"], 1),
                        layer=B.layers[int(per_layer.argmax())], share=pw / res["P"], near=B.nearest_ref(x, y)))
    return sorted(out, key=lambda c: -c["P_W"])[:top]


def plot_zoom(B, res, x, y, half, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm
    h = res["h"]
    i0, i1 = max(0, int((x - half - res["x0"]) / h)), min(res["nx"], int((x + half - res["x0"]) / h))
    j0, j1 = max(0, int((y - half - res["y0"]) / h)), min(res["ny"], int((y + half - res["y0"]) / h))
    used = [i for i, l in enumerate(B.layers) if res["cov"][l][j0:j1, i0:i1].any()]
    ext = [res["x0"] + i0 * h, res["x0"] + i1 * h, res["y0"] + j1 * h, res["y0"] + j0 * h]
    fig, axs = plt.subplots(1, len(used), figsize=(6 * len(used), 6), squeeze=False)
    for ax, i in zip(axs[0], used):
        J = np.where(res["cov"][B.layers[i]] >= 0.25, np.maximum(res["J"][i], 1), np.nan)[j0:j1, i0:i1]
        im = ax.imshow(J, extent=ext, cmap="turbo", norm=LogNorm(3, 1000), interpolation="nearest")
        ax.set_title(f"{B.layers[i]}, A/mm2")
        for r in B.geo["refs"]:
            if ext[0] < r[1] < ext[1] and ext[3] < r[2] < ext[2]:
                ax.text(r[1], r[2], r[0], fontsize=7, color="k", ha="center", va="center",
                        bbox=dict(fc="w", ec="none", alpha=0.6, pad=0.5))
        fig.colorbar(im, ax=ax, shrink=0.7)
    fig.suptitle(f"{res['name']} at ({x:.1f}, {y:.1f})")
    fig.tight_layout(); fig.savefig(path, dpi=120); plt.close(fig)


def main():
    cfg = json.load(open(sys.argv[1]))
    merge = "--merge" in sys.argv
    only = set(a for a in sys.argv[2:] if a != "--merge")
    B = Board(cfg)
    out = cfg["out"]
    os.makedirs(out, exist_ok=True)
    th = Thermal(B, cfg["thermal_pitch_mm"])
    rows, total = [], np.zeros(th.nx * th.ny)
    for case in cfg["cases"]:
        if merge:
            rows += json.load(open(os.path.join(out, "results_" + case["name"] + ".json")))
            if case.get("sum", True):
                total += np.load(os.path.join(out, case["name"] + "_power.npy")).ravel()
            continue
        if only and case["name"] not in only:
            continue
        res = solve_case(B, case, cfg["pitch_mm"])
        pm = th.power_map(res)
        T = th.rise(pm)
        if case.get("sum", True):
            total += pm
        # hottest cell and the densest loss (0.5 mm thermal cells)
        tx, ty = th.xy(T.argmax())
        px, py = th.xy(pm.argmax())
        jl, jy, jx = np.unravel_index(np.nanargmax(res["J"]), res["J"].shape)
        jpos = (res["x0"] + (jx + 0.5) * res["h"], res["y0"] + (jy + 0.5) * res["h"])
        j999 = float(np.percentile(res["J"][res["J"] > 0], 99.9))
        row = dict(name=case["name"], net=case["net"], src=case["src"], snk=case["snk"], I=res["I"], R_mohm=res["R"] * 1e3,
                   V_mV=res["V"] * 1e3, P_W=res["P"], P_via_W=res["P_via"], vias=res["n_via"], dT_K=float(T.max()),
                   dT_at=[round(tx, 1), round(ty, 1)], dT_near=B.nearest_ref(tx, ty),
                   p_peak_W_cm2=float(pm.max() / (th.ht * 0.1) ** 2), p_at=[round(px, 1), round(py, 1)], p_near=B.nearest_ref(px, py),
                   J_max=float(np.nanmax(res["J"])), J_999=j999, J_layer=B.layers[jl], J_at=[round(jpos[0], 1), round(jpos[1], 1)],
                   J_near=B.nearest_ref(*jpos), summed=case.get("sum", True), cells=res["cells"])
        row["necks"] = necks(B, res)
        for i, nk in enumerate(row["necks"][:2]):
            plot_zoom(B, res, nk["x"], nk["y"], 9, os.path.join(out, f"{case['name']}_zoom{i + 1}.png"))
        rows.append(row)
        print(f"{row['name']:28s} {row['R_mohm']:7.3f} mOhm {row['V_mV']:6.1f} mV {row['P_W']:6.2f} W  rise {row['dT_K']:5.1f} K at {row['dT_near']:16s}"
              f"  J99.9 {j999:5.0f} max {row['J_max']:5.0f} A/mm2 {row['J_layer']} near {row['J_near']}", flush=True)
        for nk in row["necks"]:
            print(f"      neck {nk['P_W']:5.2f} W ({nk['share'] * 100:3.0f} %) at ({nk['x']}, {nk['y']}) {nk['dx']} x {nk['dy']} mm {nk['layer']} near {nk['near']}", flush=True)
        plot_case(B, th, res, T, os.path.join(out, case["name"] + ".png"))
        np.save(os.path.join(out, case["name"] + "_power.npy"), pm.reshape(th.ny, th.nx).astype(np.float32))
    if only:
        for r in rows:
            json.dump([r], open(os.path.join(out, "results_" + r["name"] + ".json"), "w"), indent=1)
    if not only:
        T = th.rise(total)
        tx, ty = th.xy(T.argmax())
        print(f"all summed cases together: {total.sum():.2f} W, max rise {T.max():.1f} K near {B.nearest_ref(tx, ty)}")
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(14, 14 * th.ny / th.nx + 1))
        im = ax.imshow(T, extent=[th.x0, th.x0 + th.nx * th.ht, th.y0 + th.ny * th.ht, th.y0], cmap="inferno")
        fig.colorbar(im, ax=ax, shrink=0.7, label="K")
        ax.set_title(f"copper self-heating, all summed cases at once: {total.sum():.1f} W, max {T.max():.0f} K")
        fig.tight_layout(); fig.savefig(os.path.join(out, "all_cases.png"), dpi=110); plt.close(fig)
        json.dump(dict(rows=rows, total_W=float(total.sum()), total_dT_K=float(T.max()), total_near=B.nearest_ref(tx, ty)),
                  open(os.path.join(out, "results.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
