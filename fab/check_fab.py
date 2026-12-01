#!/usr/bin/env python3
"""Checks before the fab outputs (run with tools/p2k/bin/kipy; called by fab/make_fab.sh).

  tools/p2k/bin/kipy fab/check_fab.py [OUT.txt]

1. Coverage: every footprint on the board (board-only ones excluded: fiducials, mounting holes) is in exactly one of
   fab/jlc_bom.csv (JLC assembles) and fab/hand_fit.csv (the user fits it), and every designator in the two lists is
   on the board. U4-U6 are in both on purpose (AMC1306 backup row in the hand-fit list). JLC-assembled parts must be
   SMD; a footprint excluded from the position file must not be in the JLC BOM.
2. Vias in pads: every via whose drill lies inside a copper pad (SMD or the ring of a through-hole pad) of the same
   net. They need JLC's "via in pad, filled and capped" option (epoxy fill + copper cap), else solder wicks down
   the via. Listed to OUT (default fab/out/via_in_pad.txt).
Exit status 1 on a coverage error.
"""
import csv
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BOTH_OK = {"U4", "U5", "U6"}
MM = pcbnew.ToMM


def refs(path):
    out = {}
    for r in csv.DictReader(open(os.path.join(HERE, path))):
        for d in re.split(r"[,\s]+", r["Designator"]):
            if d.strip():
                out[d.strip()] = r
    return out


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out", "via_in_pad.txt")
    b = pcbnew.LoadBoard(os.path.join(ROOT, "kicad", "ac_psu.kicad_pcb"))
    fps = {f.GetReference(): f for f in b.GetFootprints() if not f.IsBoardOnly()}
    bom, hand = refs("jlc_bom.csv"), refs("hand_fit.csv")
    err = []
    for r in sorted(set(bom) | set(hand)):
        if r not in fps:
            err.append(f"{r}: in {'jlc_bom' if r in bom else 'hand_fit'}.csv, not on the board")
    for r, f in sorted(fps.items()):
        n = (r in bom) + (r in hand)
        if n == 0:
            err.append(f"{r} ({f.GetValue()}, {f.GetFPIDAsString()}): in neither jlc_bom.csv nor hand_fit.csv")
        elif n == 2 and r not in BOTH_OK:
            err.append(f"{r}: in both jlc_bom.csv and hand_fit.csv")
        if r in bom:
            if not f.GetAttributes() & pcbnew.FP_SMD:
                err.append(f"{r}: in the JLC BOM but not an SMD footprint ({f.GetFPIDAsString()})")
            if f.IsExcludedFromPosFiles():
                err.append(f"{r}: in the JLC BOM but excluded from the position file")
    for e in err:
        print(f"check_fab: ERROR {e}")
    smd_bom = sum(1 for r in fps if r in bom)
    print(f"check_fab: {len(fps)} parts: {smd_bom} JLC-assembled "
          f"({sum(1 for r in fps if r in bom and not fps[r].IsFlipped())} top, "
          f"{sum(1 for r in fps if r in bom and fps[r].IsFlipped())} bottom), "
          f"{sum(1 for r in fps if r in hand and r not in bom)} hand-fitted")

    pads = [(f.GetReference(), p) for f in b.GetFootprints() for p in f.Pads()
            if p.GetAttribute() in (pcbnew.PAD_ATTRIB_SMD, pcbnew.PAD_ATTRIB_PTH)]
    lines = []
    for v in b.GetTracks():
        if v.Type() != pcbnew.PCB_VIA_T:
            continue
        c = v.GetPosition()
        for ref, p in pads:
            if p.GetNetCode() != v.GetNetCode():
                continue
            hit = [L for L in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(L) and
                   p.GetEffectiveShape(L).Collide(pcbnew.SHAPE_CIRCLE(c, v.GetDrillValue() // 2), 0)]
            if not hit:
                continue
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and (c - p.GetPosition()).EuclideanNorm() < p.GetDrillSizeX() // 2 + v.GetDrillValue() // 2:
                continue        # a via in the hole of a through-hole pad: nothing to fill
            side = "/".join("top" if L == pcbnew.F_Cu else "bottom" for L in hit)
            lines.append(f"({MM(c.x):8.3f}, {-MM(c.y):8.3f})  {v.GetNetname():<28} in {ref}-{p.GetNumber()} "
                         f"({'SMD' if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD else 'THT ring'}, {side})")
            break
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        f.write("# Vias whose drill lies in a same-net pad (IPC frame mm, Y up): order JLC 'via in pad, filled and "
                "capped'\n" + "\n".join(lines) + "\n")
    print(f"check_fab: {len(lines)} vias in pads -> {os.path.relpath(out, ROOT)}")
    sys.exit(1 if err else 0)


if __name__ == "__main__":
    main()
