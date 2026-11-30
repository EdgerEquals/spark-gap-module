"""Spark Gap Module, build 1: TOP-PLATE TRIGGER BOARD (FR-4 3.2 mm, 64 mm round). SKiDL source.

    python3 gen_trigger_board.py  ->  trigger_board.net, trigger_board_BOM.csv/.xlsx, trigger_board_parts.json, ERC log

Status: Recommended (Claude, 2026-11-09). Revision 1 decisions (Danny 2026-11-09): ZS1052-class trigger coil;
3.2 mm FR-4 top plate carrying the seat and the trigger circuit; flush ports.

The whole board floats at the SEAT potential (ISO_GND = seat = BANK+ through the M5 IN lug). It is powered and
signalled only through J1 from the base board's isolation barrier (MGJ2D121505SC + Si8641BD, outputs default LOW):
  J1: 1 ISO_15V, 2 ISO_GND, 3 TRIG (3.3 V, ~5 us pulse), 4 CHG_EN, 5 CHG_PWM (set point), 6 CHG_DONE (out)

Charger (no transformer): discontinuous-mode boost, fixed on-time.
  TLC555 astable on 3.3 V: output LOW for 0.693*Rb*C = 4.72 us every 50.3 us (19.9 kHz). An inverter makes that the
  ON pulse. Q2 (600 V) on for 4.72 us ramps L1 (100 uH) to Vin*ton/L = 0.71 A, which then dumps into the 47 nF through
  D1. Energy per pulse (Vin*ton)^2/(2L) = 25.1 uJ, so input power = 0.50 W at 15.0 V, whatever the output voltage:
  matched to the ZS1052's 0.5 W trigger-power rating.
  Worst case (L -20 %, ton +6 %, 15 V +5 %): peak 0.99 A (L1 Isat 1.0 A), power x1.55 = 0.82 W; with the 0.13 W
  preload and 0.03 W logic, 0.98 W of the MGJ2's 1.2 W (+15 V, 80 mA).
  Gate: ON = OSC AND NEED_OK AND CHG_EN (74LVC1G11), and the gate driver's inverting input blocks it during TRIG.
  NEED_OK is a wired AND of two open-drain comparators (LMV393):
    B  NEED : VSET > VDIV  (set point vs divider 1)
    A  OVP  : VDIV2 < VREF (divider 2, independent, trips at 339 V)
  CHG_DONE = NOT NEED_OK  (high when charged to the set point, or on over-voltage).
  Set point: VSET = 0.607 x CHG_PWM duty x 3.3 V; dividers 20 M : 121 k (1/166.3). Full scale 333 V; firmware caps 300 V.
Dump: TRIG -> UCC27517A -> Q1 (600 V) pulls the charged plate of the 47 nF to the seat; the other plate drives the
  ZS1052 primary (pin 3) to -Vcap; the HV pin 2 goes to -9.5 kV min (first peak negative, Excelitas data).
  The primary (20 +-4 uH) rings with the 47 nF: half period 2.65..3.42 us, full period 5.30..6.84 us. TRIG must end
  inside (3.42, 5.30) us: Q1 then turns off while its body diode carries the second half-cycle, and no current is
  interrupted. The base board's one-shot sets TRIG (nominal ~4.7 us): bench check.
Coil: ZS1052 AC(H) pin 1 = primary & secondary common (ISO_GND), pin 3 = primary, pin 2 = HV (data sheet rev 2).
  Rated 300 V on 47 nF, 10 mWs and 0.5 W max: at 300 V (2.1 mJ) the coil limits the rate to 236 Hz.
"""
import json, csv, os
from skidl import *
import skidl

set_default_tool(KICAD7)
skidl.lib_search_paths[KICAD7].append("/usr/share/kicad/symbols")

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
vset, vdiv, vdiv2, vref = Net("VSET"), Net("VDIV"), Net("VDIV2"), Net("VREF_OVP")
need_ok, osc_n, osc, boost_in = Net("NEED_OK"), Net("OSC_N"), Net("OSC"), Net("BOOST_IN")
sw, hv_cap, coil_tap, hv_sec = Net("BOOST_SW"), Net("HV_CAP"), Net("COIL_PRI"), Net("HV_SEC")
hv_sec.do_erc = False                              # one pin on the board: the HV lead is a wire to the tungsten pin

# storage capacitor first so it takes C1
CS = Part("Device", "C", ref="C1", value="47nF 630V C0G", footprint="Capacitor_SMD:C_1812_4532Metric")
CS.MPN = "TDK C4532C0G2J473J320KA"
CS[1] += hv_cap; CS[2] += coil_tap

# ---------------------------------------------------------------- connector, 3.3 V
J1 = Part("Connector_Generic", "Conn_01x06", ref="J1",
          footprint="Connector_JST:JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical", value="FROM_BASE_J5")
J1.MPN = "JST B6B-XH-A"
J1[1] += v15; J1[2] += gnd; J1[3] += trig_j; J1[4] += en_j; J1[5] += pwm_j; J1[6] += done_j
decouple(v15, "10uF", "10uF", "10uF", "100nF")       # boost reservoir: 0.71 A peaks, 1.7 uC per pulse
r = R("1.8k", "R1206"); r[1] += v15; r[2] += gnd      # MGJ2 preload 8.3 mA (10 % min load; unloaded +15 V may rise 1.25x)
for a, b in ((trig_j, trig), (en_j, chg_en), (pwm_j, chg_pwm), (done_j, chg_done)):
    r = R("100R"); r[1] += a; r[2] += b                # series: cable ringing and ESD
for n in (trig, chg_en, chg_pwm):
    r = R("100k"); r[1] += n; r[2] += gnd              # defined LOW if the lead is unplugged
U1 = Part("Regulator_Linear", "MCP1792x-3302xCB", ref="U1", footprint=FP["SOT23"]); U1.MPN = "MCP1792T-3302H/CB"
U1["VI"] += v15; U1["VO"] += v3; U1["GND"] += gnd
decouple(v15, "1uF"); decouple(v3, "4.7uF")

# ---------------------------------------------------------------- set point
# CHG_PWM (3.3 V, 20 kHz) -> two-pole RC (1 ms + 1 ms) -> DC gain 46.4/(10+10+10+46.4) = 0.607 -> VSET 0..2.00 V
n1, n2 = Net("PWM_F1"), Net("PWM_F2")
r = R("10k"); chg_pwm & r & n1; c = C("100nF"); c[1] += n1; c[2] += gnd
r = R("10k"); n1 & r & n2;      c = C("100nF"); c[1] += n2; c[2] += gnd
r = R("10k"); n2 & r & vset;    r = R("46.4k"); r[1] += vset; r[2] += gnd

# ---------------------------------------------------------------- dividers (each also bleeds the 47 nF)
def divider(top, out, tag):
    d1 = Net(tag + "_D1")
    for a, b in ((top, d1), (d1, out)):
        r = R("10M", "R1206"); r[1] += a; r[2] += b     # 2 x 10 M: 170 V each at 340 V (RC1206 200 V working)
    r = R("121k"); r[1] += out; r[2] += gnd             # 1 / 166.3
    c = C("220pF"); c[1] += out; c[2] += gnd            # 27 us: under one 50 us charger cycle
divider(hv_cap, vdiv, "DIVA")
divider(hv_cap, vdiv2, "DIVB")
r = R("10k"); r[1] += v3; r[2] += vref; r = R("16.2k"); r[1] += vref; r[2] += gnd   # 2.040 V = 339 V
c = C("100nF"); c[1] += vref; c[2] += gnd

U2 = Part("Comparator", "LMV393", ref="U2", footprint="Package_SO:VSSOP-8_3.0x3.0mm_P0.65mm"); U2.MPN = "TI LMV393IDGKR"
U2[3] += vref; U2[2] += vdiv2; U2[1] += need_ok       # A: OVP, pulls NEED_OK low when VDIV2 > VREF
U2[5] += vset; U2[6] += vdiv;  U2[7] += need_ok       # B: NEED, releases while VSET > VDIV
U2[8] += v3; U2[4] += gnd
r = R("10k"); r[1] += need_ok; r[2] += v3
decouple(v3, "100nF")

# ---------------------------------------------------------------- oscillator and gating
U4 = Part("Timer", "TLC555xD", ref="U4", footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"); U4.MPN = "TI TLC555CDR"   # C grade: 2 V min
tim, dis, cv = Net("TIM_C"), Net("TIM_DIS"), Net("TIM_CV")
U4[8] += v3; U4[4] += v3; U4[1] += gnd; U4[3] += osc_n
U4[2] += tim; U4[6] += tim; U4[7] += dis; U4[5] += cv
r = R("59k"); r[1] += v3; r[2] += dis                 # Ra: high 0.693*(Ra+Rb)*C = 45.6 us
r = R("6.81k"); r[1] += dis; r[2] += tim              # Rb: low 0.693*Rb*C = 4.72 us  (= Q2 on-time)
c = C("1nF"); c[1] += tim; c[2] += gnd
c = C("10nF"); c[1] += cv; c[2] += gnd
decouple(v3, "100nF")

U5 = Part("74xGxx", "74LVC2G14", ref="U5", footprint=FP["SOT23_6"]); U5.MPN = "TI SN74LVC2G14DBVR"
U5[1] += osc_n; U5[6] += osc                          # 1A -> 1Y: ON pulse
U5[3] += need_ok; U5[4] += chg_done                   # 2A -> 2Y: CHG_DONE
U5[5] += v3; U5[2] += gnd
decouple(v3, "100nF")

U3 = Part("74xGxx", "74LVC1G11", ref="U3", footprint=FP["SOT23_6"]); U3.MPN = "TI SN74LVC1G11DBVR"
U3[1] += osc; U3[3] += need_ok; U3[6] += chg_en; U3[4] += boost_in
U3[5] += v3; U3[2] += gnd
decouple(v3, "100nF")

def gate_driver(ref, inp, inn, gate_net):
    u = custom("UCC27517A", "U", [(1, "VDD"), (2, "GND"), (3, "IN+"), (4, "IN-"), (5, "OUT")], FP["SOT23_5"],
               "TI UCC27517ADBVR")
    u.ref = ref
    u["VDD"] += v15; u["GND"] += gnd; u["IN+"] += inp; u["IN-"] += inn
    decouple(v15, "1uF", "100nF")
    drv = Net(gate_net + "_DRV")
    u["OUT"] += drv
    r = R("4.7R"); drv & r & gate_net_obj[gate_net]
    r = R("10k"); r[1] += gate_net_obj[gate_net]; r[2] += gnd
    return u

gate_net_obj = {"BOOST_GATE": Net("BOOST_GATE"), "DUMP_GATE": Net("DUMP_GATE")}
U6 = gate_driver("U6", boost_in, trig, "BOOST_GATE")    # OUT = BOOST_IN AND NOT TRIG
U7 = gate_driver("U7", trig, gnd, "DUMP_GATE")          # OUT = TRIG

# ---------------------------------------------------------------- boost power stage
L1 = Part("Device", "L", ref="L1", value="100uH", footprint="Inductor_SMD:L_Bourns-SRN8040_8x8.15mm")
L1.MPN = "Bourns SRN8040-101M (100 uH +-20 %, Isat 1.0 A, 0.40 ohm, 8x8x4)"
L1[1] += v15; L1[2] += sw
Q2 = Part("Device", "Q_NMOS_GDS", ref="Q2", value="STD10N60M2", footprint=FP["DPAK"]); Q2.MPN = "ST STD10N60M2"
Q2["G"] += gate_net_obj["BOOST_GATE"]; Q2["D"] += sw; Q2["S"] += gnd
D1 = Part("Device", "D", ref="D1", value="US1M", footprint=FP["SMA"]); D1.MPN = "Diodes US1M-13-F (1000 V, 1 A, 75 ns)"
D1["A"] += sw; D1["K"] += hv_cap

# ---------------------------------------------------------------- storage, dump, coil
Q1 = Part("Device", "Q_NMOS_GDS", ref="Q1", value="STD10N60M2", footprint=FP["DPAK"]); Q1.MPN = "ST STD10N60M2"
Q1["G"] += gate_net_obj["DUMP_GATE"]; Q1["D"] += hv_cap; Q1["S"] += gnd
T1 = custom("ZS1052", "T", [(1, "COM"), (2, "HV"), (3, "PRI")], "SparkGap:ZS1052_AC_HVPAD",
            "Excelitas ZS1052 AC(H)", value="ZS1052_AC(H)")
T1.ref = "T1"
T1["COM"] += gnd; T1["PRI"] += coil_tap; T1["HV"] += hv_sec
# pin 2's pad is enlarged (2.6 mm): the 20 kV silicone lead to the tungsten pin is soldered there with the coil lead

# ---------------------------------------------------------------- mechanical (footprints in SparkGap.pretty)
SEAT = Part("Connector", "TestPoint", ref="X1", value="SEAT", footprint="SparkGap:SEAT_12mm_soldered")
SEAT.MPN = "brass seat (parts sheet), soldered"; SEAT[1] += gnd
LUG = Part("Connector", "TestPoint", ref="X2", value="LUG_IN_M5", footprint="SparkGap:LUG_M5")
LUG.MPN = "M5 ring lug, BANK+ (drive board IN)"; LUG[1] += gnd
for i in range(2):
    h = Part("Mechanical", "MountingHole", ref=f"P{i+1}", value="GAS_PORT", footprint="SparkGap:PORT_3mm_NPTH"); h.MPN = "-"
for i in range(6):
    h = Part("Mechanical", "MountingHole", ref=f"H{i+1}", value="M3_CLAMP", footprint="SparkGap:BOLT_M3_KEEPOUT"); h.MPN = "-"
for net, name in ((osc, "TP1"), (sw, "TP2"), (vdiv, "TP3"), (gnd, "TP4"), (trig, "TP5")):
    tp = Part("Connector", "TestPoint", ref=name, value=net.name, footprint="TestPoint:TestPoint_Pad_D1.0mm")
    tp.MPN = "-"; tp[1] += net

def renumber():
    """Close gaps in R and C numbering (creation order), keeping C1 = storage capacitor."""
    for prefix, start in (("R", 1), ("C", 2)):
        k = start
        for p in default_circuit.parts:
            if p.ref.rstrip("0123456789") == prefix and not (prefix == "C" and p is CS):
                p.ref = f"TMP_{prefix}{k}"; k += 1
        for p in default_circuit.parts:
            if p.ref.startswith("TMP_"):
                p.ref = p.ref[4:]

if __name__ == "__main__":
    renumber()
    ERC()
    generate_netlist(file_="trigger_board.net")
    parts = []
    for p in default_circuit.parts:
        pins = {}
        for pin in p.pins:
            if pin.net is not None and pin.net.name and not pin.net.name.startswith("NC"):
                pins[str(pin.num)] = pin.net.name
        parts.append(dict(ref=p.ref, value=str(p.value), footprint=p.footprint, mpn=getattr(p, "MPN", ""), pins=pins))
    json.dump(parts, open("trigger_board_parts.json", "w"), indent=1)
    groups = {}
    for p in parts:
        if p["ref"].startswith(("H", "TP", "P")) or p["ref"] in ("X1",):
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
    hdr = ["Refs", "Qty", "Value", "Footprint", "MPN / description", "Datasheet"]
    with open("trigger_board_BOM.csv", "w", newline="") as f:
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
            if row[5].startswith("http"):
                u.hyperlink = row[5]; u.style = "Hyperlink"
        for col, wdt in zip("ABCDEF", (22, 5, 18, 44, 52, 60)):
            ws.column_dimensions[col].width = wdt
        wb.save("trigger_board_BOM.xlsx")
    except ImportError:
        pass
    print(len(parts), "parts;", len(groups), "BOM lines;", sum(1 for r in rows if r[5] == "MISSING"), "missing datasheets")
    for r in rows:
        if r[5] == "MISSING":
            print("  MISSING:", r[4])
