# Note: build 1 base PCB and carrier mechanism, drawings, revision 1 (2026-11-09)

**Revision 1, 2026-11-09, about 11:25 AWST:** carrier mechanism redrawn with the differential screw (Danny 11:04). Revision 0 (about 10:40) is in `Archive/note_build1-base-pcb-and-carrier_2026-11-09_rev0.md`. The base PCB is unchanged.

Written 2026-11-09, about 10:40 AWST, by Claude (Drive-connected room, Spark Gap thread). **Uncoupled note** (PROTOCOL §8). No register row references it. Status: **Recommended** (layout, parts, choices) and **Derived** (numbers). Nothing is measured; nothing here is adopted until Danny says so.

**What it rests on:**
- Danny 2026-11-09 09:37: "Google Drive updated." with Grok's spec `Build1_SparkGap_Spec_2026-11-08.md` and handover text (relayed).
- 2026-11-09 09:46: Grok's reply accepting the fixes in `note_build1-spec-review_2026-11-09.md` (relayed, not Danny's words).
- **Danny 2026-11-09 11:04:** "I'm happy with everything except I want to use a differential screw because I don't think we can adjust it at small enough steps. Can we to adjust the gap on the fly?" Fixes 1–4 of the review (ZS1052 trigger coil, split bolting with a ~58 mm motor housing, 3.2 mm FR-4 top plate, diametric magnets with a PTFE thrust washer) are therefore **Danny's decisions**; fix 5 (plain screw) is **declined** and the differential screw stays. To be logged in the register with the rest of this round's answers.

Files: `SparkGap_build1_base-pcb_carrier_2026-11-09.zip` in this folder (sources, KiCad board, Gerbers, drill, pick-and-place, BOM, STEP/STL, drawings). The BOM (`base_board_BOM.xlsx` / `.csv`) carries a Datasheet column with a link on every line. Every number below comes from `frame.py` in that zip (one source for the PCB and the CAD).

---

## 1. Frame (Derived; CONFIRM items need the real parts)

| Z (mm, from base PCB top) | What |
|---|---|
| 0 | base PCB top (1.6 mm FR-4) |
| 1 … 20 | 28BYJ-48 body, on two 20 mm M3 standoffs at its ears; shaft on the stack axis, body centre 8 mm off axis |
| 22.5 … 33.5 | outer hub on the double-D shaft; 12 × 3 diametric NdFeB on top |
| 34.0 … 35.5 | 1.5 mm brass barrier (magnet faces 2.5 mm apart through it) |
| 0 … 34.0 | printed cylinder, OD 58 / ID 54, flange OD 72 with 4 × M3 on a 65 mm circle; 7 mm top collar holds 6 heat-set inserts on the 38 mm circle (glass clamp) |
| 36.0 … 52.0 | inner hub on a 0.5 mm PTFE washer: magnet face-down, spline tower for the differential screw |
| 55.5 … 61.5 | fixed-nut bridge in the guide sleeve (M3 × 0.5 brass insert) |
| 36.5 … 86.5 | glass tube 25 × 50 on 1 mm gaskets |
| 68.0 … 82.5 | carrier (printed), keyed in the guide sleeve, M2 × 0.4 brass insert |
| 84.5 | cone base / seat mouth (0.20 mm axial back-off ≈ 0.14 mm gap) |
| 87.5 … 90.7 | FR-4 top plate, brass seat soldered in, trigger circuit on top (next board) |

CONFIRM before ordering: 28BYJ-48 shaft offset (8 mm), shaft length above the face (10 mm), cable-housing reach (26.1 mm against the cylinder's 27 mm inner radius); glass tube wall (2.0 mm assumed: carrier OD = tube ID − 2.6, sleeve OD = tube ID − 0.6); gasket compressed thickness (1.0 mm).

## 2. Base PCB (Recommended)

**Board:** 2 layers, 112 × 72 mm: a 72 mm round under the cylinder plus a connector tab. 73 parts. Source: `gen_base_board.py` (SKiDL) → netlist and BOM; `layout_base_board.py` (KiCad 7 pcbnew API) → placement, outline, keep-outs; routed with Freerouting; copper pours GND / ISO_GND.

**Parts check (2026-11-09, a separate pass over every part number):** the isolator is **Si8641BD** (the ED version first drawn defaults HIGH); the 4.7 µF 0805 is CL21B475KAFNNNE (the 10 V part is NRND); the 470 pF is Samsung CL10C471JB8NNNC (the Murata part is listed NRND at DigiKey/Octopart). MCP1792 SOT-23A pinout (1 GND, 2 VOUT, 3 VIN) matches the footprint. Excelitas lists the ZS1052 at 11 kV unloaded; its own data sheet (rev 03) gives 9.0 kV minimum.

**Checks:** ERC 0 errors, 0 warnings. DRC: 0 clearance, 0 courtyard, 0 unconnected. Left over: 73 "footprint library not found" notes (the script runs without KiCad's library table; they clear when the board is opened in KiCad) and 2 cosmetic silkscreen items. Minimum copper spacing across the isolation barrier: **3.8 mm** on both layers (measured from the board file, conservative).

**What's on it:**
- **12 V in:** Micro-Fit 3.0 2×2 (Molex 43045-0412), pins 1–2 = 12 V, 3–4 = 0 V, matching drive-board J19. SS14 reverse-polarity diode, 0.75 A PTC, SMAJ15A, 2 × 10 µF.
- **Host header:** keyed 2×4 IDC matching drive-board J7: 3 GND, 4 TRIGGER in, 5 READY, 6 host TX → module RX, 7 module TX → host RX; 1, 2, 8 not connected.
- **MCU:** STM32G031K8 (no radio, brief item 18): UART2 to the host, READY, trigger count (TIM3 capture), charger enable and set-point PWM, charger-done input, 12 V sense, a SENSE input (3-pin XH: limit switch or Hall), two spare ADC inputs on a 1×4 header (not fitted), USART1 on two test pads, SWD on a 1×5 header.
- **Stepper:** ULN2003A drives the 12 V 28BYJ-48 (5-pin XH, red = 12 V common).
- **Trigger path, hardware only:** TRIGGER → 100 Ω → 74LVC1G17 Schmitt buffer → 74LVC1G123 one-shot (about 5 µs per rising edge: 10 kΩ / 470 pF C0G, set on the scope) → digital isolator. The MCU is not in the timing path; it can disable the one-shot (CLR, pulled low at reset) and counts every trigger.
- **Isolation barrier** to the top-plate trigger board, which floats at the seat potential: Murata MGJ2D121505SC (5.2 kVDC; +15 V at 80 mA used, −5 V unused) and Si8641BD (5 kVrms, 3 forward + 1 reverse, outputs default low). 6-pin XH lead J5: ISO_15V, ISO_GND, TRIG, CHG_EN, CHG_PWM, CHG_DONE. The same part family as the drive board's Q_DUR supply.

**Answers owed to the LENR drive board (Derived; for the LENR thread to take or change):**
- **READY:** open drain, **LOW = ready**. A missing or unpowered module reads HIGH (not ready) on the drive board's pull-up.
- **TRIGGER input:** 100 Ω series into a Schmitt input with a 100 kΩ pull-down: about 33 µA at 3.3 V. Fires on the rising edge; the one-shot sets the output width, so the drive board's pulse width doesn't matter above about 50 ns (to confirm on the scope).
- **UART:** 3.3 V, USART2; protocol not yet written.
- **12 V current:** about 0.3 A maximum (motor about 80 mA with two phases on, isolated converter about 0.17 A at full load, logic about 15 mA). Missing until measured.
- **12 V range:** the MGJ2 converter is rated 10.8–13.2 V in (after the 0.4 V reverse-polarity diode: about 11.2–13.6 V at the connector). A 12 V supply is fine; a charging lead-acid or LiFePO4 rail at 14+ V is not. Supported (retrieved, unhashed: Murata MGJ2 listings).
- **Trigger power limit:** the MGJ2's +15 V gives about 1.2 W, so at 300 V charge (2.1 mJ per shot into the ZS1052) the trigger rate tops out at roughly 400–450 Hz; at 1 kHz the charge voltage tops out near 200 V. Firmware caps rate × voltage. If the bench needs more, a 3 W isolated module drops in (footprint change).

## 3. Carrier mechanism, differential screw (Recommended layout; screw type is Danny's, 11:04)

**How it works:** the inner hub turns a custom screw through a D-flat spline. The screw's M3 × 0.5 section runs in a fixed brass nut held in a bridge across the guide sleeve; its M2 × 0.4 section runs in a brass insert in the carrier. One turn moves the screw 0.5 mm and the carrier 0.1 mm (net). The spline lets the screw slide up and down while the hub and its magnet stay put on the PTFE washer, so the magnet gap never changes. A light spring between the bridge and the carrier keeps both threads loaded the same way (no backlash).

| Part | Make | Notes |
|---|---|---|
| Differential screw | turned 303 stainless | 9.0 mm D-flat (Ø3.0, flat to 2.75) for the spline, 13.0 mm M3 × 0.5, 10.4 mm M2 × 0.4; both right-hand, coaxial within 0.02 |
| Carrier | printed, PA12 MJF (or PA-CF) | OD 18.4 at a 21.0 mm tube ID, 14.5 long (Z 68.0–82.5); M2 × 4.0 brass heat-set insert (Ø3.2 hole); Ø2.4 through; Ø5.1 × 4.5 cone socket; keyway 2.2 × 1.3 (+X); braid groove 2.6 × 1.2 (−X) |
| Guide sleeve | printed | Z 35.5–79.0; bearing ring for the hub base; **fixed-nut bridge** Z 55.5–61.5 with an M3 × 5.7 brass insert and four gas holes; key rib from the bridge up; two 18 × 1.0 O-ring grooves; braid slot from the barrier up to Z 70 |
| Inner hub | printed | Ø16 base on the PTFE washer with the 12 × 3 diametric magnet face-down; Ø7 spline tower to Z 52, D-bore to Z 48.4 then round (the screw's M3 part never reaches the flat) |
| Outer hub | printed | unchanged: double-D on the 28BYJ-48 shaft, M2 grub screw, magnet 0.5 mm under the barrier |
| Cone | turned brass (or C110) | 90° point, Ø1.5 flat, Ø10 band with braid groove; shank now Ø5 × 4.0 |
| Seat | turned brass (or C110) | unchanged |
| Spring | buy | about Ø6 OD × 0.3 wire, free length about 9, between the bridge (Z 61.5) and the carrier (Z 68.0) |
| Braid | buy | 2 mm flat tinned copper, cone band → carrier groove → sleeve slot → soldered to the barrier near r = 9.5 mm |

**Numbers (Derived):** 70.7 µm of gap per turn, **0.035 µm per 28BYJ-48 full step** (2048 per turn). Any angle error (gear backlash, magnetic coupling lag under load) now costs 5× less gap than with a plain M3 screw: a 10° lag is about 2 µm of gap instead of about 10 µm. Range: ±6 turns about the working point = ±0.6 mm of carrier travel = **±0.42 mm of gap** (enough for setting the gap and some wear take-up; longer life needs a longer screw and spline). Travel checked at −6, 0 and +6 turns: the spline stays engaged (≥ 2.9 mm), the M3 part always spans the nut, the M3 part never reaches the carrier, the M2 part always fills the carrier insert, and the screw tip stays under the cone socket.

**Checks:** no overlaps between neighbouring solids at −6, 0 and +6 turns (screw/hub, screw/sleeve, screw/carrier, carrier/sleeve, cone/seat, trigger pin/cone).

**Adjusting on the fly (Danny 11:04 asked):** yes. The stepper moves the cone through the sealed barrier with nothing sliding through a seal, so it can step while the gap is firing (between shots; about 80 mA of 12 V). At 300–600 full steps per second (to be found on the bench) the gap moves about 10–20 µm per second, so a 0.1 mm change takes 5–10 s: right for holding a set point and following wear, not for shot-to-shot changes. What it needs is a reading to steer by: breakdown voltage, or trigger-to-arc delay (rising delay = gap opening). The base board already counts triggers and has two spare ADC inputs for a gap-voltage divider; the drive board measures each shot. Loop: step, fire, read, step again.

**Material note:** the carrier is now about 3.6 cm³ of plastic (sleeve about 3.7 cm³) in about 17 cm³ of argon. Dry or bake the printed parts before sealing.

## 4. Not drawn yet (next, in this order unless Danny says otherwise)
1. Top-plate trigger board (FR-4 3.2 mm): ZS1052 coil, adjustable 12→300 V charger, 47 nF, switch, seat pad and M5 IN lug, bolt clearances.
2. Barrier plate (brass, M5 OUT tab, braid solder pad), cylinder with windows and inserts, printed base, gaskets and gas ports.
3. Full assembly cross-section (the half-section here covers the stack already).

## 5. Open for Danny (asked one at a time)
1. Seals and gas: flush in/out ports for build 1, or assemble in argon and seal (brief item 30)?
2. File build 1 (external stepper + magnetic coupling, differential screw) as a brief amendment?

## 6. Credits and licences
KiCad 7 and its symbol/footprint libraries (CC-BY-SA 4.0 with the KiCad library exception; unmodified footprints used); SKiDL (MIT) for the netlist; Freerouting 1.9.0 (GPL-3.0) for routing, used as a tool, no code copied into the design; CadQuery 2.8 (Apache-2.0) for the solids. No third-party code is in the design files.
