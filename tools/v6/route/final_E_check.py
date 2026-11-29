#!/usr/bin/env python3
"""Final pass of block E: numbers from a kicad-cli DRC JSON report (stdlib).

  python3 final_E_check.py DRC.json [--list]

Open connections on the whole board (each end with its block), DRC errors by type (courtyard overlaps apart) and
dangling items inside E (blocks.block_of == "E").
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


def main():
    d = json.load(open(sys.argv[1]))
    opens = d["unconnected_items"]
    inE = [u for u in opens if any(block_of(*pos(i)) == "E" for i in u["items"])]
    err = collections.Counter()
    errs, dang = [], []
    for v in d["violations"]:
        if v["type"] in ("track_dangling", "via_dangling"):
            if any(block_of(*pos(i)) == "E" for i in v["items"]):
                dang.append(v)
        elif v.get("severity") == "error" and v["type"] != "courtyards_overlap":
            err[v["type"]] += 1
            errs.append(v)
    print(f"final_E: open whole board {len(opens)}, touching E {len(inE)}, DRC errors {sum(err.values())} "
          f"({', '.join(f'{k} {n}' for k, n in err.items()) or '-'}), dangling in E {len(dang)}")
    if "--list" in sys.argv:
        for u in opens:
            print("   open", net(u), " | ".join(f"{i['description'][:60]} @({pos(i)[0]:.2f},{pos(i)[1]:.2f})"
                                               f"[{block_of(*pos(i))}]" for i in u["items"]))
        for v in errs + dang:
            print("  ", v["type"], " | ".join(f"{i['description'][:60]} @({pos(i)[0]:.2f},{pos(i)[1]:.2f})"
                                               for i in v["items"]))


if __name__ == "__main__":
    main()
