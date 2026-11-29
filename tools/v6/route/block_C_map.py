#!/usr/bin/env python3
"""Free-space map of one layer for a track of a net (kipy): where geo.Grid lets a track centre go. Development tool
of block C (block_C.md): writes OUT.raw + OUT.json; block_C_map_png.py turns them into a PNG.

  kipy block_C_map.py BOARD(refilled) LAYER NET W X0 Y0 X1 Y1 STEP OUT [PIERCE,NETS]
"""
import json
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo  # noqa: E402

brd, L, net, w, x0, y0, x1, y1, st, out = sys.argv[1:11]
b = pcbnew.LoadBoard(brd)
cx = geo.Ctx(b)
if len(sys.argv) > 11:
    cx.pierce = set(sys.argv[11].split(","))
g = geo.Grid(cx, geo.LAYERS[L], (float(x0), float(y0), float(x1), float(y1)), float(w), net, step=float(st))
open(out + ".raw", "wb").write(bytes(g.blk))
json.dump(dict(nx=g.nx, ny=g.ny, x0=float(x0), y0=float(y0), step=float(st)), open(out + ".json", "w"))
