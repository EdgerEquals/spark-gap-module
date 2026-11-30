# Note: build 1 top-plate trigger board RevB, five coils taking turns (2026-11-10)

**Status: Recommended (Claude's design) with Derived numbers. Nothing is measured.** Filed by Claude (Drive-connected room, Spark Gap thread), 2026-11-10. Spec of record: `00_SPEC_build1_rev1_2026-11-09.md` (file revision 3, §6, §8–§10). **File revision 1 (2026-11-25):** §7 status updated after the board was placed and routed again (L1's outline fix); the previous file is in Archive as `note_build1-top-plate-trigger-board-revB_2026-11-10_rev0.md`. **File revision 3 (2026-11-27):** Danny's Chronicles maker's mark, 14 mm, on the top silkscreen (§7). File revision 2 is in Archive as `note_build1-top-plate-trigger-board-revB_2026-11-10_rev2.md`. **File revision 2 (2026-11-26):** 2 oz outer copper, after Danny's "2" (13:46 AWST): vias, coil-pin pads and U20's pads resized and three vias moved; fab capability and the MSS1278H land pattern checked (§7, §9). File revision 1 is in Archive as `note_build1-top-plate-trigger-board-revB_2026-11-10_rev1.md`. RevA's note is in Archive as `note_build1-top-plate-trigger-board_2026-11-09_rev0.md`.

## 1. Danny's decision and the requirement

> Danny, 2026-11-09 18:25 AWST: "Redesign"

That answered Claude's question: "Do you want me to redesign the trigger with five ZS1052 coils taking turns, on a bigger trigger board with a bigger isolated supply on the base board?"

The requirement came from the LENR drive-board thread (relayed by Danny at 18:22). Full trigger output, 300 V on the coil, continuously up to 1 kHz, with every trigger part inside its datasheet average-power rating.

**Why five coils (Derived).**
- One shot at 300 V on 47 nF is ½CV² = 2.115 mJ, so 1 kHz needs 2.1 W of trigger power.
- The ZS1052 is rated 0.5 W and 10 mWs (Excelitas trigger-transformer table). No coil in that table is rated 2.1 W.
- Five ZS1052s taking turns fire 200 times a second each: 0.423 W per coil, 85 % of its rating.

## 2. What changed from RevA

| | RevA | RevB |
|---|---|---|
| Plate | 64 mm | **100 mm** (bolts, seat, ports, lug and gasket zone unchanged; `frame.TOP_PLATE_OD_REVB`) |
| Layers | 2 | **4**: In1 a solid ISO_GND plane, In2 signals (In2 may pass under the bank strip, which stays solid on both outer faces) |
| Coils | 1 × ZS1052 | **5 × ZS1052**, chosen in turn by a 74HC4017 |
| Storage | 1 × 47 nF | 5 × 47 nF C0G, one per coil |
| Charger | fixed on-time boost, 0.5 W | **boundary-mode, peak-current boost**: power is set by +15 V × IPK / 2, whatever the inductor's tolerance |
| Regulation | one divider and comparator | one divider and comparator per capacitor, plus an independent over-voltage divider on channel 1 |
| Set point | full scale 333 V, stop 339 V | **full scale 311 V** (300 V at 96.5 % PWM), **stop at 320 V** |
| HV output | coil to pin | each coil through a **20 kV diode** (standing on the coil's HV pad); the five anodes join at the pin with a 1 GΩ bleed to the seat |
| Isolated supply (base board) | MGJ2D121505SC, 1.2 W at +15 V | **MGJ6D121505SC, 4.5 W at +15 V** (base board RevB) |
| J1 / J5 lead | 6 pins | unchanged |

## 3. How it works

**Channel steering.**
- TRIG goes to the 74HC4017's clock-enable input with CLK held high, so the count advances on TRIG's falling edge, after the shot (Nexperia data sheet, Table 3).
- Q0–Q4 select channels 1–5. Q5, or CHG_EN low, resets the count to Q0 through a 74LVC1G32.
- So the cycle is five long, and every time the base board enables charging it restarts at channel 1.
- Each dump driver (UCC27517A) takes IN+ = SEL_k and IN− = TRIG_N, giving OUT = SEL_k AND TRIG.
- The next channel is selected only after TRIG_N has gone high, so no channel can glitch on.

**Each channel** is RevA's single channel unchanged:
- a 47 nF C0G capacitor
- an STD10N60M2 that pulls the charged plate to the seat
- a ZS1052 (pin 1 common, 3 primary, 2 HV)

TRIG must still end between 3.42 and 5.30 µs.

**Charger.**
- One boost feeds HV_BUS. A US1M diode runs from HV_BUS to each capacitor, so the charger always fills the lowest capacitor first: the one that has just fired.
- **Boundary mode with peak-current control.** Q6 turns off when its current reaches IPK (1 Ω sense resistor, TLV3202 comparator). It turns on again when the inductor has emptied: the switch node falls below 8.2 V (the second TLV3202 section clocks a 74LVC1G74).
- The input current is then a continuous triangle from 0 to IPK. Input power is +15 V × IPK / 2, independent of the inductance and of any timing. That makes the isolated supply's load predictable from data-sheet tolerances.
- A 74LVC1G123 retriggerable one-shot (about 40 µs) restarts the cycle after idle, and at the start of each recharge, when the output is still below about 23 V.
- The boost is blocked during TRIG, as in RevA.

**Regulation.**
- Each capacitor has its own 2 × 10 MΩ + 121 kΩ divider. It is also that capacitor's bleed: 0.95 s.
- Each capacitor has its own LMV331 comparator against VSET, placed next to its divider, so only VSET and FULL run round the board. The five open-drain outputs are wired-AND into FULL, which is high only when every capacitor is at the set point.
- NEED_OK = NOT FULL (74LVC1G06, open drain). It is wired-AND with the over-voltage comparator, which watches channel 1 through a second, independent divider.
- Because the charger only ever feeds the lowest capacitor, no capacitor can rise above channel 1's level while the over-voltage stop holds channel 1 down.
- CHG_DONE = NOT NEED_OK: high when all five are charged, or on over-voltage.

## 4. Numbers (Derived; `arch_revB.py`, inputs in `parts_revB.json`)

**Shot energy and coil power.** These assume 47 nF C0G ±5 % and 200 shots/s per coil at 1 kHz.

| | Value |
|---|---|
| Shot energy at 300 V | 2.115 mJ (2.221 mJ at +5 % C) |
| Coil power at 1 kHz, 300 V | **0.423 W** (0.444 W at +5 % C); rating 0.5 W |
| Same, if regulation fails and the 320 V stop holds | 0.482 W (0.506 W at +5 % C) |
| Divider and bleed loads at 300 V | 27 mW |
| Charger output needed at 1 kHz | 2.25 W |

**Charger at its corners.** The +15 V corners are MGJ6 data: set point ±3 %, line 2 %, load regulation 10 % maximum, giving 12.75–15.75 V. IPK is from the 1 % sense resistor, a 2 % 3.3 V rail, 1 % reference resistors, a 6 mV comparator offset and 0.37 µs of filter and loop delay. L is 470 µH ±10 %.

| | Low | Nominal | High |
|---|---|---|---|
| +15 V | 12.75 V | 15.0 V | 15.75 V |
| IPK | 0.428 A | 0.467 A | 0.495 A |
| Frequency at 300 V | 66 kHz | 63 kHz | 57 kHz |
| Input power while running | 2.66 W | 3.42 W | **3.81 W** |

**At 1 kHz:**
- Recharging one capacitor from 0 to 300 V takes **0.98 ms at the low corner** (0.76 ms nominal), inside the 1 ms between shots.
- This uses a 15 % loss allowance. That is a design allowance, not an estimate; measure it on the bench.
- The computed conduction losses at the high corner are about 0.2 W.

**+15 V load (MGJ6D121505SC, rated 4.5 W on +15 V):**
- **2.94 W average at 1 kHz.**
- **4.11 W** with the charger running continuously at the high corner, including a 0.3 W allowance for logic and gate drive (91 %).

**Part ratings at 1 kHz, 300 V (worst corner):**

| Part | Load | Rating (data sheet) |
|---|---|---|
| ZS1052 ×5 | 0.42–0.44 W | 0.5 W, 10 mWs, 300 V |
| MGJ6D121505SC | 2.9 W average; 4.1 W continuous charging | 4.5 W (+15 V, 300 mA) |
| MSS1278H-474KED | 0.29 A rms, 0.49 A peak, 307 V across it | 0.80 A rms (20 °C rise), Isat 1.1 A (−10 %), 400 V |
| STD10N60M2 (boost) | 0.08 W conduction | 600 V; DPAK |
| STD10N60M2 (dump ×5) | 14.5 A peak for about 3 µs, 200 per second | 600 V; pulsed drain current as in RevA |
| 1 Ω sense, 1206 | 0.08 W | 0.25 W |
| US1M ×6 | 13 mA average in the boost diode; 2.8 mA per channel diode | 1 A, 1000 V |
| 10 MΩ 1206 dividers | 4.5 mW, 160 V each | 0.25 W, 200 V |
| 499 kΩ 1206, switch sense | at most 160 V each | 200 V |
| 2CL2FM ×5 | 11 kV reverse; about 0.4 A for a few µs | 20 kV, 100 mA, IFSM 10 A (8.3 ms) |
| MOX-2-121007FE (1 GΩ) | 0.12 W if 11 kV is held (no trigger spark) | 5 W, 20 kV |

## 5. New parts (datasheet links also in the BOM's Datasheet column)

- **Murata MGJ6D121505SC.**
  - +15 V at 300 mA (4.5 W), −5 V at 300 mA.
  - 5.7 kVDC test, 3 kVDC continuous barrier.
  - Minimum load 10 %; below that the +15 V output is clamped at 17 V, which every part on the trigger board tolerates.
  - Maximum output capacitance 220 µF.
  - Data sheet: https://pim.murata.com/asset/pim4/isolatedGateDrivePower/KDC_MGJ6SCDC_PDF_ISOLATEDGATEDRIVEPOWER?lastModifiedDatetime=20250826175012
- **Coilcraft MSS1278H-474KED.** 470 µH ±10 %, Isat 1.1 A, 0.50 Ω maximum, 400 V. Data sheet: https://www.mouser.com/datasheet/2/597/mss1278h-1947954.pdf
- **TI TLV3202AIDGKR.** Dual comparator: 5 mV offset maximum (6 mV over temperature), 50 ns. Data sheet: https://www.ti.com/lit/gpn/TLV3202
- **Nexperia 74HC4017D.**
  - 2–6 V supply. Timing is given at 2.0 V and 4.5 V; the 2.0 V figures are used as the bound at 3.3 V.
  - Data sheet: https://assets.nexperia.com/documents/data_sheet/74HC_HCT4017.pdf
- **TI single-gate logic:**
  - SN74LVC1G74DCTR: https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf
  - SN74LVC1G123DCTR: https://www.ti.com/lit/ds/symlink/sn74lvc1g123.pdf
  - SN74LVC1G06DBVR: https://www.ti.com/lit/ds/symlink/sn74lvc1g06.pdf
  - SN74LVC1G32DBVR: https://www.ti.com/lit/gpn/SN74LVC1G32
  - SN74LVC1G00DBVR: https://www.ti.com/lit/ds/symlink/sn74lvc1g00.pdf
  - SN74LVC1G08DBVR: https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf
- **TI LMV331IDBVR ×6.** Single open-drain comparator, SOT-23-5, 7 mV offset maximum (one per channel plus the over-voltage stop). Data sheet: https://www.ti.com/lit/ds/symlink/lmv339.pdf
- **Dean Technology 2CL2FM.** 20 kV, 100 mA, trr 100 ns, 15.2 × 4.3 mm body, 0.81 mm leads. Data sheet: https://www.deantechnology.com/wp-content/uploads/2022/12/D-2CL_Series_REV_5.0.pdf
- **Ohmite MOX-2-121007FE.** 1 GΩ, 20 kV, 5 W, 53.9 × 7.9 mm. Data sheet: https://www.mouser.lt/datasheet/3/132/1/res_maximox.pdf
- **Alpha Wire 392250.** UL 3239 silicone, 22 AWG, 20 kV DC. Data sheet: https://datasheets.globalspec.com/ds/alpha-wire/392250-bk005/d2c636e4-3ca0-4a4b-8592-5b1739818932
- **Bel 0ZCJ0110AF2C** (base board fuse). 1.10 A hold, 16 V. Data sheet: https://www.belfuse.com/media/datasheets/products/circuit-protection/ds-cp-0zcj-series.pdf

**Considered and not used:**
- **Murata MGJ6's DIP version:** larger.
- **RECOM REM6-1215S and Traco THM 6-1213:** 6 W, but rated 250 VAC working. The trigger board sits at BANK+, about 300 V DC from the base board's ground, continuously. The MGJ family states a 3 kVDC continuous barrier.
- **Würth 7447709471:** 120 V across the winding; the boost puts about 307 V across it.
- **Fixed on-time at 1 kHz:** with ±20 % inductance, ±5 % supply and unstated 555 timing error (the current TLC555 data sheet has deleted it), the charger's power spread was 2.5:1. The low corner could not meet 1 kHz while the high corner stayed under 4.5 W.

## 5a. Rate guard (firmware; Recommended)

- At most 1 kHz average comes from the host.
- If the host triggered faster, the charger would keep up to its own limit: up to about 3.2 W delivered, or 0.65 W per coil.
- **Base-board firmware should therefore disable TRIG (the one-shot's CLR) whenever more than 105 triggers arrive in any 100 ms.** The coil rating is thermal, so a 100 ms average is the right measure.
- Bursts are allowed: up to five shots closer than 1 ms apart, each on its own fully charged coil.

## 6. HV harness (assembled on the board; listed in the BOM, not placed by the PCB assembler)

- **DH1–DH5 (2CL2FM):** each stands on its coil's HV pad. The cathode lead goes in the pad's second hole (1.2 mm), next to the coil's own pin 2; the anode points up.
- **W1 (20 kV silicone lead):** joins the five anodes at the tungsten pin's top.
- **RH1 (1 GΩ, 20 kV):** runs from that joint to X3, a seat-potential pad near the edge at 13.5° beside the bank strip. It lies along the HV leads, sleeved.
- **Potting:** every joint is potted in RTV silicone.
- **Pin polarity:** the coil's first peak is negative, so each diode's anode faces the pin. The pin is driven negative, and an idle coil's secondary cannot load the firing coil.

## 7. Layout

- **Plate:** 100 mm round, 3.2 mm FR-4, **four layers** (F signals and parts, In1 solid ISO_GND plane, In2 signals, B signals and parts), conformal coat required (300 V nets at 1.0 mm), as RevA. **Copper: 2 oz outer, 1 oz inner** (Danny, 2026-11-26 13:46: "2"). Two layers did not route: every signal that runs round the board must squeeze between the bolt keep-outs and the HV keep-outs, and on the outer faces it cannot cross the bank strip at all. In2 closes the ring under the strip.
- **Coils:** the five coils lie on a 43.5 mm radius with their HV end leading.
- **Channel power parts:** each channel's capacitor, MOSFET, steering diode and driver sit on the free radial line 6° before each bolt mid-line.
- **Charger, J1 and 3.3 V:** these use the 304–348° sector beside the bank strip; L1 is on the bottom face.
- **Logic:** the logic is split in two groups:
  - the charger's own control (U17–U20: NAND, flip-flop, watchdog, comparators) is on the top face, between Q6, J1 and coil 5, next to the parts it drives and senses
  - the channel select (U16 counter, U15, U5, U13) is on the bottom face in the empty 180° sector; U14 and U3 stay by the charger on the bottom
- **Dividers:** every channel's divider is on the bottom face, under its coil.
- **Rules:**
  - signals: 0.2 mm track, 0.15 mm space
  - vias: 0.76 mm on a 0.4 mm drill (8:1 aspect ratio on 3.2 mm); 0.7 mm until 2026-11-26
  - outer layers at 2 oz (from 2026-11-26, `trigger_board_revB.kicad_dru`): 8 mil space, 7 mil track, 7 mil via ring; component-hole rings at least 12 mil (PCBWay's normal tier at 70 µm copper)
  - ISO_GND and ISO_15V: 0.3 mm track
  - 300 V nets: 1.0 mm
  - HV pads: 10 mm
- **Status (2026-11-25): routed and checked again** after the fix below.
  - KiCad DRC: no unconnected pads and no copper errors. Also reported:
    - 19 silkscreen items: reference labels touching outlines or pads, which the fab clips
    - 2 courtyard overlaps: gas ports P1 and P2 against the seat (see below)
    - 174 "library" items, which only mean the SparkGap footprint library is not installed in this checker
  - `hv_check_revB.py`:
    - each HV pad keeps 10.03 mm to any other copper
    - worst 300 V spacing is 1.00 mm
    - copper stays 5.51 mm from the bolt centres (keep-out 5.5)
    - the only non-ground copper in the bank strip is the one top crossing, inside its window at r 15.66–16.19 mm
  - Copper: 1,165 track segments (F 436, In2 280, B 449) and 283 vias.
  - **Fix, 2026-11-25:** the custom footprints in `SparkGap.pretty` had been saved with every outline at zero size. That left L1 (the 12.3 mm Coilcraft inductor on the bottom) with no courtyard, and C8, C10, C12 and U1 had been placed under its body. The footprint writer is fixed. The board was placed again (nothing under L1 now) and routed again with the same flow; the router converged at pass 19.
  - **Gas ports:** with the outlines back, P1 and P2 show that each 3 mm port hole is 0.5 mm from the seat's 13 mm pad. That is fine for the fab. The tube's epoxy must stay off the seat's solder joint; this is on the CONFIRM list. The port positions belong to your open gas-port answer.
  - **2 oz outer copper, 2026-11-26** (`fix_trigger_revB_2oz.py`):
    - vias 0.70 → 0.76 mm (ring 0.18 mm, 7.1 mil); 264 of 283 changed, the HV-class vias were already 0.8 mm
    - ZS1052 pins 1 and 3 on 1.4 mm pads (ring 0.35 mm, 13.8 mil), also in `SparkGap.pretty` and `make_fp_lib.py`
    - U20 (VSSOP-8) pads 0.45 → 0.44 mm wide, so its pad gaps are 0.21 mm
    - three vias moved by at most 0.12 mm to keep 8 mil: CNT_Q5, DUMP_GATE5_DRV, SEL2
    - checked again: KiCad DRC with the 2 oz rules has no clearance, ring or track errors and nothing unconnected (the same 19 silkscreen, 2 courtyard and 174 library items as before); `hv_check_revB.py` unchanged (10.03 mm at the HV pads, 1.00 mm on 300 V nets, 5.51 mm to the bolt centres)
  - **Maker's mark, 2026-11-27** (Danny, 2026-11-26 16:05: "Y"): the CHRONICLES title and star rule reduced to 14 × 3.04 mm, strokes thickened back to 0.16 mm or more (gaps 0.18 mm or more), on the F.Silkscreen at x 133.25–147.25, y 91.48–94.52 (KiCad): right of the IN BANK+ lug, clear of the HV keep-outs, pads, vias and the bank cable's path. It is the only clear spot on the top face; the full 25 mm mark does not fit there. The copper and the DRC report are unchanged (the same 195 items). Danny's own Chronicles artwork (made with Grok), prepared on the PCB motor project (iron-core-board-v1, `logo/make_mark.py`, 8 Nov 2026; every line 0.16 mm, PCBWay's silkscreen minimum being 0.15 mm), from the source zip Danny attached on 2026-11-27. `pcb/add_mark.py` places it as one group, CHRONICLES_MARK; no copper changed.
  - How it was routed (and the attempts that did not route) is in `ROUTING_trigger_board_revB.md` in the package.
- **HV pads:** each HV pad keeps 10 mm to any other copper on both faces, enforced by rule areas and checked by `hv_check_revB.py`.

## 8. Reply for the LENR drive-board thread (for Danny to send if he wants it)

> **Spark Gap module: 1 kHz at 300 V.**
>
> **Method.** Five Excelitas ZS1052 AC(H) trigger coils take turns. The ZS1052 is rated 0.5 W and 10 mWs per the Excelitas trigger-transformer table and the ZS1052 AC(H) drawing/specification; no single coil there is rated for the 2.1 W that 1 kHz × ½·47 nF·(300 V)² needs. Each coil fires 200 times a second at 0.42 W (0.44 W at +5 % capacitance).
>
> **Charger.** It is boundary-mode with peak-current control, so its input power is +15 V × IPK / 2. That is 2.7–3.8 W over all data-sheet tolerances, and it recharges a fired capacitor to 300 V in under 1 ms.
>
> **Isolated supply.** It moves to a Murata MGJ6D121505SC: 4.5 W on +15 V, 3 kVDC continuous barrier. The load is 2.9 W average at 1 kHz.
>
> **Every part** is inside its data-sheet average rating at 1 kHz; the table is in our note.
>
> **Interface (base board RevB):**
> - J19: Micro-Fit 3.0 2 × 2, pins 1–2 12 V, pins 3–4 0 V. The 12 V draw is about 0.55 A maximum (Derived). The input range at the connector is about 9.5–15 V (MGJ6 9–18 V in, the reverse diode, and the 15 V TVS).
> - J7: keyed 2 × 4 IDC.
>   - Pin 3: GND.
>   - Pin 4: TRIGGER, 3.3 V, rising edge, about 33 µA, any width above about 50 ns.
>   - Pin 5: READY, open drain, low = ready.
>   - Pin 6: host TX → module RX.
>   - Pin 7: module TX → host RX.
>   - Pins 1, 2 and 8: not connected.
> - TRIGGER goes through a hardware one-shot, nominally about 4.7 µs, to the isolated trigger board. The width must land between 3.42 and 5.30 µs; that is a bench check.
> - The link is UART at 3.3 V, not CAN.
>
> **Rate.** At most 1 kHz averaged over 100 ms; the module's firmware will stop triggering above that. Bursts of up to five shots closer than 1 ms are fine.
>
> **Still open on our side:** none of this is measured yet.

## 9. CONFIRM before ordering, and bench checks

- **MGJ6 SIP footprint: blocking.** The data sheet gives 8 pins on a 2.54 mm grid spanning 35.56 mm, but its text does not say which grid positions are populated. The base-board RevB layout needs the drawing on page 16 of the data sheet.
- **MSS1278H land pattern:** 4.0 × 5.5 mm pads on 8.5 mm centres. **Checked 2026-11-26** (Supported): matches Coilcraft Document 1511-2, revised 09/26/19.
- **2CL2FM lead:** 0.81 mm lead into a 1.2 mm hole. Check the standing height (about 20 mm with leads) against the lid or enclosure, if any.
- **Fab capability (four layers, 3.2 mm):** the board needs four layers at 3.2 mm, 0.2 mm track and 0.15 mm space, and 0.4 mm drills at 8:1. JLCPCB's published capability page lists multilayer thicknesses only up to 2.0 mm. Check that PCBWay (or the fab chosen) quotes four layers at 3.2 mm before ordering. **Checked 2026-11-26** against PCBWay's published capabilities, at 2 oz outer copper after the changes in §7: inside the normal tier (details in `note_build1-pcbway-order_2026-11-26.md`). The quote is the final check.
- **Bench checks:**
  - charger input power at 300 V, running continuously, at least 2.66 W needed
  - switch-node turn-on point (aim: within 8 V)
  - watchdog restart at the start of each recharge
  - TRIG width 3.42–5.30 µs
  - the per-channel set point at 300 V (96.5 % PWM)

## 10. Credits

- KiCad 7 libraries (CC-BY-SA 4.0 with the KiCad library exception)
- SKiDL (MIT)
- Freerouting 1.9.0 (GPL-3.0, used as a tool in the routing attempts; the final copper is not from it)
- CadQuery 2.8 (Apache-2.0)
- shapely (BSD)
- numba (BSD-2-Clause), NumPy (BSD) and Pillow (MIT-CMU), used as libraries by the router
- The router's negotiated-congestion method follows L. McMurchie and C. Ebeling, "PathFinder: a negotiation-based performance-driven router for FPGAs", FPGA '95. The code is written from scratch for this project.

No third-party code is in the design files.
