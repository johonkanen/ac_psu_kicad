#!/usr/bin/env python3
"""KiCad position file (kicad-cli pcb export pos --format csv --units mm) -> JLCPCB CPL for the
parts in fab/jlc_bom.csv.

  python3 fab/make_cpl.py POS.csv OUT.csv

Columns Designator, Mid X, Mid Y, Layer, Rotation. Coordinates are KiCad's (bottom side not
mirrored, as JLC expects). Rotation: KiCad's angle plus a per-package correction for JLC's
reel orientation: top angle + corr, bottom 180 - angle + corr (JLC looks at the bottom side from below; the same
formula as the KiCad plugin kicad-jlcpcb-tools, since 2026-12-23). The corrections are the usual KiCad -> JLC
values for these library footprints; JLC's placement preview is the final check (every part,
both sides) before the order is confirmed.
"""
import csv, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CORR = [  # (package regex, degrees)
    (r"^SOT-23-6", 270),
    (r"^SOT-23", 180),                       # SOT-23, SOT-23-5 (also the Proteus-numbered SOT-23)
    (r"^SOIC-", 270), (r"^TSSOP-", 270), (r"^VSSOP-8_3x3", 270), (r"^Infineon_PG-DSO-12", 270),
    (r"^R_Array_Convex", 90),
    (r"^X2QFN|^Texas_UQFN", 270),
    # D_SMA, D_SMB, D_SOD-323: none. JLC's drawings of these diodes (name ends in -RD) have the cathode on the left as KiCad
    # has; the previews recorded in kicad-jlcpcb-tools (tests/fixtures/jlcfootprint/truth_presses.csv) need 0 for all three
    (r"^CP_Elec", 180),
]
# by JLC code, before the package: CAP-SMD_..-FD drawings have the + end on the left as KiCad has
PART = {"C190724": 0, "C2836440": 0}


def corr(pkg, code=None):
    if code in PART:
        return PART[code]
    return next((d for rx, d in CORR if re.search(rx, pkg)), 0)


def main(pos, out):
    want = {d.strip(): r["JLCPCB Part #"] for r in csv.DictReader(open(os.path.join(HERE, "jlc_bom.csv"))) for d in r["Designator"].split(",")}
    rows, seen = [], set()
    for r in csv.DictReader(open(pos)):
        ref = r["Ref"]
        if ref not in want:
            continue
        seen.add(ref)
        side = r["Side"].strip().lower()
        c = corr(r["Package"], want[ref])
        rot = (float(r["Rot"]) + c if side == "top" else 180 - float(r["Rot"]) + c) % 360
        rows.append([ref, f"{float(r['PosX']):.4f}mm", f"{float(r['PosY']):.4f}mm",
                     "Top" if side == "top" else "Bottom", f"{rot:g}"])
    missing = sorted(set(want) - seen)
    if missing:
        sys.exit(f"make_cpl: BOM parts not in the position file: {' '.join(missing)}")
    rows.sort(key=lambda r: (re.sub(r"\d", "", r[0]), int(re.sub(r"\D", "", r[0]) or 0)))
    with open(out, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(rows)
    print(f"make_cpl: {len(rows)} parts ({sum(r[3] == 'Top' for r in rows)} top, "
          f"{sum(r[3] == 'Bottom' for r in rows)} bottom) -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
