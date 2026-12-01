#!/usr/bin/env python3
"""Test board for final_E.py's pad check (kipy): moves R22 (its pad 2 is in final_E_copper.csv) 0.1 mm east.

  kipy final_E_padtest.py IN.kicad_pcb OUT.kicad_pcb
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
fp = b.FindFootprintByReference("R22")
p = fp.GetPosition()
fp.SetPosition(pcbnew.VECTOR2I(p.x + pcbnew.FromMM(0.1), p.y))
pcbnew.SaveBoard(sys.argv[2], b)
print("final_E_padtest: R22 moved 0.1 mm east ->", sys.argv[2])
