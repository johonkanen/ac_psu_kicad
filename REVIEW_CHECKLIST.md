# Review checklist before ordering: v6 baseboard and half-bridge power card

Started 2026-12-01. Baseboard: this repository, branch `step-16` (v6 step 16 on `main` 2e3fae9;
`kicad/ac_psu.kicad_pcb`). Card: `~/dev/hb_power_card-rev1`, branch `card-rev1` at b8340c5 with the via-row change
of section 1.2 (`kicad/hb_card.kicad_pcb`).

`[x]` checked and fine, `[!]` checked and needs a change or a decision, `[ ]` not checked yet. The automatic checks
(`tools/check_all.sh` on both boards) already cover DRC, schematic parity, the insulation gaps between domains and the
placement envelopes; the items below are what those checks do not see.

## 1. Copper loss and narrow joints at 20 A (run 2026-12-01)

Tool: `tools/review/copper_export.py` + `tools/review/copper_loss.py`, cases in `tools/review/cases_*.json`, results
and plots in `reports/review/copper_loss/`. Method and limits: section 1.3.

### 1.1 Baseboard

All 29 cases at 20 A on the board after v6 step 16 (35 µm outer copper) and the same board with 70 µm outer
copper (user 2026-12-01: 2 oz outer copper is an option). Paths that are alternatives on one net are listed
separately; the "together" figure takes one path per net.

| Case | Net, path | Now: mΩ / W | With 2 oz outer: mΩ / W | Before step 16 |
|---|---|---|---|---|
| `afe_L1_1_acin1` | `AC_IN_1`, ACIN1 → R20.3 | 0.62 / 0.25 | 0.31 / 0.12 |  |
| `afe_L1_2_jee` | `JEE`, R20.1 → CM2.3 | 4.50 / 1.80 | 2.25 / 0.90 |  |
| `afe_L1_3_cmfilt1` | `CMFILT1`, CM2.2 → CM1.3 | 1.63 / 0.65 | 0.81 / 0.33 |  |
| `afe_L1_4_filter_input` | `FILTER_INPUT`, CM1.1 → FILTER_IN1 | 0.30 / 0.12 | 0.18 / 0.07 |  |
| `afe_L2_1_acin2` | `AC_IN2`, ACIN2 → CM2.4 | 2.90 / 1.16 | 1.45 / 0.58 |  |
| `afe_L2_2_cmfilt2` | `CMFILT2`, CM2.1 → CM1.4 | 1.64 / 0.66 | 0.82 / 0.33 |  |
| `afe_L2_3_lemout` | `LEMOUT`, CM1.2 → R48.3 | 11.87 / 4.75 | 5.94 / 2.37 |  |
| `afe_L2_4_afe_choke1` | `AFE_CHOKE1`, R48.4 → FILTER_OUT1 | 0.22 / 0.09 | 0.11 / 0.04 |  |
| `afe_L2_5_sw_afe_1` | `SW_AFE_1`, J5 → J5S | 0.43 / 0.17 | 0.25 / 0.10 |  |
| `dc+_J31_J35` | `DC+`, J31 → J35 | 2.80 / 1.12 | 1.83 / 0.73 |  |
| `dc+_J33_J35` | `DC+`, J33 → J35 | 1.38 / 0.55 | 0.90 / 0.36 |  |
| `dc+_J31_J33` | `DC+`, J31 → J33 | 1.86 / 0.75 | 1.22 / 0.49 |  |
| `pgnd_J36_J32` | `PGND`, J36 → J32 | 3.53 / 1.41 | 2.08 / 0.83 |  |
| `pgnd_J36_J34` | `PGND`, J36 → J34 | 1.65 / 0.66 | 0.97 / 0.39 |  |
| `pgnd_J34_J32` | `PGND`, J34 → J32 | 2.46 / 0.98 | 1.45 / 0.58 |  |
| `isodc+_J41_J37` | `ISODC+`, J41 → J37 | 3.62 / 1.45 | 2.36 / 0.94 |  |
| `isodc+_J41_J39` | `ISODC+`, J41 → J39 | 1.49 / 0.60 | 0.97 / 0.39 |  |
| `isodc+_J39_J37` | `ISODC+`, J39 → J37 | 2.50 / 1.00 | 1.63 / 0.65 |  |
| `isopgnd_J38_R64` | `ISOPGND`, J38 → R64.3 | 5.86 / 2.35 | 3.42 / 1.37 | 16.98 / 6.79 |
| `isopgnd_J40_R64` | `ISOPGND`, J40 → R64.3 | 2.64 / 1.05 | 1.35 / 0.54 | 13.13 / 5.25 |
| `isopgnd_J38_J40` | `ISOPGND`, J38 → J40 | 3.19 / 1.28 | 2.07 / 0.83 |  |
| `dab_ground_R64_J42` | `DAB_GROUND`, R64.4 → J42 | 0.56 / 0.23 | 0.28 / 0.11 |  |
| `inv_B_1_sw_inv_b` | `SW_INV_B`, J7S.1 → J7 | 1.08 / 0.43 | 0.70 / 0.28 |  |
| `inv_B_2_inu_choke` | `INU_CHOKE`, J9 → R91.4 | 0.81 / 0.32 | 0.44 / 0.17 | 4.69 / 1.88 |
| `inv_B_3_inductor_output` | `INDUCTOR_OUTPUT`, R91.3 → CM3.1 | 0.21 / 0.09 | 0.11 / 0.04 |  |
| `inv_B_4_afe_relay` | `AFE_RELAY`, CM3.3 → R79.1 | 1.43 / 0.57 | 0.72 / 0.29 |  |
| `inv_B_5_ac_out_1` | `AC_OUT_1`, R79.3 → ACOUT1 | 0.93 / 0.37 | 0.46 / 0.19 |  |
| `inv_A_1_inu_filter_input` | `INU_FILTER_INPUT`, J10 → CM3.2 | 1.57 / 0.63 | 1.57 / 0.63 |  |
| `inv_A_2_ac_out_2` | `AC_OUT_2`, CM3.4 → ACOUT2 | 0.90 / 0.36 | 0.45 / 0.18 |  |

Together: 19.0 W now (25.0 W before step 16), 10.6 W with 2 oz outer copper.

Fixed in v6 step 16 (`tools/v6/v6_16_necks.py`, 2026-12-01; DRC unchanged, check_all passes):

- [x] **`INU_CHOKE`, J9 → R91 pad 4** (inverter inductor to its shunt): was one 2 mm track on In3 (15 µm copper) and
      one via, 4.7 mΩ / 1.9 W. A 3.0 mm B.Cu track now joins the two pads: 0.81 mΩ /
      0.32 W.
- [x] **`ISOPGND` to R64 pad 3** (the DAB secondary's return through its shunt): was a 0.8 mm B.Cu track, one via and
      a 2 mm strip of the old F.Cu pour, 13.1 mΩ / 5.3 W from J40. An F.Cu pour now runs from the bus end at J40
      south of J26 and along the lane between J41 and R64: 2.64 mΩ /
      1.05 W from J40, 5.86 mΩ / 2.35 W
      from J38. What is left: the pour passes a gap about 1 mm wide and 1.3 mm long between J26's last pin and J41's
      2.5 mm clearance (0.4 W of the loss, F.Cu only; the other layers there hold ISODC+ and ISOGND). Wider needs
      J26 or J41 moved.

Open:

- [!] **`LEMOUT`, CM1 pin 2 → R48 pad 3** (AFE line to its shunt): B.Cu only, about 70 mm long and 4-8 mm wide,
      squeezed to about 2 mm beside the pads of C19 and at C161; 11.9 mΩ,
      4.7 W, no single neck (the three densest spots hold 21 % of the loss). 2 oz outer
      copper halves it (5.9 mΩ / 2.4 W); a second layer under
      it or solder on a mask opening are the other levers. Now the largest loss on the board.
- [!] **`JEE`, relay R20 pin 1 → CM2 pin 3**: 4.5 mΩ, 1.8 W; densest at
      R10's pads (352 A/mm2). 2 oz: 2.2 mΩ / 0.9 W.
- [!] **`AC_IN2`, ACIN2 → CM2 pin 4**: 2.9 mΩ, 1.2 W, F.Cu only.
      2 oz: 1.4 mΩ / 0.6 W.
- [ ] `CMFILT1`, `CMFILT2`, `AFE_RELAY`, `INU_FILTER_INPUT`: 1.4-1.6 mΩ, about 0.6 W each, single outer layer
      (`INU_FILTER_INPUT` leans on In1 near C162: 412 A/mm2 in a small spot). Acceptable or not depends on the
      target; all but `INU_FILTER_INPUT` halve with 2 oz.
- [x] DC bus planes (`DC+`, `PGND`, `ISODC+`, `ISOPGND` between the card terminals): 1.4-3.6 mΩ per terminal
      pair, 0.6-1.5 W. No narrow joint; the DC+ link at J31 shows no hot spot (0.00 W in its vias).
- [x] `AC_IN_1`, `FILTER_INPUT`, `AFE_CHOKE1`, `SW_AFE_1`, `DAB_GROUND`, `SW_INV_B`, `INDUCTOR_OUTPUT`,
      `AC_OUT_1`, `AC_OUT_2`: at most 1.1 mΩ and 0.43 W.

Options (user 2026-12-01):

- **2 oz outer copper:** total 19.0 → 10.6 W. Against JLC's capability page (read
  2026-12-01, multilayer):
  - track / gap 0.15 / 0.15 mm for 2 oz (0.09 / 0.09 mm for 1 oz): the board's narrowest outer tracks are 0.15 mm
    (35 of them; 1069 at 0.152 mm) and its clearance rule is 0.15 mm, so it is exactly on the limit, with no margin.
  - annular ring "2 oz: 0.254 mm or above" (1 oz: 0.20 mm recommended, 0.15 mm minimum), stated for plated holes;
    the page does not say whether it applies to vias. The board's 512 vias are 0.457 / 0.3 mm (ring 0.079 mm, legal
    as vias at 1 oz) and the headers have small rings: J11 0.127 mm, J21-J26 0.155 mm, J12 0.175 mm, relay coil
    pins 0.25 mm. **Ask JLC before choosing 2 oz**; J11's ring is below their 1 oz minimum as well.
  - solder mask between pads 0.20 mm for 2 oz (0.10 mm for 1 oz): U25 / U26 (pad gap 0.15 mm) lose their mask
    bridges.
- **Solder on mask openings:** solder conducts about 7 times worse than copper, so 0.3 mm of it is worth about
  40 µm of copper. Useful on the long single-layer runs (`LEMOUT`, `JEE`, `AC_IN2`, `CMFILT1/2`); not modelled yet.

### 1.2 Card

| Case | Net, path | Now: mΩ / W | Before |
|---|---|---|---|
| `dc+_J1_Q1` | `DC+`, J1 → Q1.D | 4.96 / 1.98 | 13.82 / 5.53 |
| `sw_Q1_J3` | `SW`, Q1.S → J3 | 0.60 / 0.24 | 0.50 / 0.20 |
| `sw_J3_Q2` | `SW`, J3 → Q2.D | 0.49 / 0.19 | 0.39 / 0.16 |
| `dc-_Q2_J2` | `DC-`, Q2.S → J2 | 0.15 / 0.06 | 0.15 / 0.06 |
| `mid_J4_caps_hi` | `MID`, J4 → C7+C8+C9 | 0.10 / 0.04 | 0.10 / 0.04 |
| `mid_J4_caps_lo` | `MID`, J4 → C11+C12+C13 | 0.03 / 0.01 | 0.03 / 0.01 |

- [x] **`DC+`, terminal J1 → Q1 drain, narrow strip removed (2026-12-01, `tools/copper_data.py` in the card
      repository):** the net runs only on In2 (35 µm) between the terminal at the bottom and Q1 at the
      top, and the clearance slots of two via rows cut that plane; one passage was a strip about 0.4 mm wide at the
      plane's east edge, holding 3.2 W of 5.5 W. The LS-source DC- rows moved 2 mm and lost one via each (card frame
      x 17.5 ... 22.5, 12 vias, were 14); the SW rows keep x 16.9 ... 19.9 (8 vias, were 16). Card rebuilt
      (build_board, copper, route: 154 connections, 0 failed; check_all passes). Now
      5.0 mΩ / 2.0 W, no dominant neck (largest 8 % of the loss); `SW`
      rose by 0.1 mΩ.
- [!] **`DC+` is still plane-limited:** about 45 mm of 1 oz inner copper with roughly 5 mm of effective width.
      Halving it again needs 2 oz inner copper (JLC offers it) or DC+ copper on a second layer. For the planning
      session: the same passages carry the ripple current between the capacitor bank and Q1, and fewer SW / DC-
      vias change the commutation loop slightly; the loop study (sim/loop.py) was not rerun.
- [x] `SW` (Q1 source → J3, J3 → Q2 drain): 0.6 / 0.5 mΩ, 0.2 W.
- [x] `DC-` (Q2 source → J2): 0.15 mΩ, 0.06 W.
- [x] `MID` (J4 → capacitor pads): at most 0.1 mΩ.
- [ ] The switching-frequency current between the capacitor bank and the switches is not in this check.

### 1.3 Method and limits

- 20 A DC from one terminal of a net to the next, one net at a time; copper at 60 °C (1.99e-8 ohm m).
- Copper from the board file: filled zones with their thermal spokes, tracks, pads; 0.1 mm grid on the baseboard,
  0.05 mm on the card. Via barrels 18 µm plating; soldered through-hole pads join all layers; the pads of one
  terminal are one equipotential.
- Baseboard copper 35 µm outer, 15.2 µm inner (board file). Card copper 70 µm outer, 35 µm inner (CARD_REV1_PLAN;
  the stack is not in the card's board file and JLC's build for 2 oz outer copper is not confirmed).
- Temperature rise: the loss heats a sheet made of all the board's copper plus the laminate, cooled on both faces at
  10 W/m2K. Nothing else is in the model: no heat taken by terminals, wires, parts or the heatsink, and no heat
  added by shunts, relays, chokes or the switches. Read the rise as a ranking of weak spots, not as a prediction.
  The card is clamped to the heatsink in the unit, so its real rise is far lower than in this model.
- Not covered: skin and proximity effect (switching-frequency ripple in the DC bus and the SW copper), the contact
  resistance of terminals, lugs and press-fit pins, and the parts themselves.

## 2. Current-carrying parts and joints (both boards)

- [ ] Every power terminal, lug and wire gauge against 20 A continuous and the DAB's 15-20 A RMS: M4 landings, M3
      REDCUBE press-fit 7462810, pigtail holes, blade tabs, PE screws.
- [ ] Press-fit holes 1.475 +/- 0.05 mm finished: does JLC hold it (open in the card's STATUS).
- [ ] Relays R20 / R79, shunts R48 / R91 / R64, CM chokes CM1-CM3: rated current and dissipation at 20 A.
- [ ] Thermal reliefs: which power pads have spokes and which are solid; solderability of the solid ones by hand.
- [x] DC+ link at J31 (STATUS: only 7 stitching vias carry In1's share): no hot spot at 20 A in item 1.
- [ ] Bulk capacitor ripple current and its path in the planes (not part of the 20 A DC check).

## 3. Insulation and safety

- [ ] The 126 old 2.5 mm pairs from the v4 copper (STATUS): list them, decide which matter at 450 V.
- [ ] Creepage at the card terminals and pigtail holes on the baseboard, lugs and screw heads included.
- [ ] PE6 / PE7 screw heads against the Y capacitors (accepted "for now" in v5 step 13): recheck on real parts.
- [ ] Aux transformer T1: reinforced barriers, fly-lead holes, margin tape, hipot plan.
- [ ] Card: SW to DC+ / DC- spacing under the parts, the high-side driver's isolation barrier and its transformer,
      the insulating pad and the low parts under it on side A.
- [ ] Control-card domain (CTRL): the barriers to both power sides after the final routing passes.

## 4. Schematic and function

- [ ] The 10 ERC warnings read one by one.
- [x] Card header pinout against the baseboard headers J21-J26, pin by pin, with supply and ground pins
      (2026-12-02): the card's schematic source and board agree with the baseboard on all ten pins; pins 8 and 10
      are open on both.
- [x] Header footprint (Samtec SHF-105-01-L-D-TH, the same generated footprint on both boards) against Samtec's
      print SHF-1XX-01-X-D-XX-XX-XX rev AB, sheet 1 (2026-12-02): pin 1 at one end with the odd row on the side of
      the polarising slot, even row opposite; body 12.70 x 5.59 mm; pins on 1.27 x 1.27 mm centred in the body;
      slot 2.54 mm wide in the odd-row wall. The footprint has all of that the right way round.
- [ ] Header hole size: 0.74 mm for the 0.41 mm square pin (0.58 mm across corners) is taken from the right-angle
      layout; Samtec's through-hole footprint drawing could not be downloaded (403). The cable must be FFSD
      without the strain-relief option (Samtec catalogue: SHF does not take -SR).
- [ ] Control card (efinix_soc_board) pin nets against J11 / J12 after the last pin swaps in block E.
- [ ] Sigma-delta clock and data: series resistors, routing length, which isolator channel carries which signal.
- [ ] B0512S (U29 / U30): minimum load, unregulated output against the ADuM7701 supply range.
- [ ] Aux flyback: U18 drain copper (230 mm2 was wanted), clamp, line over-voltage stop at 478 V, EEL19 winding
      design run still open.
- [ ] Gate drive on the card: R_off value (10R in the BOM; the 2026-11-26 loop study and the DAB 4 kW work point to
      3R3-6R8), R_on, the high-side gate loop of about 21 mm.
- [ ] Card variants: which parts are fitted on the AFE, inverter and DAB cards (MID capacitors, MID hole).

## 5. Mechanics and assembly

- [ ] Card envelope on the baseboard: 33 x 58 mm cards, board edge 2 mm from the heatsink face, wire lengths from
      each card's SW terminal to its landing (J5S, FILTER_IN1, J7S, J10) and the DAB leads.
- [ ] Control card 5.3 mm above the baseboard: tall parts under it; an ISO card east of J11 cannot be pulled with
      the control card in place (STATUS open question).
- [ ] Toroids on 5 mm spacers: 54 x 28 mm profile, lead holes, the disc capacitor height assumed 16 mm.
- [ ] Mounting holes and standoffs, PE screws M3 with 6.0 mm heads.
- [ ] Card: press bars, terminal height 7 mm, header mating height with the SHF header on the baseboard.

## 6. Manufacturing

- [ ] Baseboard: via-in-pad list (59) ordered filled and capped; 6-layer stack JLC06161H-3313.
- [ ] Card: stack with 2 oz outer and 1 oz inner copper confirmed with JLC (capability page 2026-12-01: 2 oz
      track / gap 0.15 / 0.15 mm, annular ring 0.254 mm for plated holes), checked against the layout.
- [ ] Baseboard: header annular rings (J11 0.127 mm, J21-J26 0.155 mm) against JLC's 0.15 mm minimum / 0.20 mm
      recommended at 1 oz.
- [x] Fab outputs regenerated after v6 step 16 (`fab/make_fab.sh`, 2026-12-01: 16 Gerber / drill files, CPL
      unchanged at 292 parts, 59 vias in pads).
- [ ] Part rotations in JLC's preview on both boards (bottom-side sign unverified per STATUS).
- [ ] Stock: AMC1306M05, ICE5AR0680AG (3 for 5 boards), IXDN609 / gate driver parts for the card.
- [ ] Hand-fit lists complete, silkscreen readable where it matters (polarity, terminal names, hazard marks).
- [ ] Remaining DRC items read once: 35 courtyard overlaps, silkscreen overlaps.

## 7. First power-up plan

- [ ] Order of tests: aux supply alone, logic rails, gate signals without bus voltage, double-pulse on one card
      (25 A, 50 A), low-voltage power, full voltage.
- [ ] Measurement points for the items left "to measure on the first board" in STATUS (U18 temperature, drain
      peak, 15 V load step, shunt inductance compensation).
