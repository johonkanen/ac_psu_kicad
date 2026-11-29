#!/usr/bin/env bash
# Renders of block C: one PNG per copper layer of the whole block (x -4 .. 120, y -85 .. -44), and zooms per layer of
# the J21 corner (x -3 .. 28, y -66 .. -44) and of the PWM channel / J22 (x 38 .. 64, y -67 .. -44).
#   tools/v6/route/block_C_render.sh BOARD OUTDIR        (render the refilled board)
set -euo pipefail
R="$(cd "$(dirname "$0")/../../.." && pwd)"
B="$1"; O="$2"; mkdir -p "$O"
RA() { python3 "$R/tools/v4/render_area.py" "$@" --board "$B" > /dev/null; }
for L in F.Cu In1.Cu In2.Cu In3.Cu In4.Cu B.Cu; do
    RA -4 120 -85 -44 "$O/C_$L.png" --layers "$L,Edge.Cuts,F.Fab" --ppm 10 &
    RA -3 28 -66 -44 "$O/C_j21_$L.png" --layers "$L,Edge.Cuts,F.Fab" --ppm 25 &
    RA 38 64 -67 -44 "$O/C_j22_$L.png" --layers "$L,Edge.Cuts,F.Fab" --ppm 25 &
    wait
done
ls "$O"/C_*.png
