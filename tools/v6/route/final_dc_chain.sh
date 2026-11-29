#!/usr/bin/env bash
# DC+ link chain (final_G.md proposal 1 + In1 doubling, user 2026-11-29): design (two stages: zones, refill, stitching
# vias + keep-outs) -> final_dc_copper.csv -> replay on a fresh 84bb98d board -> checks.
#   tools/v6/route/final_dc_chain.sh
# Boards in build/finaldc/. Heavy jobs (refill + DRC, domain_gaps) wait for 6 GB of free memory and take
# ~/.cache/ac_psu_heavy.lock (V6_PLAN 10a); kicad/ac_psu.kicad_pcb is never written.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"; R="$(cd "$H/../../.." && pwd)"
W="$R/build/finaldc"; mkdir -p "$W"
BASE_REV="${BASE_REV:-84bb98d}"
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
    kp "$H/block_A_hv.py" "$2" --all -v > "$W/$1.hv.txt"; tail -1 "$W/$1.hv.txt" | sed 's/^/   (block_A_hv --all) /'
}

echo "== 00 base board $BASE_REV, refilled (reference numbers)"
git -C "$R" show "$BASE_REV:kicad/ac_psu.kicad_pcb" > "$W/base.kicad_pcb"
cp "$W/base.kicad_pcb" "$W/base_filled.kicad_pcb"
LIST=1 "$H/final_dc_drc.sh" "$W/base_filled.kicad_pcb" "$W/base.drc.json" | sed 's/^/   /'
checks base "$W/base_filled.kicad_pcb"

echo "== 10 design: zones, refill, stitching vias + keep-outs -> CSV"
kp "$H/final_dc_make.py" zones "$W/base_filled.kicad_pcb" "$W/zones.kicad_pcb" | sed 's/^/   /'
"$H/final_dc_drc.sh" "$W/zones.kicad_pcb" "$W/zones.drc.json" > "$W/zones.drc.txt"; head -1 "$W/zones.drc.txt" | sed 's/^/   (zones only) /'
kp "$H/final_dc_make.py" vias "$W/zones.kicad_pcb" "$W/make.kicad_pcb" | sed 's/^/   /'

echo "== 20 replay on a fresh $BASE_REV board"
git -C "$R" show "$BASE_REV:kicad/ac_psu.kicad_pcb" > "$W/fresh.kicad_pcb"
kp "$H/final_dc.py" --board "$W/fresh.kicad_pcb" --out "$W/replay.kicad_pcb" | sed 's/^/   /'
kp "$H/block_D_same.py" "$W/replay.kicad_pcb" "$W/make.kicad_pcb" | sed 's/^/   /'
kp "$H/final_dc.py" --board "$W/replay.kicad_pcb" --dry | tail -1 | sed 's/^/   (second run refuses: /; s/$/)/'

echo "== 30 checks on the replayed board (refilled)"
LIST=1 "$H/final_dc_drc.sh" "$W/replay.kicad_pcb" "$W/replay.drc.json" | sed 's/^/   /'
python3 - "$W/replay.drc.json" <<'EOF' | sed 's/^/   /'
import json, sys
d = json.load(open(sys.argv[1]))
v = [i for x in d["violations"] if x["type"] in ("via_dangling", "track_dangling") for i in x["items"] if "DC+" in i["description"]]
print(f"dangling DC+ items: {len(v)}")
EOF
checks replay "$W/replay.kicad_pcb" "$W/base.islands.json"
echo "   high-voltage pairs only in the replay / only in the base (block_A_hv --all -v):"
diff <(grep -v "^block_A_hv\|pairs" "$W/base.hv.txt" | sort) <(grep -v "^block_A_hv\|pairs" "$W/replay.hv.txt" | sort) \
    | grep "^[<>]" | sed 's/^/     /' || echo "     (none: the same pairs)"
kp "$H/final_dc_width.py" "$W/replay.kicad_pcb" | sed 's/^/   /'

echo "== 40 renders"
RA() { python3 "$R/tools/v4/render_area.py" "$@" --board "$W/replay.kicad_pcb" > /dev/null; }
mkdir -p "$R/reports/v6/blocks/final_dc"
for L in F.Cu In1.Cu In2.Cu In3.Cu In4.Cu B.Cu; do
    RA -2 42 -62 -30 "$R/reports/v6/blocks/final_dc/dc_$L.png" --layers "$L,Edge.Cuts,F.Fab" --ppm 14
done
ls "$R/reports/v6/blocks/final_dc" | wc -l | sed 's/^/   renders: /'

echo "== 50 rows for lib/v6_copper.csv"
python3 "$H/final_dc_rows.py" | sed 's/^/   /'
