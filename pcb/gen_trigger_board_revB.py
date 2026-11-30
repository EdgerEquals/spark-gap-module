"""Spark Gap Module, build 1: TOP-PLATE TRIGGER BOARD RevB (five ZS1052 coils taking turns). SKiDL source.

    python3 gen_trigger_board_revB.py  ->  trigger_board_revB.net, _BOM.csv/.xlsx, _parts.json, ERC log

Status: Recommended (Claude, 2026-11-09). Danny 2026-11-09 18:25 "Redesign": five ZS1052 coils taking turns, a bigger
trigger board, a bigger isolated supply on the base board. Requirement (LENR drive-board thread, relayed by Danny
18:22): full trigger output (300 V on the coil) continuously up to 1 kHz with every part inside its datasheet
average-power rating. Numbers below are Derived in arch_revB.py.

The board floats at the SEAT potential (ISO_GND = seat = BANK+ through the M5 IN lug), powered and signalled only
through J1 from the base board's isolation barrier. J1 is unchanged from RevA:
  1 ISO_15V, 2 ISO_GND, 3 TRIG (3.3 V, ~4.7 us pulse), 4 CHG_EN, 5 CHG_PWM (set point), 6 CHG_DONE (out)

Channels: five identical channels k = 1..5, each a 47 nF C0G storage capacitor, a 600 V dump MOSFET with its own
gate driver, and a ZS1052 coil, wired exactly as RevA's single channel. A 74HC4017 counter picks the channel:
  CLK held HIGH, TRIG into CKEN, so the count advances on TRIG's FALLING edge (after the shot).
  Q0..Q4 select channels 1..5; Q5 (or CHG_EN low) resets to Q0 through a 74LVC1G32, so the cycle is 5 long and
  the counter starts at channel 1 whenever the base board enables charging.
  Dump driver k: IN+ = SEL_k, IN- = TRIG_N  ->  OUT = SEL_k AND TRIG. The new channel is selected only after TRIG_N
  has already gone high, so no channel can glitch on.
Charger: one boost into HV_BUS, then a 1000 V diode from HV_BUS to each channel's capacitor, so the charger always
  fills the lowest capacitor first (the one that just fired). Boundary mode with peak-current control replaces RevA's
  fixed on-time: input power = VIN x IPK / 2 whatever the inductor's tolerance, so the isolated supply's load is set by
  the +15 V, one sense resistor and one reference only (3.2 .. 4.0 W while running; arch_revB.py).
Regulation: each channel has its own divider (2 x 10 M + 121 k, also that capacitor's bleed: 0.95 s) and its own
  LMV331 comparator against VSET, next to the divider. The five open-drain outputs are wired-AND into FULL (high only when every capacitor is at
  the set point). NEED_OK = NOT FULL (74LVC1G06, open drain) wired-AND with the over-voltage comparator, which
  watches channel 1 through a second, independent divider. Because the charger only ever feeds the lowest
  capacitor, no capacitor can rise above channel 1's level while the over-voltage stop holds channel 1 down.
  Set point: VSET = 0.5665 x CHG_PWM duty x 3.3 V; full scale 311 V (300 V at 96.5 % duty). Over-voltage at 320 V.
  CHG_DONE = NOT NEED_OK (high when all five are charged, or on over-voltage).
HV outputs: each coil's HV pad (pin 2) carries a standing HV diode (cathode in the pad, anode up). The five anodes
  are joined by 20 kV silicone leads at the tungsten pin, with a bleed resistor to the seat (harness parts, listed in
  the BOM but not placed by the PCB assembler). The diodes stop an idle coil's secondary loading the firing coil.
"""
import json, csv, os
from skidl import *
import skidl

set_default_tool(KICAD7)
skidl.lib_search_paths[KICAD7].append("/usr/share/kicad/symbols")

OUT = "trigger_board_revB"
N_CH = 5

# ---------------- part numbers settled by the datasheet check (parts_revB.json) ----------------
PARTS = json.load(open("parts_revB.json"))

FP = {"R": "Resistor_SMD:R_0603_1608Metric", "R1206": "Resistor_SMD:R_1206_3216Metric",
      "C": "Capacitor_SMD:C_0603_1608Metric", "C0805": "Capacitor_SMD:C_0805_2012Metric",
      "C1206": "Capacitor_SMD:C_1206_3216Metric", "SOT23": "Package_TO_SOT_SMD:SOT-23",
      "SOT23_5": "Package_TO_SOT_SMD:SOT-23-5", "SOT23_6": "Package_TO_SOT_SMD:SOT-23-6",
      "DPAK": "Package_TO_SOT_SMD:TO-252-2", "SMA": "Diode_SMD:D_SMA"}
CAP_MPN = {("100nF", "0603"): "Samsung CL10B104KB8NNNC", ("10nF", "0603"): "Samsung CL10B103KB8NNNC",
           ("1nF", "0603"): "Samsung CL10C102JB8NNNC (C0G 5 %)", ("220pF", "0603"): "Samsung CL10C221JB8NNNC (C0G)",
           ("1uF", "0805"): "Samsung CL21B105KAFNNNE", ("4.7uF", "0805"): "Samsung CL21B475KAFNNNE",
           ("10uF", "1206"): "Samsung CL31B106KAHNNNE"}

def yageo_code(val):
    """'56.2k' -> '56K2', '4.7R' -> '4R7', '100R' -> '100R', '10k' -> '10K', '6.8M' -> '6M8'."""
    for unit, letter in (("k", "K"), ("M", "M"), ("R", "R")):
        if val.endswith(unit):
            num = val[:-1]
            return num.replace(".", letter) if "." in num else num + letter
    return val

def R(val, fp="R"):
    series = "RC0603FR-07" if fp == "R" else "RC1206FR-07"
    p = Part("Device", "R", value=val, footprint=FP[fp]); p.MPN = f"Yageo {series}{yageo_code(val)}L"; return p

def C(val, fp="C"):
    size = {"C": "0603", "C0805": "0805", "C1206": "1206"}[fp]
    p = Part("Device", "C", value=val, footprint=FP[fp]); p.MPN = CAP_MPN[(val, size)]; return p

def custom(name, ref, pins, fp, mpn, value=None):
    """A part defined here (no stock KiCad symbol). pins: list of (num, name)."""
    p = Part(tool=SKIDL, name=name, ref_prefix=ref, footprint=fp,
             pins=[Pin(num=str(n), name=nm, func=Pin.types.PASSIVE) for n, nm in pins])
    p.value = value or name; p.MPN = mpn
    return p

def decouple(net, *vals):
    for v in vals:
        fp = {"100nF": "C", "10nF": "C", "1uF": "C0805", "4.7uF": "C0805", "10uF": "C1206"}[v]
        c = C(v, fp); c[1] += net; c[2] += gnd

# ---------------------------------------------------------------- nets
gnd = Net("ISO_GND"); gnd.drive = POWER          # = SEAT = BANK+ potential
v15 = Net("ISO_15V"); v15.drive = POWER
v3 = Net("TB_3V3")
trig_j, en_j, pwm_j, done_j = Net("TRIG_J"), Net("CHG_EN_J"), Net("CHG_PWM_J"), Net("CHG_DONE_J")
trig, chg_en, chg_pwm, chg_done = Net("TRIG"), Net("CHG_EN"), Net("CHG_PWM"), Net("CHG_DONE")
trig_n, en_n = Net("TRIG_N"), Net("CHG_EN_N")
vset, vref, vdiv_ovp = Net("VSET"), Net("VREF_OVP"), Net("VDIV_OVP")
need_ok, full = Net("NEED_OK"), Net("FULL")
boost_in = Net("BOOST_IN")
sw, hv_bus = Net("BOOST_SW"), Net("HV_BUS")
cnt_mr, cnt_q5 = Net("CNT_MR"), Net("CNT_Q5")
hv_cap = [Net(f"HV_CAP{k}") for k in range(1, N_CH + 1)]
coil_pri = [Net(f"COIL_PRI{k}") for k in range(1, N_CH + 1)]
hv_sec = [Net(f"HV_SEC{k}") for k in range(1, N_CH + 1)]
vdiv = [Net(f"VDIV{k}") for k in range(1, N_CH + 1)]
sel = [Net(f"SEL{k}") for k in range(1, N_CH + 1)]
for n in hv_sec:
    n.do_erc = False                               # one pad each: the standing HV diode is a harness part

# storage capacitors first so they take C1..C5
CS = []
for k in range(N_CH):
    c = Part("Device", "C", ref=f"C{k+1}", value="47nF 630V C0G", footprint="Capacitor_SMD:C_1812_4532Metric")
    c.MPN = "TDK C4532C0G2J473J320KA"
    c[1] += hv_cap[k]; c[2] += coil_pri[k]
    CS.append(c)

# ---------------------------------------------------------------- connector, 3.3 V
J1 = Part("Connector_Generic", "Conn_01x06", ref="J1",
          footprint="Connector_JST:JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical", value="FROM_BASE_J5")
J1.MPN = "JST B6B-XH-A"
J1[1] += v15; J1[2] += gnd; J1[3] += trig_j; J1[4] += en_j; J1[5] += pwm_j; J1[6] += done_j
decouple(v15, *(["10uF"] * PARTS["bulk_10uF_count"]), "100nF")   # boost reservoir (arch_revB.py)
if PARTS.get("preload"):
    r = R(PARTS["preload"]["value"], "R1206"); r[1] += v15; r[2] += gnd
for a, b in ((trig_j, trig), (en_j, chg_en), (pwm_j, chg_pwm), (done_j, chg_done)):
    r = R("100R"); r[1] += a; r[2] += b                # series: cable ringing and ESD
for n in (trig, chg_en, chg_pwm):
    r = R("100k"); r[1] += n; r[2] += gnd              # defined LOW if the lead is unplugged
U1 = Part("Regulator_Linear", "MCP1792x-3302xCB", ref="U1", footprint=FP["SOT23"]); U1.MPN = "MCP1792T-3302H/CB"
U1["VI"] += v15; U1["VO"] += v3; U1["GND"] += gnd
decouple(v15, "1uF"); decouple(v3, "4.7uF")

# ---------------------------------------------------------------- set point
# CHG_PWM (3.3 V) -> two-pole RC (1 ms + 1 ms) -> DC gain 39.2/(10+10+10+39.2) = 0.5665 -> VSET 0..1.870 V (311 V)
n1, n2 = Net("PWM_F1"), Net("PWM_F2")
r = R("10k"); chg_pwm & r & n1; c = C("100nF"); c[1] += n1; c[2] += gnd
r = R("10k"); n1 & r & n2;      c = C("100nF"); c[1] += n2; c[2] += gnd
r = R("10k"); n2 & r & vset;    r = R("39.2k"); r[1] += vset; r[2] += gnd

# ---------------------------------------------------------------- dividers (each also bleeds its 47 nF)
def divider(top, out, tag):
    d1 = Net(tag + "_D1")
    for a, b in ((top, d1), (d1, out)):
        r = R("10M", "R1206"); r[1] += a; r[2] += b     # 2 x 10 M: 160 V each at 320 V (RC1206 200 V working)
    r = R("121k"); r[1] += out; r[2] += gnd             # 1 / 166.3
    c = C("220pF"); c[1] += out; c[2] += gnd            # 27 us
for k in range(N_CH):
    divider(hv_cap[k], vdiv[k], f"DIV{k+1}")
divider(hv_cap[0], vdiv_ovp, "DIVOVP")                  # independent second divider on channel 1
r = R("10k"); r[1] += v3; r[2] += vref; r = R("14k"); r[1] += vref; r[2] += gnd    # 1.925 V = 320 V
c = C("100nF"); c[1] += vref; c[2] += gnd

# comparators (one LMV331 per channel, next to its divider): output LOW when IN+ < IN-.
# NEED_k pulls FULL low while VDIV_k < VSET. Only VSET and FULL run round the board, not six divider taps.
CMP = []
for k in range(N_CH):
    u = Part("Comparator", "LMV331", ref=f"U{21 + k}", footprint=FP["SOT23_5"]); u.MPN = PARTS["lmv331"]["mpn"]
    u[1] += vdiv[k]; u[3] += vset; u[4] += full; u[5] += v3; u[2] += gnd
    decouple(v3, "100nF")
    CMP.append(u)
U26 = Part("Comparator", "LMV331", ref="U26", footprint=FP["SOT23_5"]); U26.MPN = PARTS["lmv331"]["mpn"]
U26[1] += vref; U26[3] += vdiv_ovp; U26[4] += need_ok; U26[5] += v3; U26[2] += gnd   # OVP: NEED_OK low above 320 V
decouple(v3, "100nF")
r = R("10k"); r[1] += full; r[2] += v3
r = R("10k"); r[1] += need_ok; r[2] += v3
U13 = Part("74xGxx", "74LVC1G06", ref="U13", footprint=FP["SOT23_5"]); U13.MPN = PARTS["lvc1g06"]["mpn"]
U13[2] += full; U13[4] += need_ok; U13[5] += v3; U13[3] += gnd       # open drain: NEED_OK low while FULL
decouple(v3, "100nF")

# ---------------------------------------------------------------- charger control: boundary mode, peak current
# The boost runs in boundary mode: Q6 turns on when the inductor has emptied (switch node falls below ~8 V: ZCD),
# and off when its current reaches IPK (sense resistor RS). Input current is then a continuous triangle 0..IPK, so
# input power = VIN x IPK / 2 x (V - VIN) / V: set by VIN, RS and VTH only, not by the inductor's tolerance or any
# timing. A retriggerable one-shot (U19, ~40 us) restarts the cycle after idle or when the switch node never falls
# below the ZCD level (output below ~VIN + 8 V at the start of each recharge).
#   RUN     = NEED_OK AND CHG_EN                       (U3)
#   FF U18  : D = RUN, CLK = ZCD_DET (rising), CLR = CS_OK (low at IPK), PRE = NAND(RUN, WD_EXP) (U17)
#   Q       = BOOST_IN -> U6 (IN- = TRIG blocks the boost during a dump) and retriggers U19
zcd_det, cs_ok, vcs, cs_src = Net("ZCD_DET"), Net("CS_OK"), Net("VCS"), Net("CS_SRC")
vth, zref, sw_sense = Net("VTH_CS"), Net("ZCD_REF"), Net("SW_SENSE")
run, pre_n, q_wd, wd_exp = Net("RUN"), Net("PRE_N"), Net("Q_WD"), Net("WD_EXP")
U3 = Part("74xGxx", "74LVC1G08", ref="U3", footprint=FP["SOT23_5"]); U3.MPN = PARTS["lvc1g08"]["mpn"]
U3[1] += need_ok; U3[2] += chg_en; U3[4] += run; U3[5] += v3; U3[3] += gnd
decouple(v3, "100nF")
U17 = Part("74xGxx", "74LVC1G00", ref="U17", footprint=FP["SOT23_5"]); U17.MPN = PARTS["lvc1g00"]["mpn"]
U17[1] += run; U17[2] += wd_exp; U17[4] += pre_n; U17[5] += v3; U17[3] += gnd
decouple(v3, "100nF")
U18 = custom("74LVC1G74", "U", [(1, "CLK"), (2, "D"), (3, "~Q"), (4, "GND"), (5, "Q"), (6, "~CLR"), (7, "~PRE"), (8, "VCC")],
             PARTS["lvc1g74"]["footprint"], PARTS["lvc1g74"]["mpn"])
U18.ref = "U18"
U18["CLK"] += zcd_det; U18["D"] += run; U18["Q"] += boost_in; U18["~CLR"] += cs_ok; U18["~PRE"] += pre_n
U18["VCC"] += v3; U18["GND"] += gnd; U18["~Q"] += NC
decouple(v3, "100nF")
U19 = Part("74xGxx", "74LVC1G123", ref="U19", footprint=PARTS["lvc1g123"]["footprint"]); U19.MPN = PARTS["lvc1g123"]["mpn"]
wd_rc, wd_c = Net("WD_RC"), Net("WD_C")
U19["~{A}"] += gnd; U19["B"] += boost_in; U19["~{CLR}"] += v3; U19["Q"] += q_wd
U19["RCext"] += wd_rc; U19["Cext"] += wd_c; U19["VCC"] += v3; U19["GND"] += gnd
r = R(PARTS["wd_rext"]); r[1] += v3; r[2] += wd_rc
c = C("1nF"); c[1] += wd_c; c[2] += wd_rc
decouple(v3, "100nF")
U20 = custom(PARTS["comp_fast"]["name"], "U", [(1, "OUTA"), (2, "INA-"), (3, "INA+"), (4, "V-"), (5, "INB+"), (6, "INB-"),
             (7, "OUTB"), (8, "V+")], PARTS["comp_fast"]["footprint"], PARTS["comp_fast"]["mpn"])
U20.ref = "U20"
U20["INA+"] += vth; U20["INA-"] += vcs; U20["OUTA"] += cs_ok          # CS_OK high below IPK, low at IPK
U20["INB+"] += zref; U20["INB-"] += sw_sense; U20["OUTB"] += zcd_det  # ZCD_DET high while the switch node < ~8 V
U20["V+"] += v3; U20["V-"] += gnd
decouple(v3, "100nF")
# references: 3.3 V -> 28.4 k -> VTH_CS (0.455 V = IPK 0.455 A) -> 3.74 k -> ZCD_REF (81 mV = 8.1 V at the switch) -> 806 R
r = R(PARTS["ref_chain"]["RT"]); r[1] += v3; r[2] += vth
r = R(PARTS["ref_chain"]["RM"]); r[1] += vth; r[2] += zref
r = R("806R"); r[1] += zref; r[2] += gnd
c = C("100nF"); c[1] += vth; c[2] += gnd
c = C("100nF"); c[1] += zref; c[2] += gnd
# current sense: RS in Q6's source; 1 k + 220 pF filter (220 ns) hides the turn-on gate-charge spike
RS = R("1R", "R1206"); RS[1] += cs_src; RS[2] += gnd    # 1 ohm 1 %, 1206 (0.25 W)
r = R("1k"); r[1] += cs_src; r[2] += vcs
c = C("220pF"); c[1] += vcs; c[2] += gnd
# switch-node sense: 2 x 499 k (1206) : 10 k  ->  SW_SENSE = SW / 100.8
sws = Net("SWS_D1")
r = R("499k", "R1206"); r[1] += sw; r[2] += sws
r = R("499k", "R1206"); r[1] += sws; r[2] += sw_sense
r = R("10k"); r[1] += sw_sense; r[2] += gnd

U5 = Part("74xGxx", "74LVC2G14", ref="U5", footprint=FP["SOT23_6"]); U5.MPN = "TI SN74LVC2G14DBVR"
U5[1] += need_ok; U5[6] += chg_done                   # 1A -> 1Y: CHG_DONE
U5[3] += trig; U5[4] += trig_n                        # 2A -> 2Y: TRIG_N for the five dump drivers
U5[5] += v3; U5[2] += gnd
decouple(v3, "100nF")

# ---------------------------------------------------------------- channel select
U14 = Part("74xGxx", "74LVC2G14", ref="U14", footprint=FP["SOT23_6"]); U14.MPN = "TI SN74LVC2G14DBVR"
U14[1] += chg_en; U14[6] += en_n                     # 1A -> 1Y: CHG_EN_N, holds the counter at channel 1
U14[3] += q_wd; U14[4] += wd_exp                      # 2A -> 2Y: WD_EXP, high once the one-shot has run out
U14[5] += v3; U14[2] += gnd
decouple(v3, "100nF")
U15 = Part("74xGxx", "74LVC1G32", ref="U15", footprint=FP["SOT23_5"]); U15.MPN = PARTS["lvc1g32"]["mpn"]
U15[1] += cnt_q5; U15[2] += en_n; U15[4] += cnt_mr; U15[5] += v3; U15[3] += gnd
decouple(v3, "100nF")
U16 = Part("4xxx", "4017", ref="U16", footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"); U16.MPN = PARTS["hc4017"]["mpn"]
U16.value = "74HC4017"
U16["CLK"] += v3; U16["CKEN"] += trig; U16["Reset"] += cnt_mr
for k, q in enumerate(("Q0", "Q1", "Q2", "Q3", "Q4")):
    U16[q] += sel[k]
U16["Q5"] += cnt_q5
for q in ("Q6", "Q7", "Q8", "Q9", "Cout"):
    U16[q] += NC                                      # Q6..Q9 never reached: Q5 resets the count
U16["VDD"] += v3; U16["VSS"] += gnd
decouple(v3, "100nF")
for k in range(N_CH):
    r = R("100k"); r[1] += sel[k]; r[2] += gnd        # selects LOW while the counter is unpowered

# ---------------------------------------------------------------- gate drivers
gate_nets = {}
def gate_driver(ref, inp, inn, gate_name):
    u = custom("UCC27517A", "U", [(1, "VDD"), (2, "GND"), (3, "IN+"), (4, "IN-"), (5, "OUT")], FP["SOT23_5"],
               "TI UCC27517ADBVR")
    u.ref = ref
    u["VDD"] += v15; u["GND"] += gnd; u["IN+"] += inp; u["IN-"] += inn
    decouple(v15, "1uF", "100nF")
    g = Net(gate_name); drv = Net(gate_name + "_DRV"); gate_nets[gate_name] = g
    u["OUT"] += drv
    r = R("4.7R"); drv & r & g
    r = R("10k"); r[1] += g; r[2] += gnd
    return u

U6 = gate_driver("U6", boost_in, trig, "BOOST_GATE")    # OUT = BOOST_IN AND NOT TRIG
for k in range(N_CH):
    gate_driver(f"U{7+k}", sel[k], trig_n, f"DUMP_GATE{k+1}")   # OUT = SEL_k AND TRIG

# ---------------------------------------------------------------- boost power stage
L1 = Part("Device", "L", ref="L1", value=PARTS["inductor"]["value"], footprint=PARTS["inductor"]["footprint"])
L1.MPN = PARTS["inductor"]["mpn"]
L1[1] += v15; L1[2] += sw
Q6 = Part("Device", "Q_NMOS_GDS", ref="Q6", value="STD10N60M2", footprint=FP["DPAK"]); Q6.MPN = "ST STD10N60M2"
Q6["G"] += gate_nets["BOOST_GATE"]; Q6["D"] += sw; Q6["S"] += cs_src
D6 = Part("Device", "D", ref="D6", value="US1M", footprint=FP["SMA"]); D6.MPN = "Diodes US1M-13-F (1000 V, 1 A, 75 ns)"
D6["A"] += sw; D6["K"] += hv_bus

# ---------------------------------------------------------------- channels: steering diode, dump, coil
for k in range(N_CH):
    d = Part("Device", "D", ref=f"D{k+1}", value="US1M", footprint=FP["SMA"]); d.MPN = "Diodes US1M-13-F (1000 V, 1 A, 75 ns)"
    d["A"] += hv_bus; d["K"] += hv_cap[k]
    q = Part("Device", "Q_NMOS_GDS", ref=f"Q{k+1}", value="STD10N60M2", footprint=FP["DPAK"]); q.MPN = "ST STD10N60M2"
    q["G"] += gate_nets[f"DUMP_GATE{k+1}"]; q["D"] += hv_cap[k]; q["S"] += gnd
    t = custom("ZS1052", "T", [(1, "COM"), (2, "HV"), (3, "PRI")], "SparkGap:ZS1052_AC_HVDIODE",
               "Excelitas ZS1052 AC(H)", value="ZS1052_AC(H)")
    t.ref = f"T{k+1}"
    t["COM"] += gnd; t["PRI"] += coil_pri[k]; t["HV"] += hv_sec[k]

# ---------------------------------------------------------------- mechanical (footprints in SparkGap.pretty)
SEAT = Part("Connector", "TestPoint", ref="X1", value="SEAT", footprint="SparkGap:SEAT_12mm_soldered")
SEAT.MPN = "brass seat (parts sheet), soldered"; SEAT[1] += gnd
LUG = Part("Connector", "TestPoint", ref="X2", value="LUG_IN_M5", footprint="SparkGap:LUG_M5")
LUG.MPN = "M5 ring lug, BANK+ (drive board IN)"; LUG[1] += gnd
BLEED = Part("Connector", "TestPoint", ref="X3", value="HV_BLEED_GND", footprint="SparkGap:HV_BLEED_PAD")
BLEED.MPN = "-"; BLEED[1] += gnd                      # ground end of the standing HV bleed resistor
for i in range(2):
    h = Part("Mechanical", "MountingHole", ref=f"P{i+1}", value="GAS_PORT", footprint="SparkGap:PORT_3mm_NPTH"); h.MPN = "-"
for i in range(6):
    h = Part("Mechanical", "MountingHole", ref=f"H{i+1}", value="M3_CLAMP", footprint="SparkGap:BOLT_M3_KEEPOUT"); h.MPN = "-"
for net, name in ((zcd_det, "TP1"), (sw, "TP2"), (vdiv[0], "TP3"), (gnd, "TP4"), (trig, "TP5"), (hv_bus, "TP6"),
                  (full, "TP7"), (sel[0], "TP8")):
    tp = Part("Connector", "TestPoint", ref=name, value=net.name, footprint="TestPoint:TestPoint_Pad_D1.0mm")
    tp.MPN = "-"; tp[1] += net

# ---------------------------------------------------------------- HV harness (BOM only, not on the netlist)
HARNESS = [
    ("DH1 DH2 DH3 DH4 DH5", 5, PARTS["hv_diode"]["value"], "standing, cathode lead in the coil's HV pad",
     PARTS["hv_diode"]["mpn"], PARTS["hv_diode"]["url"]),
    ("RH1", 1, PARTS["hv_bleed"]["value"], "standing, low end in X3, high end on DH1's anode",
     PARTS["hv_bleed"]["mpn"], PARTS["hv_bleed"]["url"]),
    ("W1", 1, "20 kV silicone lead", "five anodes to the tungsten pin, joints potted in RTV silicone",
     PARTS["hv_wire"]["mpn"], PARTS["hv_wire"]["url"]),
]

def renumber():
    """Close gaps in R and C numbering (creation order), keeping C1..C5 = storage capacitors."""
    for prefix, start in (("R", 1), ("C", N_CH + 1)):
        k = start
        for p in default_circuit.parts:
            if p.ref.rstrip("0123456789") == prefix and not (prefix == "C" and p in CS):
                p.ref = f"TMP_{prefix}{k}"; k += 1
        for p in default_circuit.parts:
            if p.ref.startswith("TMP_"):
                p.ref = p.ref[4:]

if __name__ == "__main__":
    renumber()
    ERC()
    generate_netlist(file_=OUT + ".net")
    parts = []
    for p in default_circuit.parts:
        pins = {}
        for pin in p.pins:
            if pin.net is not None and pin.net.name and not pin.net.name.startswith("NC"):
                pins[str(pin.num)] = pin.net.name
        parts.append(dict(ref=p.ref, value=str(p.value), footprint=p.footprint, mpn=getattr(p, "MPN", ""), pins=pins))
    json.dump(parts, open(OUT + "_parts.json", "w"), indent=1)
    groups = {}
    for p in parts:
        if p["ref"].startswith(("H", "TP", "P")) or p["ref"] in ("X1", "X3"):
            continue
        groups.setdefault((p["value"], p["footprint"], p["mpn"]), []).append(p["ref"])
    ds = json.load(open("datasheets.json"))
    def sheet(mpn):
        if mpn.startswith(("M5 ring lug", "brass seat", "-")):
            return "n/a (mechanical; see the parts sheet)"
        for k, url in ds.items():
            if k in mpn:
                return url
        return "MISSING"
    def natkey(r):
        return (r.rstrip("0123456789"), int("".join(ch for ch in r if ch.isdigit()) or 0))
    rows = []
    for (v, fp, mpn), refs in sorted(groups.items(), key=lambda kv: natkey(sorted(kv[1], key=natkey)[0])):
        rows.append([" ".join(sorted(refs, key=natkey)), len(refs), v, fp, mpn, sheet(mpn)])
    rows.append(["HV harness (assembled on the board, not placed by the PCB assembler)", "", "", "", "", ""])
    for h in HARNESS:
        rows.append(list(h))
    hdr = ["Refs", "Qty", "Value", "Footprint", "MPN / description", "Datasheet"]
    with open(OUT + "_BOM.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
        wb = Workbook(); ws = wb.active; ws.title = "BOM"; ws.append(hdr)
        for c in ws[1]:
            c.font = Font(bold=True)
        for row in rows:
            ws.append(row)
            u = ws.cell(row=ws.max_row, column=6)
            if str(row[5]).startswith("http"):
                u.hyperlink = row[5]; u.style = "Hyperlink"
            if row[0].startswith("HV harness"):
                ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
        for col, wdt in zip("ABCDEF", (24, 5, 18, 44, 56, 60)):
            ws.column_dimensions[col].width = wdt
        wb.save(OUT + "_BOM.xlsx")
    except ImportError:
        pass
    missing = [r for r in rows if r[5] == "MISSING"]
    print(len(parts), "parts;", len(groups), "BOM lines +", len(HARNESS), "harness;", len(missing), "missing datasheets")
    for r in missing:
        print("  MISSING:", r[4])
