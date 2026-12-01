#!/usr/bin/env bash
# JLCPCB fabrication + assembly outputs from kicad/ac_psu.kicad_pcb:
#   fab/out/gerber/        gerbers (6 copper layers, mask, paste, silk, outline) + Excellon drills
#   fab/out/ac_psu_gerber.zip   the upload for the PCB order
#   fab/out/jlc_bom.csv    copy of fab/jlc_bom.csv (assembly BOM)
#   fab/jlc_cpl.csv        assembly CPL (committed, regenerated here)
#   fab/out/via_in_pad.txt the vias in pads (order "via in pad, filled and capped"), from fab/check_fab.py
# fab/out/ is not committed (.gitignore). Not JLC-assembled: fab/hand_fit.csv.
# The Gerbers are plotted with the zones refilled (--check-zones): a zone fill, so run it under the shared lock
# with >= 6 GB free (V6_PLAN 10a):  flock ~/.cache/ac_psu_heavy.lock fab/make_fab.sh
set -eu
cd "$(dirname "$0")/.."
CLI=tools/p2k/bin/kicad-cli
PCB=kicad/ac_psu.kicad_pcb
OUT=fab/out
rm -rf "$OUT"; mkdir -p "$OUT/gerber"
tools/p2k/bin/kipy fab/check_fab.py "$OUT/via_in_pad.txt" 2>&1 | grep -v "Debug:"
[ "${PIPESTATUS[0]}" = 0 ] || { echo "make_fab: fab/check_fab.py failed"; exit 1; }
$CLI pcb export gerbers --layers F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.SilkS,B.SilkS,Edge.Cuts \
    --subtract-soldermask --check-zones -o "$OUT/gerber/" "$PCB" >/dev/null
$CLI pcb export drill --format excellon --drill-origin absolute --excellon-units mm \
    --excellon-separate-th -o "$OUT/gerber/" "$PCB" >/dev/null
(cd "$OUT/gerber" && zip -q -r ../ac_psu_gerber.zip .)
$CLI pcb export pos --side both --format csv --units mm -o "$OUT/pos.csv" "$PCB" >/dev/null
python3 fab/make_cpl.py "$OUT/pos.csv" fab/jlc_cpl.csv
cp fab/jlc_bom.csv "$OUT/jlc_bom.csv"
echo "make_fab: from commit $(git rev-parse --short HEAD)$(git diff --quiet -- kicad fab/jlc_bom.csv || echo " + uncommitted changes")"
echo "make_fab: $(ls "$OUT/gerber" | wc -l) gerber/drill files -> $OUT/ac_psu_gerber.zip; BOM + CPL in $OUT and fab/"
