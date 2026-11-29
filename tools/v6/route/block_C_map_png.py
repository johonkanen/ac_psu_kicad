#!/usr/bin/env python3
"""PNG of block_C_map.py output (system python3 with PIL): blocked cells grey, free white, a 1 mm grid (5 mm red).

  python3 block_C_map_png.py OUT [OUT2 ...]   -> OUT.png each
"""
import json
import sys

from PIL import Image, ImageDraw

for o in sys.argv[1:]:
    m = json.load(open(o + ".json"))
    raw = open(o + ".raw", "rb").read()
    nx, ny, s = m["nx"], m["ny"], m["step"]
    im = Image.new("RGB", (nx, ny), "white")
    px = im.load()
    for j in range(ny):
        for i in range(nx):
            if raw[j * nx + i]:
                px[i, ny - 1 - j] = (110, 110, 110)
    sc = max(1, int(1400 / nx))
    im = im.resize((nx * sc, ny * sc), Image.NEAREST)
    d = ImageDraw.Draw(im)
    W, H = im.size
    for k in range(int(m["x0"]) - 1, int(m["x0"] + nx * s) + 2):
        i = (k - m["x0"]) / s * sc
        if 0 <= i < W:
            d.line([(i, 0), (i, H)], fill=(255, 0, 0) if k % 5 == 0 else (255, 210, 210), width=1)
    for k in range(int(m["y0"]) - 1, int(m["y0"] + ny * s) + 2):
        j = H - 1 - (k - m["y0"]) / s * sc
        if 0 <= j < H:
            d.line([(0, j), (W, j)], fill=(255, 0, 0) if k % 5 == 0 else (255, 210, 210), width=1)
    im.save(o + ".png")
    print(o + ".png", im.size)
