# Spark Gap Module, build 1: base board RevC (gap sensing, internal trigger, USB-C)

**Status: Recommended (Claude's design), with Derived numbers. Nothing measured. Not ordered: the PCBWay order is on hold until both boards are right (Danny, 2026-11-29 20:24).**

Filed by Claude (Drive-connected room, Spark Gap thread), 2026-11-30. Spec of record: `00_SPEC_build1_rev1_2026-11-09.md` (file revision 10). RevB's note, `note_build1-base-board-revB_2026-11-25.md`, stays as the record of RevB; RevC replaces RevB for ordering.

## 1. Why (Danny's words, AWST, 2026-11-29)

- 19:41 "I'd prefer it to self manage so I can use it stand alone or integrated"
- 20:22 "If it doesn't make the hardware easier, then we may as well measure each shot?"
- 20:24 "I want he best outcome, fine to hold sending until we have it all right."
- 20:46 "Fibre if it's a better solution?"; 20:48 "Y", then "And the other changes"
- His choice of standalone triggering: "Both, plus USB-C (Recommended)". That means the module's own trigger rate plus outside pulses, with USB-C for settings and the log.

## 2. What changed from RevB (netlist: `pcb/gen_base_board_revC.py`)

- **MCU:** U2 STM32G031K8 is replaced by STM32G071KB.
  - Same LQFP-32 pinout, with four USARTs.
  - The pin map was checked against embassy-rs `stm32-data` (MIT / Apache-2.0), used as reference data only.
- **Internal trigger:** TIM1_CH4 (PA11) is ORed with the TRIGGER input ahead of the hardware one-shot (U9 74LVC1G32).
  - PA6 counts every trigger sent, from outside or inside.
  - The MCU is still not in the trigger timing path.
- **Trigger-board link:**
  - A second 5 kVrms isolator, U10 Si8642BD (2 forward / 2 back), beside U8.
  - It carries USART3: PB8 TX → CMD, PB9 RX ← DATA.
  - J5 becomes an 8-way JST XH (B8B-XH-A).
- **Arc current:**
  - J8 (JST XH-2) takes a current transformer on the M5 OUT cable.
  - Signal chain: 10 Ω burden, 100 Ω, BAV99 clamp, then comparator U14A (TLV3202) at 0.21 V → TIM2_CH1 (PA15).
  - TIM2 is reset by every trigger.
  - **The CT itself is not chosen (Open).**
- **Arc light:**
  - Receiver U15 is a Broadcom HFBR-2526ETZ (1 mm plastic fibre), on its own 5 V from U16 (MCP1792-5.0).
  - Its output is AC-coupled into comparator U14B at 0.30 V → TIM2_CH3 (PC6), and into a peak detector (BAT54, 10 nF, 1 MΩ) → ADC IN10 (PB2).
  - **The fibre, its connector and its clip are not chosen (Open).**
- **USB-C:** J9 is a GCT USB4115-03-C (vertical, plugged from above), with these parts:
  - USBLC6-2SC6 protection
  - FT230XS USB-serial
  - 5.1 kΩ Rd on both CC pins
  - all on their own ground (USB_GND), isolated from the module by U13 Si8642BB (2.5 kVrms) on USART1 (PA9/PA10)
  - PA12 reads USB_PRESENT.
- Every part's datasheet link is in the BOM's Datasheet column (0 missing).

## 3. Layout (`pcb/layout_base_board_revC.py`)

- **Every RevB part keeps its RevB place**, taken from the routed RevB board. Exceptions:
  - C16 and C17 swapped, so U7 pin 3 can get out.
  - D1 and D2 moved 1 mm in y.
  - J5 back near its RevB place (y 28).
- **Tab widened (Recommended, told to Danny on 2026-11-29):**
  - y −40 … +40, from x 20; it was −29 … +29.8.
  - The board's outer box goes from 125 × 72 to 125 × 80. The new parts would not fit otherwise.
  - The tab stays inside the printed base's outline (±52).
- **New parts (courtyard centres, plan mm, y up):**
  - J9 (28.2, −35.6), U11 (43.6, −35.6), U13 (52.5, −34.2)
  - J8 (61.2, −36.0)
  - U16 (70.6, −25.0), U14 (82.0, −31.6)
  - U15 pin 1 at (75.0, −30.4), turned 180°, with its port over the −y edge
  - U10 (70.3, 11.5, 90°), U9 (61, −6.6)
- **Isolation domains:**
  - GND (module)
  - ISO (seat potential, beyond the barrier strip x 30–91 / y 9.6–13.4 and x 30–36.3 / y 13.4–41)
  - USB_GND island, joined to GND only through U13
  - Each has its own pour.
- **Routing:**
  - Freerouting 1.9.0, used as a tool only (GPL-3.0; none of its code is in the project).
  - J9's breakout is drawn by hand and locked.
  - GND runs at 0.3 mm, so USB_PRESENT can get through.
  - Stitching vias join the pour islands.
- **Silkscreen:**
  - Reference designators for the parts a person handles.
  - Labels "J9 USB (ISOLATED)" and "J1 12V".
  - J8 is marked CT (0.8 mm text).
  - Danny's Chronicles vignette is on the bottom silkscreen in the copper patch he marked. The pour is allowed under it, so it prints on copper, not bare laminate.

## 4. Checks (Established from the files, 2026-11-29)

- **KiCad DRC** (`base_board_revC_drc.rpt`): 124 items.
  - 118 library-footprint notices (KiCad's own libraries)
  - 4 starved thermals
  - 2 silkscreen-to-edge items where U15 overhangs the edge on purpose
  - Nothing is unconnected and there are no copper errors.
- **Creepage** (`creepage_revC.py`, shortest copper path in the plane):

  | Pair | F.Cu | B.Cu |
  |---|---|---|
  | Seat side to GND | 3.8 mm | 3.8 mm |
  | USB island to GND | 3.0 mm (across U13's own pins) | 3.4 mm |
  | Seat side to USB island | 42.7 mm | 42.7 mm |

- **PCBWay package** (`pcbway_package.py revC base_board_revC`):
  - 52 BOM lines, 51 unique lines placed by PCBWay.
  - Parts placed: 94 SMD, including J9 (surface contacts plus through-hole shell legs), and 9 through-hole, all top side.
  - J7 is DO NOT PLACE.
  - The centroid file includes J9.
  - The BOM's formulas recalculate with no errors.

## 5. Harness

- Base J5 is an 8-way JST **XH** (2.5 mm). The trigger board's J1 is now an 8-way JST **PH** (2.0 mm), so the lead has different housings at its two ends.
- The base board could change to PH as well if Danny wants matching ends (Open; it would change J5's footprint and its cover cut-out).

## 6. Files (Drive: `build1_drawings_2026-11-09/`)

- `SparkGap_build1_base-board-revC_2026-11-29.zip`:
  - the board, project and design rules
  - netlist, BOM (with Datasheet column) and CPL
  - Gerbers and drills (`fab_base_revC/`), DRC report, renders
  - the scripts that made them
- `SparkGap_build1_PCBWay-order_2026-11-29.zip`: base board RevC's order package (Gerbers zip, PCBWay BOM with datasheets, centroid, assembly PDFs). The trigger board's will be added when it is finished.

## 7. Open

- The CT part and its clip near M5 OUT.
- The plastic fibre, its connector and its clip beside the glass.
- Firmware:
  - USB protocol
  - trigger-link protocol
  - the internal trigger rate setting
  - the gap-management loop (see `note_build1-gap-feedback-proposal_2026-11-30.md`)
- Matching harness housings (§5).
- The tab cover and printed base have been redrawn for RevC: the tab cover is at file revision 1, the base at file revision 2, with the cover inserts at y ±44.5.
