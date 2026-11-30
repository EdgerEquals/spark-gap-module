# Spark Gap Module, build 1: gap feedback proposal (RevC boards)

**Status: Recommended (Claude's design). Numbers Derived from the netlists unless marked. Nothing built or measured. Firmware not written.**

Filed by Claude (Drive-connected room, Spark Gap thread), 2026-11-30. Danny had this proposal reviewed by Grok (relayed 2026-11-30 12:07). §6 records what was taken from that review and why. The review is an input; only Danny's words are decisions.

## 0. Why (Danny's decisions, AWST)

- 2026-11-29 19:41 "I'd prefer it to self manage so I can use it stand alone or integrated"
- 20:17 "We don't need to check every pulse, prolly just every 100 or 1000"
- 20:22 "If it doesn't make the hardware easier, then we may as well measure each shot?"
- 20:24 "I want he best outcome, fine to hold sending until we have it all right."
- 20:46 "Fibre if it's a better solution?"; 20:48 "Y", then "And the other changes"
- Then his choice "Both, plus USB-C (Recommended)": internal trigger rate plus external pulses, with USB-C for settings and the log.
- 2026-11-30 11:52 "6 layers (Recommended)": trigger board RevC goes to 6 layers (it does not route on 4).

## 1. Context

- **The gap:**
  - It sits between the seat (BANK+, through the M5 IN lug) and the cone/barrier (BUSBAR, through the M5 OUT lug).
  - It is triggered by a ZS1052 coil pulse on a tungsten pin.
  - It is set by a 28BYJ-48 stepper (ULN2003 on the base board) through the two-stage differential screw.
- **Drive board (LENR thread):** 300 V design rail, 0.8 µF bank, up to 1 kHz.
- **Trigger board (Ø100 top plate):**
  - Floats at seat potential (ISO_GND = seat).
  - Powered and linked only through the base board's isolation: MGJ6 DC-DC (5.7 kVDC) and Si8641BD + Si8642BD (5 kVrms).
- **MCUs:** STM32G071KB on the base board; STM32G031F8P6 on the trigger board.

## 2. Per-shot measurements: four independent signals

### 2a. Gap voltage and arc moment (trigger board, floating at seat)

- **Contact:** X4, a copper ring on the bottom face under one clamp spacer (bolt H2). The brass spacer is clamped between the top plate and the barrier, so the ring sits at BUSBAR potential.
- **Divider:**
  - 8 × 1.24 MΩ (1206, Yageo RC1206FR-071M24L, 200 V each, 1.6 kV string) to a 30.1 kΩ leg returned to +3.3 V.
  - Gap 0 V → node 3.29 V. Gap 1000 V → node about 0.30 V.
  - Design limit 1 kV (3× the rail): 125 V per resistor at 1 kV, about 30 µA in the string at 300 V.
- **Into the ADC:** the node is clamped to the rails (BAV99), then goes through 1 kΩ + 1 nF to ADC PA0. That gives about 0.27 V of gap per count (12-bit).
- **Arc comparator:**
  - A TLV3201 (about 40 ns) compares the node with a PWM-set threshold (PA4 through 10 kΩ / 100 nF, 1 ms).
  - When the gap conducts, the node jumps back toward 3.3 V, and the comparator's edge goes to TIM3_CH2 (PA7).
- **Trigger timing:** TRIG (the coil-fire pulse) goes to TIM3_CH1 (PA6). So every shot gives its trigger-to-arc delay at 15.6 ns resolution (64 MHz).
- **Per shot, this gives:**
  - the gap voltage held before the trigger
  - fired or misfired
  - the trigger-to-arc delay
  - a self-fire flag (an arc edge with no TRIG)

### 2b. Touch-off: the zero reference (trigger board)

- **The switch:** U32, a Panasonic AQV258H5A PhotoMOS (1500 V, DIP6 with no pin 5; the output is two-way).
- **When it is on:** it connects the ring through 2 × 499 kΩ to a 1 MΩ pull-up to 3.3 V. The node goes through 10 kΩ to ADC PA1, with a BAV99 clamp.
  - Gap open: the node reads 3.3 V.
  - Cone touching the seat: about 1.65 V.
- **Interlock:** it is enabled only on command, and only after the divider reads no voltage. A 100 kΩ pull-down keeps it off while the MCU is in reset.
- **Use:** step the cone in until it touches, set the step count to 0, then back off to the set gap. That gives an absolute gap without an encoder.
- **Limit of the touch path:** about 400 V of gap, because R75 and R76 are 200 V parts each. The divider's limit is 1 kV. 400 V is fine on the 300 V rail.

### 2c. Arc current (base board)

- **Pick-up:** a current transformer on the M5 OUT cable, into J8 (JST XH-2).
- **Signal chain:** 10 Ω burden, 100 Ω, BAV99 clamp, then a TLV3202 comparator at 0.21 V. That is 21 mA in the secondary, or 2.1 A in the cable if the CT is 1:100.
- **Timing:** the comparator goes to TIM2_CH1 (PA15). TIM2 is reset by every trigger (TIM3 TRGO), so this gives a trigger-to-current delay.
- **The CT part is not chosen (Open):** ratio, a window that fits the cable, pulse rating.

### 2d. Arc light (base board, over plastic fibre)

- **Pick-up:** 1 mm plastic fibre, held by a clip beside the glass so it sees the spark through the glass.
- **Receiver:** U15, a Broadcom HFBR-2526ETZ (Versatile Link analog receiver), on its own 5 V (MCP1792).
- **Signal chain:** the output is AC-coupled (10 nF) into 1 kΩ at a 0.10 V rest level, then a TLV3202 comparator at 0.30 V to TIM2_CH3 (PC6). That gives a trigger-to-light delay.
- **Light amount:** a peak detector (BAT54, 10 nF, 1 MΩ, 10 ms decay) to ADC IN10 (PB2).
- **Not chosen (Open):** the fibre, its connector (Versatile Link simplex, or bare fibre) and the clip.

## 3. Links and triggering

- **Trigger-board link:**
  - USART (base USART3 ↔ trigger USART2 on PA2/PA3, the G0 ROM-bootloader pins).
  - It goes through a second Si8642BD (5 kVrms, 2 forward / 2 back).
  - J5 on the base (JST XH-8) to J1 on the trigger board (JST PH-8): pin 7 CMD, pin 8 DATA.
- **Per-shot records:**
  - The trigger-board MCU sends one per shot: V_before, fired, delay, self-fire.
  - The base board timestamps the CT and light edges against the same trigger.
- **Triggering:**
  - The external TRIGGER (host, 2×4 IDC) is ORed with an internal trigger (TIM1_CH4, PA11), ahead of the hardware one-shot.
  - The MCU is not in the trigger timing path. It can only disable the trigger (one-shot CLR). PA6 counts every trigger sent.
- **USB-C:**
  - J9 (vertical) goes to an FT230XS on its own ground, isolated by an Si8642BB (2.5 kVrms).
  - It carries settings, the shot log and standalone running.
- **Programming:** the trigger board has SWD test pads (TP9–TP13), so its MCU can be programmed in place.

## 4. How the module manages its gap (firmware proposal, not written)

- Every shot is measured. Statistics are kept over a window; the window size (for example 100 or 1000 shots, per Danny 20:17) is a USB-C setting.
- **Healthy shot:** arc inside the delay window after TRIG, confirmed by current and/or light.
- **Gap opened (electrode wear):** misfires (TRIG with no arc, current or light), or the delay drifting long → step closer.
- **Gap too small for the voltage:** self-fires (arc with no TRIG), or the delay collapsing → step open.
- **Travel limits (added after the review, §6):**
  - Each correction moves at most a set number of steps.
  - The cone is never driven below the touch-off zero plus a margin.
  - So a faulty sensor cannot walk the cone into the seat.
- **Touch-off** runs on demand, at power-up, after N shots, or when the statistics drift. It re-zeroes the step count.
- **Sensor disagreement is logged as a fault.** For example: an arc edge but no light means the fibre or the glass is fouled.
- **Ring fault (added after the review, §6):** a divider reading of about 0 V followed by arcs, current or light means X4 has lost contact. The reading is then distrusted and touch-off is blocked until it is cleared.
- **Standalone:** settings and the shot log over USB-C. **Integrated:** the host link plus READY.

## 5. Open, or not verified

- **Parts not chosen:** the CT and its clip near M5 OUT; the fibre, its connector and its clip beside the glass.
- **Glass bore:** waiting on LabChoice.
- **Firmware:** none written (trigger-link protocol, USB protocol, the loop in §4).
- **Trigger board RevC on 6 layers:**
  - routing nearly done
  - still to do: DRC with the 2 oz rules, the HV spacing check, fab outputs
- **Thresholds are design picks, not measurements:** 0.21 V for the CT, 0.30 V for the light, the PWM arc threshold.
- **Spacing:** every 300 V net keeps 1.0 mm, including the ring, the divider chain and U32's output. The outer layers are 2 oz copper, with 8 mil minimum space.

## 6. Review (Grok, relayed by Danny 2026-11-30 12:07) and what was taken

The review agreed with the structure. Its five points:

1. **Ring contact.** It suggested logging the divider and flagging a sudden open or short.
   - **Taken, and made stronger.** A lost ring reads as "0 V", which is exactly the touch-off interlock's go-ahead. §4 now treats 0 V followed by arc, current or light as a ring fault.
   - A second contact or a spring finger is left for later, if the ring proves unreliable.
2. **Divider polarity and range.** It found nothing to change.
3. **Touch-off: a hardware interlock on the PhotoMOS drive, and a check of its off-state leakage.**
   - **Hardware interlock declined (Claude, Recommended).** The touch path is current-limited by the 2 × 499 kΩ: about 0.3 mA into the clamp if firmware enabled it at 300 V. A comparator gate would add parts to a board that is already at its routing limit, for little gain.
   - **Leakage not an issue.** It does not affect the measurement, because touch-off is only read with the gap at about 0 V.
   - While checking this, Claude found the touch path's 400 V limit (§2b).
4. **CT plus fibre is enough for build 1.** It flagged the CT's pulse rating as still open. Nothing to change.
5. **Control rules.** It added a limit on travel per correction. **Taken** (§4), with a hard floor at the touch-off zero as well.
