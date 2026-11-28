#!/usr/bin/env bash
# Renders of block B: one PNG per copper layer of the whole block (x -130 .. -36, y -14 .. 73), and a zoom of the
# inverter sense / U30 / port area (x -102 .. -36, y 38 .. 72) per layer.
#   tools/v6/route/block_B_render.sh BOARD OUTDIR        (render the refilled board)
set -euo pipefail
R="$(cd "$(dirname "$0")/../../.." && pwd)"
B="$1"; O="$2"; mkdir -p "$O"
RA() { python3 "$R/tools/v4/render_area.py" "$@" --board "$B" > /dev/null; }
for L in F.Cu In1.Cu In2.Cu In3.Cu In4.Cu B.Cu; do
    RA -130 -36 -14 73 "$O/B_$L.png" --layers "$L,Edge.Cuts,F.Fab,B.Fab" --ppm 10 &
    RA -102 -36 38 72 "$O/B_sense_$L.png" --layers "$L,Edge.Cuts,F.Fab,B.Fab" --ppm 20 &
    wait
done
ls "$O"/B_*.png
