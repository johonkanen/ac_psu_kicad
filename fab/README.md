# fab – JLCPCB manufacturing files (v6 baseboard: routed, cleaned up, outputs made 2026-12-01)

| File | |
|---|---|
| `jlc_bom.csv` | Assembly BOM in JLC's format (Comment, Designator, Footprint, JLCPCB Part #): v6 86 lines, 292 SMD parts (132 top, 160 bottom) that JLC places; v5 text: 82 lines, 277 SMD parts that JLC places (no THT: the user fits relays, Y caps, modules and connectors). v5 complete (2026-11-15): every schematic part is in this BOM or in `hand_fit.csv`, except TR1 (off-board) and U17 (spare, not fitted) |
| `jlc_cpl.csv` | Assembly CPL (Designator, Mid X, Mid Y, Layer, Rotation) for exactly those parts, made by `make_fab.sh` |
| `hand_fit.csv` | Everything JLC does not assemble: source, JLC code where one exists, and why it is hand-fitted |
| `check_fab.py` | Run by `make_fab.sh` first: every board part is in exactly one of `jlc_bom.csv` / `hand_fit.csv` (U4-U6 in both on purpose), JLC parts are SMD; lists the vias in pads to `out/via_in_pad.txt` |
| `make_fab.sh` | Gerbers + Excellon drills → `out/ac_psu_gerber.zip`, position file → `jlc_cpl.csv`, BOM copy (`out/` is not committed) |
| `make_cpl.py` | KiCad position CSV → JLC CPL, with per-package rotation corrections |
| `jlc_bom_check.py` | Checks every JLC code (BOM and hand-fit list) for stock against the number of boards: `python3 fab/jlc_bom_check.py 5` |
| `jlc_stock_2026-12-01.json` | v6 stock check for 5 boards (see the v6 section) |
| `jlc_stock_2026-12-26.json` | stock check for 5 boards after v6 step 27: short are AMC1306M05 (0 for 15) and ICE5AR0680AG (3 for 5) |
| `jlc_stock_2026-11-15.json` | Result of the v5 stock check for 5 boards: every BOM line in stock except AMC1306M05 (2 for 15; the user buys the rest from Mouser/Digikey). Tight: IPD95R450P7 (18). Hand-fit codes incl. the snap-in and X2 capacitors. Older files: the checks before later BOM changes |
| `jlc_stock_search.py`, `jlc_stock_2026-10-22.json` | The first search (2026-10-22) that found the codes, kept for reference |

Order flow: `fab/make_fab.sh`, upload `fab/out/ac_psu_gerber.zip` (**6 layers, 1.6 mm, stack-up
JLC06161H-3313**: 1 oz outer, 0.5 oz inner, as set in the board file since v5 step 3), then `fab/jlc_bom.csv` and `fab/jlc_cpl.csv` for assembly. **Check every rotation in
JLC's placement preview**, both sides. The corrections in `make_cpl.py` are the usual KiCad →
JLC values and are not verified against a real order.

Since v5 step 4 the board has **milled slots** (15, 1.2 mm wide, on Edge.Cuts) and **many bottom-side parts**
in the card area (U19–U24, the difference amplifiers, U27, C137/C138, L2): order assembly for both sides.
Hand-fit there: PEC1/PEC2 (lug and screw on the bottom), J13/J14 (no headers: a two-wire cable soldered from the
bottom), W1 (transformer leads). The CPL is regenerated after routing.

Since v5 step 9 the aux flyback south of the card is placed as well: most of its parts are on the bottom side
(U18, C28, C113, C116, D12, D14, D15 and the small parts); T1 (EEL19, user-wound) is hand-fitted on top.

**DC bus wire link (v5 step 6; removed in v6).** The CTRL domain at J11 cuts the isolated DC bus; two pieces of 2.5 mm round
enamelled copper wire on the bottom side join it (about 10 A; four 3.0 mm solder holes, IPC frame mm):

| Wire | Net | From | To | Suggested form (bottom view coordinates as on the board) | Length |
|---|---|---|---|---|---|
| 1 | ISODC+ | BUSP1 (32.5, 38.5) | BUSP2 (63.5, 45.5) | north along x 32.5 to y 55, east to x 63.5, south | about 60 mm |
| 2 | ISOPGND | BUSN1 (33.0, 31.5) | BUSN2 (90.5, 45.0) | west to x 28, north to y 59, east to x 84, south to y 50, then to the hole | about 115 mm |

Wire 1 lies inside the loop of wire 2, so they do not cross. The enamel is **not** safety insulation: treat the
wires as bare conductors at DC-link voltage. Keep them at least 5 mm from J11's pin tails and from every CTRL part
(the suggested forms are 9 mm or more away), 4 mm from each other, and 3 mm in air above the solder tails they pass
(J8, J6, J4, INU_OUT2; stand the wire 6 mm or more off the board there). Strip the enamel only at the ends; trim
BUSP2 and BUSN2 flush on the top side (they are under the control card). The wire is stiff enough to keep its form;
if it is ever replaced by flexible wire, that wire needs reinforced insulation and cable ties.

Values: the series resistors on the sigma-delta inputs are 12.4R (C477607) for a 5 nH shunt
inductance (2.5 Ω per nH with the 100 nF C0G capacitors C90–C92). Re-pick them if the
inductance is measured.

## v6 baseboard (2026-12-01)

Order flow: `flock ~/.cache/ac_psu_heavy.lock fab/make_fab.sh` (plots with the zones refilled), upload
`fab/out/ac_psu_gerber.zip`: **6 layers, 1.6 mm, stack-up JLC06161H-3313**, 1 oz outer / 0.5 oz inner, **ENIG**, PCB remark
**"40 press-fit holes, 1.475 mm finished, ±0.05 mm"**, milled slots
on Edge.Cuts, **"via in pad: yes, filled and capped"** for the 90 vias in SMD pads listed in `out/via_in_pad.txt`.
Assembly on **both sides**: `fab/jlc_bom.csv` + `fab/jlc_cpl.csv` (292 parts), **check every rotation in JLC's
preview** (the corrections in `make_cpl.py` have not been through a real order). Fiducials FID1-FID6
(3 per side, board-only) are in the Gerbers and not in the BOM / CPL. The silkscreen is plotted with the solder mask
subtracted (the 35 mm snap-in caps' polarity hatch runs over their pads in the footprint).

v6 changes to the lists: the 2220 split capacitors C1/C35/C45-C50, the power stage Q1-Q12, the gate-card sockets
J1-J8, the DAB tabs, the DC bus wire link BUSP/BUSN and INU_OUT2 / AFE_OUT1 are gone with the power stage (the
half-bridge cards carry it). New JLC lines: C148-C159 100 nF 0603 (C14663, card header decoupling), C160-C163 1 uF
50 V 0603 (C15849, U29 / U30 in/out), D17 MM3Z5V1T1G (C75074), R257 390R 1206 (C4491, U6 VDD1 dropper), R258 33R 0603
(C23140, INU_ADCLK). New hand-fit rows: J21-J26 Samtec SHF-105-01-L-D-TH (card control headers), J31-J38 Wuerth
REDCUBE PressFit 7462810 M3 (card power terminals, pressed in; since step 25 also FILTER_IN1 and J5S), J39-J42 soldered
wire pigtails, J7S / J10 REDCUBE THR M4, U29 / U30 B0512LS-1WR3 (THT on the bottom, JLC C2682419), W1 with T1.

**Changes after the design review (2026-12-23, `jlc_stock_2026-12-23.json`):**

| Ref | Was | Now | Why |
|---|---|---|---|
| 36 divider resistors (R2-R6, R11-R16, R27, R28, R35, R36, R41, R42, R60-R63, R65-R71, R80-R85, R95, R256) | 91k C2933767 | **1M 1 % 1206 C17927** | The built board has 220k (user 2026-12-23) and reads 16.86 counts/V, so its bottom resistors are 2.2k and its ratio is 1 : 300. 3 x 1M : 10k gives the same ratio (1 : 301), so the firmware scaling stays. With 91k : 10k the ADC reads full scale at about 93 V |
| U29, U30 | B0512S-1WR3 | B0512LS-1WR3 C2682419 (hand-fit) | The board has the LS pin pattern; the S type does not fit |
| R59, R75, R94 | 470R 0805 1/8 W C17710 | 470R 0805 0.5 W C441978 | 0.12-0.17 W in them |
| Q13, Q14 | 2N7002 C8545 | AO3400A C20917 | Relay coils switched from 3.3 V logic; the 2N7002 may need 2.5 V just to start conducting. Same pins |
| R30, R40 | 820R 5 % C54920831 | 820R 1 % C25135 | They set REF_1V65 (since v6 step 27: the load of the REF3318) |
| C5, C16, C39 / C17 | 1 uF / 100 nF | 4.7 uF 10 V 0402 C23733 | U10 and U3 need 2.2 uF at their outputs (C16, C39: v6 step 28); AVDD of AD1 is its reference |
| D11 | BAS16WSQ C2942457 (gone) | BAS16WS C2919740 | same diode |
| D14, D15 | ES2DA C698723 (gone) | ES2D C382964 | same diode, SMA |
| C111, C112 | 47 nF 1 kV C54916903 (gone) | 47 nF 630 V Murata C97970 | 71 % at 450 V |

Rotation of the bottom-side parts: `make_cpl.py` now uses 180 - angle + correction, the formula of the KiCad plugin
kicad-jlcpcb-tools; the packages of U18, U25 / U26 and R87 and the SMB diode D13 got their missing table entry. Parts with
a polarity or pin 1 that change: C15, C28, C137, C138, D5, D9, D10, D13, D15, Q13, U5, U18-U21, U25-U27, R87. JLC's
preview still decides.

**Corrected 2026-12-26:** no correction for D_SMA, D_SMB and D_SOD-323 (180 before: all 13 diodes would have been placed
backwards), 0 for C15, C28, C113 by JLC code, 270 for SOT-23-6 (U28). Source: the JLC previews recorded in
kicad-jlcpcb-tools (`tests/fixtures/jlcfootprint/truth_presses.csv`) and JLC's drawing names. Unknown: C116, C137, C138.
**Stock for 5 boards (2026-12-01, `jlc_stock_2026-12-01.json`):** every JLC BOM line in stock except AMC1306M05
(U4-U6: 2 for 15, the user buys from Mouser/Digikey as before) and **ICE5AR0680AG (U18: 3 for 5; new shortage: buy
from a distributor or order fewer boards)**. Hand-fit: FKK5R0020FE 0 at JLC (distributor, as planned). Rerun
`python3 fab/jlc_bom_check.py 5` on the order day.
The DC bus wire link section below is v5 history (removed in v6), and so is the DAB_SEC_1 checklist item.

## Checklist before ordering

Open items that need a decision or a measurement by the user. Tick them off here.

- [ ] **PE screws PE1–PE8 (M3 pan head on top, standoff below; v5 step 12).** All holes are 3.2 mm (since v6 step 24) with 4.0 mm
      pads; at PE1–PE5 and PE8 other copper is 2.5 mm from a 6.0 mm head and a 6.4 mm standoff. PE6 and PE7 stand between two Y
      capacitors 5.8 / 5.9 mm apart (drawn bodies): the 6.0 mm head touches them, accepted for now (user
      2026-11-19, v5 step 13). PE6's standoff reaches about 0.45 mm over the board edge. PE4: only 0.2 mm between the head and C24 / R10. Check with the real screws, standoffs
      and capacitors; the PE path must be low-resistance and secured against loosening (IEC 61010-1).
- [ ] DAB transformer TR1 is an off-board **toroid** wound with insulated wire, mounted against the heatsink
      wall behind an insulating sheet (user's photo of the built unit, 2026-11-19). The schematic symbol still
      carries the Proteus name `ETD34_TRAN_1P1S`. Its four leads get 6.3 mm crimp receptacles for the tabs
      DAB_PRI_1/2 and DAB_SEC_1/2: check that the lead wire (cross-section and insulation diameter) fits the
      receptacle chosen.
- [ ] Blade tabs TE 62409-1 on the AC and DAB wires. DAB winding current (user 2026-11-19): 20-25 A peak,
      RMS less than half of that (about 10-12 A), 66 kHz. No current rating for the 62409-1 itself was found
      (TE drawing, distributor pages, two web searches). The usual test currents for 6.3 mm tabs (UL 310, from
      memory, not looked up: about 15 A with 1.5 mm2 / 16 AWG, 20 A with 2.5 mm2 / 14 AWG wire) would cover
      10-12 A RMS with a 2.5 mm2 receptacle. Confirm on the receptacle's data sheet when it is chosen, and
      check the AC input / output current the same way.
      **User's test (2026-11-19):** 15 A through the 6.3 mm receptacles used on the tube amplifier power
      supply did not heat them much. With the same receptacles and wire size this covers the DAB leads
      (10-12 A RMS); a different receptacle or thinner wire needs its own check.
- [x] (v5 only, gone in v6) DAB_SEC_1: 2.0 mm between its tab pads and the pads of C47 (ISODC+) and C50; accept, or leave this lead
      soldered, or move a capacitor.
- [ ] EEL19 transformer T1: bobbin base dimensions with calipers; winding design run (the turns are a hand
      calculation).
- [ ] DC+ must stay at or below 450 V (800 V switch in U18); the line over-voltage stop is at about 478 V.

## Substitutions (the schematic still names the original part)

| Ref | Design part | BOM part | Check |
|---|---|---|---|
| U4, U5, U6 | ADuM7701-8BRIZ (0 stock) | **TI AMC1306M05DWVR (C701717)**: ±50 mV version (user, 2026-10-30), JLC had 5 in stock on 2026-10-30, enough for one board (3 per board). If JLC runs out, the user buys from Mouser/Digikey and hand-solders. | Same pins and package as the M25 (VDD1/AVDD, VIN±/AINP/N, GND1/AGND, GND2/DGND, MDAT/DOUT, MCLKIN/CLKIN, VDD2/DVDD; 8-lead wide SOIC). SBAS734D: ±50 mV linear (VFSR), ±64 mV clip, R_IND 4.9 kΩ (M25: ±250/±320 mV, 22 kΩ), CMTI 50 kV/µs min / 100 typ. With the 2 mΩ shunts: ±25 A full scale, about ±32 A clip, 5× more counts per amp than the M25 (firmware scale). The fix 4 series resistors (2 × 12.4 Ω = 24.8 Ω) against 4.9 kΩ give ≈ 0.5 % gain error: calibrate it out, do not make the resistors larger. The L/R compensation does not depend on the range. Start-up test pattern accepted (firmware). TI's land pattern has 10.9 mm rows; this board has the Proteus 9.70 mm rows the ADuM7701 used. |
| U13, U15 | Si8661BD-B-IS (2 in stock) | Chipanalog CA-IS3761LW (C528659) | Same 16-pin assignment (VDD 1/16, GND 8/9, 5 forward channels on pins 2–6 → 15–11, reverse channel 10 → 7), default output low (L = Si866x "B"), 5 kVrms wide body. U17 (spare, not fitted) is not in the BOM. |
| U16 | Si8660BD-B-IS (6 in stock) | TI ISO7760FDWR (C2878538) | Same 16-pin assignment (VCC1 1 / VCC2 16, GND1 8 / GND2 9, INA–INF 2–7 → OUTA–OUTF 15–10), "F" = default output low like Si8660 "B" (PWM gate signals stay off on power loss), 2.25–5.5 V, 5 kVrms reinforced, wide SOIC-16. |
| U1, U7 | OPA2353EA (16 in stock) | TI OPA2350EA/2K5 (C115876) | Same family and VSSOP-8 pinout, rail-to-rail in/out, 2.7–5.5 V (3.3 V here), 38 MHz vs 44 MHz GBW: plenty for the 50 Hz voltage measurements. Cheaper fallback: TLV9062IDGKR (C398356, 10 MHz). |
| REF1, REF2 | REF3025AIDBZR (2.5 V) | **TI REF3318AIDBZR (C115877)**, v6 step 27 (2026-12-26) | 1.8 V, straight on REF_1V65 / REF_1V65_ISO. Same SOT-23-3 (DBZ) pinout: 1 IN, 2 OUT, 3 GND. Output capacitor 0.1-10 uF (C40 / C6 1 uF + 100 nF), sources and sinks 5 mA. |
| AD1 | ADS7056IRUGR | bought by the user, not in the JLC BOM (`hand_fit.csv`) | Consign the parts to JLC (X2QFN-8, 0.5 mm pitch) rather than hand-solder. |
| R7 | 1k | **10k** (C25744), v4 fix 11 | U1B's + leg is matched to its 10k feedback (with 1k, a common-mode gain of about 0.033). With the 1M dividers ADA3 is (LEMOUT − FILTER_INPUT) / 300 around 1.8 V. |
| R18, R9 | 100R | 820R (C25135), v6 step 27 (8.2k in v4) | With C88/C89 47 nF X7R (C106260): 4.1 kHz output filter on ADA2/ADA3, low resistance for the multiplexer U11. |
| C42 / C2 | 1n | 100 nF (C1525), v6 step 27 / 10 nF C0G (C22400107) | With R39 820R / R77 8.2k: 1.9 kHz DC-link filters (ADA1 = DC+, ISOADA3 = ISODC+). |
| C95–C106 | (new, v4 fix 11) | 1 nF C0G 0402 (C307441) | Across every 10k leg of the six difference amplifiers (15.9 kHz): tap-node filter (reports/noise finding 1). |
| C107, C108 | (new, v4 fix 11) | 4.7 nF C0G 0402 (C1518204) | ISOADA1/ISOADA2 at R54/R56 8.2k: 4.1 kHz. The control card's ADC sees an 8.2 kΩ ∥ 4.7 nF source on ISOADA1–3 (ISOADA3: 8.2k ∥ 10 nF). |
| C109, C110 | (new, v4 fix 11) | 100 nF 0402 (C1525) | Decoupling REF_1V65 / REF_1V65_ISO (at the reference output since v6 step 27). |
| R19, R32 | 420R | 0R (C17168), v6 step 27 | The reference drives the node directly; R30 / R40 820R must stay fitted as its load. |
| R87 | RESISTOR_ARRAY (no value in the Proteus data) | 4 × 33R convex 4D02 (C25501) | 33R confirmed by the user (SPI series termination). |
| C67 | 100u (now drawn as a ceramic, v4 fix 7) | Murata GRM31CR61A107MEA8L 10 V X5R (C883598) | |
| C1, C35, C45–C50 | 2.2u 2220 | TDK C5750X6S2W225KT000N 450 V X6S (C445674) | Each sees half the DC link: 225 V at DC+ max 450 V (50 %); the earlier 250 V part had 90 %. |
| C68 | 100n 1206 (DC+ to GND; the built boards had a 630 V part) | TCC1206X7R104K501HT 500 V (C5448934) | No ≥ 630 V 1206 in stock; 500 V is the closest (90 % at 450 V). Hand-fit Samsung CL31B104KIHNNNE (1 kV) instead if wanted. |
| U8 | VXO7805-1000 | **Mornsun K7805-2000R3** (5 V / 2 A), hand-fit (`hand_fit.csv`) | v4 fix 10, for the isolated control card. C93 10 µF 50 V X7R 1210 (C138687; 22 µF 50 V is not stocked in 1206/1210) at the input, C94 22 µF 10 V 0805 (C29277) at the output. |
| C7… (14 × 2n2 disc) | 2n2 | TDK CS45-E2GA222M-NKA X1/Y2 (C96522), in `hand_fit.csv` (placed by the user) | Y2 is enough (user). |

## v5 passives (picked 2026-11-12, all in stock for 5 boards)

Codes reused where the BOM already had the value and package (100n 0402/0603, 8.2k 0402, 4.7n / 10n
C0G 0402, 22u 1206, 1k 0603); otherwise JLC basic parts first, then the highest stock. Choices that
are not just "value + package":

| Ref | Design | BOM part | Why |
|---|---|---|---|
| R105 (RCS) | 0.562R 1206 | **0.56R** 1 % FOJAN FRL1206FR560TS (C2907358) | No 0.562R 1206 in stock anywhere at JLC. 0.4 % lower: CC limit ≈ +0.4 % (23.1 W worst instead of 23.0 W). ≈ 0.12 W at 100 V full load (0.25 W part). |
| C113 (CDD) | 15u 50V 1210 | **22uF 35V X5R** Taiyo Yuden GMK325BJ226MM-P (C778721) | No 15 µF and no 22 µF 50 V 1210 at JLC. VDD ≈ 14.3 V. **Check:** TI eq. 24 needs ≥ 12.9 µF *effective*; an X5R 35 V part typically keeps only about half its value at 14 V (check Taiyo Yuden's DC-bias curve), so this is near the limit. Verify the start-up into the full output capacitance on the prototype (or fit a second capacitor). |
| R98 | 10R 2512 | 10R **2 W** FOJAN FRP2512J100 (C3013385) | Carries the flyback input current: ≈ 0.2 W at 325–450 V, up to ≈ 1–2 W at 100 V full load (low-line start). |
| C111, C112 | 47n 1kV 1210 | TORCH CV1210X7R1KV473KN (C54916903) | The only 47 nF 1 kV 1210 at JLC (1690 in stock). Known-brand fallback: Murata GRM32DR72J473KW01L 630 V (C97970), 71 % at 450 V. |
| C115, C116 / C137, C138 | 470u 25V / 470u 16V, 8x10 | **polymer** jieerrui MA25V470M8x10 (C46550466) / MA16V470M8x10 (C46550462), 4.1 A ripple, 18–25 mΩ | DCM flyback outputs: ripple ≈ 1.7 × DC, about 0.65 A (Out1), 0.55 A (Out2), 1.7 A over the two CTRL capacitors. Ordinary 8x10 electrolytics are rated 0.3–0.45 A. No known-brand 470 µF polymer of this size is in stock. |
| R110–R127 | 0.1 % | Yageo RT0603BRD (thin film, 25 ppm/K): 6.8k C861539, 10k C95204, 24.9k C136967 | Diff-amp matching; the same series for all three values. |
| L2 | 15u SWPA6045S150MT | Sunlord SWPA6045S150MT (C83374) | As designed. |

## v5 ICs and discretes (2026-11-15)

Known codes from the plans: U18 UCC28710DR (C80866), Q17 IPD95R450P7 (C3289115, **18 in stock**: buy
spares from Mouser/DigiKey if more than 5 boards), U19/U20 ISO7760FDWR (C2878538, with U16), U21
CA-IS3742LW (C4944981), U22–U24 AMC1311BDWVR (C783598), U25/U26 OPA2350EA (C115876, with U1/U7), U27
TPS73033DBVR (C57424, with U3/U10; the schematic names the DBVT reel, the same part). Picked: U28
TPS54202DDCR (TI, C191884); D11 BAS16WSQ (Yangjie, C2942457); D12 US1M (MDD, basic, C412437); D13
SMBJ170A (LGE, C713706; now SMBJ150A C123818); D14/D15 ES2DA (Yangjie, C698723); D16 SS310 (MDD, C15874); Q15 MMBT3904 (CJ,
basic, C20526); Q16 MMBT3906LT1G (onsemi, C53444). Hand-fit (`hand_fit.csv`): T1 (wound by the user;
W1 = its CTRL flying-lead holes), J13/J14 (1x2 header C32713268 + a double-insulated 2-wire cable),
PEC1/PEC2 (PIN terminals, like PE1).

Voltage margins at DC+ max 450 V (user, 2026-10-29): divider chains 3 × 1M → 150 V per 200 V
resistor (75 %); 2220 split capacitors 225 V on 450 V (50 %); C68 450 V on 500 V (90 %); the
snap-in DC link capacitors are 450 V parts (user: OK).

M4 ring-lug terminals (v4 fix 13): Würth REDCUBE THR 74650074R on FILTER_IN, FILTER_OUT,
INU_OUT2, J5, J7, J9, J10 (hand-soldered; Mouser/Digikey), each with an M4 × 6 screw, a lock washer
and an insulated M4 ring lug for 2.5–6 mm² (`hand_fit.csv`). The other lead connections (DAB, ACIN,
ACOUT, AFE_OUT, PE) are still soldered pins until they are re-laid out.

Sourced and soldered by the user (no order code): the common-mode chokes CM1–CM3 and the main
inductors (AliExpress), and the off-board parts (TR1, the inductor on J7/J9).
