#!/usr/bin/env bash
# Renders of the areas the final pass of block E changes (render the refilled board):
#   P      x 40 .. 70,  y -26 .. 9    ADCLK, GPIO_BYPASS_RLY, ADA3, PWM_TRANS3's north part, GND at U11 (+ CLK1, p5)
#   S      x 39 .. 60,  y -64 .. -15  PWM_TRANS3's In2 run down to C's via
#   U19    x 56 .. 72,  y 26 .. 48    CTRLGND_A via in U19-4, GPIO_BYPASS_RLY_ISO to D's end
#   U9     x 100 .. 113, y -46 .. -37 GND pour 19 -> U9-2
#   J26    x 80 .. 100, y 38 .. 56    the port swap (p10)
#   tools/v6/route/final_E_render.sh BOARD OUTDIR
set -euo pipefail
R="$(cd "$(dirname "$0")/../../.." && pwd)"
B="$1"; O="$2"; mkdir -p "$O"
RA() { python3 "$R/tools/v4/render_area.py" "$@" --board "$B" > /dev/null; }
for L in F.Cu In2.Cu In3.Cu B.Cu; do
    RA 40 70 -26 9 "$O/P_$L.png" --layers "$L,Edge.Cuts,F.Fab" --ppm 22 &
    RA 56 72 26 48 "$O/U19_$L.png" --layers "$L,Edge.Cuts,B.Fab" --ppm 30 &
    RA 80 100 38 56 "$O/J26_$L.png" --layers "$L,Edge.Cuts,B.Fab" --ppm 30 &
    wait
done
RA 39 60 -64 -15 "$O/S_In2.Cu.png" --layers "In2.Cu,Edge.Cuts" --ppm 16 &
RA 39 60 -64 -15 "$O/S_In3.Cu.png" --layers "In3.Cu,Edge.Cuts" --ppm 16 &
RA 100 113 -46 -37 "$O/U9_F.Cu.png" --layers "F.Cu,Edge.Cuts,F.Fab" --ppm 30 &
RA 100 113 -46 -37 "$O/U9_B.Cu.png" --layers "B.Cu,Edge.Cuts" --ppm 30 &
wait
ls "$O"/*.png
