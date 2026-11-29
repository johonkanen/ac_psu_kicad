# Blocks D and D2 (ISO card band, inverter leg B header): replay script, 2026-11-29

Branch `block-D`, cut from `v6-baseboard` cd77700 (blocks E, F, A, B, C and steps 9 - 12 integrated, 44 open). Nothing
was pushed. The replay was tested on a fresh cd77700 board (`git show cd77700:kicad/ac_psu.kicad_pcb`).

**Verdict.** D and D2 are done. Every connection with both ends in D / D2 is closed: 12 open before, 0 after. Of the 15
connections with one end in D, 14 are closed; the last one is GPIO_BYPASS_RLY_ISO, whose E side (U19-15) never reached
its port (E's open). All of E's north ports, F's D2 ports and B's ports are met. The replayed board passes:

- DRC: 0 copper errors, schematic parity 0. The 35 accepted courtyard overlaps are unchanged.
- domain_gaps OK, check_layout OK, check_layout_v6 OK, assign_nets --check OK (0 orphans).
- Pour islands: 78 on 74 pour layers before and after, none worse.
- High-voltage rule: no pair with block D copper. Pairs in D 21 -> 5, whole board 143 -> **127**.
- Open connections on the whole board: 44 -> **15**.
- check_all.sh: ALL CHECKS PASSED (log `reports/v6/blocks/block_D_check_all.log`), run on the replayed, refilled
  board with the rows appended to `lib/v6_copper.csv`; both files were put back to cd77700 afterwards.

No external router run was needed. `block_D_make.py` draws explicit lanes and runs `block_D_maze.py`, a small A* over
several layers with through vias on the `geo.Grid` rasters, so every piece is checked by `geo.Ctx` (2.5 mm HV rule,
domain gaps, pours, keep-outs) before it is added. No part moved. Two fill keep-outs and the deletion of the five sdm
reserve rule areas are needed (proposals 1 - 3).

## Numbers (refilled boards, DRC with the project's .kicad_pro / .kicad_dru beside the board)

| | cd77700 | replayed D |
|---|---|---|
| Open, both ends in D / D2 (`block_of == "D"`) | 12 | **0** |
| Open, one end in D / D2 | 15 | **1** (GPIO_BYPASS_RLY_ISO, E's side) |
| Open, whole board | 44 | **15** |
| DRC copper errors / schematic parity | 0 / 0 | **0 / 0** |
| Pour islands (`islands.py`) | 78 on 74 | **78 on 74**, none worse |
| domain_gaps | OK | **OK** |
| check_layout / check_layout_v6 | OK / OK | **OK / OK** |
| assign_nets --check | OK | **OK**, 0 orphans (v5 opens pending GUI layout 28 -> 11) |
| HV-rule pairs in D (`block_D_hv.py`) | 21 | **5**, all old, none with D copper |
| HV-rule pairs, whole board (`block_D_hv.py --all` = `block_A_hv.py --all`) | 143 | **127** |
| Dangling items in D | 13 | 1 (GPIO_BYPASS_RLY_ISO's end on E's edge, waiting for E) |
| check_all.sh (rows appended, replay applied) | passes | **ALL CHECKS PASSED** |

## How to replay

```
tools/p2k/bin/kipy tools/v6/route/block_D.py [--board IN] [--out OUT] [--dry]   # default: kicad/ac_psu.kicad_pcb in place
kicad-cli pcb drc --refill-zones --save-board ...                                # refill: D adds two fill keep-outs
```

- `block_D.py` uses the fixed seed 6800. Its data is `block_D_copper.csv` (rows: 18 pad, 46 kept-copper, 77 dead
  tracks, 1 dead via, 5 dead rule areas, 171 tracks, 33 vias, 2 keep-outs).
- **Pad check.** 18 pads where new copper lands: J24-1 / -2 / -3 / -4 / -7 / -9, C154 / C155 (both pads), R62-2,
  J25-6, J26-1 / -3 / -5 / -6, J38-1, J40-1; a moved pad or changed net refuses the replay.
- **Kept-copper check.** 30 tracks, 3 vias and 13 zones by name the new copper joins or relies on (the E card planes
  on In1 / In2 / In4, the In4 ISOGND strip, the ISO bus band zones, pours 8 / 8 part 2 / 11). Every dead piece and
  each of the five rule areas (by name and box) must be there. A second run on the replayed board refuses (85 items
  missing).
- **Fence check.** Every new track end and via lies in D / D2 (`block_of == "D"`) or on the west edge x = -38 (B's
  ports); the keep-outs may reach 3 mm past it.
- **Changes.** It deletes 77 pass-1 tracks, 1 via and the 5 sdm reserve rule areas and adds 171 tracks, 33 vias (all
  locked) and 2 fill keep-outs. No zones, no part moves. No via is inside a pad; every via has a track to a pad of
  its net.

`tools/v6/route/block_D_chain.sh` runs the whole chain: base refill and checks, `block_D_make.py` (draws and writes
the CSV), replay on a fresh board, `block_D_same.py` (replay equals the drawn board: 5730 / 5730 items, 131 / 131
zones), a second replay (refuses), checks on the refilled replay, renders and `block_D_rows.py`. Log:
`reports/v6/blocks/block_D_chain.log`. Heavy jobs wait for 6 GB and take `~/.cache/ac_psu_heavy.lock`;
`block_D_drc.sh` checks a copy in `build/blockD/drc/`. The chain never writes `kicad/ac_psu.kicad_pcb`.

## What D / D2 were at the start

- **D2 / J24 (inverter leg B header):** J24's ISOGND pins, C154 / C155 (its 100 nF), 15V_ISO, 5V_ISOL and PWM_Q7 /
  PWM_Q8 were open; J24 and C154 / C155 stand inside the ISODC+ F.Cu pour 11 with 0.15 mm (16 HV pairs).
- **F's tap ports** (U7B--, U2-+, U2--) and R256 / R71's U7A-- / U7A-+ stubs did not reach the column of tap vias
  at x 28.75 (U7B-- had no column via at all).
- **B's ports:** the sigma-delta pair + 3V3_ISO (In4), INDUCTOR_OUTPUT (B.Cu) and 5V_ISOL (In4, D2) ended on x = -38.
- **E's north ports:** PWM_Q7 / Q8, DAB_PWM_LO_SEC / HI_SEC, PWM_TRANS4, MDATA_INU / INU_ADCLK, 15V_ISO had no D
  copper (or pass-1 stubs at old port points).
- **ISOPGND:** J38's south pins were not joined (the bus tongues reach the north pins only); E's pour 8 part 2 had no
  link to the bus.
- **Pass-1 copper** in D's east part (TRANS6 / GPIO / 15V lanes to the corridor under J37, the J25 -> J26 15V and 5V
  links, the In3 tap bundle) closed E's MDATA_INU / INU_ADCLK ports in on B.Cu.

## What the script draws (`block_D_make.py`)

**West / D2**
- INDUCTOR_OUTPUT (HV): B's port (-38, 57.6) B.Cu -> R62-2's west half, 0.3 mm, 2.5 mm from everything.
- 15V_ISO: F's port (16.4, 38) In3 straight north to J24's pass-1 In3 run; C154-1 via In3 onto it.
- ISOGND: F's port (13.27, 38) In1 -> via -> B.Cu to J24-9, round the even column to J24-4 / J24-2; C154-2 / C155-2
  on F.Cu to J24-9; J24-2 north on In3 beside the sigma-delta pair to a via into the In4 strip in the column (this
  joins B / F's ISOGND to E's).
- 5V_ISOL: B's port (-38, 40.6) In4 -> C155-1, C155-1 -> J24-7 (F.Cu).
- Taps: F's three In1 ports go north and west below J38 to vias at x 17 - 18, B.Cu risers up the J24 / J38 gap and
  parallel diagonals to the column (U7B-- gets its column via, F.Cu and In3 run to its pass-1 end at (60, 55.45));
  U7A-- / U7A-+ from R256 / R71's B.Cu stubs to In1 and NE beside U7B-+ to the column stubs.

**Sigma-delta link (explicit lanes, `sdm()`)**
- B's ports In4 (MDATA_INU 55.9, INU_ADCLK 56.4, 3V3_ISO 56.9); MDATA / CLK drop to In3 east of the ISODC+ B.Cu tongue
  (x 13.0 / 13.8), 3V3 drops at x -5 and crosses over them to the south side.
- In3 north of J38 at 0.612 mm pitch (ISOGND 53.055, 3V3 53.667, MDATA 54.279, CLK 54.891), into the column slots
  (52.99 / 53.602 / 54.214 / 54.826, the 05_sdm plan).
- In2 past J37 and north of J25; ISOGND guard south of the pair to a stitch via at x 40; 3V3 drops into E's In2 3V3
  plane west of J25 (E has no 3V3 port on y = 46).
- Vias at x 60 / 60.6, B.Cu east above the pass-1 TRANS6 lane and down parallel to its diagonal (x + y = 119.5 / 120.1)
  into E's ports (73.5 / 74.0, 46).
- Length in D: MDATA_INU 115.6 mm, INU_ADCLK 116.3 mm (3 vias each).

**East (`east()`)**
- PWM_Q8: B.Cu NW between TRANS5 and GPIO's diagonal, west at 52.61 between the 15V and GPIO lanes (GPIO's pass-1 lane
  moved 0.07 mm to 53.12 for this), via at the corridor mouth (43.15, 52.61), In1 down the corridor to J24-3.
- 5V_ISOL: J24-7 In2 west and round J24-9, via, F.Cu corridor lane under / beside J37, via, In1 north of Q8's via and
  east to a via onto E's 5V F.Cu link J25 -> J26 at (66.5, 48.7).
- PWM_Q7: B.Cu north of the pair, F.Cu west above J37 at y 53.5, via below the column (28.75, 52.378, the slot under
  ISOGND's), In1 north of J38 to J24-1.
- 15V_ISO: J25-6 -> J26-6 redrawn on In2 (under J39 at y 50.0); E's port 95.0 -> J26-6 on B.Cu.
- J26: DAB_PWM_HI_SEC (B.Cu, F.Cu into J26-1 from the north-west), DAB_PWM_LO_SEC and PWM_TRANS4 round the north and
  east of J26 on In3 (the ports' order is the reverse of the pins').
- ISOPGND: J38 south pins to north pins (1.5 mm on In2 and In4); J38's south-east pin into pour 8 (F.Cu); a via in
  pour 8 part 2 and a B.Cu link into J40's pad.

## Ports (net, point on the edge, layer)

**E, y = 46 (block_E.md), met as they are:**

| Net | Port | D's run |
|---|---|---|
| PWM_TRANS5 | 60.5 B (p1) | kept |
| PWM_Q8 | 61.3 B | new, to J24-3 |
| PWM_Q6 | 63.0 F (p1) | kept |
| PWM_Q5 | 63.6 B (p1) | kept |
| GPIO_BYPASS_RLY_ISO | 65.0 B (not reached by E) | D's end stays at (62.2, 46) B.Cu, see below |
| PWM_TRANS6 | 71.2 B (p1) | kept |
| MDATA_INU / INU_ADCLK | 73.5 / 74.0 B | new, the link from B |
| PWM_Q7 | 83.64 B | new, to J24-1 |
| PWM_TRANS4 | 86.19 B | new, to J26-5 |
| DAB_PWM_LO_SEC / HI_SEC | 87.45 / 88.72 B | new, to J26-3 / J26-1 |
| six divider taps | 90.9 ... 93.9 In3 (p1) | kept, the pass-1 bundle to the column |
| 15V_ISO | 95.0 B | new, to J26-6 |
| 5V_ISOL | 96.15 B (p1) | kept |

**F, y = 38:** ISOGND 13.27 In1, 15V_ISO 16.4 In3, U7B-- 26.0 / U2-+ 26.6 / U2-- 27.2 In1, U7B-+ 2.85 In1 (pass-1 run,
kept), GPIO_BYPASS_RLY_ISO 22.14 In2 (kept), AC_OUT_1 / AC_OUT_2 B.Cu (untouched, F's).

**B, x = -38:** MDATA_INU 55.9, INU_ADCLK 56.4, 3V3_ISO 56.9 (In4), INDUCTOR_OUTPUT 57.6 (B.Cu), 5V_ISOL 40.6 (In4).
D keeps the pair on In4 west of x 13 (no pour on In4 there) and brings it to In3 only north of J38.

**G:** no G port; D does not reach G.

## What stays open (one end in D) and why

| Net | Open between | Reason |
|---|---|---|
| GPIO_BYPASS_RLY_ISO | U19-15 (E) and D's end (62.2, 46) B.Cu | E's copper never reached its listed port 65.0. D cannot meet 65.0: Q5's B.Cu diagonal, J25-9 and the pair's B.Cu close it in. Proposal 4: E routes U19-15 to (62.2, 46). |

The other 14 whole-board opens are outside D (G's ISOGND / GND, C's DC+ stitching and G GND, E's GND / CTRLGND_A /
ADA3 / CLK1 / GPIO_BYPASS_RLY / ADCLK / 5V / PWM_TRANS3) and belong to E, G or the final stitching.

## Proposals that need sign-off

1. **Fill keep-out `v6 block D HV keep-out F.Cu 1`** (fill only; tracks and vias allowed). It cuts the ISODC+ F.Cu pour
   11 back 2.5 mm round J24, C154, C155 and the new F.Cu copper / vias in it. D cannot close otherwise: the 0603 caps
   and J24 stand in pour 11 with 0.15 mm, so any copper on their pads is a new HV pair. It also removes 16 old pairs.
   Side effect: pour 11's north lobe (x 5.4 ... 21.5, y 39.9 ... 49.5, about 134 mm2) loses its link to the rest of
   the pour and is removed by the refill (pour 11 now ends at y 39.9; still one island). The lobe carried no current
   (no ISODC+ pad in it). The alternative is an outline change of pour 11 round J24 (as for C150 / C151 in block C).
2. **Fill keep-out `v6 block D fill keep-out F.Cu pour 8 J37`** and the F.Cu bond from J38's south-east pin into pour
   8. The corridor under J37 holds one lane per layer above y 48 on In1 / In3 (J37's ISODC+ tongues), one on In2 /
   In4, and none on B.Cu (the ISODC+ pour 5 flare), but six nets must pass (PWM_Q8, 5V_ISOL, TRANS6, GPIO, 15V and
   one more); 5V_ISOL takes the F.Cu lane. That run cuts the pour 8 piece in the J38 / J37 gap off (an island), and
   that piece was pour 8's only link to the ISOPGND bus. The keep-out empties the piece; the new F.Cu track from
   J38's south pin restores pour 8's link. Alternative: a corridor re-plan with 15V_ISO at 0.25 mm and two lanes on
   In2 (not tried; it also moves the pass-1 vias at the corridor mouth).
3. **The five sdm reserve rule areas of 05_sdm are deleted** (`v6 route reserve sdm column and In2 north of J37`,
   `corridor In3`, `north of J38 In3`, `U21 to the corridor In3`, `west run In3`). They kept the room for the ISO
   sigma-delta link, which D draws in that room; tracks and vias are forbidden inside them, so D cannot draw the link
   with them in place.
4. **GPIO_BYPASS_RLY_ISO port:** E should route U19-15 to D's end at (62.2, 46) B.Cu instead of 65.0.
5. **J38's south pins** carry their share of the terminal current through 1.5 mm In2 / In4 tracks; extending the
   bus tongues on F / In2 / In4 down to y 45 (a bus band outline change) would be sturdier.
6. **Old HV pairs left in D (5, none with D copper):** pour 11 against the two GPIO_BYPASS_RLY_ISO vias at (22.14,
   38.77) / (23.97, 39.06) (1.99 mm), pour 11 against pour 8 (2.0 mm), R62-2 / R60-2 against their own dividers'
   tracks (2.40 mm, B's).
7. **PWM_TRANS4 takes 4 vias** round J26 (the ports' order is the reverse of the pins' and the In3 tap bundle crosses
   the J26 area); a port-order swap in E (TRANS4 east of HI_SEC) would make the three straight.

## Renders

`reports/v6/blocks/block_D/` holds the refilled replayed board, one image per copper layer:
- `D_west_<layer>.png`: x -40 ... 40, y 36 ... 73 (D2, R60 / R62, J24, J38 / J37, the column);
- `D_east_<layer>.png`: x 38 ... 120, y 36 ... 73 (J25 / J26, the pigtails, E's north edge).

What I saw in them:
- **In3 (west):** the pair, 3V3 and ISOGND in four parallel lines north of J38 into the column; 15V from F's port up
  x 16.4.
- **In1 (west):** U7B-+'s pass-1 diagonal with U7A-- / U7A-+ beside it; PWM_Q8 under J38 / J37 and up the corridor;
  PWM_Q7 north of J38 into J24-1.
- **B.Cu (west):** INDUCTOR_OUTPUT from B's port to R62; the three tap risers west of J38 with their diagonals.
- **In2 (east):** the pair and 3V3 north of J25, 3V3's drop into the 3V3 plane, the 15V J25 -> J26 link under J39.
- **B.Cu (east):** Q8 between TRANS5 and GPIO, the pair's diagonal to E's ports, PWM_Q7 north of it, the ISOPGND link
  into J40, the J26 trio.
- **F.Cu:** the pour 11 hole round J24 / C154 / C155, 5V's corridor run, PWM_Q7 above J37, pour 8 part 2 whole.

## Rows for the integration

`reports/v6/blocks/block_D_copper_rows.csv` (lib/v6_copper.csv format, 282 rows): 201 `unrouted,*` rows (one per
straight leg of new copper, collinear pieces merged, half width + 0.5 mm; one per via) and 81 `area` rows (77 deleted
tracks on their layer, the deleted via as `area,*`, the two fill keep-outs on F.Cu, and one row covering the whole
pour 11 cluster the J24 keep-out removes: the pour's north lobe round J24 loses its link to the rest of the pour and
goes as one cluster, x 5.4 ... 21.5, y 32.6 ... 61.2; the first check_all run failed the gerber round trip on exactly
that cluster before the row was added).

## What was wrong in the brief

1. **E's "dangling" pass-1 runs at 58.89 (15V_ISO) and 64.2 (5V_ISOL) are not dangling**: they join C156-1 / C157-1
   (J25's 100 nF caps, in E) to J25. They are kept.
2. **GPIO_BYPASS_RLY_ISO 65.0 is not a port**: E's copper stops at U19-15. D's end stays at (62.2, 46).
3. **3V3_ISO has no E port on y = 46**: E's In2 3V3 plane reaches into D up to y 48.8; D ties 3V3 into it there.
4. **F's tap trunk "up In1 between J38 and J37" does not fit**: J38's press-fit pads carry a 2.5 mm local clearance,
   so the J38 / J37 gap holds one lane per layer; and the sdm column reserve sat on top of it. The taps go up the J24 /
   J38 gap on B.Cu instead.
5. **J24, C154 and C155 stand in the ISODC+ F.Cu pour 11** (16 old HV pairs); joining them needs a fill keep-out.
6. **The corridor under J37 is one lane short** (see proposal 2), and the sdm reserves forbid the very link D draws.
7. **Pass-1 copper closed E's sigma-delta ports in on B.Cu** (TRANS6's B.Cu diagonal, the J25 -> J26 15V B.Cu link
   at y 49.95, the In3 tap bundle, the planes on In1 / In2 / In4 up to y 48.8). The 15V link is redrawn on In2.
8. **ISOPGND:** pour 8 reached the bus only through the J38 / J37 gap; pour 8 part 2 had no link at all; J38's south
   pins were open.
9. **geo.Ctx does not see copper graphic shapes**: one ISOGND F.Cu line east of J25-9 (65.3 ... 68.3, y 50) is a
   PCB_SHAPE; D's Ctx adds drawings as obstacles.
10. **`block_of` returns "D" for D2** (`k[0]`), and x = -38 belongs to B, so B's ports are on the edge, not in D.
11. **Shared lock:** most elapsed time was waiting on other sessions' check_all runs.
