# DC+ link at J31 (bus band <-> bulk caps' pour 5): replay script, 2026-11-29

Branch `final-dc`, cut from `v6-baseboard` 84bb98d (final G integrated, 10 open). Nothing was pushed. This is
final_G.md proposal 1 with the In1 doubling, as the user chose it. The replay was tested on a fresh 84bb98d board.

**Verdict.** DC+ is closed and the main DC link exists, on F.Cu and In1 together. The replayed board passes every
check:

- Open connections, whole board: 10 -> **9**, all E's (or E / D's).
- DRC: 0 copper errors, parity 0. The 35 accepted courtyard overlaps are unchanged.
- High-voltage pairs: 126 -> 126, the same pairs (diffed).
- PGND pour 7 and PGND B.Cu pour 0 stay one island each.
- domain_gaps OK, check_layout OK, check_layout_v6 OK, assign_nets --check OK.
- check_all: ALL CHECKS PASSED.

## What it adds (`tools/v6/route/final_dc.py`, seed 6950, `final_dc_copper.csv`)

| Item | Layer | Detail |
|---|---|---|
| Zone "v6 final DC+ link F.Cu J31" | F.Cu | DC+, priority 25 (over PGND pour 7's 24), clearance 2.5. Outline (9,-57) (18.5,-57) (18.5,-52) (22.5,-52) (22.5,-44) (24,-44) (24,-40.5) (9,-40.5): from J31's band tongue up into pour 5's lobe. |
| Zone "v6 final DC+ link In1.Cu J31" | In1.Cu | DC+, priority 25, clearance 2.5. Same north-south path from J31's In1 tongue, then east under pour 5 (x 18.5 ... 33, y -40.5 ... -52) and up to the via field (x 32 ... 37, y -35 ... -47). The south corner stays off the tongue's corner, because a shared corner left a 0.0 mm² sliver island of "v6 bus DC+ In1". |
| 7 stitching vias | through | DC+ vias, 0.457 / 0.3 mm, 0.9 mm grid: (33.4, -38.6), (34.2, -37.8), (34.4, -38.8), (35.0, -37.0), (35.2, -38.0), (36.0, -37.0), (36.0, -38.6). After the refill, each one is inside pour 5 on F.Cu and inside the In1 link zone (checked). DRC finds no dangling DC+ item. |
| Fill keep-out "v6 final DC+ link HV keep-out B.Cu 1" | B.Cu | The union of 2.5 mm + via radius + 0.08 mm discs round the vias, cut into PGND pour 0. Pour 0 goes 1798 -> 1749 mm² and stays one island. No other layer needed one. |

- Pad check: J31's four DC+ pads, C11-1 / C11-2 and C10-1 / C10-2.
- Kept-zone check: pour 5, "v6 bus DC+ F", "v6 bus DC+ In1", pour 7 and pour 0.
- Fence: x 5 ... 40, y -60 ... -33 (blocks F / C, west of E's x 40; nothing in E).
- A second run on the replayed board refuses (3 items missing).

## Effective width (refilled replay, `final_dc_width.py`)

| Leg | F.Cu | In1.Cu | Together |
|---|---|---|---|
| North-south, J31's tongue -> C10 row (narrowest at y -52.1, between J21's 2.5 mm ring / the 5V via (20.0, -55.2) and C10-1's ring) | 7.64 mm | 7.64 mm | **15.3 mm** |
| East-west, under pour 5 to the via field | pour 5 itself (wider than 10 mm) | 9.61 mm (narrowest at x 23.0) | — |

So F.Cu + In1 together exceed the 10 mm of V6_PLAN §5. Each layer alone has a 7.64 mm neck.

## The In1 part: what is near it, and why the via field is where it is

- **In1 copper of other nets nearby:**
  - J21's GND In1 run (x <= 7.4, y -47 ... -51) and the VCC / ADCLK vias at (8.7, -48.3) / (7.9, -47.5): the fill
    keeps 2.5 mm from them;
  - F's GPIO_BYPASS_RLY In1 lane (y -39.3, then north-east from (28.26, -39.3)): the outline stays south of it, and
    the fill keeps 2.5 mm;
  - PE8 / C10 / C7 (earth and PGND): 2.5 mm, through the fill clearance.
- **The In1 bus DC+ zone** is the same net; the link overlaps its J31 tongue.
- **No tracks on In1** at all, and nothing in the card area: check_layout OK.
- **Via field.** Where the In1 zone runs under pour 5 (x 22 ... 32, y -41 ... -47), no DC+ via fits on every layer.
  Three lanes close it in with the 2.5 mm high-voltage rule:
  - In3 MDATA along y -42;
  - B.Cu 15V along y -46.8;
  - In1 GPIO_BYPASS_RLY along y -39.3.

  The only free spot is north of MDATA, west of its x 39 run and east of GPIO's diagonal: x 32.6 ... 36.1,
  y -36 ... -39. Seven vias fit there; the field search rejected 68 other spots on In3. That is about 7 × 1 ... 1.5 A
  of via capacity for In1's share of the current. More vias would need MDATA (In3) or the 15V B.Cu run moved.

## Checks

| | 84bb98d | replayed |
|---|---|---|
| Open, whole board | 10 | **9** (DC+ closed) |
| DRC copper errors / parity | 0 / 0 | **0 / 0** |
| Pour islands | 82 on 78 pour layers | 84 on 80: the 2 new zones have 1 island each, no existing pour changed (pour 7 1, pour 0 1, bus DC+ In1 1) |
| High-voltage pairs (`block_A_hv.py --all`) | 126 | **126**, the same pairs |
| domain_gaps / check_layout / check_layout_v6 / assign_nets | OK | **OK** |
| check_all.sh (replay applied, rows appended) | passes | **ALL CHECKS PASSED** (`reports/v6/blocks/final_dc_check_all.log`) |

`tools/v6/route/final_dc_chain.sh` runs it all, and its log is `reports/v6/blocks/final_dc_chain.log`:
1. base refill and checks;
2. `final_dc_make.py zones`, then a refill;
3. `final_dc_make.py vias`, which places the vias (each tested by geo.Ctx with PGND pierceable), makes the keep-outs
   and writes the CSV;
4. replay on a fresh board, then `block_D_same.py`: replay = drawn, 5747 / 5747 items, 139 / 139 zones;
5. a second replay, which refuses;
6. checks, the high-voltage diff, the widths, renders and rows.

The board, `lib/v6_copper.csv` and the files check_all rewrites were put back to 84bb98d before the commit.

## Costs and notes

- **PGND F.Cu pour 7** loses its south-east part, 611 -> 413 mm² (x 6.5 ... 19.6, y -40.5 ... -57). It stays one
  island, and C10-1, J32 and C11-2 keep their PGND through B.Cu pour 0 / the In2 band.
- **PGND B.Cu pour 0** loses 49 mm² round the via field (keep-out).

## Renders

`reports/v6/blocks/final_dc/dc_<layer>.png`, x -2 ... 42, y -62 ... -30, one per copper layer. I looked at them:
- **F.Cu:** the link zone fills from J31's pads up past the AFE leg 1 header into pour 5.
- **In1:** the link from J31's tongue north, east under C11 / pour 5 and up to the via field at x 33 ... 36.
- **B.Cu:** the round keep-out in pour 0 round the via field.

## Rows

`reports/v6/blocks/final_dc_copper_rows.csv` has 11 rows:
- 9 `unrouted,*`: 7 vias and the 2 zone outlines;
- 2 `area`:
  - the B.Cu keep-out;
  - one F.Cu row covering pour 7's lost south-east part as the round trip sees it: x -2.3 ... 20.3,
    y -81.83 ... -37.53.

  The first check_all run failed only the Gerber round trip. Its one unexplained cluster was "F.Cu OTHER only
  Proteus 362.8 mm², box x -1.80 ... 19.80, y -81.33 ... -38.03": the lost pour 7 copper joins Proteus' old pour down
  to the strip, so it is one cluster. My first row (x 6 ... 24.5, y -57.5 ... -40) covered only part of it. The row
  now covers the whole box + 0.5 mm, and the second full check_all run is the one reported above.
