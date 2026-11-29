# v6 step 11: block B tweaks (2026-11-29)

Branch `block-B-tweaks`, cut from `v6-baseboard` 50233ab (blocks E, F, A and B and steps 9 / 10 integrated, 68 open).
Not pushed. Script `tools/v6/v6_11_block_b_tweaks.py` (run once, like the other `v6_*` steps), log
`reports/v6/v6_11_block_b_tweaks.log`, check_all log `reports/v6/v6_11_check_all.log`.

**Verdict.** All four changes are done and `tools/check_all.sh` passes (ALL CHECKS PASSED). Nothing got worse:

- open connections stay at 68;
- DRC has 0 copper errors and parity 0;
- the 35 accepted courtyard overlaps are the same pairs;
- no pour has more islands than before;
- the high-voltage rule is not worse anywhere. Pairs in B went from 11 to 10, and on the whole board from 150 to 149.
  The fixed pair is C37-2 / R94-2.

2 vias are saved, one by change 1 and one by change 2.

Things that did not go as the brief expected:

- **Change 1 keeps one old via and two smaller keep-outs.** U4's ISOGND reaches U30 through the via at the old
  C162-2 stub, (-98.37, 45.49), so that via stays. It still stands in pour 14 and pour 29. Block B's keep-outs
  `F.Cu 1` / `B.Cu 1` therefore shrink to a 2.5 mm circle round that via; they are not deleted.
- **Change 2 frees one of the two 3V3_ISO vias, not both.** The C37-2 via is also where the ISO link to the D
  port starts on In4.

## Before / after

| | 50233ab (refilled) | step 11 (refilled) |
|---|---|---|
| Open connections, whole board (DRC unconnected) | 68 | **68** |
| DRC copper errors / schematic parity | 0 / 0 | **0 / 0** |
| DRC courtyard overlaps (accepted) | 35 | 35, the same pairs |
| DRC dangling | 79 | 79 |
| Pour islands (`islands.py`) | 77 on 73 pour layers | **78 on 74**. The only change is the new zone `v6 INDUCTOR_OUTPUT link B.Cu`, which counts as "WORSE: None -> 1"; no existing pour changed its count |
| domain_gaps | OK | **OK** |
| check_layout / check_layout_v6 | OK / OK | **OK / OK** |
| assign_nets --check | OK, 0 orphans | **OK, 0 orphans** |
| High-voltage pairs in B (`block_B_hv.py`) | 11 | **10**, all old (listed in block_B.md proposal 5, minus R94-2 / C37-2) |
| High-voltage pairs, whole board (`block_A_hv.py --all`) | 150 | **149**; the list is the old one minus R94-2 / C37-2, with every gap the same |
| Vias | | **-2** (5V_ISOL at the old C162, 3V3_ISO at U4-8), none added |
| check_all.sh | passed (block B) | **ALL CHECKS PASSED** (about 17 min, heavy-job lock, 14 GB available) |

## The changes

### 1. C162 next to U30

- **The move.** C162 moves from (-99.15, 44.29) beside U4 to (-59.0, 45.4) on the bottom, turned 180 degrees.
  It sits just south of U30's courtyard, with 0.16 mm between the two courtyards.
  - Pad 1 (5V_ISOL) is at (-58.225, 45.4), right under U30-1.
  - Pad 2 (ISOGND) is at (-59.775, 45.4).
- **Why that side.** U30 is a through-hole SIP on the bottom, so its body covers its own courtyard.
  - West: the INDUCTOR_OUTPUT track and the pour 14 tongue (change 4) leave no room for 2.5 mm.
  - East: the ISODC+ pour.
  - South: free.
- **New copper:** two B.Cu tracks, 0.3 mm wide, straight onto the through-hole pins.
  - 5V_ISOL: C162-1 -> U30-1, 2.2 mm.
  - ISOGND: C162-2 north along x -59.775, west of U30-1 (0.58 mm from its pad), -> U30-2, 5.4 mm.
- **Deleted, about 51 mm of copper:**
  - C162's two B.Cu stubs;
  - the 5V_ISOL via (-99.92, 43.09);
  - the 10-piece 5V_ISOL In4 run from that via through the J9 / J7 gap into U30-1, 48.8 mm. The kept In4 run from
    U30-1 to the D2 port is untouched.
  - **Vias saved: 1.**
- **Kept:** the ISOGND via (-98.37, 45.49). It joins the In3 run from the C37-1 via (U4-5 / C37-1) to the In4 run to
  U30-2, and it is tied to C37-1 by track (In3 -> C37-1 via -> B.Cu stub). U4's ground path to U30 is the same as
  before.
- **Keep-outs.** The block B fill keep-outs `v6 block B HV keep-out F.Cu 1` / `B.Cu 1` covered C162 and both vias
  (about 7.2 × 8.0 mm). Each one is now a 2.81 mm circle round the kept via (2.5 mm + via radius + 0.08 mm), with
  the same names. Refilled, pour 29 (F.Cu) and pour 14 (B.Cu) stand 2.58 mm from the via and fill in again where
  C162 was (render `c162_old_*`).
- **Gaps at the new place** (refilled):

  | Copper | Nearest high-voltage copper | Gap |
  |---|---|---|
  | C162-1 | INU_FILTER_INPUT track at J10 | 2.88 mm |
  | C162-2 | the new link zone (change 4) | 2.50 mm |
  | ISOGND track | the new link zone | 2.50 mm |
  | ISOGND track | U30-4 (INU_SHUNT2) | 4.2 mm |

  No fill keep-out was needed at the new place.
- **Checks:** check_layout_v6 rule 5 (the inductor profile) skips bottom parts, and C162 is SMD, so the lug rule
  does not count it.

### 2. C37 0.2 mm west

- **Which part.** C37 moves from (-93.553, 60.771) to (-93.753, 60.771). R94 0.2 mm east gives the same gap, but
  its courtyard overlap with D9 would grow from 0.047 to 0.194 mm². Moving C37 west shrinks its overlap with U4
  instead (0.329 -> 0.212 mm²). The DRC courtyard pairs are unchanged.
- **Gap:** C37-2 (3V3_ISO) to R94-2 (ISO_AFE_SDM_RAW_VOLTAGE) goes from 2.336 to **2.513 mm**. 0.15 mm would give
  2.468, so 0.2 mm is the least that works.
- **C37's tracks end inside the moved pads** (checked by the script): U4-5 -> C37-1, the C37-1 stub to its ISOGND via,
  and the C37-2 stub to its 3V3_ISO via.
- **3V3_ISO simplified.** C37-2 now reaches U4-8 on B.Cu, by a 0.2 mm track 6.6 mm long. It goes north at
  x -92.85, east of U4-5 … U4-7 (0.27 mm from their pads), and enters U4-8 from the east.
  - Gaps: 2.65 mm to R94-2, 3.24 mm to the ISO_AFE_SDM_RAW_VOLTAGE via, 2.58 mm to pour 14.
  - Deleted: the U4-8 B.Cu stub, the U4-8 via (-95.6, 66.5), and the In4 pieces (-93.6, 59.8) -> (-93.6, 64.5) ->
    (-95.6, 66.5). **Vias saved: 1.**
  - Kept: the C37-2 via (-93.6, 59.8). The In4 ISO link to the D port (x = -38) starts there, and the link cannot
    leave U4 on B.Cu (pour 14 and the side-1 copper are in the way).
- **New fill keep-out:** `v6 step 11 HV keep-out B.Cu 1` (x -95.95 … -90.17, y 58.09 … 68.40, fill only). It is
  made the same way as blocks A / B made theirs. Pour 14 under U4's body stood 2.25 mm from the new track and about
  2.4 mm from the moved C37-1; the keep-out cuts it back by about 0.3 mm (render `c37_u4_B.Cu*`). See proposal 1.

### 3. In3 reserve "v6 route reserve sdm west run In3" cut to x >= -38

The outline goes from (-62 … 5, 52.6 … 60) to (-38 … 5, 52.6 … 60). The rule area keeps its settings (no tracks, no
vias, In3). Block B's part, over U30-4 / U30-6 and the column beside it, is gone. It is a rule area without a fill
restriction, so no copper changes and no row is needed.

### 4. INDUCTOR_OUTPUT link zone over the pour 14 tongue

- **The zone:** `v6 INDUCTOR_OUTPUT link B.Cu`, net INDUCTOR_OUTPUT, B.Cu, priority 15 (pour 14 is 14), clearance
  2.5 mm, outline x -68 … -61.5, y 34 … 50.5, locked.
- **What it covers.** It lies over the tongue where block B's INDUCTOR_OUTPUT track from the D port lands
  ((-66.25, 44) … (-66.2, 50.2)). It reaches south over the body of pour 14 below CM3-2 / J9.
- **Overlaps.** Its outline overlaps no zone of another net on B.Cu; the script checks this before it adds the zone.
  So the higher priority beats no other net.
- **Its 2.5 mm clearance shapes the fill.** Refilled, it holds 2.50 mm to C162-2, CM3-2 (INU_FILTER_INPUT), J9
  (INU_CHOKE) and the AC_OUT_2 track at (-54.4, 36.7). The fill is one island of 57.8 mm².
- **Neck.** The narrowest neck between the track's landing and the pour body grows from **0.64 mm** (pour 14 alone)
  to **1.67 mm** (pour 14 + link).
  - Measured by eroding the fill until the track region and the pour body come apart.
  - The neck is now set by the CM3-2 clearance ring on one side and the AC_OUT_2 tracks south-east of it on the other,
    both at 2.5 mm.
  - The zone has its own outline, so an outline change of pour 14 at the tongue can no longer cut the link.
- **The 2.0 mm pour.** Pour 14 itself still has clearance 2.0 mm; it fills its old tongue under the link, as before.

### Checks inside the script

- **Before any change** (all or nothing, exit 1 otherwise), the script requires:
  - each part at its 50233ab place and turn;
  - every deleted track and via found exactly once;
  - the kept tracks and vias the new copper or the kept via depends on (7 tracks, 2 vias);
  - the two block B keep-outs;
  - the reserve with its old outline;
  - no link zone yet;
  - pour 14 below priority 15;
  - no other-net B.Cu zone under the link outline.
- **After the moves:** it checks the 4 pads of C162 / C37 for net and position, the C37-2 / R94-2 gap (>= 2.5 mm),
  and that C37's kept track ends lie inside the moved pads.
- **New copper:** each piece goes through `geo.Ctx` (2.5 / 1.0 mm high-voltage rule, the U4 side-1 group, domain
  gaps, pours, keep-outs) and the block B fence.

## Integration rows and deviations

- **`reports/v6/v6_11_copper_rows.csv`** has 34 rows, all appended to `lib/v6_copper.csv`:
  - 11 `unrouted,*` rows: one per new track piece (half width + 0.6 mm), one for the link zone (outline + 0.5 mm),
    and one over each new cluster (C162 with its two tracks, C37 with the 3V3_ISO track). The round trip then finds
    every corner of a cluster's box in one row.
  - 23 `area,<layer>` rows: one per deleted track and via (+0.6 mm), C162's old and new pad places, C37's old and new
    pads together, the old outlines of the two shrunk keep-outs, and the new fill keep-out.
- **`lib/v6_deviations.csv`:** unchanged. `make_v6_lists.py --nets` reproduces it exactly.
  - C37 already has its `moved` row (v6 step 3).
  - C162 is a v6 part (`part,C162`, not in Proteus), so it takes no `moved` row.
  - `tools/v6/v6_parts.py` gained a comment saying so.
- check_board, ipc356_diff and gerber_roundtrip pass with these rows.

## Proposals (not done)

1. **The new fill keep-out** `v6 step 11 HV keep-out B.Cu 1` (pour 14 cut back about 0.3 mm under U4's body for the
   3V3_ISO track and the moved C37) needs the same sign-off as blocks A / B's.
2. **U4's ISOGND detour.** U4-5 / C37-1 still reach U30-2 the long way: In3 west and south to (-98.4, 45.5), then
   In4 back east through the J9 / J7 gap, about 55 mm. A shorter ISOGND link would let the via (-98.37, 45.49) and
   both shrunk keep-outs go. That is the rest of the saving the block B report expected from moving C162. Two ways:
   - In3 from the C37-1 via east, south of the ISO_AFE_SDM_RAW_VOLTAGE run (y 60.3) and the INU_SHUNT2 run (y 58.2),
     into U30-2. The reserve cut of change 3 opens x < -38 on In3.
   - Join an ISOGND plane / pour, if D plans one.
3. **The rest of keep-out `v6 block B HV keep-out B.Cu 2`** still has a bump round the deleted U4-8 via
   (-95.6, 66.5). It is harmless (pour 14 just stays back there) but could be redrawn.
4. **The link neck (1.67 mm)** is now set by the AC_OUT_2 tracks south-east of CM3-2. Moving those tracks about
   1 mm south-east, or a second INDUCTOR_OUTPUT track from the D-port run to R91-3, would widen it further. The
   2.5 mm clearance of the link zone stays either way.
5. **STATUS.md / V6_PLAN.md** are not updated on this branch. Record step 11 there when merging.

## What was wrong in the brief

1. **"If that frees the two 3V3_ISO vias".** Only the U4-8 via goes. The C37-2 via is also the start of the In4 ISO
   link to the D port.
2. **"If the fill keep-out block B made round C162 is no longer needed, remove it".** It is still needed, smaller:
   the ISOGND via at the old C162-2 stub carries U4's ground to U30 and stays in pours 14 / 29. So the two keep-outs
   shrink to a circle round it. Deleting the via would mean rerouting U4's ISOGND, which is not C162's copper
   (proposal 2).
3. **"Record moved parts … adds a `moved` row".** No row is added: C37 had one already, and C162 is a v6 part, not a
   Proteus part.
4. **"The round trip tests every corner of each copper cluster's box against one row".** In
   `tools/gerber_roundtrip.py`, each corner is tested on its own against all rows (`deviations.in_area`). The corners
   may lie in different rows, as long as each corner is in some row. The cluster rows were added anyway.
5. **The block B report called the tongue x -66.5 … -66.** The pour outline actually stops at x -65.52. The fill neck
   between the CM3-2 clearance ring and that edge was 0.64 mm.
6. **`tools/p2k` links** were made as in steps 9 / 10. `tools/p2k` is a submodule path, so they do not show in
   `git status` and were not committed.

## Renders (refilled result board; looked at)

`reports/v6/v6_11/` (each with a `_before` twin where useful):

- `u30_B.Cu.png`: C162 below U30, its 5V_ISOL track straight up into U30-1, ISOGND west of U30-1 into U30-2. The
  link zone fills the old tongue to x -62 and down into the pour body.
- `u30_In4.Cu.png`: the 5V_ISOL run from the west into U30-1 is gone. The ISOGND run into U30-2 and the 5V_ISOL run
  from U30-1 to the D2 port remain.
- `c37_u4_B.Cu.png`: the 3V3_ISO track from C37-2 north, east of U4-5 … U4-7, into U4-8. The U4-8 via is gone, and
  the pour 14 tongue under U4 sits a little further east.
- `c37_u4_In4.Cu.png`: the ISO link leaves the C37-2 via as before; the piece to the old U4-8 via is gone.
- `c162_old_B.Cu.png` / `c162_old_F.Cu.png`: pour 14 / pour 29 fill in where C162 and the 5V_ISOL via were, leaving a
  round hole at the kept ISOGND via.
- `tongue_B.Cu.png`: the link zone over the tongue between J9 / CM3-2 and U30.
- `sense_In4.Cu.png`: the whole sense area on In4 (x -102 … -36, y 38 … 72).
