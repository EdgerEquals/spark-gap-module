"""Spark Gap Module, build 1: BASE PCB RevB. SKiDL source (KiCad 7 libraries).

    python3 gen_base_board_revB.py   ->  base_board_revB.net, base_board_revB_BOM.csv, base_board_revB_parts.json, ERC

Status: Recommended (Claude, 2026-11-10). RevB = RevA with the bigger isolated supply for trigger board RevB
(Danny 2026-11-09 18:25 "Redesign": five ZS1052 coils taking turns, bigger isolated supply on the base board):
  * U6 Murata MGJ2D121505SC (+15 V 80 mA, 1.2 W) -> MGJ6D121505SC (+15 V 300 mA, 4.5 W; 5.7 kVDC test,
    3 kVDC continuous barrier). Trigger board RevB draws 2.9 W average at 1 kHz and at most 4.1 W while charging
    continuously at the worst-case corner (arch_revB.py). MGJ6 minimum load is 10 %; below it the +15 V output is
    clamped at 17 V (data sheet), which every part on the trigger board tolerates, so no preload.
  * F1 0.75 A -> 1.10 A hold (Bel 0ZCJ0110AF2C): 12 V draw at most about 0.55 A (MGJ6 at 4.1 W out, 78 % minimum
    efficiency, plus motor and logic).
Earlier (RevA) fixes from note_build1-spec-review_2026-11-09.md.
What it does:
  * 12 V in on a Micro-Fit 3.0 2x2 (pins 1-2 = 12 V, 3-4 = 0 V), matching drive-board J19.
  * Signals on a keyed 2x4 IDC, matching drive-board J7:
      3 GND, 4 TRIGGER (3.3 V pulse in), 5 READY (open drain, LOW = ready), 6 host TX -> module RX,
      7 module TX -> host RX, 1/2/8 not connected.
  * STM32G031K8 (no radio): UART, READY, step count, trigger count, charger enable / set-point.
  * ULN2003A drives the 12 V 28BYJ-48 (5-pin JST XH, red = common to 12 V).
  * TRIGGER path is hardware only (Schmitt buffer -> 74LVC1G123 one-shot -> digital isolator), so the
    MCU is not in the timing path. The MCU can disable it (one-shot CLR) and counts every trigger.
  * Isolation barrier to the top-plate trigger board (which floats at the seat potential):
      Murata MGJ6D121505SC (5.7 kVDC, +15 V 300 mA) and Si8641BD (5 kVrms, 3 forward + 1 reverse,
      outputs default LOW). The 6-pin lead J5 carries ISO_15V, ISO_GND, TRIG, CHG_EN, CHG_PWM, CHG_DONE.
"""
import json, csv, os
from skidl import *
import skidl

set_default_tool(KICAD7)
skidl.lib_search_paths[KICAD7].append("/usr/share/kicad/symbols")

FP = {
    "R": "Resistor_SMD:R_0603_1608Metric",
    "C": "Capacitor_SMD:C_0603_1608Metric",
    "C0805": "Capacitor_SMD:C_0805_2012Metric",
    "C1206": "Capacitor_SMD:C_1206_3216Metric",
    "LED": "LED_SMD:LED_0603_1608Metric",
    "SMA": "Diode_SMD:D_SMA",
    "SOT23": "Package_TO_SOT_SMD:SOT-23",
    "SOT23_5": "Package_TO_SOT_SMD:SOT-23-5",
}

def R(val, mpn=""):
    code = val.replace("k", "K") if "k" in val else val          # 1k -> 1K, 100R stays 100R
    p = Part("Device", "R", value=val, footprint=FP["R"]); p.MPN = mpn or f"Yageo RC0603FR-07{code}L"; return p

CAP_MPN = {("100nF", "0603"): "Samsung CL10B104KB8NNNC", ("1uF", "0805"): "Samsung CL21B105KAFNNNE",
           ("4.7uF", "0805"): "Samsung CL21B475KAFNNNE", ("4.7uF", "1206"): "Samsung CL31B475KAHNNNE",
           ("10uF", "1206"): "Samsung CL31B106KAHNNNE", ("470pF", "0603"): "Samsung CL10C471JB8NNNC"}

def C(val, fp="C", mpn=""):
    size = {"C": "0603", "C0805": "0805", "C1206": "1206"}[fp]
    p = Part("Device", "C", value=val, footprint=FP[fp]); p.MPN = CAP_MPN[(val, size)]; return p

# ---------------------------------------------------------------- nets
gnd, v12_in, v12, v3 = Net("GND"), Net("+12V_IN"), Net("+12V"), Net("+3V3")
iso_gnd, iso15, iso3 = Net("ISO_GND"), Net("ISO_15V"), Net("ISO_3V3")
iso_neg5 = Net("ISO_NEG5")
iso15.drive = POWER                                   # driven by U6 (custom part, passive pins)
for n in (gnd, iso_gnd, v12):
    n.drive = POWER

trig_in, trig_in_r, trig_buf = Net("TRIGGER_IN"), Net("TRIGGER_R"), Net("TRIG_BUF")
trig_en, trig_pulse = Net("TRIG_EN"), Net("TRIG_PULSE")
chg_en, chg_pwm, chg_done = Net("CHG_EN"), Net("CHG_PWM"), Net("CHG_DONE")
t_iso, en_iso, pwm_iso, done_iso = Net("TRIG_ISO"), Net("CHG_EN_ISO"), Net("CHG_PWM_ISO"), Net("CHG_DONE_ISO")
ready_n, ready_drv = Net("READY_N"), Net("READY_DRV")
host_tx, host_rx = Net("HOST_TX"), Net("HOST_RX")          # named from the drive board's side
mcu_rx, mcu_tx = Net("MCU_RX"), Net("MCU_TX")
vin_sense, sense_in, sense_raw = Net("VIN_SENSE"), Net("SENSE_IN"), Net("SENSE_RAW")
nrst, swdio, swclk = Net("NRST"), Net("SWDIO"), Net("SWCLK")
led_stat = Net("LED_STAT")
m_in = [Net(f"MOT_IN{i}") for i in range(1, 5)]
m_out = [Net(f"MOT_{c}") for c in ("A_BLU", "B_PNK", "C_YEL", "D_ORG")]

# ---------------------------------------------------------------- connectors
J1 = Part("Connector_Generic", "Conn_02x02_Top_Bottom", ref="J1",
          footprint="Connector_Molex:Molex_Micro-Fit_3.0_43045-0412_2x02_P3.00mm_Vertical", value="12V_IN")
J1.MPN = "Molex 43045-0412"
J1[1] += v12_in; J1[2] += v12_in; J1[3] += gnd; J1[4] += gnd

J2 = Part("Connector_Generic", "Conn_02x04_Odd_Even", ref="J2",
          footprint="Connector_IDC:IDC-Header_2x04_P2.54mm_Vertical", value="HOST_2x4")
J2.MPN = "Amphenol T821108A1S100CEU"
J2[3] += gnd; J2[4] += trig_in; J2[5] += ready_n; J2[6] += host_tx; J2[7] += host_rx
for p in (1, 2, 8):
    J2[p] += NC

J3 = Part("Connector_Generic", "Conn_01x05", ref="J3",
          footprint="Connector_JST:JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical", value="MOTOR_28BYJ48")
J3.MPN = "JST B5B-XH-A"
J3[1] += m_out[0]; J3[2] += m_out[1]; J3[3] += m_out[2]; J3[4] += m_out[3]; J3[5] += v12

J4 = Part("Connector_Generic", "Conn_01x03", ref="J4",
          footprint="Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical", value="SENSE")
J4.MPN = "JST B3B-XH-A"
J4[1] += v3; J4[2] += sense_raw; J4[3] += gnd

J5 = Part("Connector_Generic", "Conn_01x06", ref="J5",
          footprint="Connector_JST:JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical", value="TRIG_BOARD_ISO")
J5.MPN = "JST B6B-XH-A"
J5[1] += iso15; J5[2] += iso_gnd; J5[3] += t_iso; J5[4] += en_iso; J5[5] += pwm_iso; J5[6] += done_iso

J6 = Part("Connector_Generic", "Conn_01x05", ref="J6",
          footprint="Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical", value="SWD")
J6.MPN = "Wurth 61300511121 (fit by hand)"
J6[1] += v3; J6[2] += swclk; J6[3] += gnd; J6[4] += swdio; J6[5] += nrst

# ---------------------------------------------------------------- 12 V entry
D1 = Part("Device", "D_Schottky", ref="D1", value="SS14", footprint=FP["SMA"]); D1.MPN = "Vishay SS14 (1 A, 40 V)"
D1["A"] += v12_in
F1 = Part("Device", "Polyfuse", ref="F1", value="1.10A", footprint="Fuse:Fuse_1206_3216Metric")
F1.MPN = "Bel 0ZCJ0110AF2C (1.10 A hold, 2.20 A trip, 16 V, 1206)"
D1["K"] & F1 & v12
D2 = Part("Device", "D_TVS", ref="D2", value="SMAJ15A", footprint=FP["SMA"]); D2.MPN = "Littelfuse SMAJ15A"
D2[1] += v12; D2[2] += gnd
for v in ("10uF", "10uF"):
    c = C(v, "C1206", "1206 X7R 10uF 25V"); c[1] += v12; c[2] += gnd

# 3.3 V
U1 = Part("Regulator_Linear", "MCP1792x-3302xCB", ref="U1", footprint=FP["SOT23"]); U1.MPN = "MCP1792T-3302H/CB"
U1["VI"] += v12; U1["VO"] += v3; U1["GND"] += gnd
c = C("1uF", "C0805", "0805 X7R 1uF 25V"); c[1] += v12; c[2] += gnd
c = C("4.7uF", "C0805", "0805 X7R 4.7uF 10V"); c[1] += v3; c[2] += gnd
LED1 = Part("Device", "LED", ref="D3", value="GRN", footprint=FP["LED"]); LED1.MPN = "Wurth 150060GS75000"
r = R("1k"); v3 & r & LED1["A"]; LED1["K"] += gnd

# ---------------------------------------------------------------- MCU
U2 = Part("MCU_ST_STM32G0", "STM32G031K8Tx", ref="U2"); U2.MPN = "STM32G031K8T6"
U2["VDD"] += v3; U2["VSS"] += gnd
for v in ("100nF", "4.7uF"):
    c = C(v, "C" if v == "100nF" else "C0805"); c[1] += v3; c[2] += gnd
U2["PF2"] += nrst
c = C("100nF"); c[1] += nrst; c[2] += gnd
U2["PA13"] += swdio; U2["PA14"] += swclk
U2["PA0"] += vin_sense
U2["PA1"] += sense_in
U2["PA2"] += mcu_tx            # USART2_TX
U2["PA3"] += mcu_rx            # USART2_RX
U2["PA6"] += trig_buf          # TIM3_CH1 capture: counts every trigger
U2["PA7"] += chg_pwm           # TIM3_CH2 / TIM14_CH1: charger set-point PWM
U2["PA8"] += trig_en           # one-shot CLR (pulled low: disabled at reset)
U2["PB0"] += chg_done
U2["PB1"] += chg_en
U2["PB3"] += ready_drv
for i, pin in enumerate(("PB4", "PB5", "PB6", "PB7")):
    U2[pin] += m_in[i]
U2["PC14"] += led_stat
# Spare header (not fitted): two ADC inputs for later sensors (gap voltage, arc current CT, Hall); USART1 on test pads.
spare = {n: Net(f"SPARE_{n}") for n in ("PA4", "PA5", "PA9", "PA10")}
U2["PA4"] += spare["PA4"]; U2["PA5"] += spare["PA5"]
U2[19] += spare["PA9"]; U2[21] += spare["PA10"]   # PA9 / PA10 on LQFP-32 pins 19 / 21 (USART1)
J7 = Part("Connector_Generic", "Conn_01x04", ref="J7",
          footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", value="SPARE_ADC")
J7.MPN = "Wurth 61300411121 (not fitted)"
J7[1] += v3; J7[2] += spare["PA4"]; J7[3] += spare["PA5"]; J7[4] += gnd
# USART1 (PA9 TX / PA10 RX) brought to two test pads beside the MCU for a debug console
for net, name in ((spare["PA9"], "TP7"), (spare["PA10"], "TP8")):
    tp = Part("Connector", "TestPoint", ref=name, value=net.name, footprint="TestPoint:TestPoint_Pad_D1.0mm")
    tp.MPN = "-"; tp[1] += net
for pin in (1, 3, 17, 20, 22, 23, 26, 32):     # PB9, PC15, PB2, PC6, PA11, PA12, PA15, PB8: unused
    U2[pin] += NC

# VIN sense 100k / 22k (12 V -> 2.16 V; 15 V -> 2.70 V)
r1, r2 = R("100k"), R("22k"); v12 & r1 & vin_sense & r2 & gnd
c = C("100nF"); c[1] += vin_sense; c[2] += gnd
# SENSE input: 1k series, 10k pull-down
r = R("1k"); sense_raw & r & sense_in
r = R("10k"); r[1] += sense_in; r[2] += gnd
# UART: 100R series both ways
r = R("100R"); mcu_tx & r & host_rx
r = R("100R"); host_tx & r & mcu_rx
r = R("10k"); r[1] += mcu_rx; r[2] += v3          # idle high if the host is absent
# status LED
LED2 = Part("Device", "LED", ref="D4", value="BLU", footprint=FP["LED"]); LED2.MPN = "Wurth 150060BS75000"
r = R("1k"); led_stat & r & LED2["A"]; LED2["K"] += gnd

# READY: open drain, LOW = ready. Unpowered or missing module reads HIGH (= not ready) on the host's pull-up.
Q1 = Part("Transistor_FET", "2N7002", ref="Q1", footprint=FP["SOT23"]); Q1.MPN = "onsemi 2N7002LT1G"
Q1["G"] += ready_drv; Q1["S"] += gnd; Q1["D"] += ready_n
r = R("100k"); r[1] += ready_drv; r[2] += gnd

# ---------------------------------------------------------------- stepper driver
U3 = Part("Transistor_Array", "ULN2003A", ref="U3", footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm")
U3.MPN = "ULN2003ADR"
for i in range(4):
    U3[f"I{i+1}"] += m_in[i]; U3[f"O{i+1}"] += m_out[i]
for i in (5, 6, 7):
    U3[f"I{i}"] += gnd; U3[f"O{i}"] += NC
U3["GND"] += gnd; U3["COM"] += v12
c = C("100nF"); c[1] += v12; c[2] += gnd

# ---------------------------------------------------------------- trigger path (hardware)
r = R("100R"); trig_in & r & trig_in_r
r = R("100k"); r[1] += trig_in_r; r[2] += gnd    # TRIGGER input load: about 33 uA at 3.3 V
U4 = Part("74xGxx", "74LVC1G17", ref="U4", footprint=FP["SOT23_5"]); U4.MPN = "SN74LVC1G17DBVR"
U4[1] += NC; U4[2] += trig_in_r; U4[3] += gnd; U4[4] += trig_buf; U4[5] += v3
c = C("100nF"); c[1] += v3; c[2] += gnd

U5 = Part("74xGxx", "74LVC1G123", ref="U5", footprint="Package_SO:SSOP-8_2.95x2.8mm_P0.65mm")
U5.MPN = "SN74LVC1G123DCTR"
rc_node = Net("OS_RC")
U5[1] += gnd           # ~A tied low: fire on B rising
U5[2] += trig_buf      # B
U5[3] += trig_en       # ~CLR: MCU enable (low = disabled, output forced low)
U5[4] += gnd; U5[8] += v3
U5[5] += trig_pulse    # Q: about 5 us per trigger edge (Rext 10k, Cext 470 pF; set on the scope)
U5[7] += rc_node
r = R("10k"); r[1] += v3; r[2] += rc_node
c = C("470pF"); c[1] += U5[6]; c[2] += rc_node
c = C("100nF"); c[1] += v3; c[2] += gnd
r = R("100k"); r[1] += trig_en; r[2] += gnd

# ---------------------------------------------------------------- isolation barrier
# MGJ6 SIP pins (Murata data sheet KDC_MGJ6C): 1 Dis/Sync, 2 +Vin, 3 15Vout, 4 5VB RTN, 5 5VA RTN/5VB, 6 15V RTN/5VA,
# 7 -Vin, 8 -Vin. MOSFET (+15/-5) connection: +15 V on 3, 0 V on 6, -5 V on 5, 4 not connected. Dis/Sync (1) to +Vin:
# floating also enables it, but the data sheet (p. 8) says to tie an unused Dis/Sync to +Vin for noise immunity, and
# a spark gap is a noisy neighbour (2026-11-25; Dis/Sync input high is 2-60 V).
U6 = Part(tool=SKIDL, name="MGJ6D121505SC", ref_prefix="U", footprint="SparkGap:Murata_MGJ6_SIP8",
          pins=[Pin(num=str(n), name=nm, func=Pin.types.PASSIVE) for n, nm in
                ((1, "DIS"), (2, "+VIN"), (3, "15VOUT"), (4, "5VB_RTN"), (5, "5VA_RTN_5VB"), (6, "15V_RTN_5VA"),
                 (7, "-VIN"), (8, "-VIN2"))])
U6.ref = "U6"; U6.value = "MGJ6D121505SC"
U6.MPN = "Murata MGJ6D121505SC (5.7 kVDC; +15 V 300 mA, -5 V 300 mA)"
U6["-VIN"] += gnd; U6["-VIN2"] += gnd
U6["15VOUT"] += iso15; U6["15V_RTN_5VA"] += iso_gnd; U6["5VA_RTN_5VB"] += iso_neg5
U6["5VB_RTN"] += NC
FB1 = Part("Device", "FerriteBead_Small", ref="FB1", footprint="Inductor_SMD:L_0805_2012Metric", value="600R@100MHz")
FB1.MPN = "Murata BLM21PG601SN1D"
v12_iso_in = Net("+12V_DCDC"); v12_iso_in.drive = POWER
FB1[1] += v12; FB1[2] += v12_iso_in; U6["+VIN"] += v12_iso_in     # bead on the converter input
U6["DIS"] += v12_iso_in
c = C("10uF", "C1206", "1206 X7R 10uF 25V"); c[1] += v12_iso_in; c[2] += gnd
c = C("4.7uF", "C1206", "1206 X7R 4.7uF 25V"); c[1] += iso15; c[2] += iso_gnd
c = C("1uF", "C0805", "0805 X7R 1uF 25V"); c[1] += iso_neg5; c[2] += iso_gnd   # -5 V output unused, kept quiet

U7 = Part("Regulator_Linear", "MCP1792x-3302xCB", ref="U7", footprint=FP["SOT23"]); U7.MPN = "MCP1792T-3302H/CB"
U7["VI"] += iso15; U7["VO"] += iso3; U7["GND"] += iso_gnd
c = C("1uF", "C0805", "0805 X7R 1uF 25V"); c[1] += iso15; c[2] += iso_gnd
c = C("4.7uF", "C0805", "0805 X7R 4.7uF 10V"); c[1] += iso3; c[2] += iso_gnd

U8 = Part("Isolator", "Si8641BD-B-IS", ref="U8"); U8.MPN = "Skyworks Si8641BD-B-IS (5 kVrms, outputs default LOW)"
U8["VDD1"] += v3; U8["GND1"] += gnd; U8["EN1"] += v3
U8["VDD2"] += iso3; U8["GND2"] += iso_gnd; U8["EN2"] += iso3
U8["A1"] += trig_pulse;  U8["B1"] += t_iso
U8["A2"] += chg_en;      U8["B2"] += en_iso
U8["A3"] += chg_pwm;     U8["B3"] += pwm_iso
U8["B4"] += done_iso;    U8["A4"] += chg_done
for vv, gg in ((v3, gnd), (iso3, iso_gnd)):
    for v in ("100nF", "1uF"):
        c = C(v, "C" if v == "100nF" else "C0805"); c[1] += vv; c[2] += gg
r = R("100k"); r[1] += done_iso; r[2] += iso_gnd      # CHG_DONE reads low if the trigger board is absent
r = R("100k"); r[1] += chg_en; r[2] += gnd            # charger off at reset

# ---------------------------------------------------------------- mechanical and test points
for ref, val in (("H1", "CYL_FIX"), ("H2", "CYL_FIX"), ("H3", "CYL_FIX"), ("H4", "CYL_FIX"),
                 ("H5", "MOTOR_STANDOFF"), ("H6", "MOTOR_STANDOFF")):
    h = Part("Mechanical", "MountingHole", ref=ref, value=val, footprint="MountingHole:MountingHole_3.2mm_M3")
    h.MPN = "-"
for net, name in ((trig_buf, "TP1"), (trig_pulse, "TP2"), (t_iso, "TP3"), (iso_gnd, "TP4"), (gnd, "TP5"), (v12, "TP6")):
    tp = Part("Connector", "TestPoint", ref=name, value=net.name, footprint="TestPoint:TestPoint_Pad_D1.0mm")
    tp.MPN = "-"; tp[1] += net

def libname(p):
    try:
        return f"{getattr(p.lib, 'filename', '')}:{p.name}"
    except (KeyError, AttributeError):
        return f"custom:{p.name}"

if __name__ == "__main__":
    ERC()
    generate_netlist(file_="base_board_revB.net")
    parts = []
    for p in default_circuit.parts:
        pins = {}
        for pin in p.pins:
            if pin.net is not None and pin.net.name and not pin.net.name.startswith("NC"):
                pins[str(pin.num)] = pin.net.name
        parts.append(dict(ref=p.ref, value=str(p.value), footprint=p.footprint, mpn=getattr(p, "MPN", ""),
                          lib=libname(p), pins=pins))
    json.dump(parts, open("base_board_revB_parts.json", "w"), indent=1)
    # BOM grouped by value + footprint + MPN
    groups = {}
    for p in parts:
        if p["ref"].startswith(("H", "TP")):
            continue
        k = (p["value"], p["footprint"], p["mpn"])
        groups.setdefault(k, []).append(p["ref"])
    ds = json.load(open("datasheets.json")) if os.path.exists("datasheets.json") else {}
    def sheet(mpn):
        for k, url in ds.items():
            if mpn.startswith(k) or k in mpn:
                return url
        return "MISSING"
    with open("base_board_revB_BOM.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Refs", "Qty", "Value", "Footprint", "MPN / description", "Datasheet"])
        for (v, fp, mpn), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
            w.writerow([" ".join(sorted(refs, key=lambda r: (r.rstrip('0123456789'), int(''.join(c for c in r if c.isdigit()) or 0)))),
                        len(refs), v, fp, mpn, sheet(mpn)])
    print(len(parts), "parts;", len(groups), "BOM lines")
