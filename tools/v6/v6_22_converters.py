#!/usr/bin/env python3
"""v6 step 22 (run once, kipy): U29 / U30 are the LS package of the 5 V -> 12 V converter (design review 2026-12-23).

  tools/p2k/bin/kipy tools/v6/v6_22_converters.py

The hole pattern on the board (pins 1, 2, 4, 6 on 2.54 mm: Vin, GND, 0V, +Vo) is that of the B0512LS-1WR3; the part
number in the lists was the B0512S-1WR3, whose four pins stand side by side in another order. The pads stay where they
are (holes 0.9 -> 1.0 mm); the body is 19.6 mm long instead of 11.6 mm and off centre, so on the bottom side
1. U29: C161 goes to the free side of pins 4 / 6, R55 and C64 west / south of the body, C71 / C73 0.4 mm west;
2. U30: C162 1.3 mm south and 1.2 mm east, clear of the body end.
Coordinates: IPC frame (Y up), mm.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v6_edit import Board, P, cut, move, swap  # noqa: E402

b = Board(8200)
swap(b, ["U29", "U30"], "ac_psu:Converter_DCDC_B05xxLS-1WR3_SIP-4")


def place(ref, want):
    """Move / turn a two-pad part so that its pads land on want = {pin: (x, y)}."""
    for rot in (0, 90, 180, 270):
        p = move(b, ref, rot=rot)
        b.log.pop()
        dx, dy = want["1"][0] - p["1"][0], want["1"][1] - p["1"][1]
        if abs(want["2"][0] - p["2"][0] - dx) < 0.03 and abs(want["2"][1] - p["2"][1] - dy) < 0.03:
            return move(b, ref, d=(dx, dy))
    raise SystemExit(f"{ref}: no angle fits {want}")


# U29: C161 (12 V output) east of pins 4 / 6; +12 V now runs through it
sdm = "SDM_RAW_VOLTAGE"
cut(b, sdm, "B.Cu", [((-22.45, -70.55), (-22.45, -66.05)), ((-23.10, -71.20), (-22.45, -70.55)),
                     ((-29.20, -72.45), (-29.20, -70.50)), ((-29.20, -70.50), (-28.45, -69.75)),
                     ((-28.45, -69.75), (-28.45, -66.25)), ((-28.45, -66.25), (-29.20, -65.50))])
place("C161", {"2": (-21.60, -70.09), "1": (-20.05, -70.09)})
b.track("B.Cu", [(-23.50, -70.09), (-21.60, -70.09)], 0.3, "SHUNT1")
b.track("B.Cu", [(-22.45, -66.05), (-22.45, -67.70), (-20.05, -70.10)], 0.3, sdm)
b.track("B.Cu", [(-20.05, -70.09), (-20.05, -70.80), (-20.55, -71.30), (-23.00, -71.30), (-23.10, -71.20)], 0.3, sdm)
b.track("B.Cu", [(-29.20, -72.45), (-29.20, -71.20)], 0.2, sdm)
for r in ("C71", "C73"):
    move(b, r, d=(-0.4, 0.0))
# R55 (U5 data, series) and C64 (U5 VDD2)
n55 = "Net-(U5-MDAT)"
cut(b, "MDATA", "B.Cu", [((-27.49, -76.00), (-26.30, -76.00))])
cut(b, n55, "B.Cu", [((-29.30, -76.60), (-28.70, -76.00)), ((-29.30, -78.30), (-29.30, -76.60)),
                     ((-30.30, -79.30), (-29.30, -78.30)), ((-28.70, -76.00), (-28.51, -76.00))])
place("R55", {"1": (-30.32, -78.00), "2": (-29.30, -78.00)})
b.track("B.Cu", [(-29.30, -78.00), (-28.30, -78.00), (-26.30, -76.00)], 0.2, "MDATA")
b.track("B.Cu", [(-30.32, -78.00), (-30.32, -79.28), (-30.30, -79.30)], 0.2, n55)
cut(b, "GND", "B.Cu", [((-27.52, -82.30), (-27.52, -78.50))])
cut(b, "VCC", "B.Cu", [((-28.48, -78.50), (-29.00, -79.40))])
place("C64", {"2": (-29.40, -80.35), "1": (-29.40, -81.31)})
b.track("B.Cu", [(-29.00, -79.40), (-29.40, -79.80), (-29.40, -80.35)], 0.3, "VCC")
b.track("B.Cu", [(-29.40, -81.31), (-29.40, -82.30)], 0.3, "GND")

# U30: C162
cut(b, "5V_ISOL", "B.Cu", [((-58.23, 45.40), (-58.25, 47.58))])
cut(b, "ISOGND", "B.Cu", [((-59.77, 45.40), (-59.77, 49.45))])
place("C162", {"1": (-57.00, 44.10), "2": (-58.54, 44.10)})
b.track("B.Cu", [(-57.00, 44.10), (-57.00, 46.35), (-58.25, 47.58)], 0.3, "5V_ISOL")
b.track("B.Cu", [(-58.54, 44.10), (-59.77, 45.33), (-59.77, 49.45)], 0.3, "ISOGND")
for ref, x, y in (("C161", -18.2, -68.9), ("R55", -31.9, -78.0), ("C64", -30.4, -80.9), ("C162", -57.8, 42.9), ("C73", -26.2, -68.5)):
    t = b.fp(ref).Reference()
    t.SetPosition(P(x, y))
    t.SetTextAngleDegrees(90 if ref == "C64" else 0)
b.save("v6 step 22: U29 / U30 in the LS package, five small parts clear of their bodies")
