# Simulations of the measurement circuits (ngspice)

    sim/measurement/fetch_models.sh                      once: TI's op-amp models (only for the comparison)
    python3 sim/measurement/run.py                       all analyses, about 30 s -> results.txt
    python3 sim/measurement/plots.py                     plots/*.png

After a layout change, the strays again:

    tools/p2k/bin/kipy sim/measurement/geometry.py sim/measurement/build/geo.json
    python3 sim/measurement/strays.py sim/measurement/build/geo.json sim/measurement/strays_v6.csv

The decks are built from the KiCad netlist (`circuit.py`), so they follow the schematic. Switching frequencies are those
the FPGA runs: 40 kHz for the bridges, 150 kHz for the DAB. All errors are volts at the board's terminals.

## Findings (2026-12-26, v6 step 27)

1. **The 1M dividers work.** 1M : 10k gives 16.55 counts/V, linear beyond +-450 V. 91k : 10k ends at about 90 V DC and
   40 V AC. The logic signals beside the sense nodes add less than 0.01 V, even at the two close places (R5 / MDATA,
   R27 / PWM_G4). The two long nodes of ADA3 (78 mm on In2, 11 pF each) let 0.08 V per 100 V of 40 kHz common mode
   through (0.2 V on 95 % of boards).
2. **References: fixed in v6 step 27.** Before, 2.5 V through 422R / 820R (278 ohm) held the zero of both AC channels, and
   the divider currents flow into that node. Every 100 V that a measured pair stood above DC- added 2.8 V to **both** AC
   readings: +4.5 V on ADA2 and ADA3, +8.9 V on ISOADA1 and ISOADA2 with the bridges switching 0-400 V at 40 % duty. It moved
   with the duty, so no calibration could remove it. Now REF1 / REF2 are REF3318 (1.8 V, +-5 mA) straight on the node, R19 /
   R32 = 0R: 0.02 V or less in the same case. R30 / R40 **must stay fitted**: the 2.2 mA they draw keeps the reference's
   output impedance near 5 ohm (unloaded it is tens of ohms). What is left is the 1 % resistors: 1.8 V per 100 V on 95 % of
   boards, none on average; 0.1 % resistors would lower it. Range +450 / -520 V in the model; the op-amps are only specified to
   50 mV from the rail, so count on **+415 V** (3.3 V rail 2 % low) to +435 V. **The zero moves from about 8190 to about 8940
   counts, 8900 on the isolated channels** (card: `zero` in the scaling table). The nets keep the names REF_1V65 / REF_1V65_ISO.
   The built board (220k : 2.2k) has this error too, 4.5 times larger.
3. **Multiplexer U11: reduced in v6 step 27.** Its 23 pF common terminal takes the last position's voltage into the next
   channel. With the 8.2k sources used before, ADA2 read 9 V low (2.1 us a position) or 15 V low (1.17 us, the rate measured on
   the card). Now R18, R9, R39 = 820R with C88, C89 = 47 nF and C42 = 100 nF: 0.9 / 1.6 V, the same filter corners. The isolated
   channels are buffered on the control card (U1304) and do not have this.
4. **The DAB current reading depends on the shunt's inductance, which is not known.** The filter (2.5 us) suits 5 nH. At 2 nH
   the reading of a 31.5 A peak current reaches only 22 A; at 10 nH it clips most of the time. No figure was found for
   the FKK5R0020FE. Measure it on the first board with a current step and set R73 / R74 / C92 to L / R. Also, the AMC1306M05 is
   linear to +-25 A and clips at +-32 A: the 4 kW, 1 s case peaks at 31.5 A.
5. **Accuracy before calibration** (1 % resistors): gain within 1.9 %, zero within 4 V, **plus the ADC's own
   reference**: it is the 3.3 V rail (+-2 %), which adds 2 % of gain and up to 11 V of zero on the AC channels. Calibrate each board.
6. **The noise on the first board's vac_in is not explained.** Its sense nodes picked up more from the DC link (0.19 V per
   volt of ripple, new board 0.0005), but +-19 V would need about 100 V of ripple, or 150 V of common mode. So another way in is
   likely, such as the ground between the boards or off-board wiring. The new filters take 150 kHz down by 53 dB if it comes in before
   the op-amps, and do nothing if it comes in at the ADC. Repeat the measurement of 2026-12-08 on the new board.

![common mode](plots/common_mode.png)
![response](plots/response.png)

## What is modelled, and what is not

- **Strays** (`strays.py`): a 2D field solution in cuts every 0.5 mm along each sense node. Checked against the textbook
  strip-over-plane formula (2 % off). No vias, no air above the outer layers; take the figures as right within a factor of two. The
  results hold at 0 and at 2 times the strays.
- **Op-amps** (`opamps.lib`): own models from the datasheets' typical figures; within 1 % of TI's models up to 1 MHz. TI's
  models find false operating points in ngspice when several are in one circuit.
- **Isolation amplifiers:** gain 1, 275 kHz, clipped at 2.516 V. The sigma-delta modulators themselves are not modelled.
- **Not in it:** cards, chokes, wires and the control card above the board, ground bounce between the boards,
  radio-frequency rectification in the op-amps, temperature.
- **References:** 0.09 ohm at DC (50 ppm/mA) rising to 5.5 ohm, from the REF33 datasheet's curve at 1 mA load.
- The 0.04 pF across each 1206 resistor is assumed.
