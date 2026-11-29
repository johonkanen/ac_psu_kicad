# Block E final pass (control-card area): replay script, 2026-11-29

Branch `final-E`, cut from `v6-baseboard` 055bd19 (all blocks integrated, 14 open). Nothing was pushed. The replay was
tested on a fresh 055bd19 board (`git show 055bd19:kicad/ac_psu.kicad_pcb`).

**Verdict.** 8 of E's 9 open connections are closed by the replay. The 9th, CLK1, and item 10 (the J26 port swap) each
need another net's copper redrawn, so they are delivered as two proposals. Both proposals are drawn, replayable
(`--with p5,p10`) and checked, but they are not applied by default.

On the replayed board:
- Whole-board open count: 14 -> **6**.
- DRC: 0 copper errors, parity 0.
- Islands: not worse. domain_gaps, check_layout, check_layout_v6 and assign_nets: OK.
- High-voltage pairs: 126 -> 126.
- check_all: ALL CHECKS PASSED (log `reports/v6/blocks/final_E_check_all.log`). It ran with the replay applied and
  refilled and the rows appended to `lib/v6_copper.csv`. Both files, and the reports check_all rewrites, were put
  back to 055bd19 afterwards.

With both proposals applied the open count is **5**, and the same checks pass.

No part moved. No keep-out was added. No other net's copper was touched by the default replay.

## Items

| # | Net | Result | How / why |
|---|---|---|---|
| 1 | GND, U11-5 | **closed** | U11-5 was joined only to its own two dangling F.Cu stubs. Fix: a 0.25 mm F.Cu link U11-5 -> U11-6, the same as the existing U11-6 -> U11-7 link. The 3 stub pieces are deleted. |
| 2 | GND, pour 19 / pour 19 part 2 | **closed** | A via in pour 19 at (104.6, -42.2), then 0.4 mm B.Cu (5.3 mm) to U9-2, the TH pad in part 2. The dangling In1 stub on U9-2 is deleted. |
| 3 | CTRLGND_A, U19-3 | **closed (via in pad)** | U19-3 is tied to U19-4 only. The bottom-fan lanes form a closed loop round U19's C row. The maze found no via site inside the loop outside the pads (18 k states searched on B / F / In3), and `drawlib.end_via` found none within 3 mm. So there is a via in U19-4's pad at (64.285, 30.8), 0.05 mm from the pad centre, tied to the pad by a track, into the In1 / In4 CTRLGND_A planes. |
| 4 | ADA3 | **closed** | 14.8 mm, 2 vias: F.Cu west of U1's group, B.Cu, then F.Cu into the kept run to U11-12. The direct F.Cu diagonal (5.4 mm) would close R22-2 in, and then ADCLK has no way in, so ADCLK is drawn first. The kept stub that ended at (53.639, 1.561) is deleted. |
| 5 | CLK1 | **open -> proposal 1** | R87 is a 0.5 mm-pitch array. R87-3 can only leave north. The room between the array and the C\|P barrier strip (y 5.8) holds one lane, and SDATA1 (R87-2) uses it. A via in R87-3's pad does not fit: the 0.45 mm minimum via is 0.125 mm from R87-2 / R87-4. |
| 6 | PWM_TRANS3 | **closed** | 76.3 mm, 4 vias. From U13-15's stub: In3 beside TRANS2, an F.Cu hop over REF_1V65's In3 line, In3 SW, then a via at (46.95, -21.3) north of the DC+ pour 5 edge. From there In2 down the free In2 band east of the four In2 port lanes, on through C to C's via (46.7, -62.95). **C's 16 mm In3 run (port -> via) is redrawn on In2 on the same path.** Why: the port lies under the F.Cu DC+ pour 5, where no via is possible, and E's In3 lane fan closes the In3 room round it. The maze reached 780 mm2 from the port on In3 and none of it connects north. |
| 7 | GPIO_BYPASS_RLY | **closed** | 31.3 mm F.Cu, no via, from the kept v4 via (45.52, -22.04) up x 45.5 to U15-12. The dangling F.Cu stub on that via is deleted. |
| 8 | ADCLK | **closed** | 25.9 mm, 3 vias: from the kept In2 end, a via west of the card at (41.8, -17.7), B.Cu, In3, then F.Cu into R22-2. |
| 9 | GPIO_BYPASS_RLY_ISO | **closed** | 16.0 mm, 2 vias: B.Cu off U19-15, In3 (free since block D deleted the sdm reserves), then a via at D's end (62.2, 46). |
| 10 | Port swap TRANS4 / LO_SEC / HI_SEC | **not applied -> proposal 2** | The swap with straight D runs is drawn. It cannot go in without redrawing E's 15V_ISO link from its port (95.0, 46) to J26-6. That link and 5V_ISOL's B.Cu run wall J26-1 / -3 / -5 in on B.Cu, and In3 there carries the tap bundle. The link is not redundant: deleting it opens 15V_ISO. |

| Check (refilled, project rules) | 055bd19 | replay (main) | main + p5 + p10 |
|---|---|---|---|
| Open, whole board | 14 | **6** | **5** |
| Open touching E | 10 | 2 (CLK1; 5V E-G, which is G's) | 1 (5V E-G) |
| DRC copper errors / parity | 0 / 0 | **0 / 0** | **0 / 0** |
| Dangling (whole board) | 34 | 24 | 24 |
| Islands (`islands.py`) | 78 on 74 | **78 on 74**, none worse | **78 on 74**, none worse |
| domain_gaps | OK | **OK** | **OK** |
| check_layout / check_layout_v6 | OK / OK | **OK / OK** | **OK / OK** |
| assign_nets --check | OK (11 v5 opens pending GUI) | **OK** (5) | **OK** (4) |
| HV pairs, whole board (`block_A_hv.py --all`) | 126 | **126** | **126** |
| check_all.sh (replay applied, rows appended) | passes | **ALL CHECKS PASSED** | not run |

The 6 opens left after the main replay:
- **G:** ISOGND x2 and GND at G.
- **C / F:** DC+ bus band to pour 5.
- **5V:** E's In2 stub (63.57, -18) to G's In3 run (G's port, the other helper's).
- **CLK1:** proposal 1.

## How to replay

```
tools/p2k/bin/kipy tools/v6/route/final_E.py [--board IN] [--out OUT] [--dry] [--with p5,p10]
kicad-cli pcb drc --refill-zones --save-board ...          # refill
```

- **Data.** `final_E.py` uses the fixed seed 7100. Its data is `final_E_copper.csv`: 8 pad, 6 needtrack, 2 needvia,
  4 needzone, 10 deadtrack, 53 track and 13 via rows. With `--with p5` / `--with p10` it also applies
  `final_E_p5_copper.csv` / `final_E_p10_copper.csv`, in that order.
- **Pad check.** Every pad the new copper lands on is checked for reference, number, net and position (0.01 mm). The
  check was tested by moving R22 0.1 mm: the run refuses.
- **Kept-copper check.** Every track, via and zone (by name) the new copper joins, and every dead piece, must exist.
  A second run on the replayed board refuses: 10 items are missing.
- **Fence.** No new point in G. In C only PWM_TRANS3. In D only on y = 46, except D's J26 runs and 15V_ISO with p10.
  No In1 / In4 track inside the card outline.
- **Changes.** The main CSV deletes 10 tracks and adds 53 tracks and 13 vias, all locked. No zones, keep-outs or part
  moves.
- **Chain.** `tools/v6/route/final_E_chain.sh` runs, in order:
  1. Base refill and checks.
  2. `final_E_make.py`, which draws and writes the 3 CSVs.
  3. The replay on a fresh board, main only and main + p5 + p10.
  4. `block_D_same.py`: the replay equals the drawn board, 5774 / 5774 items and 132 / 132 zones.
  5. A second run, which refuses, and the moved-pad test, which refuses.
  6. DRC and checks on both replayed boards.
  7. Renders and rows.

  The log is `reports/v6/blocks/final_E_chain.log`. Heavy jobs wait for 6 GB and take the shared lock
  (`final_E_drc.sh` checks a copy in `build/finalE/drc/`). The chain never writes `kicad/ac_psu.kicad_pcb`.
- **Other tools.** The make script reuses `block_D_make.Board` / `Ctx` and `block_D_maze.Maze`. G is a wall on every
  layer. In1 / In4 are walls inside the card outline.

## Proposals (need sign-off)

1. **CLK1, `--with p5`.** This redraws SDATA1's B.Cu lane:
   - 10 SDATA1 B.Cu pieces north of R87 are deleted.
   - SDATA1 leaves R87-2 north and goes west to a new via at (58.05, 5.5), then In3 to its old via at U13-10.
   - CLK1 takes the freed lane: B.Cu from R87-3 east at y 5.5 to a via at (62.2, 5.5), then F.Cu into U13-12.
   - 2 new vias, 5.5 / 5.0 mm. DRC, islands and HV checks are clean (main + p5 + p10 column above).
2. **J26 port swap, `--with p10`.**
   - **New ports on y = 46 (B.Cu):** HI_SEC 86.19, LO_SEC 87.45, TRANS4 88.72, which is J26's pin order.
   - **E side.** Each net leaves its U20 pin on its existing in-pad via on In3. B.Cu just north of the pins carries
     MDATA_DAB / ADCLK_DAB. Each net then changes to B.Cu once:
     - HI_SEC low, at (88.7, 42.3), and west on B.Cu over the other two;
     - LO_SEC at (87.45, 43.75);
     - TRANS4 at (88.72, 45.4), after an In3 run east over LO.
   - **D side.** Three parallel B.Cu runs, 45 degrees, then east, then straight up into J26-1 / -3 / -5. There are no
     vias in D; today TRANS4 has 4 vias in D, LO_SEC and HI_SEC 1 each.
   - **15V_ISO.** E's link from its port (95.0, 46) to J26-6 is redrawn: a via at (95.3, 46.3), then In3 round J26's
     east side, through the room D's old LO_SEC In3 run used, into J26-6. 10.9 mm, 1 via, 0.4 mm.
   - **Deleted:** 44 tracks and 9 vias, which are the three nets' old copper in E and D (the U20 in-pad vias are kept)
     and the 7 old 15V_ISO B.Cu pieces.
   - **Checks:** DRC 0 copper errors, parity 0, islands not worse, HV 126.
3. **Via in pad at U19-4 (CTRLGND_A), applied.** It needs no part move, deletion or keep-out, so it is in the main
   replay. The only via-free alternative is redrawing the bottom-fan lanes round U19's C row.
4. **PWM_TRANS3 in C, applied.** C's In3 run from the port to its via is redrawn on In2 on the same path. This is the
   same net's copper, so it is in the main replay. With it the port layer at (45.5, -46) becomes In2. In C the In2
   run passes 1.2 mm east of TRANS2's In2 run.
5. **Not done, for C / A:** ADCLK's v4 tail in C at (7.884, -47.485) (block_F.md note 2) can now be deleted, since
   ADCLK is joined end to end. It is outside E.

## Renders

`reports/v6/blocks/final_E/` holds the replayed, refilled board (main). `reports/v6/blocks/final_E/proposals/` holds
the board with both proposals. The areas:
- `P_<layer>`: x 40..70, y -26..9.
- `S_In2` / `S_In3`: the TRANS3 In2 run, x 39..60, y -64..-15.
- `U19_<layer>`: x 56..72, y 26..48.
- `U9_F/B`: x 100..113, y -46..-37.
- `J26_<layer>`: x 80..100, y 38..56.

What I saw in them:
- **S_In2:** TRANS3 is a fifth In2 lane east of the four port lanes, down to C's via at J23. It keeps clear of
  C12-2's pad.
- **P_F:** GPIO_BYPASS_RLY runs up the west edge at x 45.5 to U15-12.
- **P_B:** ADCLK's B.Cu diagonal comes from the west via. ADA3's B.Cu leg runs below U1.
- **U19_In3:** GPIO_BYPASS_RLY_ISO's In3 diagonal runs NW to D's end.
- **U9_B:** the short B.Cu link from the pour 19 via to U9-2.
- **proposals/J26_B:** the three parallel runs go straight into J26-1 / -3 / -5. 15V_ISO's B.Cu stub ends on its In3
  via.
- **proposals/J26_In3:** 15V_ISO goes round J26's east side and in from the north.

## Rows for the integration

`reports/v6/blocks/final_E_copper_rows.csv` (lib/v6_copper.csv format, 76 rows) is written by `final_E_rows.py` from
the main CSV. It holds:
- 66 `unrouted,*` rows: one per straight leg of new copper (collinear pieces merged, half width + 0.5 mm) and one per
  via.
- 10 `area,<layer>` rows: the deleted pieces, with a 0.5 mm margin.

`final_E_rows.py --with p5,p10` gives the rows with the proposals.

## What was wrong in the brief

1. **PWM_TRANS3.** On 055bd19, E's copper is only the 2.6 mm F.Cu stub at U13-15 (67.15, 0.6 .. 3.6); the In3 run
   that "stops at (56.95, -38.25)" (block_C.md) is no longer on the board. The port (45.5, -46) on In3 cannot be
   reached from E at all: there are no vias under pour 5, and E's lane fan closes it in. C's run had to move to In2.
2. **Item 10** needs E's 15V_ISO port -> J26-6 link redrawn. The brief said to redraw only the three runs.
3. **CLK1** cannot close without another net's copper: SDATA1 holds R87's only lane, and the project's 0.45 mm
   minimum via rules out a via in R87-3's pad.
4. **High-voltage count.** `block_A_hv.py --all` gives 126 pairs at 055bd19, not 127.
5. **Item 2 (pour 19)** was "joined in block C" per block_E.md, but it was still open on 055bd19.
6. **Item 1:** the island was U11-5 with its own two stubs, not a B.Cu / F.Cu pair of stubs.
7. **Shared lock.** Most elapsed time was spent waiting on other sessions' check_all runs.
