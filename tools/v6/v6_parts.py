"""v6 part list (stdlib only): the baseboard for six half-bridge power cards (V6_PLAN.md,
~/dev/hb_power_card-rev1/CARD_REV1_PLAN.md section 8 and 9). One place for what leaves the board and what is
added; tools/v6/make_v6_lists.py writes the part_map rows and lib/v6_deviations.csv from it, the sheet scripts
take refdes, nets and values from here.
"""

# ---- removed (V6_PLAN.md section 5, checked against the netlist: every net these parts leave is listed in
# reports/v6/v6_1_schematic.log; nothing on the list serves a part that stays)
SWITCHES = [f"Q{i}" for i in range(1, 13)]
GATE_HEADERS = "J1 J2 J3 J4 J6 J8".split()
DAB_TABS = "DAB_PRI_1 DAB_PRI_2 DAB_SEC_1 DAB_SEC_2".split()
DAB_CAPS = "C1 C35 C45 C46 C47 C48 C49 C50".split()
BUS_LINKS = ["BUSP1", "BUSP2", "BUSN1", "BUSN2"]
# user 2026-11-24: the leg 2 / leg A SW wires land on FILTER_IN1 / J10; their own landing terminals go
LANDINGS = ["AFE_OUT1", "INU_OUT2"]   # v6 step 3: the ISO DC bus runs as copper in the freed strip
REMOVED = SWITCHES + GATE_HEADERS + DAB_TABS + DAB_CAPS + BUS_LINKS + LANDINGS
REMOVED_NOTE = {**{r: "v6: switch on the power card" for r in SWITCHES},
                **{r: "v6: gate-card header replaced by the card CTRL header" for r in GATE_HEADERS},
                **{r: "v6: DAB leads go from the card to the transformer" for r in DAB_TABS},
                **{r: "v6: DAB split capacitor on the DAB card" for r in DAB_CAPS},
                **{r: "v6: ISO DC bus wire link replaced by copper in the freed card strip" for r in BUS_LINKS},
                **{r: "v6: SW landing terminal deleted, the card's SW wire lands on FILTER_IN1 / J10 (user 2026-11-24)"
                   for r in LANDINGS}}
# Proteus / v5 parts that v6 step 3 places elsewhere (the two current-sense groups go to the choke-lead terminals,
# INU_OUT2 leaves the passage north of J11)
MOVED = {**{r: "v6: AFE current sense at the choke-lead terminal FILTER_OUT1" for r in
            ("R48", "U5", "D8", "R59", "R57", "R58", "C52", "C53", "C91", "C71", "C73", "C64", "R55")},
         **{r: "v6: inverter current sense at the choke-lead terminal J9" for r in
            ("R91", "U4", "D9", "R94", "R92", "R93", "C51", "C54", "C90", "C55", "C78", "C37", "R50")},
         # v6 step 9 (user 2026-11-27); R48 (turned to -90 deg, 1.8 mm north) and C64 (turned 180 deg) are listed above
         "R90": "v6 step 9: 0.2 mm south, 2.5 mm from the relay contact R20-3 (AC_IN_1), user 2026-11-27",
         # v6 step 11 (user 2026-11-29): C37 0.2 mm west is listed above; C162 (moved next to U30) is a v6 part
         # (lib/v6_deviations.csv 'part' row), not a Proteus one, so it takes no 'moved' row
}
MOVED["PE1"] = "v6 step 18: 1.2 mm east, head and standoff 2.5 mm from the FILTER_IN1 pigtail pad"
MOVED["R64"] = "v6 step 19: DAB shunt on the bottom side under its old place (user 2026-12-07), force pads joined to the F.Cu copper by vias"
MOVED_NOT_PROTEUS = ("C90", "C91")

# V6_PLAN.md section 9 (user 2026-11-23): the two current-sense circuits R48 / U5 and R91 / U4 STAY on the board
# with all their parts. Each shunt moves to the other end of its choke (the end that does not switch):
#   R48: between the choke lead on terminal FILTER_OUT1 (new net AFE_CHOKE1) and the filter node LEMOUT
#   R91: between the choke lead on terminal J9 (new net INU_CHOKE) and the filter node INDUCTOR_OUTPUT
# Side 1 of U5 / U4 was fed from the gate cards (header pin 39): now one isolated DC/DC module each.

# pins of kept parts that change net (KiCad refdes): stated here, because nets this small cannot be matched by members
PIN_TO = {("R48", "3"): "LEMOUT", ("R48", "4"): "AFE_CHOKE1", ("FILTER_OUT1", "1"): "AFE_CHOKE1",
          ("R91", "3"): "INDUCTOR_OUTPUT", ("R91", "4"): "INU_CHOKE", ("J9", "1"): "INU_CHOKE",
          ("J5", "1"): "SW_AFE_1"}      # step 5c: the AFE choke lead hole on the leg 1 switch node with J5S
PIN_NOTE = {("J5", "1"): "v6 step 5c: AFE choke lead hole on the leg 1 switch node, with the SW landing J5S (was SHUNT1_FORCE)"}

HDR = "ac_psu:Samtec_SHF-105-01-L-D-TH"
TERM = "ac_psu:Wuerth_REDCUBE-PressFit_7462810_M3"
# Inverter leg A and DAB secondary: the control card (5.3 mm above the board, outline to y 46.36) leaves no room for
# a REDCUBE and its lug on the ISO wall east of x 42.6, so their DC wires are pigtails soldered into two plated holes
# per net (planning session 2026-11-23); the pigtail carries a ring lug to the card's own screw terminal.
# One hole per net (step 4): with a spare hole per net the pads fill y 53..64 and leave no 8 mm lane for the ISO DC
# bus between the holes and the wall; with one hole at 16 mm from the wall the lane y 61.25 ... 69.25 is free.
PIGTAIL = "ac_psu:WirePigtail_D6.0mm_Drill3.0mm"
PIGTAIL_CARDS = ("Inverter leg A", "DAB secondary")
C0603 = "Capacitor_SMD:C_0603_1608Metric"

# ---- the six cards: (name, header, DC+ terminal, DC- terminal, PWM_HI, PWM_LO, PWM_TRANS, 15 V, 5 V, GND,
#                      MCLK, MDAT, DC+ net, DC- net, capacitor on 15 V, capacitor on 5 V)
# BASEBOARD.md section 4; header pinout of CARD_REV1_PLAN.md section 4 (ribbon 1:1).
CARDS = [
    ("AFE leg 1", "J21", "J31", "J32", "PWM_G1", "PWM_G2", "PWM_TRANS1", "15V", "5V", "GND", None, None, "DC+", "PGND", "C148", "C149"),
    ("AFE leg 2", "J22", "J33", "J34", "PWM_G3", "PWM_G4", "PWM_TRANS2", "15V", "5V", "GND", None, None, "DC+", "PGND", "C150", "C151"),
    ("DAB primary", "J23", "J35", "J36", "DAB_PWM_PRI_HI", "DAB_PWM_PRI_LO", "PWM_TRANS3", "15V", "5V", "GND", None, None, "DC+", "PGND", "C152", "C153"),
    ("Inverter leg B", "J24", "J37", "J38", "PWM_Q7", "PWM_Q8", "PWM_TRANS6", "15V_ISO", "5V_ISOL", "ISOGND", None, None, "ISODC+", "ISOPGND", "C154", "C155"),
    ("Inverter leg A", "J25", "J39", "J40", "PWM_Q5", "PWM_Q6", "PWM_TRANS5", "15V_ISO", "5V_ISOL", "ISOGND", None, None, "ISODC+", "ISOPGND", "C156", "C157"),
    ("DAB secondary", "J26", "J41", "J42", "DAB_PWM_HI_SEC", "DAB_PWM_LO_SEC", "PWM_TRANS4", "15V_ISO", "5V_ISOL", "ISOGND", None, None, "ISODC+", "DAB_GROUND", "C158", "C159"),
]


def header_nets(card):
    """{pin: net or None} of a card's CTRL header."""
    name, j, tp, tn, hi, lo, tr, v15, v5, gnd, clk, dat = card[:12]
    return {1: hi, 2: gnd, 3: lo, 4: gnd, 5: tr, 6: v15, 7: v5, 8: clk, 9: gnd, 10: dat}


# (ref, sheet, symbol, value, footprint, note)
PARTS = []
for c in CARDS:
    PARTS += [
        (c[1], 2, "HDR_2X5", "CTRL " + c[0], HDR, f"CTRL header of the {c[0]} card: Samtec SHF-105-01-L-D-TH, ribbon 1:1"),
        (c[2], 2, "PIN", "PIN", PIGTAIL if c[0] in PIGTAIL_CARDS else TERM,
         f"{c[12]} pigtail holes of the {c[0]} card (wire soldered, ring lug to the card)" if c[0] in PIGTAIL_CARDS else
         f"{c[12]} terminal of the {c[0]} card: Wuerth 7462810, M3 press-fit"),
        (c[3], 2, "PIN", "PIN", PIGTAIL if c[0] in PIGTAIL_CARDS else TERM,
         f"{c[13]} pigtail holes of the {c[0]} card (wire soldered, ring lug to the card)" if c[0] in PIGTAIL_CARDS else
         f"{c[13]} terminal of the {c[0]} card: Wuerth 7462810, M3 press-fit"),
        (c[14], 2, "C", "100n", C0603, f"{c[7]} at {c[1]}"),
        (c[15], 2, "C", "100n", C0603, f"{c[8]} at {c[1]}"),
    ]
# U6 side-1 supply from 15V_ISO: the zener regulator of the removed U4 / U5 supplies (R + MM3Z5V1). R257 drops from
# 15V_ISO into the node R75 was fed from, R75 stays in series, D17 clamps VDD1 to 5.1 V against GND1.
# (15..17 V - 5.1 V) / (390 + 470) = 11.5..13.8 mA; ADuM7701 I_DD1 10 mA max.
PARTS += [
    ("R257", 8, "R", "390R", "Resistor_SMD:R_1206_3216Metric", "U6 VDD1 dropper from 15V_ISO (with R75 470R)"),
    # planning session 2026-11-24: the inverter sigma-delta clock gets a series resistor at the driving end (U21
    # pin 14), like ADCLK has R22 at U15; the run to U4 at J9 is over 100 mm
    ("R258", 11, "R", "33R", "Resistor_SMD:R_0603_1608Metric", "INU_ADCLK series resistor at the U21 output"),
    ("D17", 8, "D_Zener", "MM3Z5V1T1", "ac_psu:D_SOD-323_AC", "U6 VDD1 5.1 V"),
]
# Side-1 supplies of U5 / U4: B0512LS-1WR3 (5 V in, 12 V out, 1 W, 1.5 kV) into the existing 470R + 5.1 V zener
# (R59 / D8, R94 / D9): 12 .. 14 V unloaded-ish, 15 .. 19 mA, as the gate cards gave before (above the 10 % minimum load).
# Pins 1 Vin, 2 GND, 4 0V, 6 +Vo: this is the LS package (step 22, 2026-12-23). The B0512S named here before has the
# pins 1 GND, 2 Vin, 3 0V, 4 +Vo side by side and cannot be fitted.
DCDC = "ac_psu:Converter_DCDC_B05xxLS-1WR3_SIP-4"
C0603_ = "Capacitor_SMD:C_0603_1608Metric"
PARTS += [
    ("U29", 8, "B05XXS", "B0512LS-1WR3", DCDC, "U5 side-1 supply from 5V (AFE current sense at the choke's filter end)"),
    ("C160", 8, "C", "1u", C0603_, "U29 input"),
    ("C161", 8, "C", "1u 25V", C0603_, "U29 output"),
    ("U30", 10, "B05XXS", "B0512LS-1WR3", DCDC, "U4 side-1 supply from 5V_ISOL (inverter current sense at the choke's output end)"),
    ("C162", 10, "C", "1u", C0603_, "U30 input"),
    ("C163", 10, "C", "1u 25V", C0603_, "U30 output"),
]
# V6_PLAN section 15 (user / planning session 2026-11-26): the inductor leads go into plain soldered holes again
# (2.3 mm finished, 5 mm pad); the inverter leg B SW wire lands on J7S (M4) outside the inductor profile
HOLE = "ac_psu:WireHole_D5.0mm_Drill2.3mm"
FOOTPRINT = {"J7": HOLE, "J9": HOLE, "J5": HOLE, "FILTER_OUT": HOLE,     # Proteus refdes -> new footprint
             # the AFE leg 2 SW wire lands on FILTER_IN1: a soldered pigtail hole in step 5 (no legal place for an M4
             # terminal), since step 25 the M3 press-fit terminal of the power cards at the same place
             "FILTER_IN": TERM,
             # step 24: 3.2 mm holes for the M3 earth screws
             **{f"PE{i}": "ac_psu:Terminal_D4.0mm_Drill3.2mm" for i in range(1, 9)}}
RENAME = {"INDUCTOR_INPUT": "SW_INV_B"}   # J7 + J7S: switch node of the inverter leg B, section 15
FOOTPRINT_NOTE = "v6: plain soldered hole for the inductor lead (2.0 mm wire), V6_PLAN section 15"
FOOTPRINT_NOTES = {"FILTER_IN": "v6 step 25: M3 press-fit screw terminal for the AFE leg 2 SW wire",
                   **{f"PE{i}": "v6 step 24: 3.2 mm hole for the M3 earth screw" for i in range(1, 9)}}
PE_RULE = "ac_psu:Terminal_D4.0mm_Drill3.0mm"     # footprint of PE1, PE5, PE6, PE7 before (no v4 / v5 swap row)
# step 24: the two CTRL earth bonds are v5 parts; the v6 rows replace their footprint
PARTS += [("PEC1", 11, "PIN", "PIN", "ac_psu:Terminal_D4.0mm_Drill3.2mm", "PE bond of CTRL island A (CTRLGND_A), 3.2 mm hole"),
          ("PEC2", 7, "PIN", "PIN", "ac_psu:Terminal_D4.0mm_Drill3.2mm", "PE bond of CTRL island B (CTRLGND), 3.2 mm hole")]
PARTS += [("J7S", 5, "PIN", "PIN", "ac_psu:Wuerth_REDCUBE-THR_74650074_M4_PTH",
           "SW wire landing of the inverter leg B card, joined to the inductor lead hole J7 (net SW_INV_B)")]
# step 5c (user 2026-11-27): no legal M4 place north of the bus band beside J21; the AFE leg 1 SW wire was soldered
# into a pigtail hole between J32 and the wall; since step 25 an M3 press-fit terminal clear of the choke
PARTS += [("J5S", 1, "PIN", "PIN", TERM,
           "SW wire landing of the AFE leg 1 card (M3 press-fit terminal), joined to the choke lead hole J5 (net SW_AFE_1)")]
VALUE = {p[0]: p[3] for p in PARTS}

# step 26 (design review 2026-12-23): values of kept parts, ref -> (old, new, note)
DIVIDERS = ("R2 R3 R4 R5 R6 R11 R12 R13 R14 R15 R16 R27 R28 R35 R36 R41 R42 R60 R61 R62 R63 R65 R66 R67 R68 R69 R70 R71 "
            "R80 R81 R82 R83 R84 R85 R95 R256").split()
VALUES_26 = {**{r: ("91K", "1M", "v6 step 26: 3 x 1M : 10k = 1 : 300 as on the built board (3 x 220k fitted there, user 2026-12-23); "
                              "with 91k the 14-bit ADC reads full scale at about 93 V") for r in DIVIDERS},
          "C5": ("1u", "4.7u", "v6 step 26: 3V3_ISO regulator U10 needs 2.2 uF at least"),
          "C17": ("100n", "4.7u", "v6 step 26: AVDD of AD1 is its reference, 3.3 uF recommended")}
# step 27 (user 2026-12-26, sim/measurement/README.md): a reference that holds REF_1V65 / REF_1V65_ISO itself (1.8 V, the
# nets keep their names), and less source resistance at the multiplexer U11 with the same filter corners
_REF = "v6 step 27: 1.8 V straight from the reference; the 2.5 V divider (279 Ohm) moved with the bridges' common mode"
_MUX = "v6 step 27: U11 carries charge between channels; 820R + 47n / 100n keeps the corner at a tenth of the resistance"
VALUES_27 = {"REF1": ("REF3025", "REF3318", _REF), "REF2": ("REF3025", "REF3318", _REF),
             "R19": ("422R", "0R", _REF), "R32": ("422R", "0R", _REF),
             "R18": ("8.2k", "820R", _MUX), "R9": ("8.2k", "820R", _MUX), "R39": ("8.2k", "820R", _MUX),
             "C88": ("4.7n C0G", "47n", _MUX), "C89": ("4.7n C0G", "47n", _MUX), "C42": ("10n C0G", "100n", _MUX)}
# step 28 (review 2026-12-26): U3 (TPS73033) needs 2.2 uF at its output; VCC had 2.7 uF, most of it 18 ... 35 mm away
VALUES_28 = {r: ("1u", "4.7u", "v6 step 28: VCC regulator U3 needs 2.2 uF at least, as U10 (C5)") for r in ("C16", "C39")}
VALUES = {**VALUES_26, **VALUES_27, **VALUES_28}
