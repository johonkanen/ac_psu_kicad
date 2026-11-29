#!/usr/bin/env bash
# Final pass of block E (V6_PLAN.md section 16): drawn design -> final_E_copper.csv (+ the proposals' CSVs) ->
# replay on a fresh 055bd19 board -> checks. No external router: final_E_make.py draws explicit lanes and runs
# block_D_maze.py (A* over several layers with through vias on geo.Grid rasters); every piece is tested by geo.Ctx.
#   tools/v6/route/final_E_chain.sh            [SKIP_BASE=1: reuse build/finalE/base_filled.kicad_pcb]
# Boards in build/finalE/. Heavy jobs (refill + DRC, domain_gaps) wait for 6 GB of free memory and take
# ~/.cache/ac_psu_heavy.lock (V6_PLAN 10a); kicad/ac_psu.kicad_pcb is never written.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"; R="$(cd "$H/../../.." && pwd)"
W="$R/build/finalE"; mkdir -p "$W"
BASE_REV="${BASE_REV:-055bd19}"
KIPY="$R/tools/p2k/bin/kipy"
LOCK="$HOME/.cache/ac_psu_heavy.lock"
kp() { "$KIPY" "$@" 2>&1 | grep -v -e "Debug:" -e "memory leak" || true; }
memwait() { while [ "$(free -g | awk '/^Mem:/{print $7}')" -lt 6 ]; do echo "   (waiting for memory)"; sleep 20; done; }
checks() {   # checks NAME BOARD(refilled) [BASE.islands.json]
    kp "$H/islands.py" "$2" "$W/$1.islands.json" ${3:+"$3"} | tail -8 | sed 's/^/   /'
    memwait
    flock "$LOCK" "$KIPY" "$R/tools/v4/domain_gaps.py" --board "$2" 2>&1 | grep -v Debug | tail -1 | sed 's/^/   /' || true
    kp "$R/tools/v5/check_layout.py" --board "$2" | tail -1 | sed 's/^/   /'
    AC_PSU_BOARD="$2" "$KIPY" "$R/tools/v6/check_layout_v6.py" 2>&1 | grep -v Debug | tail -1 | sed 's/^/   /' || true
    cp "$R/reports/assign_nets.txt" "$W/assign_nets.save"
    AC_PSU_BOARD="$2" "$KIPY" "$R/tools/assign_nets.py" --check 2>&1 | grep -v Debug | tail -3 | sed 's/^/   /' || true
    cp "$W/assign_nets.save" "$R/reports/assign_nets.txt"
    kp "$H/block_A_hv.py" "$2" --all | tail -1 | sed 's/^/   (high voltage, whole board) /'
}

if [ -z "${SKIP_BASE:-}" ]; then
    echo "== 00 base board $BASE_REV, refilled (reference numbers)"
    git -C "$R" show "$BASE_REV:kicad/ac_psu.kicad_pcb" > "$W/base.kicad_pcb"
    cp "$W/base.kicad_pcb" "$W/base_filled.kicad_pcb"
    LIST=1 "$H/final_E_drc.sh" "$W/base_filled.kicad_pcb" "$W/base.drc.json" | sed 's/^/   /'
    checks base "$W/base_filled.kicad_pcb"
fi

echo "== 10 design -> CSVs (drawn on the refilled base: geo.Ctx reads the pour fills)"
kp "$H/final_E_make.py" "$W/base_filled.kicad_pcb" "$W/make.kicad_pcb" | sed 's/^/   /'

echo "== 20 replay on a fresh $BASE_REV board (main), and with both proposals"
git -C "$R" show "$BASE_REV:kicad/ac_psu.kicad_pcb" > "$W/fresh.kicad_pcb"
kp "$H/final_E.py" --board "$W/fresh.kicad_pcb" --out "$W/replay.kicad_pcb" | sed 's/^/   /'
kp "$H/final_E.py" --board "$W/fresh.kicad_pcb" --out "$W/replay_p.kicad_pcb" --with p5,p10 | sed 's/^/   /'
kp "$H/block_D_same.py" "$W/replay_p.kicad_pcb" "$W/make.kicad_pcb" | sed 's/^/   /'
kp "$H/final_E.py" --board "$W/replay.kicad_pcb" --dry | tail -1 | sed 's/^/   (second run refuses: /; s/$/)/'
kp "$H/final_E_padtest.py" "$W/fresh.kicad_pcb" "$W/padtest.kicad_pcb" | sed 's/^/   /'
kp "$H/final_E.py" --board "$W/padtest.kicad_pcb" --dry | tail -1 | sed 's/^/   (moved pad refuses: /; s/$/)/'

echo "== 30 checks on the replayed board (main, refilled)"
LIST=1 "$H/final_E_drc.sh" "$W/replay.kicad_pcb" "$W/replay.drc.json" | sed 's/^/   /'
checks replay "$W/replay.kicad_pcb" "$W/base.islands.json"

echo "== 35 checks with both proposals (refilled)"
LIST=1 "$H/final_E_drc.sh" "$W/replay_p.kicad_pcb" "$W/replay_p.drc.json" | sed 's/^/   /'
checks replay_p "$W/replay_p.kicad_pcb" "$W/base.islands.json"

echo "== 40 renders"
"$H/final_E_render.sh" "$W/replay.kicad_pcb" "$R/reports/v6/blocks/final_E" | sed 's/^/   /'
"$H/final_E_render.sh" "$W/replay_p.kicad_pcb" "$R/reports/v6/blocks/final_E/proposals" | sed 's/^/   /'

echo "== 50 rows for lib/v6_copper.csv (main)"
python3 "$H/final_E_rows.py" | sed 's/^/   /'
