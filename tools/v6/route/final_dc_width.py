#!/usr/bin/env python3
"""Effective copper width of the DC+ link at J31 on a refilled board (kipy).

  kipy final_dc_width.py BOARD

North-south leg (y -55.5 .. -47.5, from J31's tongue up to the C10 row): the narrowest horizontal cut through the
link zone's fill, per layer. In1 east-west leg (x 23 .. 31, under pour 5 to the via field): the narrowest vertical
cut. Cuts sampled every 0.1 mm; a cut counts every fill piece the line crosses inside the zone's outline.
"""
import sys

import pcbnew

F, T = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
NAMES = {"F.Cu": "v6 final DC+ link F.Cu J31", "In1.Cu": "v6 final DC+ link In1.Cu J31"}


def cut(fill, a, c, n=600):
    """length of the segment a-c inside fill (sampled)"""
    inside = 0
    for k in range(n + 1):
        x = a[0] + (c[0] - a[0]) * k / n
        y = a[1] + (c[1] - a[1]) * k / n
        if fill.Contains(pcbnew.VECTOR2I(F(x), F(-y))):
            inside += 1
    L = ((c[0] - a[0]) ** 2 + (c[1] - a[1]) ** 2) ** 0.5
    return L * inside / (n + 1)


for layer, name in NAMES.items():
    L = b.GetLayerID(layer)
    z = [z for z in b.Zones() if z.GetZoneName() == name][0]
    fill = z.GetFilledPolysList(L)
    best = min((cut(fill, (8.0, y / 10), (25.0, y / 10)), y / 10) for y in range(-555, -474))
    print(f"final_dc_width: {layer}: north-south leg narrowest {best[0]:.2f} mm at y {best[1]:.1f}")
    if layer == "In1.Cu":
        best = min((cut(fill, (x / 10, -53.0), (x / 10, -34.0)), x / 10) for x in range(230, 311))
        print(f"final_dc_width: {layer}: east-west leg narrowest {best[0]:.2f} mm at x {best[1]:.1f}")
