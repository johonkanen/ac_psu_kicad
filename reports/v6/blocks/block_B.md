# Block B (inverter filter / AC out / INV sense): replay script, 2026-11-28

Branch `block-B`, cut from `v6-baseboard` adc6548 (blocks E, F, A and step 9 integrated, 76 open). Nothing was
pushed. The replay was tested on a fresh adc6548 board (`git show adc6548:kicad/ac_psu.kicad_pcb`).

**Verdict.** B is done. Every connection with both ends in B is closed: 8 open before, 0 after. The five nets that
leave B end on fixed ports on x = -38 (four to D, one to D2). F's ports are met as they are, and no net crosses A-B.
The replayed board passes:

- DRC: 0 copper errors, schematic parity 0. The 35 accepted courtyard overlaps are unchanged.
- domain_gaps: OK. check_layout and check_layout_v6: OK. assign_nets --check: OK, 0 orphans.
- New copper keeps the 2.5 mm high-voltage rule everywhere (`block_B_hv.py --new`: 0 pairs with block B copper).
- High-voltage pairs inside B: 23 on the base board, 11 after the replay. The 11 left are old copper (listed below).
- Open connections on the whole board: 76 before, 68 after.
- check_all.sh: ALL CHECKS PASSED, on a copy of the replayed, refilled board with the rows appended to `lib/v6_copper.csv` (log `reports/v6/blocks/block_B_check_all.log`; the board and the csv were restored afterwards, the integration is the main session's).

No router run was needed: every piece is drawn by script and checked by `geo.Ctx` before it is added (grid runs on
one layer, then the staircases straightened at 45-degree multiples, again through `geo.Ctx`). No part moved and no
rule area changed. The replay adds 3 fill keep-outs (proposal 1); without them the new vias at U4 / C162 would stand
2.0 mm from the high-voltage pours after a refill.

## Numbers (refilled boards, DRC with the project's .kicad_pro / .kicad_dru beside the board)

| | adc6548 | replayed B |
|---|---|---|
| Open, both ends in B (`block_of == "B"`) | 8 | **0** |
| Open, one end in B | 5 (3V3_ISO, INU_ADCLK, MDATA_INU, 5V_ISOL, INDUCTOR_OUTPUT) | 5: the same nets, now from B's port stubs on x = -38 to their ends in D / D2 / E |
| Open, whole board | 76 | **68** |
| DRC copper errors / schematic parity | 0 / 0 | **0 / 0** |
| Pour islands (`islands.py`) | 76 on 72 pour layers | **76 on 72**, none worse |
| domain_gaps | OK | **OK** |
| check_layout / check_layout_v6 | OK / OK | **OK / OK** |
| assign_nets --check | OK, 0 orphans | **OK, 0 orphans** |
| HV-rule pairs in B (`block_B_hv.py`: 2.5 mm HV to other nets, 1.0 mm between HV nets, U4 side-1 nets one group) | 23 | **11**, none with new copper |
| Dangling items in B | 3 | 6: the 5 port stubs and the old INU_FILTER_INPUT stub at (-56.7, 40.4) |
| check_all.sh (rows appended to lib/v6_copper.csv, replay applied) | passes (step 9) | **ALL CHECKS PASSED** |

## How to replay

```
tools/p2k/bin/kipy tools/v6/route/block_B.py [--board IN] [--out OUT] [--dry]   # default: kicad/ac_psu.kicad_pcb in place
kicad-cli pcb drc --refill-zones --save-board ...                                # refill: B adds fill keep-outs
```

- `block_B.py` uses the fixed seed 6600. Its data is `block_B_copper.csv` (128 rows).
- **Pad check.** 12 pads: U30-1/2/4/6, U4-5/7/8, C37-1/2, R50-2, C162-1/2.
- **Kept-copper check.** 12 items: the INU_SHUNT2 In3 run and its via (-62.4, 58.2), the ISO_AFE_SDM_RAW_VOLTAGE In3
  run and its via (-90.2, 58.8) at R94-2, the relay group's ISOGND via (-67.812, 11.733) with its In1 piece (the
  start of F's ISOGND port run), and 6 zones by name: `v6 SW_INV_B F.Cu / In1.Cu / In2.Cu`, `v6 J10 link In1.Cu /
  In2.Cu` and `Proteus B.Cu pour 14`.
- It also refuses a board where the 2 dead stubs are missing or B's keep-outs are already present. A second run on
  the replayed board refuses (5 items missing).
- **Fence check.** Every new track end and via lies in B or exactly on a B edge; keep-outs may reach 3 mm past B.
- **Changes.** It deletes 2 dead tracks. It adds 92 tracks, 7 vias and 3 fill keep-outs, all locked. No zones, no
  part moves, no rule-area changes. No via is in a pad; every via has a track to a pad of its net.

`tools/v6/route/block_B_chain.sh` runs the whole chain (about 2 minutes of work, plus waiting for the shared lock).
Its log is `reports/v6/blocks/block_B_chain.log`.

1. 00: refill and check the base board.
2. 10: `block_B_make.py` draws the design on the refilled base and writes the CSV (deterministic: the chain's run
   rewrote the committed CSV byte for byte).
3. 20: replay on a fresh board; `block_B_same.py` compares it with the drawn board (same tracks, vias, zones and
   footprints); a second replay refuses.
4. 30: DRC, islands, domain_gaps, check_layout, assign_nets and `block_B_hv.py --new` on the replayed board.
5. 40: renders. 50: `block_B_rows.py` writes the integration rows.

Heavy jobs wait for 6 GB of free memory and take `~/.cache/ac_psu_heavy.lock`. `block_B_drc.sh` checks a copy in
`build/blockB/drc/`; the chain never writes `kicad/ac_psu.kicad_pcb`.

## What B was at the start

- **Area.** B is x -128.3 … -38, y -12 … 71.8 (A owns the line y = -12; B owns x = -38 against D / D2 / F). It holds
  the output filter (CM3, C29 … C34, AC_OUT terminals), the output relay R79 with Q13 / R78 / R88 / D3 / D4, the
  inverter landings J7 / J7S / J9 / J10 of step 5, the inverter sense R91 / U4 / U30 with their parts, C59 / C60 /
  C61 and the PE terminals.
- **Copper.** Except for the sense group, all of B was already joined by kept v4 copper. The 8 open connections were
  all at the sense group:
  - U30 (moved 3 mm south in step 5) had lost both high-voltage connections: the INU_SHUNT2 F.Cu stub and the
    ISO_AFE_SDM_RAW_VOLTAGE In3 stub still ended at the old pin places.
  - U4 side 2, C37 and C162 had no copper at all (ISOGND 4 opens, 3V3_ISO, 5V_ISOL).
- **Base-board faults found in B** (high-voltage rule, `block_B_hv.py`, 23 pairs): the INDUCTOR_OUTPUT B.Cu pour 14
  (clearance 2.0 mm) stood 2.0 mm from every U4 side-2 pin, R50, C37 and C162 (12 pairs); the rest are listed below.

## What B adds (`block_B_make.py`)

| Net | What | Layers |
|---|---|---|
| INU_SHUNT2 | kept In3 via (-62.4, 58.2) to U30-4; the dead F.Cu stub to the old pin place deleted | F.Cu, 0.3 mm |
| ISO_AFE_SDM_RAW_VOLTAGE | R94-2 via (-90.2, 58.8) along y 60.3 to U30-6 (1 mm from INU_SHUNT2, 2.5 mm from J7); the dead In3 stub deleted | In3, 0.3 mm |
| INDUCTOR_OUTPUT | D port (-38, 57.6) west between J10 and J7S, between U30-4 and U30-6, south-west into the north tongue of pour 14 at (-66.25, 44) | B.Cu, 0.25 mm |
| ISOGND | U4-5 to C37-1; C37-1 via to the C162-2 via (In3, west of the ISO_AFE_SDM_RAW_VOLTAGE via); C162-2 via through the J9 / J7 gap into U30-2 from the north (In4); U30-2 down to the relay group's ISOGND via (-67.812, 11.733), which is on F's ISOGND port run (In3) | B.Cu stubs, In3, In4, 0.25 mm |
| 5V_ISOL | C162-1 via through the J9 / J7 gap, west of U30-2, into U30-1; U30-1 under J10 to the D2 port (-38, 40.6) | In4, 0.25 mm |
| 3V3_ISO | C37-2 via to the U4-8 via; from the C37-2 via between the U4 side-1 vias, through the J9 / J7 gap, north of U30, down the column and east to the D port | In4, 0.152 mm |
| INU_ADCLK, MDATA_INU | U4-7 / R50-2 vias west of the ISO_AFE_SDM_RAW_VOLTAGE vias, south, east through the J9 / J7 gap beside 3V3_ISO, north of U30, down the column, to the D ports | In4, 0.152 mm |
| (fill keep-outs) | 3 rule areas, fill only (proposal 1) | F.Cu 1, B.Cu 2 |

**The bottleneck is the column between U30-6 and the J7S corner pad.** Any net from U4 to the east has to pass it:
J7S, J10, U30 and the SW_INV_B band leave no other way (south of U30 the U30-4 2.5 mm circle and J10's corner pad
overlap). It is 1.0 mm wide for low-voltage copper at the pinch (U30-6 is high voltage, J7S has a 2.5 mm local
clearance). F / In1 / In2 are closed there by the SW_INV_B band zones, In3 by the sdm reserve (see "What was wrong"),
B.Cu is taken by INDUCTOR_OUTPUT. So the three low-voltage link nets cross it on In4 as straight parallel pieces at
0.332 mm pitch (0.167 mm to spare), laid out from the two circle centres in `block_B_make.py`.

## Ports (net, point on the B edge, layer)

**To D, x = -38 (y 46 … 71.8): new, placed by me.** They stand between J10 and J7S; D sorts them on.

| Net | Port | D finishes it |
|---|---|---|
| MDATA_INU | 55.9 In4 | to E's port at (64.9, 46) / U21-12 |
| INU_ADCLK | 56.4 In4 | to E's port at (74.0, 46) / R258-2 |
| 3V3_ISO | 56.9 In4 | to E's 3V3_ISO copper (via at (66.34, 38.73)) |
| INDUCTOR_OUTPUT | 57.6 B.Cu | to R62-2 (-20.07, 48.0) B.Cu, high voltage (2.5 mm to other nets) |

Lane count on x = -38 … -54 between the J10 and J7S 2.5 mm circles: about 1.9 mm per layer; In4 and B.Cu are used.
The 05_sdm plan ran the ISO pair on In3 in the reserve west of x 5; D has to bring the three In4 stubs to In3 (or keep
In4: there is no pour on In4 west of x 5).

**To D2, x = -38 (y 38 … 46): new.** 5V_ISOL 40.6 In4, to C155-1 (8.5, 43.73).

**To F, x = -38 (y -12 … 38): F's ports, met as they are.** ISOGND 19.17 In1 and 15V_ISO 19.17 In2 (kept runs to the
relay group, untouched; B's ISOGND network joins the ISOGND via at the start of the In1 run), GPIO_BYPASS_RLY_ISO
21.3 In2 (kept, untouched), the ISOPGND B.Cu pour (untouched). AC_OUT_1 / AC_OUT_2 (B-F, kept B.Cu runs to F's D2
ports) untouched.

**To A, y = -12: none.** `blocks.py nets` lists no net with pads in A and B, and no B copper crosses y = -12.

## What stays open (one end in B) and why

| Net | Open between | Reason |
|---|---|---|
| MDATA_INU, INU_ADCLK, 3V3_ISO | B's ports on x = -38 and E's ends north of E | D's half of the ISO link |
| INDUCTOR_OUTPUT | B's port (-38, 57.6) and R62-2 | D's half (about 20 mm) |
| 5V_ISOL | B's port (-38, 40.6) and C155-1 | D2's half |

## Proposals that need sign-off

1. **The 3 fill keep-outs** (`v6 block B HV keep-out F.Cu 1 / B.Cu 1 / B.Cu 2`, fill only; tracks and vias allowed),
   made the same way as block A's 15. Each cuts a high-voltage pour back 2.5 mm from every object of another net in
   B that the pour came closer to:
   - B.Cu 2 (x -100.1 … -90.2, y 57.0 … 69.3): INDUCTOR_OUTPUT pour 14 around U4 side 2, R50, C37 and the new vias;
   - B.Cu 1 / F.Cu 1 (x -103 … -95.3, y 40.3 … 48.3): pour 14 and INU_FILTER_INPUT F.Cu pour 29 around C162 and its
     two vias.
   They are needed by the new vias, and they also remove 12 old pairs (pour 14 at 2.0 mm from those pads). The
   alternative is an outline change of pour 14 (and 29) round the U4 side-2 / C162 area.
2. **C162 placement.** C162 (1 µF, 5V_ISOL / ISOGND) is U30's input capacitor, but it stands 41 mm away beside U4,
   inside the high-voltage pours. Next to U30-1 / U30-2 it would save about 60 mm of In4 / In3 copper, the F.Cu 1 /
   B.Cu 1 keep-outs and a crossing of the J9 / J7 gap. A part move; not done.
3. **C37 / R94 placement.** C37-2 (3V3_ISO) is 2.34 mm from R94-2 (ISO_AFE_SDM_RAW_VOLTAGE), pad to pad. That is why
   3V3_ISO cannot join U4-8 to C37-2 on B.Cu and needs two vias. Moving C37 0.2 mm west or R94 0.2 mm east fixes it.
   Not done.
4. **The sdm reserve "v6 route reserve sdm west run In3"** (x -62 … 5, y 52.6 … 60, In3, no tracks and no vias). Its
   B part (x < -38) is now unused: it lies over U30-4 / U30-6 and the column, where low-voltage In3 copper cannot pass
   anyway. Proposal: cut it to x ≥ -38 (D decides about its own part). Not done.
5. **The 11 old HV pairs left in B** (none with block B copper):
   - F.Cu AFE_RELAY pour 31 (clearance 1.95) against R79-2 / R79-5 / R79-6, the ISOGND via (-67.81, 11.73) and the
     GPIO_BYPASS_RLY_ISO via (-64.12, 13.01): 1.95 … 2.12 mm (5 pairs). The relay group's low-voltage side sits in
     the relay contact pour. A pour clearance of 2.5 mm, or fill keep-outs, would fix them.
   - In2: R79-1 (AFE_RELAY) against the kept 15V_ISO run: 2.16 mm.
   - B.Cu: AC_OUT_1 pour 13 against R79-5 (unconnected relay pin): 2.07 mm.
   - B.Cu: R94-2 against C37-2: 2.34 mm (proposal 3).
   - C61 (bulk cap of the ISO bus): ISODC+ pad 1 against the ISOPGND F.Cu pour 8 at 0.55 mm, and the ISODC+ B.Cu
     pour 5 against C61-2 / the ISOPGND B.Cu run at 2.0 mm. ISOPGND is not in `hv.py`, so the rule counts the bus
     pair; the pour clearances are F's / v4's.
6. **INDUCTOR_OUTPUT ends in a narrow tongue of pour 14** (x -66.5 … -66, y 36 … 48). It connects after every refill
   (DRC agrees), but a change of that pour could cut it. A track on to R91-3 or CM3-1 would be sturdier but costs a
   crossing of the sense group.

## Renders

`reports/v6/blocks/block_B/` holds the refilled replayed board:
- `B_<layer>.png`: the whole block (x -130 … -36, y -14 … 73), one image per copper layer;
- `B_sense_<layer>.png`: the sense / U30 / port area (x -102 … -36, y 38 … 72).

What I saw in them:
- **In4:** the five low-voltage runs: the 5V_ISOL / ISOGND pair from C162 east along J9's top into U30-1 / U30-2,
  5V_ISOL on south under J10 to the D2 port; the three link tracks from U4 (MDATA_INU / INU_ADCLK round the west of
  the U4 group, 3V3_ISO from C37 between the side-1 vias) through the J9 / J7 gap, north over U30, down the column as
  three parallel straight pieces and east to x -38.
- **In3:** ISO_AFE_SDM_RAW_VOLTAGE along y 60.3 into U30-6, north of the kept INU_SHUNT2 run; ISOGND from C37 west of
  the U4 group down to C162, and from U30-2 down x -61.8 to the relay group's ISOGND via.
- **B.Cu:** INDUCTOR_OUTPUT from the port between U30-4 / U30-6 into the tongue of pour 14; pour 14 now holds 2.5 mm
  round U4 side 2, R50, C37 and C162.
- **F.Cu:** the INU_SHUNT2 piece from the kept via to U30-4; pour 29 has round 2.5 mm holes at the C162 vias.
- **In1 / In2:** unchanged (the SW_INV_B band and the J10 link zones are whole).

## Rows for the integration

`reports/v6/blocks/block_B_copper_rows.csv` is in `lib/v6_copper.csv` format and holds 101 rows: 96 `unrouted,*` rows
(one per straight leg of new copper, collinear pieces merged, L shapes split, half width + 0.1 mm; one per via) and 5
`area,<layer>` rows (2 deleted stubs, 3 fill keep-outs).

## What was wrong in the brief

1. **B was not routing work for a router.** Only 8 connections were open, all at the inverter sense group (U30's two
   high-voltage pins lost by the step 5 move, U4 side 2 / C37 / C162 never routed). The filter, relay and landings
   were already joined by kept v4 copper.
2. **B has a D2 neighbour too.** x = -38 for y 38 … 46 is the B-D2 edge; 5V_ISOL (C155 is in D2) leaves there.
3. **The sdm reserve blocks B's planned link layer.** "v6 route reserve sdm west run In3" (from 05_sdm, before U30
   moved) covers U30-4 / U30-6 and the only passage east and forbids vias, so the ISO link cannot use In3 in B; it
   runs on In4 (proposal 4).
4. **The guard tracks of the 05_sdm plan do not fit.** The column between U30-6 and J7S takes three 0.152 mm tracks;
   the ISO pair goes with 3V3_ISO only. ISOGND is joined inside B (to F's port run at the relay) instead of beside
   the pair.
5. **J9 / J7 are 5 mm square pads**, not round (`WireHole_D5.0mm` in step 5); the 2.5 mm keep-away is wider at the
   corners, which narrows the J9 / J7 gap.
6. **The HV rule needs keep-outs here too** (as block A found): the DRU holds only the domain gaps, so the pours keep
   their own clearance (pour 14: 2.0 mm) from new low-voltage copper unless a keep-out cuts them back.
7. **`tools/p2k` links and the shared lock:** the links were made as in A / F (not committed). Most of the elapsed
   time was waiting for the shared heavy-job lock (other sessions' check_all, gerber round trips and a material sweep).
