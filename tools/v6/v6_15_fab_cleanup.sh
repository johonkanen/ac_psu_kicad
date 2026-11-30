#!/usr/bin/env bash
# v6 step 15: manufacturing clean-up (tools/v6/v6_15_fab_cleanup.py). Heavy (DRC with zone refill per round):
# run alone, under the shared lock (V6_PLAN 10a):  flock ~/.cache/ac_psu_heavy.lock tools/v6/v6_15_fab_cleanup.sh
set -eu
cd "$(dirname "$0")/../.."
B=kicad/ac_psu.kicad_pcb
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
drc() { tools/p2k/bin/kicad-cli pcb drc --refill-zones --save-board --severity-all --format json -o "$W/drc.json" "$B" >/dev/null; }
echo "== v6 step 15: manufacturing clean-up"
echo "-- dangling tracks / vias (DRC decides)"
for round in $(seq 1 40); do
    drc
    n=$(python3 -c "import json, os; k = set(open('$W/keep').read().split()) if os.path.exists('$W/keep') else set(); print(sum(1 for v in json.load(open('$W/drc.json'))['violations'] if v['type'] in ('track_dangling', 'via_dangling') for i in v['items'] if i['uuid'] not in k))")
    [ "$n" = 0 ] && break
    echo "round $round: $n flagged"
    tools/p2k/bin/kipy tools/v6/v6_15_fab_cleanup.py dangling "$W/drc.json" "$W/keep"
done
echo "-- kept dangling tracks cut back to their link point"
tools/p2k/bin/kipy tools/v6/v6_15_fab_cleanup.py trim "$W/keep"
drc
echo "-- U16, reference labels, fiducials"
tools/p2k/bin/kipy tools/v6/v6_15_fab_cleanup.py finish
drc
python3 - "$W/drc.json" <<'EOF'
import collections, json, sys
d = json.load(open(sys.argv[1]))
print("-- DRC after the clean-up:", dict(collections.Counter(v["type"] for v in d["violations"])),
      "unconnected", len(d.get("unconnected_items", [])))
EOF
