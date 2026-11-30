# Spark Gap Module, build 1: top-plate trigger board RevC (gap sensing): WORK IN PROGRESS

**Status: routing in progress. Not orderable yet.**

- **Recommended:** Claude's design.
- **Adopted:** 6 layers (Danny, 2026-11-30 11:52).
- **Not done yet:** routing, DRC, HV spacing check, fab outputs.
- Nothing measured.

Filed by Claude (Drive-connected room, Spark Gap thread), 2026-11-30, about 12:30 AWST.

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
  - The base board's J5 is an 8-way XH, so the lead has different housings at its two ends.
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

## 4. Routing so far (`pcb/ROUTING_trigger_board_revC.md`)

- **HV_BUS:** pre-routed on In2 and locked. It runs from D2's via (−10.55, 27.25) west to RevB's In2 run toward D3, and east to RevB's via toward D1. RevB ran this bus on the bottom face, where U32 and the divider now sit.
- **Locked:** all 300 V copper from RevB.
- **Kept and locked where the new parts did not touch it:**
  - RevB's other copper
  - the ground fan-out vias
  - the pad escapes at fine-pitch pins
- **The router:** `maze_route.py` (written for this project), negotiated congestion after McMurchie and Ebeling's PathFinder (1995).
  - It runs on F, In2, In3, In4 and B.
  - New options for six-layer boards: `MAZE_6L`, and `MAZE_OUTER_MIN` for the 8 mil outer spacing that 2 oz copper needs.
- **Result so far:**
  - The best 6-layer run left 4 nets open and 1 clash: CNT_Q5, TB_NRST, TB_SWDIO, TOUCH_LED, TRIG_J.
  - The last run, with RevB's copper round J1 freed to move, was down to 6 clashes when it stopped.
  - On 4 layers, about ten runs never got below 4 open nets; most stalled at 15–30 clashes.
- **Found along the way:** the router routed at 0.15 mm on every layer, while 2 oz outer copper needs 8 mil. RevB was cleaned up after routing (three vias moved). On RevC the DRC with `trigger_board_revC.kicad_dru` decides.

## 5. Still to do on this board

1. Finish routing.
2. Clean up dangling tracks and vias, for example RevB's old bottom-face HV_BUS piece at (6.45, 29.75).
3. `layout_trigger_board_revC.py finish`:
   - ISO_GND pours on F, In1 and B
   - RevC silkscreen: J1's 8 pins, X4, SWD, GAP SENSE
   - fill
4. DRC with the 2 oz rules.
5. `hv_check_revC.py`:
   - HV pads
   - every 300 V net, including X4, the divider chain and U32's output
   - bolt keep-outs, with the X4 ring excepted on its own bolt
   - the bank strip
6. Renders, Gerbers and drills for 6 layers (`export_trigger_revC.sh`), CPL, and the PCBWay package (`pcbway_package.py revC`).
7. The PCBWay quote for 6 layers, 3.2 mm, 2 oz outer and 1 oz inner.
8. The 3D viewer and the parts list, updated for RevC.

## 6. Files (Drive: `build1_drawings_2026-11-09/SparkGap_build1_trigger-board-revC_2026-11-30_WIP.zip`)

- **Boards:**
  - the placed board
  - the 6-layer starting board
  - the best routed state so far
- **Netlist, BOM and parts JSON.**
- **The scripts:**
  - `gen_trigger_board_revC.py`, `make_fp_revC.py`, `eco_apply.py`
  - `layout_trigger_board_revC.py`, `maze_route.py`, `hv_check_revC.py`, `export_trigger_revC.sh`
- **`ROUTING_trigger_board_revC.md`.**
