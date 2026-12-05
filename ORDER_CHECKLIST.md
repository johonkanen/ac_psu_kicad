# Order checklist: half-bridge card and v6 baseboard

Written 2026-12-05. What is still open before the two JLCPCB orders, most important first. Tick a box when it is
settled and write the answer next to it. The full design review, with the measurements behind these items, is
`REVIEW_CHECKLIST.md`. Order settings: `hb_power_card/fab/ORDER.md` (card) and `fab/README.md` (baseboard).

Order files: `C:\dev\ac_psu_revb\half_bridge\` (card) and `C:\dev\ac_psu_revb\baseboard\`. The folder
`C:\dev\ac_psu_revb\hb_card\` is an older copy: delete it.

State on 2026-12-05: both boards routed, `tools/check_all.sh` passes on both, fab files current (card `a8930cb`,
baseboard: v6 step 18).

## 1. Half-bridge card (order 10-12 boards)

### Must be settled before the PCB order

- [ ] **Copper build.** JLC confirms a 4-layer stack with 2 oz outer and 1 oz inner copper. Ask for the prepreg
      thickness between layers 1-2 and 3-4: the bus voltage stands across it where DC+, SW and DC- copper overlap
      (about 75 mm2 each); 0.2 mm is assumed.
- [ ] **Press-fit holes.** JLC holds 1.475 +/- 0.05 mm finished on the 12 terminal holes (press-fit option or an
      order remark). If not: the terminals are soldered.
- [ ] **DC+ path.** 5.0 mOhm, 2.0 W at 20 A DC on one 1 oz inner layer. The ripple current between the capacitor
      bank and Q1 uses the same passage and is not calculated. Accept, or order 2 oz inner copper.
- [ ] **Terminal pins on the heatsink side.** They stand 1.9 mm out, 2.55 mm from the earthed heatsink. Cut them or
      cover them with the pad. If neither is acceptable, the terminals move to the other side (layout change).
- [ ] **Via in pad.** 7 vias: order "filled and capped".

### Must be settled before the assembly order

- [ ] **Q1 / Q2 (IMLT65R020M2H).** 24 needed for 12 cards, JLC had 7. DigiKey had 1 111 on 2026-12-05. Consign to
      JLC, or have the cards built without Q1 / Q2 and solder them by hand.
- [ ] **Bank capacitors C7-C9, C11-C13.** 72 needed. JLC: 0 under C2168251, 193 under C445674 (most likely the same
      TDK part under its older code: not confirmed on TDK's site). DigiKey had 11 742. Choose: JLC C445674, or
      hand-fit from DigiKey.
- [ ] **Stock on the order day.** Rerun `python3 fab/bom.py` in the card repository after a new stock file.

### Check in JLC's preview when ordering

- [ ] **Rotation of every part, both sides.** The bottom-side correction sign has never been checked on a real
      order. Q1 / Q2 (TOLT) have no known correction: pin 1 (source) and the drain row must match the footprint.

### Checked and fine (2026-12-05)

- [x] IXDN609SIATR pinout against the datasheet (one pin diagram for the SI and SIA packages).
- [x] Insulation gaps measured from the copper: 2.5 mm or more between the bus nets on the outer layers (one spot
      2.17 mm, next to the gate transformer's own 1.33 mm pin gap), 1.0 mm inside.
- [x] Header hole 0.74 mm against Samtec's footprint drawing. The pin tail is 1.91 mm: only 0.3 mm shows through a
      1.6 mm board.
- [x] Header pinout against the baseboard headers J21-J26 (2026-12-02).
- [x] R_off stays 10R until the double-pulse test (decided 2026-12-02).

## 2. Baseboard (v6)

### Must be settled before the PCB order

- [ ] **U8 against the control card.** The regulator body (9.0 mm) does not fit between the control card's edge and
      T1 (8.5 mm). Decided: bend the pins. That works only if the real T1 sits back from the end of its base.
      **Measure the EEL19:** setback of windings and core from the base end facing U8 at 5, 10 and 17 mm height
      (an 18 deg lean needs about 1.5, 3.1 and 5.8 mm). If it has no setback: change U8 to the Traco TSR 2-2450N
      (layout change: U8, C93 and C94 move 0.65 mm).
- [ ] **AC paths on one layer.** At 20 A: `LEMOUT` 4.9 W, `JEE` 1.8 W, `AC_IN2` 1.2 W. Accept, add solder on mask
      openings, or go to 2 oz outer copper (the header rings are too small for JLC's 2 oz rules as drawn).
- [ ] **Header annular rings.** J11 0.127 mm, J21-J26 0.155 mm, against JLC's 0.15 mm minimum at 1 oz. Ask JLC, or
      enlarge the pads.
- [ ] **Via in pad.** 59 vias: order "filled and capped". Stack JLC06161H-3313, 6 layers, 1.6 mm.
- [ ] **PEC1 screw (control ground bond).** Its head sits over a signal track and its standoff over a via, under
      the solder mask. Fit an insulating washer under the head, or have the tracks re-routed (layout change).
- [ ] **PEC2 lug:** 6 mm outer diameter at most (1.06 mm to the W1.1 pad after the move in step 18).
- [ ] **Mounting holes H1-H4: nylon or metal standoffs?** With metal ones to the earthed floor, live copper is
      0.8-1.5 mm away under the solder mask (H2 and H3: ISODC+ pour). Nylon needs no change; metal needs the
      pours cut back (layout change).
- [ ] **Six body overlaps from the original placement:** U9 with C67 / C58, film capacitor C21 with C23 / C19,
      C24 with C13 / C23 (0.35-1.7 mm in the drawing). Compare with the built unit.

### Must be settled before the assembly order

- [ ] **AMC1306M05 (U4-U6).** DigiKey 0 on 2026-12-05 (reels expected 2027-01-28); Mouser figures unclear. TI names
      AMC0306M05 as a drop-in replacement: not checked against the datasheet.
- [ ] **ICE5AR0680AG (U18).** JLC had 3; DigiKey 1 178.
- [ ] **Stock on the order day:** `python3 fab/jlc_bom_check.py <boards>`.

### Check in JLC's preview when ordering

- [ ] **Rotation of every part, both sides** (292 parts; bottom-side sign unverified).

### Checked and fine (2026-12-05)

- [x] J11 / J12 pin nets against the control card: 44 of 44 agree.
- [x] Bus-voltage gaps: the 0.15 mm and 0.55 mm spots are now 2.5 mm (v6 step 17). The 117 remaining pairs under
      2.5 mm are 1.4 mm or more at bus voltage.
- [x] Copper loss at 20 A: narrow joints fixed in steps 16 and 17.
- [x] Screws (v6 step 18): PE1 moved 1.2 mm east, the 15V track moved out round PE8, PEC2 moved 1.1 mm west. The
      chassis holes for PE1 and PEC2 move with them.
- [x] The 10 ERC warnings: none needs a change (two are a harmless wire stub beside R48 and R91).
- [x] Parts under the control card (besides U8): smallest gap 0.85 mm (U16), no contact.
- [x] Card terminals and bus pigtail pads: 2.5 mm or more pad to pad.
- [x] DRC: 29 of 35 courtyard overlaps have clear bodies; the silkscreen warnings are cosmetic (two labels at
      R122 / R123 / R127 overlap).

## 3. Not blocking the PCB orders (can be done while the boards are made)

- [ ] Clamp hardware for the cards: press bar, spacers, spring washers (concept only).
- [ ] Thermal pad: at least 4 kV and 3 W/m·K, covering the whole card face.
- [ ] Heatsink drilling: four M2.5 threaded holes per card, 24 in total.
- [ ] EP7 gate transformer: bobbins and cores from Würth directly (not at DigiKey or Mouser); 12 to wind.
- [ ] Würth 7462810 terminals (36) and Samtec SHF headers: DigiKey has both.
- [ ] Ring-lug fit on J4 for the DAB cards.
- [ ] DAB transformer place: the 3D model's assumed size overlaps the Inverter leg B card by about 6 mm.
- [ ] Terminal, lug and wire ratings at 20 A; relay, shunt and choke dissipation.
- [ ] B0512S minimum load; aux flyback winding design; U18 temperature.
- [ ] Power-up plan: aux supply alone, logic rails, gate signals without bus voltage, double-pulse on one card,
      low voltage, full voltage.
