#!/usr/bin/env python3
"""plots/*.png from the data run.py left in build/ (run.py first)."""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INK, SOFT, GRID, BG = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
BLUE, AQUA = "#2a78d6", "#1baf7a"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
                     "text.color": INK, "figure.facecolor": BG, "axes.facecolor": BG, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8})


def tran():
    d = np.load(os.path.join(HERE, "build", "tran.npz"))
    fig, ax = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")
    for a, side, ch, name in ((ax[0], "pri", 2, "ADA3, AFE filter voltage"), (ax[1], "iso", 1, "ISOADA1, inverter filter voltage")):
        for var, col, lab in (("1M, 2.5 V divider", BLUE, "before: 2.5 V reference and divider"), ("as drawn", AQUA, "now: 1.8 V reference directly")):
            w = d[f"{side}|{var}|1"]
            t = (w[:, 0] - w[0, 0]) * 1e6
            m = t <= 100
            a.plot(t[m], w[m, 1 + ch], color=col, lw=2, label=lab)
            a.annotate(f"mean {w[:, 1 + ch].mean():+.1f} V", (100, w[m, 1 + ch][-1]), xytext=(0, 9), textcoords="offset points", ha="right", color=INK)
        a.set_title(name, loc="left", fontsize=11)
        a.set_xlabel("time, us")
    ax[0].set_ylabel("error of the reading, V")
    ax[0].set_ylim(-1.5, 11)
    fig.legend(*ax[0].get_legend_handles_labels(), loc="outside upper left", ncol=2, frameon=False,
               title="Simulated: both measured nodes jump 0-400 V together at 40 kHz, the true voltage is 0", alignment="left")
    fig.savefig(os.path.join(HERE, "plots", "common_mode.png"), dpi=130)


def freq():
    d = np.load(os.path.join(HERE, "build", "freq.npz"))
    fig, a = plt.subplots(figsize=(8, 4.4), layout="constrained")
    for key, col, lab in (("as drawn|1|pri|1", BLUE, "ADA2, mains"), ("as drawn|1|iso|1", AQUA, "ISOADA1, inverter filter")):
        a.semilogx(d["f"], 20 * np.log10(np.maximum(d[key], 1e-6)), color=col, lw=2, label=lab)
    for f, t in ((40e3, "40 kHz bridges"), (150e3, "150 kHz DAB")):
        a.axvline(f, color=SOFT, lw=1, ls=(0, (4, 3)))
        a.text(f * 1.06, 3, t, rotation=90, ha="left", va="top", color=SOFT, fontsize=9)
    a.set_ylim(-100, 5)
    a.set_xlim(10, 1e6)
    a.set_xlabel("frequency, Hz")
    a.set_ylabel("reading against its value at 50 Hz, dB")
    a.set_title("Simulated response of the voltage channels, 1M dividers, with the board's strays", loc="left", fontsize=11)
    a.legend(frameon=False, loc="lower left")
    fig.savefig(os.path.join(HERE, "plots", "response.png"), dpi=130)


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "plots"), exist_ok=True)
    tran()
    freq()
