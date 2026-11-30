# Spark Gap Module, build 1: top-plate trigger board RevC (gap sensing)

**Status: finished and checked. Not ordered: the PCBWay order is on hold until Danny lifts it (2026-11-29 20:24).**

- **Recommended:** Claude's design.
- **Adopted:** 6 layers (Danny, 2026-11-30 11:52).
- **Established from the files:** DRC, the HV spacing check and the fab outputs (§5).
- Nothing measured.

Filed by Claude (Drive-connected room, Spark Gap thread). **File revision 1 (2026-11-30, 14:40 AWST):** routing finished, checks run, fab outputs and the PCBWay package made. File revision 0 (12:30, work in progress) is in Archive as `note_build1-top-plate-trigger-board-revC_2026-11-29_rev0.md`. **File revision 2 (2026-11-30, 15:10):** the base board's J5 is now an 8-way JST PH as well, so the lead has the same housing at both ends (Danny 14:48 "Y"; §2, §7). File revision 1 is in Archive as `note_build1-top-plate-trigger-board-revC_2026-11-29_rev1.md`.

RevB's note, `note_build1-top-plate-trigger-board-revB_2026-11-10.md`, stays as the record of RevB. RevC replaces RevB for ordering once it is finished. How the sensing works is in `note_build1-gap-feedback-proposal_2026-11-30.md`.

## 1. Decisions (Danny, AWST)

- 2026-11-29: 19:41 / 20:22 / 20:24 / 20:46 / 20:48 (see the gap-feedback note §0). The module senses its own gap, on every shot.
- 2026-11-30 11:52, "6 layers (Recommended)", answering: "Trigger board RevC (the Ø100 top plate): the gap-sensing parts don't route on 4 layers. On 6 layers it's nearly done. Same 3.2 mm thickness and 2 oz outer copper; two extra inner layers, so PCBWay's price goes up for this board. Go to 6 layers?"
  - **Stack:**
    - F (2 oz)
    - In1, solid ISO_GND plane
    - In2, In3, In4: signal layers
    - B (2 oz)
  - Board thickness 3.2 mm.

## 2. What RevC adds to RevB (netlist: `pcb/gen_trigger_board_revC.py`; 37 parts)

- **U30, STM32G031F8P6** (TSSOP-20), on the board's own 3.3 V:
  - TIM3 times TRIG to the arc on every shot.
  - Two ADC inputs: gap voltage and touch-off.
  - USART2 to the base board: CMD and DATA, through R60 and R61 (100 Ω).
  - SWD test pads TP9–TP13 on the top face.
- **X4:** a bottom-face copper ring under the clamp spacer at bolt H2 (90°), to pick up BUSBAR potential. Footprint `SPACER_RING_5mm`.
- **The divider:** R63–R70, 8 × 1.24 MΩ (1206) to R71 (30.1 kΩ) at +3.3 V.
  - D7 clamp, R72 / C58 filter.
  - U31, a TLV3201 arc comparator, with its threshold set by PWM through R73 / C60.
- **Touch-off:** U32, an AQV258H5A PhotoMOS (footprint `SMDIP-5_W9.53mm_AQV258`, pad 5 left out).
  - R75 and R76 (2 × 499 kΩ), R77 (1 MΩ pull-up), D8 clamp, R78 (10 kΩ) to the ADC.
  - R74 (390 Ω) drives the PhotoMOS LED; R79 (100 kΩ) keeps it off in reset.
  - **U32 outputs swapped on 2026-11-30, for routing (the output is two-way, so they work either way round):**
    - pin 6 now takes BUSBAR_SENSE, next to X4 and R63
    - pin 4 takes TOUCH_SW
- **J1:** an 8-way JST PH (B8B-PH-K-S, 2.0 mm pitch), the same length as RevB's 6-way XH, and centred on RevB's J1.
  - Pins 7 and 8 are new: CMD in, DATA out.
  - The base board's J5 is an 8-way PH too, since 2026-11-30 (Danny 14:48), so the lead has PHR-8 housings at both ends.
- **BOM:** every line has its datasheet link; none missing.

## 3. Placement (`pcb/layout_trigger_board_revC.py place`)

- **RevB parts:** every one keeps its RevB place and its RevB copper. The new parts' placement takes up only the tracks it lands on.
- **Divider:**
  - A row of four 1206s going away from X4, along y 16.7: R63 to R66, with R63 at x −8.9.
  - Then a column of four going up at x −25: R67 to R70, y 21.7 to 37.3.
  - The hot end is at the ring; the cold end is by U31 and U30.
- **U32:** bottom face at (−15.5, 22.3).
- **U30:** top face at (−26.5, 34.5), turned 90°.
  - Its pin rows run across the board.
  - It was first put at 0°, with a pin column facing the board edge and over the divider column. That pin column could not fan out.
- **R79:** fixed at (−21.0, 29.8). Its first, greedy spot sat on channel 2's RevB 300 V route (DIV2_D1).
- **RESERVE corridors:** kept clear for RevB copper that has to pass the new parts:
  - channel 2's DIV2_D1 run
  - VDIV2's via beside R16
  - HV_BUS's via by D2

## 4. Routing (`pcb/ROUTING_trigger_board_revC.md`)

- **HV_BUS:** pre-routed on In2 and locked. It runs from D2's via (−10.55, 27.25) west to RevB's In2 run toward D3, and east to RevB's via toward D1. RevB ran this bus on the bottom face, where U32 and the divider now sit.
- **Locked:** all 300 V copper from RevB, and RevB's other copper wherever the new parts did not take it up.
- **The router:** `maze_route.py` (written for this project), negotiated congestion after McMurchie and Ebeling's PathFinder (1995), on F, In2, In3, In4 and B.
  - The best negotiated run left 4 nets open and 1 clash, round J1 and U30.
  - TB_NRST, TB_SWDIO, TOUCH_LED and CNT_Q5 were then routed one at a time with forced rounds.
  - TRIG_J was finished by hand: RevB's via for it had been taken up because it sat 0.13 mm from the new test pad TP9. It is now 0.15 mm along the same stub, 0.24 mm from TP9 (8 mil needed).
- **Clean-up:**
  - 33 dangling pieces taken up, each only if nothing became unconnected (among them RevB's old bottom HV_BUS piece and a dead CHG_EN_N branch)
  - 7 tracks cut back to the joint they carry
  - one of two stacked ground vias removed (holes 0.3 mm apart)
- **Silkscreen:**
  - J1's eight pin names do not fit beside J1: vias and parts fill both faces there. The pinout is one line, "J1: 15V 0V TRG EN PWM DONE CMD DATA", on the top face, 37 mm from J1, the nearest place it fits.
  - TP9–TP13 are labelled 3V3, DIO, CLK, RST, 0V beside each pad, with "SWD" above.
  - All text 0.8 mm or larger.
- `pcb/revC_routing_steps/finish_6L.sh` repeats the finishing steps from the saved board. Run again in a copy, it gave the same copper.

## 5. Checks (Established from the files, 2026-11-30)

- **KiCad DRC** with `trigger_board_revC.kicad_dru` (2 oz outer: 8 mil space, 7 mil track and via ring), report `trigger_board_revC_drc.rpt`:
  - 0 unconnected; no clearance, track, ring, hole or dangling items
  - still reported: 199 library-path notices, 13 silkscreen-over-copper and 11 silkscreen-overlap items (reference designators against footprint outlines; RevB had 10 and 9), and RevB's 2 courtyard overlaps (gas ports P1 and P2 against the seat, which are holes)
- **`hv_check_revC.py`** (all six copper layers; plain bolt holes are not counted as copper):
  - HV pads to other copper: 10.03 mm
  - 300 V nets: 1.00 mm, the HV300 class clearance
  - X4 ring and divider chain to other nets: 1.00 mm
  - copper to bolt centres: 5.51 mm (keep-out 5.5), the X4 ring excepted on its own bolt
  - bank strip as RevB
- **Copper:** 320 vias (304 at 0.76/0.4 mm, 16 at 0.8/0.4 mm), all tented. Track lengths: F 0.99 m, In2 1.28 m, In3 0.20 m, In4 0.45 m, B 0.99 m.
- **Fab outputs** (`pcb/export_trigger_revC.sh`, now with In3 and In4): Gerbers for 6 copper layers, drills, CPL, renders of F, B, In2, In3 and In4.
- **PCBWay package** (`pcbway_package.py revC trigger_board_revC`): 47 unique lines placed by PCBWay; 180 SMD (79 top, 101 bottom) and 6 through-hole (J1, T1–T5); 3 harness lines for Danny. The form values, remarks and capability checks are in `note_build1-pcbway-order_2026-11-29.md`.

## 6. Files

- **Drive, `build1_drawings_2026-11-09/`:**
  - `SparkGap_build1_trigger-board-revC_2026-11-30.zip`:
    - the board, project and design rules
    - netlist, BOM (Datasheet column), parts JSON and CPL
    - Gerbers and drills (`fab_trigger_revC/`), DRC report, renders
    - the scripts that made them, the routing record, and the routing steps
  - `SparkGap_build1_PCBWay-order_2026-11-29.zip`: both boards' order packages and the order note.
- The work-in-progress zip of 12:30 is in Archive as `SparkGap_build1_trigger-board-revC_2026-11-30_WIP_rev0.zip`.
- The repo `EdgerEquals/spark-gap-module` has the same files.

## 7. Open

- Danny's go-ahead on the order and the quantities.
- The lead between the boards: PH-8 at both ends; its length and wire (base board note §5).
- Firmware for U30 (programmed through TP9–TP13).
- The 3D viewer and the parts list, updated for RevC.
