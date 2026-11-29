#!/usr/bin/env bash
# Renders of blocks D / D2: one PNG per copper layer of the west half (x -40 .. 40, y 36 .. 73: D2, the R60 / R62
# group, J24 / J38 / J37) and of the east half (x 38 .. 120, y 36 .. 73: J25 / J26, the pigtails, E's north ports).
#   tools/v6/route/block_D_render.sh BOARD OUTDIR        (render the refilled board)
set -euo pipefail
R="$(cd "$(dirname "$0")/../../.." && pwd)"
B="$1"; O="$2"; mkdir -p "$O"
RA() { python3 "$R/tools/v4/render_area.py" "$@" --board "$B" > /dev/null; }
for L in F.Cu In1.Cu In2.Cu In3.Cu In4.Cu B.Cu; do
    RA -40 40 36 73 "$O/D_west_$L.png" --layers "$L,Edge.Cuts,F.Fab" --ppm 14 &
    RA 38 120 36 73 "$O/D_east_$L.png" --layers "$L,Edge.Cuts,F.Fab" --ppm 14 &
    wait
done
ls "$O"/D_*.png
