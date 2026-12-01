#!/usr/bin/env bash
# Run every case of a case file, a few at a time, then merge. CPUS and JOBS limit the load
# (default: logical CPUs 0-9 = five performance cores of the i9-13900K, five cases at once).
set -eu
cd "$(dirname "$0")/../.."
cases=$1
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python3 -c "import json,sys; print('\n'.join(c['name'] for c in json.load(open(sys.argv[1]))['cases']))" "$cases" |
  taskset -c "${CPUS:-0-9}" xargs -P "${JOBS:-5}" -I{} python3 tools/review/copper_loss.py "$cases" {}
taskset -c "${CPUS:-0-9}" python3 tools/review/copper_loss.py "$cases" --merge
