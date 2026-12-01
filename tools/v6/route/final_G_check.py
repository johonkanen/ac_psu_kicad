#!/usr/bin/env python3
"""Final pass G: open connections of a kicad-cli DRC JSON report, one line each, with the block of each end (stdlib).

  python3 final_G_check.py DRC.json [--list]
"""
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blocks import block_of  # noqa: E402


def pos(i):
    return i["pos"]["x"], -i["pos"]["y"]


def net(u):
    d = u["items"][0]["description"]
    return d.split("[")[-1].split("]")[0] if "[" in d else "?"


d = json.load(open(sys.argv[1]))
un = d["unconnected_items"]
c = collections.Counter(net(u) for u in un)
print(f"open {len(un)}: " + ", ".join(f"{n} {k}" for n, k in c.most_common()))
if "--list" in sys.argv:
    for u in un:
        print("   ", " | ".join(f"{i['description'][:64]} @({pos(i)[0]:.2f},{pos(i)[1]:.2f}) {block_of(*pos(i))}"
                              for i in u["items"]))
