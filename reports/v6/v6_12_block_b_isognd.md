# v6 step 12: block B ISOGND on In3, INDUCTOR_OUTPUT neck (2026-11-29)

Branch `step-12`, cut from `v6-baseboard` e2b584e (step 11 integrated, 68 open). Not pushed. Script
`tools/v6/v6_12_block_b_isognd.py` (run once, like the other `v6_*` steps), log `reports/v6/v6_12_block_b_isognd.log`,
check_all log `reports/v6/v6_12_check_all.log`. New measuring tool `tools/v6/route/io_neck.py` (the neck below).

**Verdict.** Both changes are done and `tools/check_all.sh` passes (ALL CHECKS PASSED). Nothing got worse:

- open connections stay at 68;
- DRC has 0 copper errors and parity 0; the 35 accepted courtyard overlaps are the same pairs;
- no pour has more islands than before;
- the high-voltage pairs are the same lists: 10 in B, 149 on the whole board.

The INDUCTOR_OUTPUT neck grows from **1.67 mm to 2.79 mm**. One via is saved.

One thing goes beyond the wording of the brief. To move the AC_OUT_2 diagonal, **AC_OUT_1 moved with it**, by the same
1.5 mm. AC_OUT_1 runs parallel 2.08 mm south-east of AC_OUT_2, so AC_OUT_2 cannot move south-east alone without
coming closer to it. Moved together, the pair keeps its spacing. If the user wants AC_OUT_1 left in place, the most
AC_OUT_2 can move alone is about 0.4 mm. Up to that, the pair's smallest gap (1.65 mm, further east) still sets
their spacing. The neck would then be about 2.0 mm (an estimate from the 1.5 mm result, not measured).

## Before / after

| | e2b584e (refilled) | step 12 (refilled) |
|---|---|---|
| Open connections, whole board (DRC unconnected) | 68 | **68** |
| DRC copper errors / schematic parity | 0 / 0 | **0 / 0** |
| DRC courtyard overlaps (accepted) / dangling | 35 / 79 | 35, the same pairs / 79 |
| Pour islands (`islands.py`) | 78 on 74 pour layers | **78 on 74**, none worse |
| domain_gaps | OK | **OK** |
| check_layout / check_layout_v6 | OK / OK | **OK / OK** |
| assign_nets --check | OK, 0 orphans | **OK, 0 orphans** |
| High-voltage pairs in B (`block_B_hv.py`) | 10 | **10**, the same list |
| High-voltage pairs, whole board (`block_A_hv.py --all`) | 149 | **149**, identical output |
| Vias | | **-1** (ISOGND at the old C162-2 stub), none added |
| INDUCTOR_OUTPUT neck (`io_neck.py`) | 1.67 mm | **2.79 mm** |
| U4 side-2 ISOGND to U30-2 | about 63 mm (In3 17 mm + via + In4 46 mm) | **52 mm, all on In3** (4.5 mm kept + 47.6 mm new) |
| check_all.sh | passed (step 11) | **ALL CHECKS PASSED** (heavy-job lock, 10 GB available) |

## The changes

### 1. U4's ISOGND to U30 on In3

**The new run.** It is In3, 0.4 mm wide. 0.4 is the widest of the widths tried (0.4 / 0.3 / 0.25) that passes
`geo.Ctx`. It starts at the end of the kept In3 piece from the C37-1 via, (-98.5, 57.8), and runs:

- south to (-98.5, 53.3);
- east at y 52.5 to x -91;
- up to y 54.3 and east at y 54.3 to x -63;
- diagonally down into U30-2 at (-58.25, 50.124).

**Why it still swings west.** The ISO_AFE_SDM_RAW_VOLTAGE run on In3 is a fence between the C37-1 via and U30. It runs
from its via at (-95.55, 55.5) east and north-east to U30-6. ISOGND has to pass round the fence's west end, the via.
- 2.52 mm from that via (the rule is 2.5 mm).
- The y 54.3 stretch passes between J9-1 (INU_CHOKE, local clearance 2.5 mm) and the INU_SHUNT2 run at y 58.2. It is
  2.92 mm from the INU_SHUNT2 via (-81, 57.65) and more than 3 mm from J9-1.

**Deleted:**
- the In3 piece (-98.5, 57.8) -> (-98.4, 45.5) and its stub to the via;
- the ISOGND via (-98.37, 45.49). The script checks that only dead pieces end at it;
- the 9-piece In4 run from the via through the J9 / J7 gap into U30-2.

**Kept:**
- U4-5 -> C37-1 -> the C37-1 via (B.Cu), and the In3 piece from that via to (-98.5, 57.8). It stays 0.25 mm wide;
- the other ISOGND branch from U30-2 (In3 to the relay group's via at (-67.81, 11.73)).

**Keep-outs:**
- **`v6 block B HV keep-out F.Cu 1` / `B.Cu 1` deleted.** Since step 11 they were only the 2.81 mm circles round the
  via. The script checks that before it deletes them. Refilled, pour 29 (F.Cu) and pour 14 (B.Cu) close over the old
  via spot (renders `oldvia_F.Cu`, `u4_B.Cu`).
- **`v6 block B HV keep-out B.Cu 2` redrawn without the bump.** The new outline is the old outline cut down to the
  2.5 + 0.08 mm offsets of the B.Cu copper (non-HV, not INDUCTOR_OUTPUT) still under it: 23 objects.
  - Area: 88.95 -> 85.48 mm². The 3.47 mm² removed is the north side of the old U4-8 via circle. Its top now follows
    U4-8's own offset (y 68.6 instead of 69.31).
  - The script checks that (-95.6, 69.0) is outside the new outline and that the outline is still one piece.

### 2. INDUCTOR_OUTPUT neck

**Where the neck is.** It lies between the CM3-2 clearance ring and the 45 degree AC_OUT_2 track south-east of CM3-2.

**The move.** Both AC_OUT diagonals move 1.5 mm (perpendicular) south-east. Their corners slide 2.12 mm east along the
straight runs, and the outer ends stay where they were:
- AC_OUT_2: (-54.4, 36.7) -> (-60.279, 36.7) -> (-65.679, 31.3) -> (-77.8, 31.3);
- AC_OUT_1: (-53.5, 34.6) -> (-59.226, 34.6) -> (-64.725, 29.1) -> (-77.0, 29.1);
- both 0.1524 mm, as before. 6 tracks deleted, 6 drawn.

**Gaps.**
- Each new piece passes `geo.Ctx` and stands at least 2.5 mm from every other-net pad, track and via on B.Cu (partner
  excepted; the script checks this).
- The pair's diagonals stay 2.08 mm apart edge to edge.
- Refilled, the gaps (`gaps.py`-style scan, x -80 … -50, y 26 … 42) are the same as before:

  | Copper | Other copper | Gap |
  |---|---|---|
  | AC_OUT_2 | AC_OUT_1 (east, not moved) | 1.648 mm |
  | AC_OUT_2 | pour 14 (its clearance 2.0) | 2.001 mm |
  | AC_OUT_2 | INU_FILTER_INPUT | 2.947 mm |
  | INDUCTOR_OUTPUT | CM3-2 | 2.001 mm |
  | INDUCTOR_OUTPUT | J9-1 | 2.501 mm |
  | INDUCTOR_OUTPUT (link) | C162-2 | 2.501 mm |

**The neck** grows from **1.67 mm to 2.79 mm**.
- Measured by `tools/v6/route/io_neck.py`, the same erosion method as step 11. It reproduces step 11's 1.67 mm on
  e2b584e.
- The link zone outline and pour 14 are unchanged.

**No second track to R91-3.** It cannot be drawn on B.Cu:
- R91-3 (x -87.4 … -84.5, y 43.45 … 49.05) is boxed in. R91-4 (INU_CHOKE) is to its east and R91-1 is 0.8 mm north
  of it.
- The two sense tracks from R91-1 / R91-2 to U4 cross every way in from the north.
- J9-1 lies between the landing and R91.

## Integration rows

`reports/v6/v6_12_copper_rows.csv` has 34 rows, all appended to `lib/v6_copper.csv`. Every row has a 0.5 mm margin
(plus half the track width).
- 13 `unrouted,*` rows, one per new track piece: 7 ISOGND on In3, 6 AC_OUT on B.Cu.
- 21 `area,<layer>` rows:
  - one per deleted track (11 ISOGND, 6 AC_OUT);
  - the deleted via (`area,*`);
  - the old outlines of the two deleted keep-outs;
  - the old outline of the redrawn `B.Cu 2`.

check_board, ipc356_diff and gerber_roundtrip pass with them. `lib/v6_deviations.csv` is unchanged, because no part
moved.

## Proposals (not done)

1. **AC_OUT_1 moved too** (see the verdict). It needs the user's sign-off. The alternative is AC_OUT_2 alone by
   about 0.4 mm, for a neck of about 2.0 mm (estimate).
2. **The neck could grow further.** There is free board south-east of AC_OUT_1, so a larger shift of the pair is
   possible. 1.5 mm gave 2.79 mm.
3. **A shorter ISOGND run** would need the ISO_AFE_SDM_RAW_VOLTAGE In3 run (its west via at (-95.55, 55.5)) to start
   further east. That is not ISOGND's copper.
4. **The kept In3 piece** from the C37-1 via to (-98.5, 57.8) is 0.25 mm wide; the new run is 0.4 mm. It could be
   redrawn at 0.4 by moving its end 0.1 mm west.
5. **STATUS.md / V6_PLAN.md** are not updated on this branch. Record step 12 there when merging.

## What was wrong in the brief

1. **"Keep 2.5 mm between INDUCTOR_OUTPUT / AC_OUT_2 and every other net"** cannot hold for the copper as it is:
   - pour 14 (clearance 2.0 mm) is 2.0 mm from AC_OUT_2 and from CM3-2;
   - AC_OUT_2 is 1.65 mm from AC_OUT_1. Both nets are HV, and the HV-HV rule is 1.0 mm.

   What was done: every new piece keeps 2.5 mm from every other net except its partner, and no existing gap shrank.
2. **"Move the AC_OUT_2 tracks south-east"** cannot be done alone without bringing them closer to AC_OUT_1, which runs
   parallel to them. Hence AC_OUT_1 moved too.
3. **"Add a second track to R91-3"**: not possible on B.Cu (above).
4. **"Detours about 55 mm"**: it was about 63 mm, including the via. The new run is 52 mm, not much shorter, because
   the ISO_AFE_SDM_RAW_VOLTAGE fence on In3 forces it round the fence's west end. The step 11 suggestion to go
   "east, south of the y 60.3 and y 58.2 runs" was right, but there is no way under the fence without first going
   west.
5. **`tools/p2k` links** were made as in steps 9 to 11. `tools/p2k` is a submodule path, so they do not show in
   `git status` and were not committed.

## Renders (refilled result board, each with a `_before` twin; looked at)

`reports/v6/v6_12/`:
- `isognd_In3.Cu.png`: the new ISOGND run from the C37-1 via piece south, under the ISO_AFE fence, east at y 54.3,
  and into U30-2.
- `isognd_In4.Cu.png`: the old In4 run through the J9 / J7 gap is gone; the other In4 runs are untouched.
- `u4_B.Cu.png`: pour 14 fills the old via spot. The keep-out round U4 has lost its north bump at the old U4-8 via.
- `oldvia_F.Cu.png`: pour 29 fills the old via spot.
- `neck_B.Cu.png`: the AC_OUT pair 1.5 mm further south-east, with a wider link fill between CM3-2 and AC_OUT_2.
