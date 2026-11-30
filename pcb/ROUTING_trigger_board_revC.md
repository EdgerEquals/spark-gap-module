# How the trigger board RevC copper was made (2026-11-29 to 30; finished 2026-11-30)

RevC is RevB's routed board with the gap-sensing parts added. The routed board file `trigger_board_revC.kicad_pcb` is the source of truth for copper. The steps below reproduce how it was made.

1. `python3 gen_trigger_board_revC.py`: netlist, BOM with a Datasheet column (plus the HV harness), parts JSON, ERC.
2. `python3 make_fp_revC.py`: adds `SPACER_RING_5mm` (X4) and `SMDIP-5_W9.53mm_AQV258` (U32) to SparkGap.pretty. X4's courtyard was redrawn on 2026-11-30 as one closed outline (circle plus tab). It had been an open circle with three lines, which DRC reported as a malformed courtyard.
3. `eco_apply.py`: brings the 37 new parts into RevB's routed board (parked) → `/tmp/tb_eco.kicad_pcb`.
4. `python3 layout_trigger_board_revC.py place`:
   - places the new parts (CHAIN, FIXED_PLACE, test pads, GREEDY)
   - keeps the RESERVE corridors clear
   - takes up the RevB tracks the new parts land on
   - writes `route_nets_revC.txt`
5. Before routing (`/tmp/prep11.py`; Claude, 2026-11-30):
   - X4 is swapped for the library footprint with the closed courtyard.
   - HV_BUS is pre-routed on In2 and locked: D2's via at (−10.55, 27.25), west to RevB's In2 run toward D3 at (−26.25, 13.15), and east to RevB's via at (10.45, 27.95). RevB took this bus along the bottom face, where U32 and the divider now sit. The unlocked copper the pre-route crosses is taken up.
   - Every 300 V net's copper is locked (HV_CAP, COIL_PRI, DIV_D1, DIVOVP_D1, HV_BUS, BOOST_SW, SWS_D1, HV_SEC).
   - The ISO_GND pours on F and B are taken off; the In1 plane stays. The router counts a pad touching any ISO_GND copper as joined. Old outer pours from RevB therefore hid ground pads that had lost their via, and these showed as open once the pours were filled again. `finish` pours F and B again.
6. CMD_J and DATA_J (J1 pins 7 and 8 to R60 and R61 beside U30) cross the whole board, about 115 mm each. They are routed first and on their own (`maze_route.py`, default mode, one forced round: it took up only VCS), then locked.
7. Everything else: `MAZE_MODE=negotiate MAZE_LAYERS=F.Cu,In2.Cu,B.Cu MAZE_HALF=51 MAZE_REDGE=50 MAZE_PLANE=ISO_GND:In1.Cu MAZE_HIST_W=1.0 MAZE_PRES_GROWTH=1.4 MAZE_PRES_MAX=3000 MAZE_ITERS=70 MAZE_PLATEAU=16 python3 maze_route.py trigger_board_revC.kicad_pcb <nets>`, with ISO_GND last.
8. `python3 layout_trigger_board_revC.py finish`:
   - ISO_GND pours on F, In1 and B
   - reference designators and the RevC silkscreen: J1's pinout line, X4, a label beside each SWD pad (TP9–TP13, whose reference designators are hidden), GAP SENSE
   - fill
   - solid connection on any ground pad left with one thermal spoke
9. Checks:
   - KiCad DRC with `trigger_board_revC.kicad_dru` (2 oz outer: 8 mil space, 7 mil track and via ring)
   - `hv_check_revC.py`: HV pads, the 300 V nets including X4's ring, the divider chain and U32's output, the bolt keep-outs and the bank strip

What did not work (kept so it is not tried again):
- Routing all 44 nets at once from the placed board, with RevB's 300 V copper free to move. The router rerouted HV_BUS, HV_CAP1, DIVOVP_D1 and VDIV_OVP and left four nets open. RevB's 300 V routing had been checked against the bank strip and the keep-outs, so from then on it is locked.
- R79 at its first, greedy spot (beside R74): it sat on channel 2's RevB DIV2_D1 route, which then could not be routed again at 1.0 mm. R79 is now fixed at (−21.0, 29.8), and the RESERVE corridor keeps the other new parts off that route.
- U32 at y 23.0: its pin 4 (BUSBAR_SENSE) sat 0.42 mm from the HV_BUS via by D2, so the bus could not leave D2. U32 is now at y 22.3 and the divider row at y 16.7.
- Locking all of RevB's ground fan-out vias: the router then had no room and left 7 to 14 nets open.

## 2026-11-30: six layers (Danny 11:52 "6 layers (Recommended)")

- The board becomes F / In1 (solid ISO_GND plane) / In2 / In3 / In4 / B. Every rule area that covered In2 now covers In3 and In4 as well (`/tmp/prep14b.py` logic: SetCopperLayerCount(6), extend rule areas).
- Placement changes before routing:
  - U32 at y 22.3; its outputs are swapped (pin 6 BUSBAR_SENSE, pin 4 TOUCH_SW).
  - The divider row is at y 16.7.
  - U30 is turned 90° at (−26.5, 34.5).
  - R79 is fixed at (−21.0, 29.8).
  - RESERVE corridors.
- **Locking:**
  - RevB's copper is locked wherever the new parts did not take it up. The router joins the pieces.
  - Freeing all of RevB's low-voltage copper made things worse: rerouted nets lost RevB's tight escapes (TB_3V3 at R30 and U19, VDIV2 at R16), which the grid plus margin cannot redraw.
- **Router:**
  - `MAZE_6L=1 MAZE_LAYERS=F.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu`, negotiate mode.
  - `MAZE_OUTER_MIN=0.2032` enforces the 2 oz outer spacing. It boxed in some RevB fine-pitch pins, so the runs so far are without it, and the DRC with `trigger_board_revC.kicad_dru` decides.
- **Best negotiated run:** 4 nets open and 1 clash after clean-up (CNT_Q5, TB_NRST, TB_SWDIO, TOUCH_LED; TRIG_J). They are round J1 and the U30 cluster.
- Freeing RevB's copper within 6 mm of J1 (`unlock_local.py`) reached 6 clashes and then stopped. Not used.

## 2026-11-30 afternoon: finished

From the best negotiated run (`trigger_revC_work/trigger_board_revC_6L_best_routed_2026-11-30.kicad_pcb`):

1. TB_NRST, TB_SWDIO, TOUCH_LED and CNT_Q5 were routed one at a time in the default mode with forced rounds (`MAZE_ROUNDS`; a forced round may take up other nets' unlocked copper, which are then routed again). All four joined. CNT_Q5 was then locked.
2. TRIG_J stayed open → `trigger_revC_work/trigger_board_revC_6L_forced_TRIGJ-open_2026-11-30.kicad_pcb`.
   - Cause: RevB joined TRIG_J's bottom stub at R1.1 to its In2 run with a via at (−27.05, 4.65). Placement had taken that via up, because it is 0.13 mm from the new test pad TP9 on the top face. The forced CNT_Q5 route then put its own via next to the spot.
   - Fix (`revC_routing_steps/fix_trigj_6L.py`): CNT_Q5's forced via and stubs out; RevB's CNT_Q5 via back at its own junction (−26.48, 3.85); TRIG_J's via at (−27.2, 4.62), 0.24 mm from TP9, with a 0.15 mm In2 link to RevB's run.
   - The same script takes out one of two stacked ISO_GND vias at (−28.65, 29.85 / 30.15), whose holes were 0.3 mm apart.
3. `finish`, then dangling copper (`revC_routing_steps/dedangle.py`): each dangling track is taken up only if nothing becomes unconnected, and the pass repeats until it changes nothing. 33 pieces went, among them RevB's old bottom HV_BUS piece at (6.45, 29.75) and a dead CHG_EN_N branch on In2 and In3 (15 tracks and a via).
4. Seven dangling tracks carry a joint part-way along. They were cut back to the joint (`trim_dangling_ends.py`, five; `trim_by_hand_6L.py`, CHG_EN_J and CHG_DONE_J).
5. `finish` again, so the pours and the silkscreen are made on the cleaned copper.

`revC_routing_steps/finish_6L.sh` runs steps 2 to 5 and the checks. Run again from the saved board in a copy of `pcb/`, it gave the same copper (1804 tracks and vias, none different).

**Silkscreen (in `finish`):**
- Text boxes are now measured from the stroke font. RevB's estimate (0.78 × size per character) ran up to 3 mm short, so some labels ran onto pads.
- J1's eight pin names did not fit beside J1: vias and parts fill both faces there. The pinout is one line, "J1: 15V 0V TRG EN PWM DONE CMD DATA", on the top face at (31.8, 12.2), 37 mm from J1's centre. That is the nearest place it fits.
- TP9–TP13 have their function beside each pad (3V3, DIO, CLK, RST, 0V) and "SWD" above the column. Their TP reference designators are hidden.
- All text is 0.8 mm or larger.

**Result:**
- KiCad DRC with `trigger_board_revC.kicad_dru`: 0 unconnected; no clearance, track, ring, hole or dangling items. It still reports 199 library-path warnings, 13 silkscreen-over-copper and 11 silkscreen-overlap items (reference designators against footprint outlines; RevB had 10 and 9), and the 2 courtyard overlaps RevB had (gas ports P1 and P2 against the seat X1, which are holes). Report: `trigger_board_revC_drc.rpt`.
- `hv_check_revC.py` (now over all six copper layers, and not counting the plain bolt holes as copper): HV pads 10.03 mm; 300 V nets 1.00 mm; the X4 ring and the divider chain 1.00 mm; bolt keep-outs 5.51 mm with the X4 ring on its own bolt; bank strip as RevB.
- 320 vias (304 at 0.76/0.4 mm, 16 HV300 at 0.8/0.4 mm), all tented. Track on F 0.99 m, In2 1.28 m, In3 0.20 m, In4 0.45 m, B 0.99 m.
