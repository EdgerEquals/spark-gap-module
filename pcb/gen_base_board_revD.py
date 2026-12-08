"""Spark Gap Module, build 1: BASE PCB RevD. SKiDL source (KiCad 7 libraries).

    python3 gen_base_board_revD.py   ->  base_board_revD.net, base_board_revD_BOM.csv, base_board_revD_parts.json, ERC

RevD (Claude, 2026-12-08; Adopted): RevC with the arc-light receiver replaced. Broadcom's HFBR-2526ETZ (U15) is obsolete
(PCBWay could not source it, 2026-12-04). Danny 2026-12-08 12:47 "Yes. Go ahead with the IF-D91B and the OPA356 on
3.3 V, and put the positive input at about 0.5 V." and 12:51 "Yes — connect it directly.":
  * D7 Industrial Fiber Optics IF-D91B: PIN photodiode in a connector-less 1 mm POF housing (bare fibre, locking nut).
  * U17 TI OPA356 transimpedance amplifier on +3V3_FIBRE (3.3 V through 4.7 R, filtered). + input at LIGHT_REF, 0.50 V
    (one chain 51k / 3.9k / 10k from +3V3_FIBRE, 100 nF). Output LIGHT_OUT rests at about 0.5 V and rises with light, to about 3.2 V at most, so it
    cannot drive the 3.3 V comparator or ADC past their rails.
  * Gain resistor 10k and feedback capacitor 1.5 pF C0G: a starting point (estimate), changed after the first sparks.
  * DC coupled: U14B reads LIGHT_OUT directly against LIGHT_TH 0.70 V, from the same chain, so the threshold
    tracks the rest level.
    The 10 nF coupling capacitor and the 0.10 V rest network are gone (they would pull U14's input about 1.2 V
    below ground at the end of a large flash).
  * Peak detector fed from LIGHT_OUT through 1k (BAT54 into 10 nF, 1M decay): for flashes shorter than about 10 us it
    reads the light energy of the spark rather than its peak (Derived).
  * U15 and U16 (MCP1792-5.0, the 5 V rail that fed only U15) are removed, with their capacitors.
RevC notes follow.

RevC (Claude, 2026-11-29; Recommended), after Danny 2026-11-29 19:41 "I'd prefer it to self manage so I can use it stand
alone or integrated", 20:24 "I want he best outcome", 20:46 "Fibre if it's a better solution?", 20:48 "Y" / "And the
other changes", and his choice "Both, plus USB-C" for standalone triggering:
  * U2 STM32G031K8 -> STM32G071KB (same LQFP-32 pinout, Supported: embassy-rs stm32-data, MIT/Apache-2.0, used as
    reference data only): four USARTs (the G031 runs out at two plus an LPUART that shares PA2/PA3).
  * Internal trigger: TIM1_CH4 (PA11) ORed with the TRIGGER input ahead of the one-shot (U9 74LVC1G32). PA6 (TIM3_CH1)
    now counts the one-shot output, so it counts every trigger sent, outside or internal.
  * Trigger-board link: a second 5 kVrms isolator, Si8642BD (2 forward, 2 back), beside U8, carries USART3
    (PB8 TX -> CMD, PB9 RX <- DATA) to the trigger board's own microcontroller. J5 becomes an 8-way JST PH
    (2026-11-30, Danny 14:48 "Y": the same housing as the trigger board's J1 at both ends of the lead; it was XH).
  * Arc current: J8 (XH-2) for a current transformer on the M5 OUT cable, 10 R burden, clamp, comparator U14A ->
    TIM2_CH1 (PA15).
  * Arc light: U15 Broadcom HFBR-2526ETZ plastic-fibre receiver (PIN + transimpedance, 5 V from U16), AC coupled into
    comparator U14B -> TIM2_CH3 (PC6), and a peak detector -> ADC IN10 (PB2).
  * USB-C (J9, vertical, plug from above): FT230XS USB-serial, its own ground, isolated from the module by U13
    Si8642BB (2.5 kVrms) on USART1 (PA9/PA10); PA12 reads USB_PRESENT.
RevB notes follow.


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
    # Yageo codes: 1k -> 1K, 100R stays 100R, 3.9k -> 3K9, 4.7R -> 4R7 (RevD; RevC wrote 6.8K, which PCBWay corrected)
    code = val.replace("k", "K") if "k" in val else val
    if "." in code:
        unit = code[-1]; code = code[:-1].replace(".", unit)
    p = Part("Device", "R", value=val, footprint=FP["R"]); p.MPN = mpn or f"Yageo RC0603FR-07{code}L"; return p

CAP_MPN = {("100nF", "0603"): "Samsung CL10B104KB8NNNC", ("1uF", "0805"): "Samsung CL21B105KAFNNNE",
           ("4.7uF", "0805"): "Samsung CL21B475KAFNNNE", ("4.7uF", "1206"): "Samsung CL31B475KAHNNNE",
           ("10uF", "1206"): "Samsung CL31B106KAHNNNE", ("470pF", "0603"): "Samsung CL10C471JB8NNNC",
           ("10nF", "0603"): "Samsung CL10B103KB8NNNC", ("1.5pF", "0603"): "Samsung CL10C1R5BB8NNNC", ("1uF", "0603"): "Samsung CL10A105KB8NNNC"}

def C(val, fp="C", mpn=""):
    size = {"C": "0603", "C0805": "0805", "C1206": "1206"}[fp]
    p = Part("Device", "C", value=val, footprint=FP[fp]); p.MPN = CAP_MPN[(val, size)]; return p

def custom(name, ref, pins, fp, mpn, value=None):
    """A part defined here (no stock KiCad symbol). pins: list of (num, name)."""
    p = Part(tool=SKIDL, name=name, ref_prefix=ref, footprint=fp,
             pins=[Pin(num=str(n), name=nm, func=Pin.types.PASSIVE) for n, nm in pins])
    p.value = value or name; p.MPN = mpn
    return p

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

cmd_iso, data_iso = Net("CMD_ISO"), Net("DATA_ISO")
J5 = Part("Connector_Generic", "Conn_01x08", ref="J5",
          footprint="Connector_JST:JST_PH_B8B-PH-K_1x08_P2.00mm_Vertical", value="TRIG_BOARD_ISO")
J5.MPN = "JST B8B-PH-K-S"
J5[1] += iso15; J5[2] += iso_gnd; J5[3] += t_iso; J5[4] += en_iso; J5[5] += pwm_iso; J5[6] += done_iso
J5[7] += cmd_iso; J5[8] += data_iso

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
U2 = Part("MCU_ST_STM32G0", "STM32G071KBTx", ref="U2"); U2.MPN = "STM32G071KBT6"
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
U2["PA6"] += trig_pulse        # TIM3_CH1 capture: counts every trigger sent (outside or internal); TRGO resets TIM2
U2["PA7"] += chg_pwm           # TIM3_CH2 / TIM14_CH1: charger set-point PWM
U2["PA8"] += trig_en           # one-shot CLR (pulled low: disabled at reset)
U2["PB0"] += chg_done
U2["PB1"] += chg_en
U2["PB3"] += ready_drv
for i, pin in enumerate(("PB4", "PB5", "PB6", "PB7")):
    U2[pin] += m_in[i]
U2["PC14"] += led_stat
# Spare header (not fitted): two ADC inputs kept free for later sensors (Danny's sound test); USART1 now goes to USB.
spare = {n: Net(f"SPARE_{n}") for n in ("PA4", "PA5", "PA9", "PA10")}
U2["PA4"] += spare["PA4"]; U2["PA5"] += spare["PA5"]
U2[19] += spare["PA9"]; U2[21] += spare["PA10"]   # PA9 / PA10 on LQFP-32 pins 19 / 21 (USART1)
J7 = Part("Connector_Generic", "Conn_01x04", ref="J7",
          footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", value="SPARE_ADC")
J7.MPN = "Wurth 61300411121 (not fitted)"
J7[1] += v3; J7[2] += spare["PA4"]; J7[3] += spare["PA5"]; J7[4] += gnd
# USART1 (PA9 TX / PA10 RX): to the USB isolator U13, with the two test pads kept for a probe
for net, name in ((spare["PA9"], "TP7"), (spare["PA10"], "TP8")):
    tp = Part("Connector", "TestPoint", ref=name, value=net.name, footprint="TestPoint:TestPoint_Pad_D1.0mm")
    tp.MPN = "-"; tp[1] += net
# RevC pins (AF numbers from the G071 alternate-function data, Supported)
trig_int, link_tx, link_rx = Net("TRIG_INT"), Net("LINK_TX"), Net("LINK_RX")
arc_ct, arc_light, light_pk, usb_present = Net("ARC_CT"), Net("ARC_LIGHT"), Net("LIGHT_PK"), Net("USB_PRESENT")
U2[22] += trig_int      # PA11  TIM1_CH4 (AF2): internal trigger
U2[32] += link_tx       # PB8   USART3_TX (AF4): to the trigger board's MCU
U2[1] += link_rx        # PB9   USART3_RX (AF4): from the trigger board's MCU
U2[26] += arc_ct        # PA15  TIM2_CH1 (AF2): arc-current comparator
U2[20] += arc_light     # PC6   TIM2_CH3 (AF2): arc-light comparator
U2[17] += light_pk      # PB2   ADC1_IN10: arc-light peak
U2[23] += usb_present   # PA12  GPIO: high while a USB host powers the far side of U13
U2[3] += NC             # PC15 unused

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
trig_or = Net("TRIG_OR")
U5[2] += trig_or       # B: outside TRIGGER or internal TRIG_INT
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
# ---------------------------------------------------------------- RevC: internal trigger ORed ahead of the one-shot
U9 = Part("74xGxx", "74LVC1G32", ref="U9", footprint=FP["SOT23_5"]); U9.MPN = "SN74LVC1G32DBVR"
U9[1] += trig_buf; U9[2] += trig_int; U9[3] += gnd; U9[4] += trig_or; U9[5] += v3
c = C("100nF"); c[1] += v3; c[2] += gnd
r = R("100k"); r[1] += trig_int; r[2] += gnd     # no internal triggers while the MCU is in reset
# ---------------------------------------------------------------- RevC: link to the trigger board's microcontroller
U10 = Part("Isolator", "Si8642BD-B-IS", ref="U10"); U10.MPN = "Skyworks Si8642BD-B-IS (5 kVrms, 2 forward / 2 back, outputs default LOW)"
U10["VDD1"] += v3; U10["GND1"] += gnd; U10["VDD2"] += iso3; U10["GND2"] += iso_gnd
U10["EN1"] += v3; U10["EN2"] += iso3
U10["A1"] += link_tx; U10["B1"] += cmd_iso
U10["A2"] += gnd;     U10["B2"] += NC                  # spare forward
U10["B3"] += data_iso; U10["A3"] += link_rx
U10["B4"] += iso_gnd; U10["A4"] += NC                  # spare back
for vv, gg in ((v3, gnd), (iso3, iso_gnd)):
    c = C("100nF"); c[1] += vv; c[2] += gg
r = R("100k"); r[1] += data_iso; r[2] += iso3         # DATA idles high if the trigger board is absent
r = R("10k"); r[1] += link_rx; r[2] += v3             # and on this side
# ---------------------------------------------------------------- RevC: arc current (current transformer on the M5 OUT cable)
ct_a, ct_sig, ct_th = Net("CT_A"), Net("CT_SIG"), Net("CT_TH")
J8 = Part("Connector_Generic", "Conn_01x02", ref="J8", footprint="Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
          value="ARC_CT"); J8.MPN = "JST B2B-XH-A"
J8[1] += ct_a; J8[2] += gnd
r = Part("Device", "R", value="10R", footprint="Resistor_SMD:R_1206_3216Metric"); r.MPN = "Yageo RC1206FR-0710RL"
r[1] += ct_a; r[2] += gnd                              # burden
r = R("100R"); ct_a & r & ct_sig
D5 = custom("BAV99", "D", [(1, "A"), (2, "K"), (3, "COM")], FP["SOT23"], "Nexperia BAV99,215"); D5.ref = "D5"
D5[1] += gnd; D5[2] += v3; D5[3] += ct_sig            # clamp CT_SIG to the rails (pin 3 = common)
r1, r2 = R("100k"), R("6.8k"); v3 & r1 & ct_th & r2 & gnd   # threshold 0.21 V
U14 = custom("TLV3202", "U", [(1, "OUTA"), (2, "INA-"), (3, "INA+"), (4, "V-"), (5, "INB+"), (6, "INB-"), (7, "OUTB"), (8, "V+")],
             "Package_SO:VSSOP-8_3.0x3.0mm_P0.65mm", "TI TLV3202AIDGKR"); U14.ref = "U14"
U14[3] += ct_sig; U14[2] += ct_th; U14[1] += arc_ct
U14[8] += v3; U14[4] += gnd
c = C("100nF"); c[1] += v3; c[2] += gnd
# ---------------------------------------------------------------- RevD: arc light (1 mm plastic fibre from beside the glass)
v3f, l_in, l_out, l_ref, l_th, l_pkin = (Net("+3V3_FIBRE"), Net("LIGHT_IN"), Net("LIGHT_OUT"), Net("LIGHT_REF"),
                                          Net("LIGHT_TH"), Net("LIGHT_PKIN"))
r = Part("Device", "R", value="4.7R", footprint=FP["R"]); r.MPN = "Yageo RC0603FR-074R7L"; r.ref = "R24"; v3 & r & v3f
c = C("1uF"); c.ref = "C26"; c[1] += v3f; c[2] += gnd
D7 = custom("IF-D91B", "D", [(1, "A"), (2, "K")], "SparkGap:IF-D91B",
            "Industrial Fiber Optics IF-D91B (PIN photodiode, connector-less 1 mm POF housing)"); D7.ref = "D7"
D7["A"] += gnd; D7["K"] += l_in                         # photocurrent pulled out of LIGHT_IN: output rises with light
U17 = custom("OPA356", "U", [(1, "OUT"), (2, "V-"), (3, "+IN"), (4, "-IN"), (5, "V+")], FP["SOT23_5"],
             "TI OPA356AIDBVR (200 MHz GBW CMOS op amp, transimpedance)"); U17.ref = "U17"
U17["V+"] += v3f; U17["V-"] += gnd; U17["+IN"] += l_ref; U17["-IN"] += l_in; U17["OUT"] += l_out
c = C("100nF"); c.ref = "C27"; c[1] += v3f; c[2] += gnd  # at U17's V+ pin
# one chain sets both levels (RevD layout, 2026-12-08): +3V3_FIBRE - 51k - LIGHT_TH - 3.9k - LIGHT_REF - 10k - GND
# LIGHT_REF = 3.26 V x 10/64.9 = 0.50 V; LIGHT_TH = 3.26 V x 13.9/64.9 = 0.70 V, so the threshold stays 0.20 V above rest
r1 = R("51k"); r1.ref = "R25"
r3 = R("10k"); r3.ref = "R26"
r2 = R("3.9k"); r2.ref = "R28"
v3f & r1 & l_th & r2 & l_ref & r3 & gnd
c = C("100nF"); c.ref = "C28"; c[1] += l_ref; c[2] += gnd             # holds the reference still
rf = R("10k"); rf.ref = "R27"; rf[1] += l_in; rf[2] += l_out           # gain: 10 mV per uA (starting value, estimate)
cf = C("1.5pF"); cf.ref = "C29"; cf[1] += l_in; cf[2] += l_out         # sized for the diode's 11 pF plus amplifier and board
U14[5] += l_out; U14[6] += l_th; U14[7] += arc_light
r = Part("Device", "R", value="1k", footprint=FP["R"], ref="R36"); r.MPN = "Yageo RC0603FR-071KL"
l_out & r & l_pkin                                     # keeps the peak detector off the timing edge (R36: new ref, so RevC refs hold)
D6 = custom("BAT54", "D", [(1, "A"), (2, "NC"), (3, "K")], FP["SOT23"], "Nexperia BAT54,215"); D6.ref = "D6"
D6["A"] += l_pkin; D6["K"] += light_pk; D6["NC"] += NC                 # peak detector
c = C("10nF"); c.ref = "C30"; c[1] += light_pk; c[2] += gnd
r = R("1M"); r.ref = "R30"; r[1] += light_pk; r[2] += gnd             # 10 ms decay
# ---------------------------------------------------------------- RevC: USB-C, isolated from the module
usb_gnd, vbus, usb_3v3 = Net("USB_GND"), Net("VBUS"), Net("USB_3V3")
for n in (usb_gnd, vbus):
    n.drive = POWER
dp_c, dm_c, dp, dm, cc1, cc2 = Net("USB_DP_C"), Net("USB_DM_C"), Net("USB_DP"), Net("USB_DM"), Net("CC1"), Net("CC2")
ft_txd, ft_rxd = Net("FT_TXD"), Net("FT_RXD")
mcu_usb_tx, mcu_usb_rx = spare["PA9"], spare["PA10"]
J9 = Part("Connector", "USB_C_Receptacle", ref="J9", footprint="Connector_USB:USB_C_Receptacle_GCT_USB4115-03-C")
J9.MPN = "GCT USB4115-03-C (vertical)"
for p in ("A1", "A12", "B1", "B12"):
    J9[p] += usb_gnd
for p in ("A4", "A9", "B4", "B9"):
    J9[p] += vbus
J9["A6"] += dp_c; J9["B6"] += dp_c; J9["A7"] += dm_c; J9["B7"] += dm_c
J9["A5"] += cc1; J9["B5"] += cc2
J9["S1"] += usb_gnd
for p in ("A2", "A3", "A8", "A10", "A11", "B2", "B3", "B8", "B10", "B11"):
    J9[p] += NC
for cc, rr in ((cc1, "R31"), (cc2, "R32")):
    r = R("5.1k"); r.ref = rr; r[1] += cc; r[2] += usb_gnd   # UFP: Rd on both CC pins
U12 = Part("Power_Protection", "USBLC6-2SC6", ref="U12", footprint="Package_TO_SOT_SMD:SOT-23-6"); U12.MPN = "ST USBLC6-2SC6"
U12["I/O1"] += dp_c; U12["I/O2"] += dm_c; U12["VBUS"] += vbus; U12["GND"] += usb_gnd
r = R("27R"); r.ref = "R33"; dp_c & r & dp
r = R("27R"); r.ref = "R34"; dm_c & r & dm
U11 = Part("Interface_USB", "FT230XS", ref="U11", footprint="Package_SO:SSOP-16_3.9x4.9mm_P0.635mm"); U11.MPN = "FTDI FT230XS-R"
U11["USBDP"] += dp; U11["USBDM"] += dm; U11["VCC"] += vbus; U11["GND"] += usb_gnd
U11["3V3OUT"] += usb_3v3; U11["VCCIO"] += usb_3v3
U11["TXD"] += ft_txd; U11["RXD"] += ft_rxd
for p in U11.pins:
    if p.net is None:
        p += NC
for v, n, cr in (("4.7uF", vbus, "C31"), ("100nF", vbus, "C32"), ("100nF", usb_3v3, "C33")):
    c = C(v, "C0805" if v == "4.7uF" else "C"); c.ref = cr; c[1] += n; c[2] += usb_gnd
U13 = Part("Isolator", "Si8642BB-B-IS1", ref="U13"); U13.MPN = "Skyworks Si8642BB-B-IS1 (2.5 kVrms, 2 forward / 2 back)"
U13["VDD1"] += usb_3v3; U13["GND1"] += usb_gnd; U13["VDD2"] += v3; U13["GND2"] += gnd
U13["EN1"] += usb_3v3; U13["EN2"] += v3
U13["A1"] += ft_txd; U13["B1"] += mcu_usb_rx
U13["A2"] += usb_3v3; U13["B2"] += usb_present          # high while USB powers the far side
U13["B3"] += mcu_usb_tx; U13["A3"] += ft_rxd
U13["B4"] += gnd; U13["A4"] += NC
for vv, gg, cr in ((usb_3v3, usb_gnd, "C34"), (v3, gnd, "C35")):
    c = C("100nF"); c.ref = cr; c[1] += vv; c[2] += gg
r = R("100k"); r.ref = "R35"; r[1] += usb_present; r[2] += gnd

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
    generate_netlist(file_="base_board_revD.net")
    parts = []
    for p in default_circuit.parts:
        pins = {}
        for pin in p.pins:
            if pin.net is not None and pin.net.name and not pin.net.name.startswith("NC"):
                pins[str(pin.num)] = pin.net.name
        parts.append(dict(ref=p.ref, value=str(p.value), footprint=p.footprint, mpn=getattr(p, "MPN", ""),
                          lib=libname(p), pins=pins))
    json.dump(parts, open("base_board_revD_parts.json", "w"), indent=1)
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
    with open("base_board_revD_BOM.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Refs", "Qty", "Value", "Footprint", "MPN / description", "Datasheet"])
        for (v, fp, mpn), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
            w.writerow([" ".join(sorted(refs, key=lambda r: (r.rstrip('0123456789'), int(''.join(c for c in r if c.isdigit()) or 0)))),
                        len(refs), v, fp, mpn, sheet(mpn)])
    print(len(parts), "parts;", len(groups), "BOM lines")
