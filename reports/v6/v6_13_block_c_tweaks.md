# v6 step 13: block C tweaks (2026-11-29)

Branch `step-13`, cut from `v6-baseboard` cd77700 (block C integrated, 44 open). Not pushed. Script
`tools/v6/v6_13_block_c_tweaks.py` (run once, like the other `v6_*` steps), log `reports/v6/v6_13_block_c_tweaks.log`,
check_all log `reports/v6/v6_13_check_all.log`.

**Verdict.** Changes 1 and 3 are done. Change 2 (shorter PWM lanes) is **not done**: neither approved idea
shortens the lanes, so as the brief says, nothing was changed there. `tools/check_all.sh` passes (ALL CHECKS PASSED).

- **1. In4 strip keep-out at C7-2.** This was the last old high-voltage pair in C. HV pairs: 1 -> 0 in C, 143 -> 142 on
  the whole board. The strip is still one island.
- **2. PWM lanes.**
  - Moving PE8 5 mm west opens no way west: C7-1 / C10-2 are on the same earth net and still close the band below it.
  - A port swap needs the two In3 lanes of a group to cross inside E. That costs one via in E for each via it saves
    in C.
  - Lanes and vias are unchanged. A shorter redraw that uses neither idea is a proposal below.
- **3. G's GND to J23-2** through the In2 port at (82.6, -54.6). Open connections go from **44 to 43**.

## Before / after (refilled boards, DRC with the project .kicad_pro / .kicad_dru beside the board)

| | cd77700 | step 13 |
|---|---|---|
| Open connections, whole board (DRC unconnected) | 44 | **43** (G's GND island closed) |
| DRC copper errors / schematic parity | 0 / 0 | **0 / 0** |
| DRC courtyard overlaps (accepted) / dangling | 35 / 64 | 35, the same pairs / 64 |
| Pour islands (`islands.py`) | 78 on 74 pour layers | **78 on 74**, none worse; `v6 strip In4 GND` 1, `v5 aux P In2.Cu GND` 1 |
| domain_gaps | OK | **OK** |
| check_layout / check_layout_v6 | OK / OK | **OK / OK** |
| assign_nets --check | OK, 0 orphans | **OK, 0 orphans** |
| High-voltage pairs in C (`block_C_hv.py`) | 1 (C7-2 to the In4 strip, 1.00 mm) | **0** |
| High-voltage pairs, whole board (`block_A_hv.py --all`) | 143 | **142**: only the C7-2 pair has gone; the other lines are identical |
| PWM lanes in C (y <= -46), length / vias | see the table below | **unchanged** |
| check_all.sh | passed (block C) | **ALL CHECKS PASSED** (heavy-job lock, 13 GB available) |

PWM lanes in C, from E's port to the header pin (measured on the board; the same before and after):

| Header | Net | Length | Vias |
|---|---|---|---|
| J21 | PWM_G1 / PWM_G2 / PWM_TRANS1 | 73.2 / 71.4 / 71.3 mm | 0 / 0 / 1 |
| J22 | PWM_G3 / PWM_G4 / PWM_TRANS2 | 32.8 / 34.6 / 33.5 mm | 1 / 1 / 1 |
| J23 | DAB_PWM_PRI_HI / PRI_LO / PWM_TRANS3 | 82.1 / 83.4 / 84.7 mm | 1 / 1 / 1 |
| | total | 567 mm | 7 |

## The changes

### 1. Fill keep-out on In4 round C7-2

- **The keep-out.** `v6 step 13 HV keep-out In4 C7-2` is C7-2's In4 pad grown by 2.5 + 0.08 mm, as blocks A / B / C
  do: a 48-point circle, x 40.62 … 47.78, y -58.58 … -51.42. It blocks fill only; tracks and vias are still allowed.
- **After the refill:**
  - the strip has a round notch under C7-2;
  - `block_C_hv.py` finds no pair in C;
  - the strip is still one island.
- **J23's In4 lanes are untouched.** They start at the via row (45.4 … 46.7, -61.75 … -62.95), outside the circle.

### 2. PWM lanes: neither idea helps, nothing changed

**Where the earth parts block.** A 0.2 mm P track needs this much room round each part (pad + 2.5 mm + half the
track + geo's 0.02 mm margin):

| Part | Net | Pad centre | Track centre kept out to |
|---|---|---|---|
| PE8 | Net-(C10-Pad2) (earth) | (36.5, -49) | 4.62 mm |
| C7-1 / C10-2 | Net-(C10-Pad2) (earth) | (36.7, -55) / (30.7, -55) | 3.62 mm |
| C7-2 | DC+ (high voltage) | (44.2, -55) | 3.62 mm |

Free-space maps of In1 … In4 (`block_C_map.py`, board without the nine lanes) show:

- **PE8 about 5 mm west (x 31.5): no gain.**
  - The PE8 circle (y -44.4 … -53.6) overlaps the C7-1 / C10-2 circles (top y -51.4) wherever PE8 stands between
    x 27 and 41.
  - At x 31.5 it sits right on top of C10-2, so the band between E's ports and J21 stays closed on every layer. The
    map of that move shows it (not kept; `build/s13/map/pe8w5_In3.png`).
  - block_C.md's "about 40 mm shorter" assumed the C7 / C10 row does not block. It does, because C7-1 and C10-2 are
    the same earth net as PE8.
  - A way west would need PE8 off that band altogether. Two places could take it:
    - north of y -42.4, among F's bulk caps;
    - on the C7 / C10 row between C10-2 and C7-1. That spot is inside both Y-cap bodies (F.Fab x 20.6 … 46.7), and
      the M3 head (6.0 mm) and standoff (6.4 mm) do not fit.
  - So PE8 was not moved, and `V.MOVED` / `make_v6_lists.py` are unchanged.
- **Port swap: no gain.**
  - In J21's group, PWM_G1 and PWM_TRANS1 are both In3. In J22's group, PWM_G3 and PWM_G4 are both In3. In E the two
    lanes of each pair run side by side from the isolators:
    - G1 and TRANS1 as parallel 45 degree diagonals 0.35 mm apart;
    - G3 west of G4 down to y -45.
  - Mirroring the order makes each pair cross on In3. That needs a layer change in E, one via, for the one via it
    saves at the header.
  - Neither pair can take another layer in E instead. In2 holds the four verticals at x 43.5 … 45.0 (y -25.5 …
    -45). F.Cu in E's south band is the DC+ pour, so any via there also needs a keep-out in it.
  - J23's group goes to In4 anyway (only In4 passes J33 / J34). Its order already suits a via row from north-west to
    south-east, so a swap changes nothing there.
- **Port layers were not touched.** E's south ports and E's copper are as at cd77700.

### 3. G's GND to J23-2

**Is it the same ground?** It is, so the link was drawn. The script checks each point:
- `v5 aux P In2.Cu GND` (G's aux GND island), J23-2 and the open DRC pair are all on net `GND`, domain P.
- `v5 barrier strip aux 1 (5 mm, reinforced)` is at x 82.93 … 87.91, y -52.98 … -4.01, so it ends north of the port.
- The barrier separates the aux supply's P side (west: GND, AUX_*, DC+) from its I side (east: ISOGND, 15V_ISO,
  5V_ISOL, AUX_W2). Both ends of the new link lie on the P side.

**The new copper:** In2, 0.5 mm wide (the widest that passes `geo.Ctx`), 7.19 mm long:
- (82.6, -54.3) -> port (82.6, -54.6): **0.3 mm inside G**, the only copper in G. It is there so the end overlaps
  G's fill.
- -> (86.165, -58.165) at 45 degrees -> J23-2 (88.01, -58.165) from the west.

**Checks:**
- It clears J33 (DC+, local clearance 2.5) and the barrier strip.
- domain_gaps is OK. It runs more than 5 mm from the I copper east of the barrier.
- After the refill, DRC no longer lists the pair "G's F.Cu GND stub (81.94, -51.5) / J23-2", and open goes 44 -> 43.

## Integration rows

`reports/v6/v6_13_copper_rows.csv` has 4 rows, all appended to `lib/v6_copper.csv`. Each has a 0.5 mm margin (plus
half the track width).
- 1 `area,In4.Cu` row: the keep-out (the strip loses copper inside it).
- 3 `unrouted,*` rows: one per new GND track piece.

Nothing was deleted and no pad moved, so there are no other area rows. check_board, ipc356_diff and gerber_roundtrip
pass with these rows.

## Proposals (not done)

1. **Shorter PWM lanes with the existing placement.** This is a redraw only, using neither approved idea.
   - **J21: the C7-1 / C7-2 slit.** There is a gap of about 0.3 mm (track centre) at x 40.45, between C7-1 (earth)
     and C7-2 (DC+). The slit is open on In1, In2 and In3 and reaches the ports past the east side of PE8's circle.
   - **Tested with geo.Ctx** (dry run on a scratch board; it goes down the slit, then joins the existing J21 end at
     x 26.0 / 26.4):

     | Net | Layer / width | Length |
     |---|---|---|
     | PWM_G2 | In2, 0.2 mm | 71.4 -> 59.0 mm |
     | PWM_G1 | In3, **0.127 mm** | 73.2 -> 60.0 mm |
     | PWM_TRANS1 | In3, **0.127 mm** | 71.3 -> 58.7 mm |

     The two In3 lanes share the slit, so they must be 0.127 mm wide (0.15 mm does not fit with geo's margin). The
     other choice is one In3 lane moved to In1 by a via near the ports, in the DC+ pour 5, which would need a fill
     keep-out there. TRANS1's via at J21 stays.
   - **J22: 3 vias -> 1 (estimate).** With J21's lanes out of the channel east of C7, PWM_G3 (In3) and PWM_TRANS2
     (In2) can enter J22's south row directly. Only PWM_G4 (the second In3 lane) needs a via. J23's lanes would then
     have to drop to In4 above J22's turn: they are east of J22's lanes in the channel and on the same layers.
   - **J23: about 6 mm shorter per lane (estimate).** Put the In4 vias at the foot of the channel instead of the
     U-turn west to x 45.4 … 46.7. J23 keeps 3 vias, because only In4 passes J33 / J34.
   - **Total.** Roughly 35 mm less on J21, and 2 vias fewer at J22, with no part moves and no change to E. J22 and
     J23 were not drawn.
2. **PWM_TRANS3 is still open on E's side** (E's copper stops at (56.95, -38.25)). It belongs to E's own routing,
   not to this step.
3. **Moving PE8 farther** (off the y -46 … -51 band) would be the only way to the roughly 40 mm saving on J21. The
   places are listed above; none is free.
4. **STATUS.md / V6_PLAN.md** are not updated on this branch. Record step 13 there when merging.

## What was wrong in the brief

1. **"PE8 about 5 mm west" opens no way west.** C7-1 and C10-2 are on PE8's earth net and close the band below PE8.
   block_C.md's 40 mm estimate left them out.
2. **"Swap the port order so the headers need no layer swap"** only moves the layer change from C into E. The pairs
   that would swap are on the same layer (In3) in E.
3. **"J23's lanes about 60 mm"**: they are 82 … 85 mm in C. J21's 71 … 73 mm (about 70) is right.
4. **"G's In2 GND fill stops at y -54.2"**: at cd77700 the fill reaches y -54.6, the C / G edge, at x 82.6. So the
   copper in G is only a 0.3 mm stub, there so the track end overlaps the fill.
5. **Open count:** the brief said 44 must not rise and the G link should take it down by one. It did: 44 -> 43.
6. **`tools/p2k` links** were made as in steps 9 to 12. `tools/p2k` is a submodule path, so they do not show in
   `git status` and were not committed.

## Renders (refilled result board, each with a `_before` twin; looked at)

`reports/v6/v6_13/`:
- `c72_In4.Cu.png`: the In4 strip with its new round notch under C7-2. Before, the strip came up to 1.0 mm from
  C7-2.
- `g_gnd_In2.Cu.png`: the new 0.5 mm In2 GND link from the south-east corner of G's aux GND fill, through the port,
  diagonally down into J23-2.
