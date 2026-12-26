#!/usr/bin/env bash
# TI's SPICE models of the op-amps (TI's copyright, so not in the repository) -> sim/measurement/models/ (ignored by git)
set -eu
cd "$(dirname "$0")"; mkdir -p models; cd models
get() { [ -s "$2" ] && return; d=$(mktemp -d); curl -sfL -m 60 -A "Mozilla/5.0" -o "$d/a.zip" "https://www.ti.com/lit/zip/$1"; unzip -qo "$d/a.zip" -d "$d"; cp "$(find "$d" -iname "$2" | head -1)" "$2"; chmod u+w "$2"; rm -r "$d"; }
get sbom280 OPAx350.LIB      # OPA2350 (U1, U7, U25, U26)
get sbom976 TLV316.LIB       # TLV316 (U2, U12, U14)
ls -l
