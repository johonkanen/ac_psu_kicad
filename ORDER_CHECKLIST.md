# Order checklist: half-bridge card and v6 baseboard

Written 2026-12-05. What is still open before the two JLCPCB orders, most important first. Tick a box when it is
settled and write the answer next to it. The full design review, with the measurements behind these items, is
`REVIEW_CHECKLIST.md`. Order settings: `hb_power_card/fab/ORDER.md` (card) and `fab/README.md` (baseboard).

Order files, made 2026-12-29 from `main` (card 27363cb, baseboard b4abb0e), kept only in the Linux work folders (user 2026-12-29; not
in git): `~/dev/ac_psu_kicad/hb_power_card/wt_main/fab/out/` (card) and `~/dev/ac_psu_kicad/base_board/wt_main/fab/out/` (baseboard). If a board or parts list changes,
run `fab/make_fab.sh` in that folder again. The hand-fit list of the baseboard is `fab/hand_fit.csv`.

**Do not order from `C:\dev\ac_psu_revb\`:** its three folders hold files from before the design review.

State: both boards routed, all checks pass on both. Baseboard: v6 step 28; card: R5 not fitted, J4 3.0 mm, T1 on a through-hole EE10.

## 1. Half-bridge card (order 10-12 boards)

### Must be settled before the PCB order

- [ ] **Wind and test-fit one gate transformer T1 before ordering the cards:** EE10 core and lying ("horizontal")
      bobbin, pins through the card and trimmed on the heatsink side (user 2026-12-28: bending the pins flat was tried, the
      bobbin breaks or the pins come loose). On a spare check:
      - 4 + 4 pins, 2.5 mm apart in the row, rows 10.4 mm apart (2.54 and 10.16 mm fit too), at most 0.8 mm thick (holes 1.0 mm);
      - with the core at most 13 mm across the pin rows, 11 mm along them and 12 mm high (this size is checked in the 3D model);
      - pin 8 can be cut off at the bobbin (the card has no hole for it: 1.6 mm from DC+ copper on the heatsink side);
      - no air gap in the core: 10 turns give about 85 uH (much less means a gap);
      - 10 turns and 2 x (20 + 4) turns with tape fit. Winding table and pin numbers (new): `hb_power_card/fab/ORDER.md`.
- [ ] **Copper build.** Ask JLC: how thick is the prepreg between layers 1-2 and 3-4 with 2 oz outer and 1 oz inner
      copper? The bus voltage stands across it where DC+, SW and DC- copper overlap (about 75 mm2 each); 0.2 mm is
      assumed. JLC's page offers these copper weights and shows 0.21 mm for JLC04161H-7628, but drawn with 1 oz outer
      copper only (2026-12-23).
- [x] **Press-fit holes.** JLC lists +/- 0.05 mm for press-fit holes on multilayer ENIG boards when the holes are named
      in the PCB remark (2026-12-23). Choose ENIG and write: "J1, J2, J3: 12 press-fit holes, 1.475 mm finished,
      +/-0.05 mm". J4 is a soldered wire hole, not press-fit.
- [ ] **DC+ path.** 5.0 mOhm, 2.0 W at 20 A DC on one 1 oz inner layer; about 0.1 W at the 5 A of 2 kW / 400 V. The
      ripple current between the capacitor bank and Q1 uses the same passage and is not calculated. Accept (proposed
      2026-12-23), or order 2 oz inner copper.
- [ ] **Terminal pins on the heatsink side.** They stand 1.9 mm out, 2.55 mm from the earthed heatsink. Proposed
      2026-12-23: cut them after pressing and cover them with the insulating pad ("Thermal pad, oversized" in section 4).
      If that is not acceptable, the terminals move to the other side (layout change).
- [ ] **Via in pad.** 6 vias: order "filled and capped". JLC's page does not say whether it is offered on 4 layers: ask.

### Must be settled before the assembly order

- [ ] **Q1 / Q2 (IMLT65R020M2H): buy 24 for 12 cards** at DigiKey (1 111 on 2026-12-05, 52 weeks lead time).
      Hand-soldered (user 2026-12-23): JLC has 0, and they are not in the JLC files. Ask JLC to print no paste on Q1
      and Q2. Proposed: solder two cards first and run the double-pulse test before the rest.
- [x] **Bank capacitors C7-C9, C11-C13: fitted by JLC** (user 2026-12-23). C2168251: 500 in stock, 72 needed for 12
      cards.
- [ ] **Stock on the order day.** Last stock check 2026-12-23 (`fab/stock_2026-12-23.csv`); every other part JLC
      fits has at least 700 in stock. If the order is much later: new stock file, `python3 fab/bom.py`,
      `fab/make_fab.sh`.
- [x] **One assembly order for all cards** (user 2026-12-29): the balance resistors R1 / R2 are fitted on the DAB cards too, so the split
      capacitors are balanced before the DAB starts. Only J4 differs: the DAB transformer's lead, soldered by hand on two of the six cards.

### Check in JLC's preview when ordering

- [ ] **Rotation of every part, both sides.** The bottom-side correction sign has never been checked on a real
      order.

### Checked and fine (2026-12-05)

- [x] IXDN609SIATR pinout against the datasheet (one pin diagram for the SI and SIA packages).
- [x] Insulation gaps measured from the copper: 2.5 mm or more between the bus nets on the outer layers, 1.0 mm
      inside. Measured again 2026-12-28 with the through-hole T1: the high side keeps 4.1 mm (side A) and 2.73 mm (side B) to every
      other group, so the old 2.17 mm spot and the narrow pin gap at T1 are gone.
- [x] Header hole 0.74 mm against Samtec's footprint drawing. The pin tail is 1.91 mm: only 0.3 mm shows through a
      1.6 mm board.
- [x] Header pinout against the baseboard headers J21-J26 (2026-12-02).
- [x] R_off stays 10R until the double-pulse test (decided 2026-12-02).

## 2. Baseboard (v6)

### Must be settled before the PCB order

- [x] **T1 bobbin: the old 4 + 6 EEL19 is used for now** (user 2026-12-08; the 5 + 5 bobbin with more creepage
      takes weeks to arrive, its footprint `Transformer_EEL19_V_5+5_SideLeads` is in the library, not on the board).
      Measured on the old bobbin (user 2026-12-08): 6 pins in the long row, 4-pin row pitch 3.54 mm, 12.38 mm over
      the outside of the two pin rows, winding width 19.43 mm, window depth 2.6 to 2.9 mm. **v6 step 20:** the
      isolated row moved 0.6 mm inwards (rows 11.9 mm apart) with 1.3 mm holes, so 0.6-0.8 mm pins drop in. Not
      blocking the order: the **winding** (design assumed 21.2 mm width, widest layer 20.0 mm) needs fewer turns
      per layer or another layer split before T1 is wound.
- [ ] **U8 against the control card.** The regulator body (9.0 mm) does not fit between the control card's edge and
      T1 (8.5 mm). Decided: bend the pins. That works only if the real T1 sits back from the end of its base.
      **Measure the EEL19:** setback of windings and core from the base end facing U8 at 5, 10 and 17 mm height
      (an 18 deg lean needs about 1.5, 3.1 and 5.8 mm). If it has no setback: change U8 to the Traco TSR 2-2450N
      (layout change: U8, C93 and C94 move 0.65 mm).
- [x] **AC paths on one layer.** At 20 A: `LEMOUT` 4.9 W, `JEE` 1.8 W, `AC_IN2` 1.2 W. Accepted for the order
      (2026-12-08): at the DAB's 2 kW continuous limit the mains side carries 8.7 A at 230 V, `LEMOUT` 0.93 W.
      Bench fix if 20 A continuous is ever wanted: scrape the mask and solder a 1.5 mm2 wire along `LEMOUT`
      (bottom side, CM1 pin 2 to R48 pad 3).
- [ ] **Header annular rings.** J11 0.127 mm, J21-J26 0.155 mm, against JLC's 0.15 mm minimum at 1 oz. Ask JLC, or
      enlarge the pads.
- [ ] **Via in pad.** 90 vias (30 of them in the DAB shunt's pads, v6 step 19): order "filled and capped". Stack JLC06161H-3313, 6 layers, 1.6 mm.
- [ ] **Press-fit holes.** 40 holes in 10 terminals, ENIG. PCB remark: "J31-J38, FILTER_IN1, J5S: 40 press-fit holes,
      1.475 mm finished, +/-0.05 mm".
- [x] **Screw terminals instead of soldered wires** (v6 step 25): FILTER_IN1 and J5S are M3 press-fit terminals now, J5S
      11.6 mm east of its old place. Lugs at most 6.6 mm wide; **insulate the lug at FILTER_IN1**, it is 0.7 mm from choke
      CM1. J39-J42 stay soldered: a lug at J40 or J42 would touch the card's DC+ screw.
- [x] **U29 / U30** (v6 step 22): the board has the pin pattern of the **B0512LS-1WR3**, not of the B0512S that was in the
      list. The list is corrected (C2682419), the holes and outlines match its drawing, three small parts moved.
- [x] **ISOPGND path from J38** (v6 step 23): 0.9 mm wide at its narrowest place before, 5.7 mm now.
- [x] **Screw holes 3.2 mm** (v6 step 24) at H1-H4, PE1-PE8, PEC1 and PEC2; no track or via under the PEC1 screw any more.
- [ ] **PEC1 and PEC2 lugs:** 6 mm outer diameter at most (PEC1: tracks 3.2 mm from the centre; PEC2: 1.06 mm to the W1.1 pad).
- [ ] **Lugs on J5S and FILTER_IN1:** insulating sleeve, and point the tail of the J5S lug away from the DC+ terminal of the AFE
      leg 1 card (about 2.3 mm between 6.6 mm lugs, estimated from the 3D model).
- [ ] **Tightening torque of the 7462810 terminals:** read it from the Wuerth datasheet (the review quotes 0.5 N.m) and use a torque driver.
- [ ] **Board ends against the end panels.** The board is 246.9 mm in 249 mm (measured; 250 mm stated): about
      1 mm at each end. The control end has isolated-side copper 0.55 mm inside the edge, so 1.6-2.1 mm from the
      earthed panel (rule 2.5 mm). Fit an insulating strip on the panel there, or pull that copper back (layout
      change).
- [x] **Mounting holes H1-H4: metal or nylon standoffs** (v6 step 24): the live copper is cut back to 5.5 mm or more from
      the hole centre, so metal standoffs are possible. **At H3 use a nylon screw:** a 6 mm head is 0.2 mm from the can of C8. Check at H1: pad 1 of J7S is 2.3 mm from the corner of a 6.4 mm hex
      standoff; turn a flat towards it (2.7 mm) or use nylon there.
- [ ] **Six body overlaps from the original placement:** U9 with C67 / C58, film capacitor C21 with C23 / C19,
      C24 with C13 / C23 (0.35-1.7 mm in the drawing). Compare with the built unit.

### Must be settled before the assembly order

- [ ] **AMC1306M05 (U4-U6).** JLC 0 on 2026-12-26. DigiKey 0 on 2026-12-05 (reels expected 2027-01-28); Mouser figures unclear. TI names
      AMC0306M05 as a drop-in replacement: not checked against the datasheet.
- [ ] **ICE5AR0680AG (U18).** JLC had 3; DigiKey 1 178.
- [ ] **Divider resistors: 1M, not 220k** (36 pieces, changed 2026-12-23). The built board has 220k on top and, from its
      measured 16.86 counts/V, about 2.2k below: a ratio of 1 : 300. The new board has 10k below, and 1M gives the same
      ratio. 220k with 10k would read full scale at about 220 V. Confirm the 2.2k on the built board (R in the feedback
      of U1 / U2 / U7) with a meter.
- [x] **Two parts-list changes from the simulation** (v6 step 27, 2026-12-26, no layout change): REF3318 with 0R in R19 / R32;
      820R with 47 nF / 100 nF at U11.
- [ ] **At bring-up: set the AC channels' zero** in the card's scaling table: about 8940 counts for vac_in and vfilt_in, about 8900
      for vac_out and vfilt_out (was about 8140-8150). Then **calibrate each board before trusting a voltage limit**: the 2 % tolerance of the
      3.3 V rail alone moves the AC zero by up to 11 V. AC readings are good to about +415 V; keep trip levels below 410 V.
- [ ] **DAB shunt inductance:** measure on the first board, then set R73 / R74 / C92 (the filter assumes 5 nH).
- [ ] **Stock on the order day:** `python3 fab/jlc_bom_check.py <boards>`.
- [ ] **X2 capacitors C21 and C24:** the 6.8 uF type is 22 mm thick, the outline 20 mm; the discs C13, C19 and C23 stand
      in the way. Buy a 20 mm type for these two, or bend the discs.

### Check in JLC's preview when ordering

- [ ] **Rotation of every part, both sides** (292 parts). Corrected on 2026-12-26 for all 13 diodes, C15, C28, C113 and U28 from
      recorded JLC previews; not through a real order yet. **Not known: C116, C137, C138** (find the + end). Then look at Q13, Q14,
      U1, U3, U7, U10, U11, U18, U21, U25-U27, R87.

### Checked and fine (2026-12-05)

- [x] J11 / J12 pin nets against the control card: 44 of 44 agree.
- [x] Bus-voltage gaps: the 0.15 mm and 0.55 mm spots are now 2.5 mm (v6 step 17). 103 pairs under
      2.5 mm remain (`lib/v6_hv_gaps.csv`), 1.4 mm or more at bus voltage. Step 25 had put J5S 0.30 mm from GND on In4.Cu; fixed
      in step 28, and `tools/v6/hv_gaps.py` now checks every pair.
- [x] Copper loss at 20 A: narrow joints fixed in steps 16 and 17.
- [x] DAB shunt R64 on the bottom side (v6 step 19, 2026-12-07), under its old place; the three R64 paths are
      0.2-0.25 mOhm higher through the vias (ISOPGND from J40 1.14 W, DAB_GROUND 0.32 W at 20 A).
- [x] Screws (v6 step 18): PE1 moved 1.2 mm east, the 15V track moved out round PE8, PEC2 moved 1.1 mm west. The
      chassis holes for PE1 and PEC2 move with them.
- [x] The 10 ERC warnings: none needs a change (two are a harmless wire stub beside R48 and R91).
- [x] Parts under the control card (besides U8): smallest gap 0.85 mm (U16), no contact.
- [x] Card terminals and bus pigtail pads: 2.5 mm or more pad to pad.
- [x] DRC: 29 of 35 courtyard overlaps have clear bodies; the silkscreen warnings are cosmetic (two labels at
      R122 / R123 / R127 overlap).

## 3. Chassis (found 2026-12-05)

The chassis is the former "WA135": outside 230 x 90 x 260 mm. Inside, measured: **157 mm between the heatsinks x
249 mm deep x 84 mm high** (the manufacturer states 158 x 250 x 84). The 3D model (`tools/mech/`) uses the measured
figures. The AliExpress listing with 161 x 246 x 84 mm inside (211 x 90 x 257 outside) is a different chassis and
0.9 mm too short for the board.

Decided:

- [x] **The new unit goes into the same chassis model as the built one** (user 2026-12-05: the same chassis
      found for sale and will be bought). When it arrives, measure its inside once against 157 x 249 x 84 mm.
- [x] **12 mm standoffs** under the baseboard (not 15 mm): the lid is then 70.4 mm above the board.

Follows from the measurements:

- [ ] **Insulating sheet on the floor** (0.3-0.5 mm, with holes for the standoffs and earth screws): with 12 mm
      standoffs C116 (isolated side, metal can) is 2.0 mm and U29 / U30 are 1.9 mm from the earthed floor.
- [ ] **Insulating strip at the control end panel** (section 2).
- [ ] **Front panel cut-out for the control card's Ethernet jack:** it overhangs the board end by about 4.9 mm
      and the panel is 1 mm away, so it reaches 3.8 mm into the 5.5 mm panel.
- [ ] **Heatsink faces are 1.1 mm from the board edges** (1.6 mm by the manufacturer's figure), not the 2 mm
      assumed before: check the power wire lengths and the card ribbon on the first card.
- [ ] **Clamp holes in the heatsinks,** with 12 mm standoffs: 40.8 mm and 57.8 mm above the floor, 12.5 mm either
      side of each card's centre line; three cards per wall. Card centres in the board's x (IPC frame), corrected
      2026-12-23 (31.7, 65.7 and 99.7 mm before, 0.5 mm off V6_PLAN.md): **primary wall 32.2, 66.2 and 100.2 mm; ISO
      wall 34.2, 68.2 and 102.2 mm** (2 mm towards the front panel, to make room for the DAB transformer). Mark them
      from a fitted baseboard, not from these numbers alone.
- [ ] **Floor holes moved in v6 step 18:** PE1 1.2 mm and PEC2 1.1 mm from their earlier places.
- [ ] **Room under the lid:** the cards reach 62 mm and the DAB transformer is assumed at 66 mm, against 70.4 mm.
- [ ] **U8 against T1:** measure the EEL19 (section 2) before the regulator is fitted.

## 4. Not blocking the PCB orders (can be done while the boards are made)

- [ ] **Control card sockets.** The baseboard gets female sockets at J11 / J12 (user 2026-12-23). The Ti135 card's own
      J3 / J6 are drawn as female sockets too (efinix_soc_board/MECHANICAL.md): fit male headers there instead, or use
      loose double-ended pin strips. The gap between the boards then changes from the 5.3 mm of the 3D model.
- [ ] **From the design review, outside the boards:** an inlet fuse and a 275 VAC varistor; about 100k across the X
      capacitors; a bleeder on each DC bus (for example 100k, 3 W or more); insulating press bars (G10); an insulating
      sheet at the front panel by the DAB secondary card (its DC+ lug is about 1 mm from the panel).
- [ ] **All cards stay charged for a while** when they are pulled out: R1 / R2 empty the bank in about 15 to 20 s (450 V to below 50 V,
      calculated). Measure DC+ to DC- before touching a card.
- [ ] **FPGA before power-up: the gate signals now reach the switches they are named after; on the built unit they did not.** Its
      gate cards plug in with odd and even pins exchanged (the supply pins only match that way), so there `DAB_PWM_HI_SEC` drives
      the low side Q12, G1 / G2 drive leg 2 (Q3 / Q4), G3 / G4 leg 1, Q5 / Q6 drive Q7 / Q8 and the reverse. On the new unit:
      - **DAB: the default "secondary inverted" (dhb_test register 7 bit 0 = 1) is probably wrong** and would give the -50 A of
        issues.md item 15. Find the right setting at low voltage with a current limit; it also depends on how the transformer's leads
        are connected.
      - **AFE and inverter: the two legs are exchanged**, so the bridge voltage has the opposite sign against the current and voltage
        readings. Exchange the legs in the FPGA, and check the sign at low voltage before closing a current loop.
- [ ] **FPGA before power-up, other items** (tz100_ac_psu): PWM Q7 is held low and sent to `pwm_q7_flywire`; the inverter current has
      the wrong sign and the scale of a 0.5 mOhm shunt (2 mOhm is fitted); the output relay R79 is not driven.
- [ ] Wiring: keep the cards' switch-node wires away from the voltage sense runs on the baseboard (strips
      x -15 ... 52, y -25 ... -5 and x -10 ... 110, y 2 ... 58, IPC frame); noise baseline of the first board in
      `~/dev/tz100_ac_psu/bringup/measurements/2026-12-08_noise/`.
- [ ] Clamp hardware for the cards: press bar, spacers, spring washers (concept only).
- [ ] **Thermal pad, oversized:** at least 4 kV and 3 W/m·K, under the whole card face and **at least 3 mm past the card's top edge and
      outer side edges** (T1's pins 1 to 4 are 0.5 mm from the top edge). Best one piece for the three cards of a wall, with no
      other holes than the four clamp screws of each card.
- [ ] **T1's pins on the heatsink side:** trimmed before soldering to at most 0.7 mm, with solder at most 1.0 mm, no spikes (the gap is
      2.55 mm; pins 5 to 7 carry the switch node). Insulation test from the pins to the heatsink before the bus is switched on.
- [ ] Heatsink drilling: four M2.5 threaded holes per card, 24 in total (positions in section 3).
- [ ] **Gate transformer T1, 12 to wind:** 2 lots of the AliExpress kit "EE10 Ferrite Magnetic Core + 4+4Pins Bobbin,
      Horizontal", pin pitch 2.5 mm, array pitch 10.4 mm, 15 sets a lot (9.79 EUR shown 2026-12-28). No air gap allowed (AL about
      850 nH); the listing does not say, so ask the seller or measure (section 1). Also polyimide tape, for between
      the windings and between the core and the pins.
- [ ] Würth 7462810 press-fit terminals: 46 (36 for 12 cards, 10 for the baseboard). DigiKey had 4 071 on
      2026-12-05; JLC has 4. Pressed in by hand: a press and a flat support are needed. Samtec SHF headers:
      DigiKey.
- [ ] **Card ribbon cables: 6** (one per card, card J5 to baseboard J21-J26, 10-way, straight 1:1; the nets of all ten
      pins agree on both boards, checked 2026-12-23). Samtec FFSD-05-D-04.00-01-N: socket on both ends, 101.6 mm; the
      3D model's runs are about 30-65 mm. Not the -SR version (does not fit SHF). Wired straight, pin 1 to
      pin 1 (Samtec's drawing, read 2026-12-23).
- [ ] DAB cards (user 2026-12-08: the split capacitors and the MID lead stay on the card; a placement trial on the
      baseboard found no room): the transformer's MID fly lead is soldered into J4 (plated hole, 3.0 mm; no lug). Check that the
      lead fits the hole and that its solder joint clears the lugs on J1 and J2, about 6 mm away on either side.
- [ ] DAB transformer place: the 3D model's assumed size overlaps the Inverter leg B card by about 6 mm.
- [ ] Terminal, lug and wire ratings at 20 A; relay, shunt and choke dissipation.
- [x] U29 / U30 minimum load: about 15 mA drawn, 8.4 mA needed (10 %).
- [ ] Aux flyback winding design; U18 temperature.
- [ ] **First start of the DAB:** wait about 20 s after the bus has come up, so that R1 / R2 can bring the midpoint to half the bus (time
      constant at most about 7 s). Measure J4 to DC- on both DAB cards the first time: half of DC+ to DC-, within about 10 %.
- [ ] Power-up plan: aux supply alone, logic rails, gate signals without bus voltage, double-pulse on one card,
      low voltage, full voltage.
