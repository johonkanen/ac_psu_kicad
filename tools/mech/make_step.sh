#!/bin/bash
# STEP assembly of the unit -> build/mech/ac_psu_assembly.step, clash_report.txt (see build_step.py)
#   CTRL_PCB (control card board file) and CQ_PYTHON (Python with CadQuery) can be set in the environment.
#   A board is exported again only when its file is newer than the last export.
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT=build/mech
CTRL_PCB=${CTRL_PCB:-$HOME/dev/ac_psu_kicad/control_card/titanium_soc/wt_main/kicad/ti135_card.kicad_pcb}
CQ_PYTHON=${CQ_PYTHON:-$HOME/.venvs/cq/bin/python}
mkdir -p "$OUT"

board() {   # name, board file
    [[ $OUT/$1.step -nt $2 && $OUT/$1.json -nt $2 && $OUT/$1.json -nt tools/mech/export_parts.py ]] && return
    rm -f "$OUT/$1.new.step"
    tools/p2k/bin/kipy tools/mech/export_parts.py "$2" "$OUT/$1.json"
    # exit code 2 = written, but a 3D model file is missing: shown below
    tools/p2k/bin/kicad-cli pcb export step --force --no-dnp --subst-models -o "$OUT/$1.new.step" "$2" >"$OUT/$1.step.log" 2>&1 || true
    if ! grep -q "STEP file .* created" "$OUT/$1.step.log" || [[ ! -s $OUT/$1.new.step ]]; then
        cat "$OUT/$1.step.log"; echo "STEP export of $2 failed"; return 1
    fi
    grep -i "not found" "$OUT/$1.step.log" | sort -u || true
    mv "$OUT/$1.new.step" "$OUT/$1.step"
}

tools/p2k/bin/kicad-cli version >/dev/null     # mounts the AppImage once, before the parallel calls
board base kicad/ac_psu.kicad_pcb & P1=$!
board card hb_power_card/kicad/hb_card.kicad_pcb & P2=$!
board ctrl "$CTRL_PCB" & P3=$!
wait $P1; wait $P2; wait $P3
python3 tools/mech/build_scene.py "$OUT" | grep -E "^scene: ([0-9]+ items|tallest)"
"$CQ_PYTHON" tools/mech/build_step.py "$OUT"
