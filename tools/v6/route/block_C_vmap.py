#!/usr/bin/env python3
"""Via map (kipy): where geo.Ctx.via_ok accepts a via of a net (development tool of block C, block_C.md).
Writes OUT.raw + OUT.json for block_C_map_png.py (1 = no via).

  kipy block_C_vmap.py BOARD(refilled) NET X0 Y0 X1 Y1 STEP OUT [VIA_PIERCE,NETS]
"""
import json
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo  # noqa: E402

brd, net, x0, y0, x1, y1, st, out = sys.argv[1:9]
x0, y0, x1, y1, st = map(float, (x0, y0, x1, y1, st))
b = pcbnew.LoadBoard(brd)
cx = geo.Ctx(b)
if len(sys.argv) > 9:
    cx.via_pierce = set(sys.argv[9].split(","))
nx, ny = int(round((x1 - x0) / st)) + 1, int(round((y1 - y0) / st)) + 1
blk = bytearray(nx * ny)
for j in range(ny):
    for i in range(nx):
        if cx.via_ok(net, x0 + i * st, y0 + j * st) is None:
            blk[j * nx + i] = 1
open(out + ".raw", "wb").write(bytes(blk))
json.dump(dict(nx=nx, ny=ny, x0=x0, y0=y0, step=st), open(out + ".json", "w"))
