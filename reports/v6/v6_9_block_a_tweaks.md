# v6 step 9: block A part tweaks and the switch nodes in hv.py (2026-11-28)

Branch `block-A-tweaks`, cut from `v6-baseboard` 43dffa5 (blocks E, F and A integrated, 76 open). Not pushed.
Script `tools/v6/v6_9_block_a_tweaks.py` (run once, like the other `v6_*` steps), log
`reports/v6/v6_9_block_a_tweaks.log`, check_all log `reports/v6/v6_9_check_all.log`.

**Verdict.** All four tweaks are done and `tools/check_all.sh` passes (ALL CHECKS PASSED). The numbers that must not
get worse did not:

- open connections stay at 76;
- DRC has 0 copper errors and parity 0;
- the 35 accepted courtyard overlaps are the same set;
- no pour has more islands than before.

High-voltage pairs in A fell from 15 to 12. The AFE choke current now reaches R48 by a 5.6 mm wide B.Cu zone 2.2 mm
long; the 12-via field and its zones on F.Cu / In1 / In2 / B.Cu are gone. SW_AFE_1 and SW_INV_B are in `hv.py`, and
no copper on the board breaks the 2.5 mm rule for them.

Two things did not go as the brief said:

- **C64 saves no via.** Turning it moves the VCC via next to the pad (about 3 mm less VCC path), but the via count
  stays the same.
- **R48 needed a move as well as the turn.** Turned in place, it collides with C91 and C71, so it also moved 1.8 mm
  north. Its LEMOUT pad (3) does not face the LEMOUT pour to the west, as the block A report expected; it is fed from
  the east.

## Before / after

| | 43dffa5 (refilled) | step 9 (refilled) |
|---|---|---|
| Open connections, whole board (DRC unconnected) | 76 | **76** |
| DRC copper errors / schematic parity | 0 / 0 | **0 / 0** |
| DRC courtyard overlaps (accepted) | 35 | 35, the same pairs |
| Pour islands (`islands.py`) | 79 on 75 pour layers | **76 on 72**. The three deleted AFE_CHOKE1 link zones (F.Cu, In1, In2) count as "WORSE: 1 -> None". No pour has more islands; PGND pour 7 stays 1 island |
| domain_gaps | OK | **OK** |
| check_layout / check_layout_v6 | OK / OK | **OK / OK** |
| assign_nets --check | OK, 0 orphans | **OK, 0 orphans** |
| High-voltage pairs in A (`block_A_hv.py`) | 15 | **12**, all old v4 divider copper |
| High-voltage pairs with SW_AFE_1 / SW_INV_B, whole board (`block_A_hv.py --all --only`) | (not HV before) | **0** (closest: 2.50 mm, J5S-1 to the PGND / GND pours) |
| Vias | | **-12** (13 deleted, 1 added) |
| check_all.sh | passed at 43dffa5 | **ALL CHECKS PASSED** (about 17 min, heavy-job lock, 12 GB free) |

## The changes

### 1. C64 turned 180 degrees in place

- **Pads now:** C64-2 (VCC) is on the west at (-28.48, -78.5), C64-1 (GND) on the east at (-27.52, -78.5).
- **VCC:** the via at (-26.55, -77.35) and its 2-piece B.Cu stub are deleted. A new via sits at (-29.0, -79.4), the
  corner of the existing In4 VCC run, with a 1.0 mm B.Cu stub to the pad. The In4 run is unchanged.
- **GND:** the riser from the board-edge run (y -82.3) moves from x -28.48 to x -27.52.
- **Vias: 0 saved** (one deleted, one added). U5-8 cannot reach C64 on B.Cu without a via. MDAT (U5-6 to R55-1)
  separates them on that layer whichever way C64 faces, and side-1 copper blocks a way round to the north. What the
  turn gives is a shorter VCC path: about 9 mm + 1 mm to the pad, instead of about 13 mm.
- **Keep-out:** the new via stands in the FILTER_INPUT F.Cu pour 24 (clearance 0.15 mm). One fill keep-out was added
  for it, `v6 step 9 HV keep-out F.Cu 1` (x -31.81 … -26.19, y -82.21 … -76.59), of the same kind as block A's.

### 2. R90 moved 0.2 mm south

- R90 moves from (-105.3, -64.6) to (-105.3, -64.8).
- The R20-3 (AC_IN_1) to R90-1 (GPIO_BYPASS_RLY) gap goes from 2.325 to **2.522 mm**.
- The GPIO and GND tracks end inside the moved pads. No copper was changed, and DRC reports no dangling ends there.
- Recorded as a moved part: `V.MOVED["R90"]` in `tools/v6/v6_parts.py`, which gives a `moved,R90` row in
  `lib/v6_deviations.csv` (via `make_v6_lists.py --nets`, which reproduces the old file exactly plus that row).

### 3. PGND "Proteus F.Cu pour 7" clearance 2.0 -> 2.5 mm

- The gap to DC+ F.Cu pour 5 goes from 2.002 to **2.501 mm**.
- It also fixes the C79-1 (DC+) pair: 2.184 -> **2.500 mm**. That one was a separate old pair.
- Pour 7 still feeds the same pads (C11-2, C79-2) and the same 8 tracks / vias, as 1 island. Its area went from 645.5
  to 620.3 mm². No new islands.

### 4. R48 turned (-90 degrees) and moved 1.8 mm north

R48 moves from (-36.0, -62.4) at 0 degrees to (-36.0, -60.6) at -90 degrees.

| Pad | Net | Position | Side |
|---|---|---|---|
| 4 | AFE_CHOKE1 (force) | (-33.95, -58.15) | NE, under FILTER_OUT1 |
| 3 | LEMOUT (force) | (-33.95, -63.05) | SE |
| 2 | SHUNT2 (sense) | (-38.05, -58.15) | NW |
| 1 | SHUNT1 (sense) | (-38.05, -63.05) | SW |

- **Why the move.** Turned in place, pad 1 would stand 0.1 mm from C91-2, and pad 3 0.95 mm from C71-2 (the rule
  is 1.0 mm). Moved 1.8 mm north, pad 2 stays 3.0 mm from the FILTER_OUT1 pad, whose local clearance is 2.5 mm. The
  courtyard overlaps do not change.
- **AFE_CHOKE1.** Deleted: the 12 vias, 7 ties and the zones `v6 AFE_CHOKE1 link F.Cu / In1.Cu / In2.Cu / B.Cu`. Added: one
  zone, `v6 AFE_CHOKE1 link B.Cu` (priority 16, clearance 1.0, x -36.6 … -30.4, y -58.4 … -51.0). It joins the
  FILTER_OUT1 pad to pad 4 across a 2.2 mm gap, 5.6 mm wide. The zone stays 1.00 mm from pad 2, and pad 4 stays
  1.25 mm from LEMOUT. FILTER_OUT1's 2.5 mm pad clearance keeps pour 24 off it on F.Cu, so no F.Cu zone is needed.
- **LEMOUT.** Pad 3 is fed by the kept 2 mm B.Cu run from C21-1 around the east of FILTER_OUT1. Its last 25 short
  pieces (a staircase into the old pad 3) are deleted. A new 2 mm tail runs (-28.15, -57.5) -> (-28.15, -61.6) ->
  (-29.1, -62.55) -> into pad 3 at (-32.0, -62.55). It keeps 1.05 mm from SHUNT1, 1.46 mm from C161 and 1.95 mm from
  pad 4.
- **Kelvin sense.** Each sense pad has its own track, and no force copper touches it:
  - SHUNT1 (0.2 mm): pad 1 -> (-37.95, -65.0) -> R58-2. It joins block A's R58-2 -> C52-2 run. Pad 3 keeps 1.10 mm
    from it.
  - SHUNT2 (0.152 mm): pad 2 -> west of pad 1 at x -38.9 -> between C91 and SHUNT1 at x -38.3 -> R57-2.
  - The old SHUNT1 stub from the old pad 1 (6 pieces) and the old SHUNT2 run (6 pieces) are deleted.
- **Unchanged:** U5's own copper and the rest of the sense loop (C52, C53, C71, C73, D8, C161, U29, VIN+ / VIN-).

### Checks inside the script

- **Before it changes anything** (all or nothing, exit 1 otherwise), it requires:
  - each part at its 43dffa5 place and turn;
  - pour 7 at 2.0 mm;
  - every deleted track / via / zone found exactly once, and 25 LEMOUT tail pieces;
  - the kept tracks the new copper joins.
- **After the moves:** it checks all 8 pads of R48 / C64 / R90 for net and position.
- **New copper:** each piece goes through `geo.Ctx` (2.5 / 1.0 mm high-voltage rule, the U5 side-1 group, domain
  gaps, pours, keep-outs) and the block A fence.
- **Rows:** it writes `reports/v6/v6_9_copper_rows.csv`.

## hv.py: SW_INV_B and SW_AFE_1

- **The change:** both nets are added to `HV` in `tools/v6/route/hv.py`. The docstring now lists who reads it.
- **Readers:**
  - `geo.py`: every scripted drawing step and block script that uses `geo.Ctx`.
  - `lanes.py`: lane counts, run by hand, nothing generated.
  - `gen_clearances.py`.
  - `block_A_make.py` / `block_A_hv.py`: they add SW_AFE_1 themselves, which is now redundant but harmless.
- **Regenerated:** `gen_clearances.py` rewrote `hv_clearances.json` with the 2 nets added (45 nets).
  `sense_clearances.json` is unchanged. Without the hv.py change, a regeneration would have put both nets into the
  low-voltage list.
- **Who uses the regenerated file:** the router steps (`routing.json`, `steps.sh`, `block_E_chain.sh`) pass
  `hv_clearances.json` as `--net-clearances`. Router runs from now on keep 2.5 mm from the switch-node copper.
- **Board check:** `block_A_hv.py` gained `--all` (whole board) and `--only NET,...`. Run as
  `--all --only SW_AFE_1,SW_INV_B` on the result it finds 0 pairs. The closest gaps are exactly 2.50 mm, from J5S-1 to
  `v6 bus PGND In2` / `v6 bus PGND B` / `v6 strip In4 GND`, held by J5S's pad clearance.

## Integration rows and deviations

- **`reports/v6/v6_9_copper_rows.csv`** has 82 rows, all appended to `lib/v6_copper.csv`:
  - 16 `unrouted,*` rows: one per new track piece and via (half width + 0.1 mm), and one for the new zone;
  - 66 `area,<layer>` rows: one per deleted track, via and zone, one for the R90 pads (old and new), and one for the
    fill keep-out.
- **`lib/v6_deviations.csv`:** `moved,R90` added. R48 and C64 were already `moved` rows since v6 step 3.
- check_board, ipc356_diff and gerber_roundtrip pass with these rows.

## Proposals (not done)

1. **R48's LEMOUT feed is a 2 mm B.Cu track,** about 20 mm from C21-1 around FILTER_OUT1. It carries the full AFE
   choke current; the pre-existing v4 / step 3 copper was kept at that width. A LEMOUT zone along that path, or a
   wider run east of FILTER_OUT1, would match the new 5.6 mm AFE_CHOKE1 link. There is room east of FILTER_OUT1 down
   to y -61.
2. **The new fill keep-out** (`v6 step 9 HV keep-out F.Cu 1`, around the new VCC via) is needed by the new copper,
   like block A's 15, and needs the same sign-off.
3. **The 12 HV pairs left in A** are the divider resistors R4 / R11 / R14 / R95: each one's own low-side track passes
   2.09 … 2.30 mm from its HV pin (block A report, proposal 5). Fixing them means turning or redrawing those v4
   tracks.
4. **The SW_AFE_1 override** in `block_A_make.py` / `block_A_hv.py` can be dropped now that hv.py has the net.
5. **STATUS.md / V6_PLAN.md** are not updated on this branch. Record step 9 there when merging.

## What was wrong in the brief

1. **"Rotate C64: that saves one via."** It does not; see change 1.
2. **"Rotate R48 so that pin 4 lies under FILTER_OUT1 and pin 3 faces the LEMOUT pour to the west"** (block A
   report). A turn alone cannot give both, because that needs a mirror image. With pad 4 under FILTER_OUT1, pad 3 is
   south-east and must be fed from the east. A turn in place also collides with C91 and C71, so R48 needed the 1.8 mm
   move as well. That is a placement change beyond "rotate".
3. **Observation:** the via field was not forced by R48's old orientation. FILTER_OUT1's west side could have been
   joined to the old pad 4 on B.Cu directly (about 4.4 mm wide, 6 mm long) without moving R48. The turn gives the
   shorter, wider link.
4. **"15 old pairs in A"** was right (15 at 43dffa5). Three of them were fixed here: R20-3 / R90-1, pour 5 / pour 7
   and C79-1 / pour 7.
5. **`tools/p2k` links:** `tools/p2k` is a submodule path, so the links do not show in `git status` and were not
   committed.

## Renders (refilled result board; looked at)

`reports/v6/v6_9/`:

- `sense_B.Cu.png` and `sense_B.Cu_before.png` (x -45 … -20, y -85 … -48), plus `sense_F.Cu / In1.Cu / In2.Cu /
  In4.Cu.png`. B.Cu shows the AFE_CHOKE1 zone running from the FILTER_OUT1 pad straight into pad 4, the LEMOUT tail
  entering pad 3 from the east, and the two sense tracks leaving the west pads to R57 / R58. F.Cu shows pour 24
  refilled where the F.Cu link zone was, with a ring around FILTER_OUT1 and a round hole at the new VCC via. In1 and
  In2 are clear where the old link zones were.
- `r90_B.Cu.png`: R90 below the R20-3 pad.
- `pour7_F.Cu.png` and `pour7_F.Cu_before.png`: PGND pour 7 pulled back from DC+ pour 5.
