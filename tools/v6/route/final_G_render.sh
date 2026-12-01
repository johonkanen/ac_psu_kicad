#!/usr/bin/env bash
# Renders of the areas the final G pass changes (refilled board), one PNG per copper layer:
#   G_iso   x 86 .. 100, y -38 .. -4   (items 1 / 2: U8's ISOGND to T1-9 and to the card I plane)
#   G_west  x 60 .. 82,  y -28 .. -4   (items 3 / 4: C41-2's GND via, the 5V E -> G link)
#   G_dc    x 30 .. 90,  y -70 .. -40  (item 5: DC+ pour 5 and the bus band, unchanged; for the proposal)
#   G_j38   x 15 .. 33,  y 39 .. 53    (item 6: the ISOPGND tongues over J38's south pins)
#   tools/v6/route/final_G_render.sh BOARD OUTDIR
set -euo pipefail
R="$(cd "$(dirname "$0")/../../.." && pwd)"
B="$1"; O="$2"; mkdir -p "$O"
RA() { python3 "$R/tools/v4/render_area.py" "$@" --board "$B" > /dev/null; }
for L in F.Cu In1.Cu In2.Cu In3.Cu In4.Cu B.Cu; do
    RA 86 100 -38 -4 "$O/G_iso_$L.png" --layers "$L,Edge.Cuts,F.Fab" --ppm 20 &
    RA 60 82 -28 -4 "$O/G_west_$L.png" --layers "$L,Edge.Cuts,F.Fab" --ppm 20 &
    RA 30 90 -70 -40 "$O/G_dc_$L.png" --layers "$L,Edge.Cuts,F.Fab" --ppm 10 &
    RA 15 33 39 53 "$O/G_j38_$L.png" --layers "$L,Edge.Cuts,F.Fab" --ppm 25 &
    wait
done
ls "$O"/G_*.png | wc -l
