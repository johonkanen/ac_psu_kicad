# Final pass G (aux flyback) + ISOPGND tongues at J38: replay script, 2026-11-29

Branch `final-G`, cut from `v6-baseboard` 055bd19 (all blocks integrated, 14 open, check_all passing). Nothing was
pushed. The replay was tested on a fresh 055bd19 board (`git show 055bd19:kicad/ac_psu.kicad_pcb`).

**Verdict.** Five of the six items are done. Four of G's five opens are closed, and the J38 tongues are widened.
The DC+ tie (item 5) is **not closed**, because bus band and pour 5 do not meet anywhere. Closing it means taking
copper from another net (PGND F.Cu pour 7), so it is proposal 1. That proposal was tested on a scratch board: it
closes DC+ with DRC 0, no new high-voltage pairs and every check OK, but its neck is about 7.5 mm, under the 10 mm
target. The replayed board passes everything:

- Open connections, whole board: 14 -> **10**. The 9 left besides DC+ are E's (GND x 2, CTRLGND_A, ADA3, CLK1,
  PWM_TRANS3, GPIO_BYPASS_RLY, ADCLK) and E / D's (GPIO_BYPASS_RLY_ISO).
- DRC: 0 copper errors, parity 0. The 35 accepted courtyard overlaps are unchanged.
- domain_gaps OK, check_layout OK, check_layout_v6 OK, assign_nets --check OK (0 shorts, 0 orphans, 0 opens).
- check_all.sh: **ALL CHECKS PASSED** (`reports/v6/blocks/final_G_check_all.log`), run with the replay applied
  (refilled) and the rows appended to `lib/v6_copper.csv`. All rewritten files were put back to 055bd19 afterwards.

## Results

| # | Item | Result | How / why |
|---|---|---|---|
| 1 | ISOGND C94-2 -> T1-9 group | **closed** | B.Cu, 0.5 mm, 10.9 mm: down x 96.75 east of D15 (AUX_W2) into the 0.8 mm T1-9 / R109-2 / C116-2 track at (95.9, -34.55) |
| 2 | ISOGND U8 pours -> card I plane | **closed** | In1 ISOGND zone "v6 final G ISOGND bridge In1" (x 94.5 ... 97.4, y -13.6 ... -9.0, priority 91) joins "v4 fix 1" (U8's In1 ISOGND) to "v5 card I In1.Cu ISOGND". It is a zone, not a track, because In1 is a ground-plane layer in the card area and check_layout rejects tracks there. |
| 3 | GND C41-2 -> via (73.1, -12.5) | **closed** | C41-2's B.Cu stub went on to (76.5, -12.0), then a via into the In2 / In4 "GND north" zones (the via the stub was made for was missing). It lies 3.1 mm south of C41 so that it clears the AUX_ST2 pads (high voltage) by 2.5 mm. |
| 4 | 5V E In2 -> G In3 | **closed** | From E's In2 end (64.3, -24.514), a via at (65.35, -23.15), then In3 east at y -24.55 to G's run at (70.1, -24.55). The via is off x 64.3 because a dead GND In1 stub of E lies along x 64.3 (left alone, it is E's). G's dead In3 diagonal to (67.0, -21.45) is deleted. |
| 5 | DC+ band <-> pour 5 | **open** | They do not meet. The nearest gaps are 9.5 mm below pour 5 (J22, C's PWM via rows, C150 / C151) and about 6 mm at J33's tongue (J34's 2.5 mm circle, G's GND via (71.15, -54.3), C111 / T1-11). Proposal 1. |
| 6 | ISOPGND tongues at J38 | **done** | Zones "v6 final G ISOPGND tongue J38 F.Cu / In2.Cu / In4.Cu" (x 21 ... 26, y 44.9 ... 48.6, priority 7, clearance 2.5) cover both south pins. Block D's four 1.5 mm In2 / In4 links are deleted. D's F.Cu bond from J38's south-east pin into pour 8 is kept. |

| | 055bd19 | replayed |
|---|---|---|
| Open, whole board | 14 | **10** |
| DRC copper errors / parity | 0 / 0 | **0 / 0** |
| Pour islands (`islands.py`) | 78 on 74 pour layers | 82 on 78. The 4 new zones have 1 island each; no existing pour changed (islands.py prints the new zones as "None -> 1") |
| High-voltage pairs (`block_A_hv.py --all`) | **126** | **126**, the same pairs (diffed with `-v`) |
| domain_gaps / check_layout / check_layout_v6 / assign_nets | OK | **OK** |
| check_all.sh | passes | **ALL CHECKS PASSED** |

## How to replay

```
tools/p2k/bin/kipy tools/v6/route/final_G.py [--board IN] [--out OUT] [--dry]   # default kicad/ac_psu.kicad_pcb in place
kicad-cli pcb drc --refill-zones --save-board ...                                # refill: final G adds 4 zones
```

- `final_G.py` (seed 6900) replays `final_G_copper.csv` (41 rows):
  - 5 pads (C94-2, C41-2, J38's two south pins) — a moved pad or changed net refuses the replay;
  - 5 kept tracks and 9 kept zones the new copper joins (the fix-1 / card I In1 ISOGND, the GND north zones, pours
    15 / 22, the three ISOPGND bus zones);
  - 5 dead tracks (deleted), 10 tracks and 2 vias (locked), 4 zones.
- Fence: every new track end, via and zone vertex lies in G or in one of two windows: E's side of item 4 (x 62.5 ...
  67, y -27.5 ... -20.5) and the J38 tongue (x 21 ... 26, y 44.9 ... 48.6).
- No part moves, no keep-outs, no rule areas. Every via has a track to a pad of its net (GND via -> C41-2; 5V via ->
  E's 5V run and G's 5V run).
- Run on the replayed board, it refuses (9 items missing).
- `tools/v6/route/final_G_chain.sh` runs the whole chain, and its log is `reports/v6/blocks/final_G_chain.log`:
  - base refill and checks;
  - `final_G_make.py`, which draws the design with geo.Ctx / block_D_maze and writes the CSV;
  - replay on a fresh board, then `block_D_same.py`: replay = drawn board, 5740 / 5740 items, 136 / 136 zones;
  - a second replay, which refuses;
  - checks on the refilled replay, including the high-voltage pair diff;
  - renders and `final_G_rows.py`.
- Heavy jobs wait for 6 GB and take `~/.cache/ac_psu_heavy.lock`. The chain never writes `kicad/ac_psu.kicad_pcb`.
- Helper scripts: `final_G_drc.sh` (refill + DRC + parity in `build/finalG/drc/`), `final_G_check.py` (open list with
  block of each end), `final_G_render.sh`.

## Proposals (need sign-off)

1. **DC+ link at AFE leg 1 (J31's tongue), F.Cu.** Add a DC+ F.Cu zone "v6 proposal DC+ link F.Cu J31" with priority
   25 (above PGND F.Cu pour 7's 24) and clearance 2.5. Outline: (9, -57) (18.5, -57) (18.5, -52) (22.5, -52)
   (22.5, -44) (24, -44) (24, -40.5) (9, -40.5). It overlaps pour 5's lobe (x 21.6 ... 31.8, down to y -46) and J31's
   band tongue (x 8.5 ... 18.5, from y -56).
   - **Tested on a scratch board** (the replay + this zone, refilled; `build/finalG/p1.kicad_pcb`):
     - DC+ closes, so open goes 10 -> 9;
     - DRC 0 copper errors, parity 0;
     - high-voltage pairs 126, unchanged;
     - domain_gaps, check_layout and check_layout_v6 OK;
     - pour 7 stays one island.
   - **Cost:** PGND pour 7 loses its south-east part, 611 -> 413 mm² (x 6.5 ... 19.6, y -40.5 ... -57). C10-1 and the
     J32 / C11-2 PGND pads keep their B.Cu pour 0 / In2 band links.
   - **Neck:** about 7.5 mm of F.Cu between J21's 2.5 mm ring and C10-1's (y -52 ... -57), under the 10 mm of
     V6_PLAN §5. Two ways to double it on In1:
     - an In1 DC+ zone in the same outline, which is free on In1 below the GPIO_BYPASS_RLY lane at y -39.3, plus
       stitching vias in the overlap with pour 5. Each via needs a fill keep-out in PGND B.Cu pour 0 (2.5 mm);
     - moving C10 a few mm east.
   - Renders: `P1_before_F.Cu.png` / `P1_dc_link_F.Cu.png`.
2. **DC+ link at J33's tongue (rejected as the main link).** Moving G's GND via (71.15, -54.3) and its B.Cu stub to
   C112-2 opens about 3 mm of F.Cu and 1.5 mm of In1 between J34's 2.5 mm circle and G's aux input (C111, T1-11,
   the AUX_DRAIN In1 zone). That is far too narrow for the bus current.
3. **DC+ link below pour 5 (x 40 ... 48, In1).** This would need C's six J22 / J23 PWM vias (43.45 ... 46.7,
   -59.95 ... -62.95) moved out. It gives at most 8 mm on In1, the thin inner copper only, because F.Cu is crossed by
   the 5V run at y -63.65 and In3 by the PWM lanes. Not recommended.
4. **E's dead GND In1 stub** (64.3, -24.514) -> (64.3, -19.751) -> (63.715, -19.166), 0.152 mm, dangling, in E. It is
   left for E's helper to delete.

## Renders (refilled replayed board, `reports/v6/blocks/final_G/`, one per copper layer)

- `G_iso_*`: x 86 ... 100, y -38 ... -4. On B.Cu, the new 0.5 mm ISOGND line runs from C94-2 down x 96.75 into the
  T1-9 track. On In1, the bridge zone fills between the card plane and U8's fix-1 pour; the neck beside the 5V_ISOL
  via is about 2.7 mm wide.
- `G_west_*`: x 60 ... 82, y -28 ... -4. On B.Cu, C41-2's line runs down to the new via, which lands in the In2 GND
  north fill. On In3, the 5V link runs at y -24.55, and the old diagonal is gone.
- `G_j38_*`: x 15 ... 33, y 39 ... 53. On F / In2 / In4, J38's four pins sit in solid ISOPGND copper 5 mm wide. On
  F.Cu, D's bond down into pour 8 is still there.
- `G_dc_*`: x 30 ... 90, y -70 ... -40. Pour 5 and the band, unchanged: the gap the DC+ open sits in.
- `P1_*`: proposal 1 on F.Cu, before and after.

## Integration rows

`reports/v6/blocks/final_G_copper_rows.csv` (lib/v6_copper.csv format) has 21 rows:
- 16 `unrouted,*`: one per straight leg of new copper (half the width + 0.5 mm), one per via, one per new zone
  (its outline);
- 5 `area,<layer>`: the deleted tracks, with a 0.5 mm margin.

No cluster spanned two rows. The Gerber round trip passed with these rows on the first run, so no cover row was
needed.

## What was wrong in the brief

1. **"Stitch them with vias and/or a short zone overlap where they meet": the pours do not meet.** The band's tongues
   are at J31 (x 8.5 ... 18.5), J33 (72.4 ... 82.4) and J35 (109.2 ... 116), and its top edge is at y -66.5. Pour 5
   ends at y -57 (x 42.9 ... 62.1) and at x 69.08. STATUS / v6_4_pours said "tongues ... into DC+ F pour 5", but no
   tongue reaches pour 5. The tie needs new copper across 6 ... 9.5 mm through J22, J34, C's via rows or PGND pour 7.
2. **The high-voltage count at 055bd19 is 126, not 127** (`block_A_hv.py --all` on the refilled 055bd19 board).
3. **Item 2 cannot be a track:** In1 / In4 are ground-plane layers in the card area (check_layout rejects tracks
   there), so the link is a small In1 zone.
4. **Item 3** was a missing via, not a missing route. The via also cannot sit at the stub end (76.5, -8.9), because
   that point is 1.4 mm from the AUX_ST2 pads (high voltage).
5. **Item 4:** G's In3 west end (67.0, -21.45) and E's In2 end (64.3, -24.514) were 4 mm apart on different layers.
   E's dead GND In1 stub on x 64.3 keeps a via off E's end.
6. **Shared lock:** check_all took about 40 minutes, mostly the Gerber round trip.
