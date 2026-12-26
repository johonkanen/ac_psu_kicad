#!/usr/bin/env python3
"""v6 step 27 (run once, kipy): the values of tools/v6/v6_parts.py VALUES_27 on the board (no copper change).

  tools/p2k/bin/kipy tools/v6/v6_27_values.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v6_parts as V  # noqa: E402
from v6_edit import Board  # noqa: E402

b = Board(8700)
for ref, (old, new, note) in V.VALUES_27.items():
    if b.comps[ref]["value"] != new:
        raise SystemExit(f"{ref}: the schematic says {b.comps[ref]['value']}, not {new}")
    if b.fp(ref).GetValue() == new:
        raise SystemExit("v6 step 27: already applied")
    b.set_value(ref, new)
b.save("v6 step 27: 1.8 V references, 820R filters at the multiplexer")
