# Block C (primary card band): replay script, 2026-11-29

Branch `block-C`, cut from `v6-baseboard` e2b584e (blocks E, F, A, B and steps 9 - 11 integrated, 68 open). Nothing
was pushed. The replay was tested on a fresh e2b584e board (`git show e2b584e:kicad/ac_psu.kicad_pcb`).

**Verdict.** C is done. Every connection with both ends in C is closed: 9 open before (10 if the C150-1 / 15V trunk
pair is counted, which DRC files as one end in F), 0 after. All nine primary PWMs run from E's ports to their header
pins, and A's four port nets and two GND pairs are closed. The replayed board passes:

- DRC: 0 copper errors, schematic parity 0. The 35 accepted courtyard overlaps are unchanged.
- domain_gaps OK, check_layout OK, check_layout_v6 OK, assign_nets --check OK (0 orphans).
- Pour islands: 78 on 74 pour layers before and after, none worse.
- High-voltage rule: no pair with block C copper. Pairs in C 7 -> 1, whole board 149 -> 143.
- Open connections on the whole board: 68 -> **44**.
- check_all.sh: ALL CHECKS PASSED (log `reports/v6/blocks/block_C_check_all.log`). It was run on the replayed,
  refilled board with the rows appended to `lib/v6_copper.csv`. Both files were then put back to e2b584e.

No router run was needed. Every piece is drawn by script and checked by `geo.Ctx` before it is added. The nine PWMs
are explicit lanes; four short supply runs use `geo.Grid` on one layer. No part moved and no rule area changed. One
fill keep-out in the DC+ pour 5 is needed (proposal 1).

## Numbers (refilled boards, DRC with the project's .kicad_pro / .kicad_dru beside the board)

| | e2b584e | replayed C |
|---|---|---|
| Open, both ends in C (`block_of == "C"`) | 9 (+1, see verdict) | **0** |
| Open, one end in C | 17 | 3: DC+ bus to pour 5 (F / integration), G's GND stub (G), PWM_TRANS3 on E's side (E) |
| Open, whole board | 68 | **44** |
| DRC copper errors / schematic parity | 0 / 0 | **0 / 0** |
| Pour islands (`islands.py`) | 78 on 74 | **78 on 74**, none worse |
| domain_gaps | OK | **OK** |
| check_layout / check_layout_v6 | OK / OK | **OK / OK** |
| assign_nets --check | OK | **OK**, 0 orphans |
| HV-rule pairs in C (`block_C_hv.py`, block G's area skipped) | 7 | **1**, old (C7-2 to the In4 GND strip, 1.0 mm), none with new copper |
| HV-rule pairs, whole board (`block_C_hv.py --all`) | 149 | **143** |
| Dangling items in C | 4 (pass-1 stubs) | 1 (PWM_TRANS3's port end, waiting for E) |
| check_all.sh (rows appended, replay applied) | passes | **ALL CHECKS PASSED** |

## How to replay

```
tools/p2k/bin/kipy tools/v6/route/block_C.py [--board IN] [--out OUT] [--dry]   # default: kicad/ac_psu.kicad_pcb in place
kicad-cli pcb drc --refill-zones --save-board ...                                # refill: C adds a fill keep-out
```

- `block_C.py` uses the fixed seed 6700. Its data is `block_C_copper.csv` (261 rows).
- **Pad check.** 37 pads: J21 / J22 / J23 pins, C148 - C151, C10, C7, PE8, C57, and one pad of each of J31 - J36.
- **Kept-copper check.** 20 items:
  - 7 tracks: the 15V B.Cu trunk end, C's VCC copper at (2.6, -52.2), the kept part of the 5V F.Cu run, the 5V In3
    trunk J22 -> J23, two 15V In4 pieces, and J23's 5V B.Cu;
  - 4 vias;
  - 9 zones by name: the In4 GND strip, pour 5, the five bus band zones and the two SW_AFE_1 zones.
- It refuses a board where any of the 57 deleted pieces is missing or C's keep-out is already there. A second run on
  the replayed board refuses (58 items missing).
- **Fence check.** Every new track end and via lies in C or exactly on a C edge (A's ports on x = -2, E's on
  y = -46). The keep-out may reach 3 mm past C.
- **Changes.** It deletes 57 pass-1 tracks and adds 132 tracks, 14 vias and 1 fill keep-out, all locked. No zones,
  no part moves, no rule-area changes. No via is in a pad, and every via has a track to a pad of its net.

`tools/v6/route/block_C_chain.sh` runs the whole chain: base refill and checks, `block_C_make.py` (draws and writes
the CSV), replay on a fresh board, `block_C_same.py` (replay equals the drawn board: 5609 / 5609 items, 136 / 136
zones), a second replay (refuses), checks on the refilled replay, renders, and `block_C_rows.py`. Its log is
`reports/v6/blocks/block_C_chain.log`. Heavy jobs wait for 6 GB and take `~/.cache/ac_psu_heavy.lock`.
`block_C_drc.sh` checks a copy in `build/blockC/drc/`. The chain never writes `kicad/ac_psu.kicad_pcb`.

Development tools (not part of the replay): `block_C_map.py` / `block_C_vmap.py` + `block_C_map_png.py` draw where
`geo` lets a track or a via go on one layer. They showed the passages described below.

## What C was at the start

Pass-1 copper had already joined most of the band: the J21 -> J22 5V (F.Cu) and 15V (B.Cu) trunks, the J22 -> J23 5V
(In3, through G) and 15V (In4) runs, and C152 / C153. What was open:

- At J21:
  - A's four ports (15V, GND, VCC, 5V) stopped on x = -2.
  - J21-2 / J21-4 / J21-9, C148-2 and C149-2 were separate GND pieces, and the J21 group was not tied to the In4
    strip.
  - There were dead pass-1 stubs: a 37-piece PWM_G1 In3 stub, GND In1 / B.Cu bits, and a 15V In3 bit.
- C150 / C151 (J22's caps) had no copper. They stand in the DC+ pour 5 with a 1.5 mm ring, which is 6 old HV pairs.
- C10-1 (PGND side of the Y cap) was loose.
- C57 (E's 5V regulator output and GND pour 19, whose pads lie in C) was tied neither to J23's 5V nor to the strip.
- The nine PWMs ended on E's ports. PWM_TRANS3 has no stub there.

## The PWM problem and how it is solved

- **West is closed.** PE8 (earth, 4 mm pad) and C7 / C10 (earth midpoint, and DC+ on C7-2) need 2.5 mm from P copper
  on every layer. Their circles overlap from y -44.5 (inside F) down to -58.6. So no lane can go west from the ports
  inside C, and E's "J21 trunks turn west" does not work.
- **The one way down is the channel east of C7-2** (x 47.9 ... 49.6, In2 / In3). Vias are impossible anywhere near
  the ports (the DC+ pour 5 covers F.Cu there).
- **East past J33 there is only In4.** On every layer J33 (DC+) and J34 (PGND, 2.5 mm local clearance) with their bus
  tongues reach from G's edge (y -54.6) down to the band. The only way past them inside C is In4 below the two
  terminals, beside pass-1's 15V In4 run.
- **Pin order flips.** The south pin rows are entered from the south, so each header's order flips relative to the
  ports. Each group needs a layer change for the pair that would cross.

What the script draws:

1. All nine lanes run east under the ports (latitudes -46.9 ... -48.5, 0.4 mm pitch, nested) and go down the channel.
   At the bottom they turn west under the C7 / C10 row.
2. **J21** (G1 In3, G2 In2, TRANS1 In3): west at y -58.7 / -59.1, up between C10-1 and C10-2 (x 26.0 / 26.4), then
   west at y -52.4 / -53.0 into J21 from the south. PWM_TRANS1 ends in a via at (4.0, -53.0) and climbs into J21-5
   on F.Cu, which swaps it with PWM_G1.
3. **J22** (G3, G4, TRANS2): vias on a NW -> SE diagonal at (43.45 ... 44.75, -59.95 ... -61.15), then back east on
   B.Cu into J22-1 (from the west), J22-3 and J22-5.
4. **J23** (PRI_HI, PRI_LO, TRANS3): vias on the same diagonal at (45.40 ... 46.70, -61.75 ... -62.95), then on In4
   back east, up west of J22, east north of J22 (y -57.3 ... -58.1), and down between J22 and J34. From there they
   run SE and east parallel to the 15V In4 run (0.48 / 0.86 / 1.24 mm from it) under J34 / J33, then up east of J33
   and into J23's south row.
5. **Pass-1 copper moved for this.** The 5V F.Cu run J21 - J22 lay on the via line (y -61.1); it now runs at
   y -63.65. The 15V In4 run's NE end at J23 crossed the climb; it now turns 1.6 mm further east.

## Ports (net, point on the C edge, layer)

**A, x = -2: A's ports, met as they are.**

| Net | Port | C's run |
|---|---|---|
| 15V | -48.6 In4 | east at -48.6, down into J21-6 from the north |
| GND | -49.86 In1 | straight through J21-2 into J21-4, then round the north of the pin row into J21-9 |
| VCC | -52.4 In4 | to a via at (0.3, -52.4), then B.Cu to C's VCC copper at (2.6, -52.2) |
| 5V | -53.6 In4 | east at -53.6, up into J21-7 from the south |
| GND (2 pairs at the strip corner) | - | J21-9 on In4 down the J32 / J31 gap (x 8.25) into the In4 strip; C57-1 ties pour 19 to the strip |

**E, y = -46: E's ports, met as they are.** G1 41.5 In3, G2 42.0 In2, TRANS1 42.5 In3, G3 43.0 In3, G4 43.5 In3,
TRANS2 44.0 In2, PRI_HI 44.5 In2, PRI_LO 45.0 In2, TRANS3 45.5 In3. Each C run starts at (x, -46) on E's stub layer.
PWM_TRANS3's C run starts at its port point, but E's copper stops at (56.95, -38.25) (block_E.md), so it stays open
on E's side.

**F:** nothing new. F's kept 15V B.Cu trunk end (C's) now reaches C150-1 through J22-6. F's GND via (2.77, -44.9)
reaches C148-2, and the J21 GND run now joins it. The DC+ pour stitching F listed is left to the integration
(below).

**G (frozen; ports recorded from lane counts, no new copper in G):**

| Net | Port | Layer | Note |
|---|---|---|---|
| 5V | (67.0, -54.45) in, (84.25, -54.6) out | In3 | pass-1 trunk J22 -> J23 through G's south edge, kept |
| 15V | (92.2, -54.6) | F.Cu | G's 15V into J23-6, kept |
| GND | (82.6, -54.6) proposed | In2 | Lane count: one In2 lane between J33's 2.5 mm circle (x >= 82.34) and the aux barrier strip (x >= 82.9). G's In2 GND zone fill stops at y -54.2, so a C stub there would not touch it; G has to bring GND to the edge. |

C uses no other lane on G's edge. J33 / J34 leave no room between y -54.6 and the terminals on any layer.

## What stays open (one end in C) and why

| Net | Open between | Reason |
|---|---|---|
| DC+ | the bus band zones (C) and pour 5 (F) | The 20 A feed from the bulk caps to the band needs a pour change (outline / stitching), not tracks. Block F already filed it under integration. |
| GND | G's F.Cu stub at (81.94, -51.5) and J23-2 | G's aux GND island. It needs copper in G (port above). |
| PWM_TRANS3 | E's end at (56.95, -38.25) and C's port end (45.5, -46) | E's half; C's run from the port to J23-5 is drawn. |

## Proposals that need sign-off

1. **Fill keep-out `v6 block C HV keep-out F.Cu 1`** (fill only; tracks and vias allowed). It cuts the DC+ pour 5
   back 2.5 mm round C150, C151, their new stubs / vias and J22-2 / J22-10.
   - **C cannot close otherwise.** The 0603 caps stand in pour 5 with a 1.5 mm ring, so any copper on their pads,
     including a via in the pad, is a new HV pair.
   - It also removes 6 old pairs: C150 / C151 pads at 1.5 mm, J22-2 / J22-10 at 2.0 mm.
   - The alternative is moving C150 / C151 below pour 5, next to J22's north row (a part move).
2. **The PWM bundle is long** (J21 lanes about 70 mm, J23 lanes about 60 mm). The cause is the placement of PE8 / C7 /
   C10 (earth) right below E's ports, and J33 / J34 against G.
   - If PE8 moved about 5 mm west, or the C7 / C10 pair moved, the J21 trio could go straight west (about 40 mm
     shorter).
   - Fewer vias would follow if E put the ports in mirrored order (J21: TRANS1, G2, G1; J22: TRANS2, G4, G3; J23:
     TRANS3, PRI_LO, PRI_HI), since the pin rows are entered from the south.
   - Not done.
3. **In4 GND strip.** The J23 lanes cross the strip from x 45 to 91 (a groove about 1.6 mm wide beside the 15V run's
   groove), and J21-9 / C57-1 tie into it. Islands are unchanged, but the strip is the primary-side ground reference
   under the cards. A separate shield is not possible on this route.
4. **Old pair left in C:** C7-2 (DC+) to the In4 GND strip at 1.0 mm (the strip's clearance is 0.3). A strip fill
   keep-out round C7-2 at 2.5 mm, or a strip clearance change, would fix it. Not done (not needed by C).
5. **The DC+ band to pour 5 link** (open above) is an integration / pour task.

## Renders

`reports/v6/blocks/block_C/` holds the refilled replayed board:
- `C_<layer>.png`: the whole block (x -4 ... 120, y -85 ... -44), one image per copper layer;
- `C_j21_<layer>.png`: the J21 corner (x -3 ... 28, y -66 ... -44);
- `C_j22_<layer>.png`: the PWM channel and J22 (x 38 ... 64, y -67 ... -44).

What I saw in them:
- **In3 / In2:** the bundle under the ports, down the channel east of C7, west under C7 / C10. The J21 trio climbs
  between C10-1 / C10-2 and runs to J21; the J22 / J23 lanes end in the diagonal via row.
- **B.Cu:** the J22 trio from the via row into J22's south row, C10-1's PGND line into the band, and C57's 5V down
  between J23 and J36 to the 5V via.
- **In4:** the J23 trio from the via row, up west of J22, along its north side, then down and SE beside the 15V run
  under J34 / J33, up east of J33 into J23. Also A's 15V / VCC / 5V at J21, J21-9's GND line into the strip, and
  C57-1's GND into the strip. The strip refills round the lanes.
- **F.Cu:** pour 5 with rounded holes round C150 / C151 (the keep-out), the 5V run moved to y -63.65, and TRANS1's
  climb into J21-5.
- **In1:** the J21 GND run round the pin row, and C150-2's GND to J22-2.

## Rows for the integration

`reports/v6/blocks/block_C_copper_rows.csv` is in `lib/v6_copper.csv` format and holds 203 rows:
- 145 `unrouted,*` rows: one per straight leg of new copper (collinear pieces merged) and one per via, each with a
  0.5 mm margin past the copper;
- 58 `area,<layer>` rows: 57 deleted pass-1 pieces and the keep-out.

## What was wrong in the brief

1. **"J21 trunks turn west" cannot be done.** PE8 and C7 / C10 are earth (2.5 mm to P copper) and close every layer
   between the ports and J21 inside C. The J21 trio goes round under them.
2. **The ports' order is mirrored for the pin rows.** All three headers are entered from the south, so the order
   flips. Each header needed a layer change: TRANS1 on F.Cu, J22 on B.Cu, J23 on In4.
3. **J33 / J34 close the way east on every layer except In4**, and G's edge sits right above them. So the J23 PWMs
   use In4 through the GND strip, as pass-1's 15V did.
4. **Block C's DC+ "pour stitching" open is not routing work.** The band is not tied to the bulk caps' pour 5, and
   closing that is a pour change (F said the same).
5. **G's GND open is G's.** G's aux GND island has no copper on the C/G edge.
6. **C150 / C151 sit inside the DC+ pour.** Closing them needs a fill keep-out; a via in the pad does not avoid the HV
   pair.
7. **"9 or 10 open inside C" depends on the DRC pairing.** The C150-1 / 15V trunk pair is filed once with an item
   in F.
8. **Shared lock:** most elapsed time was waiting for other sessions' check_all (gerber round trip).
