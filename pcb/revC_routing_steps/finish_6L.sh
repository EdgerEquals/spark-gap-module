#!/bin/bash
# Trigger board RevC, 6 layers: from the forced-routed board to the finished board (2026-11-30). Run in pcb/.
set -e
W=trigger_revC_work/trigger_board_revC_6L_forced_TRIGJ-open_2026-11-30.kicad_pcb
python3 revC_routing_steps/fix_trigj_6L.py $W trigger_board_revC.kicad_pcb 2>&1 | grep -v "memory leak"
cp trigger_revC_work/trigger_board_revC_6L_best_routed_2026-11-30.kicad_pro trigger_board_revC.kicad_pro   # net classes
python3 layout_trigger_board_revC.py finish 2>&1 | grep -v "memory leak" | tail -2
# dangling copper: take a piece up only if nothing becomes unconnected; repeat until none can go
python3 revC_routing_steps/dedangle.py trigger_board_revC.kicad_pcb 2>&1 | grep -v "memory leak" | tail -3
# the pieces that carry a joint part-way along and run on past it: cut back to the joint
python3 revC_routing_steps/trim_dangling_ends.py trigger_board_revC.kicad_pcb "TRIG,-24.85,10.65,-28.45,8.35" \
  "TB_3V3,-23.45,17.45,-23.25,10.15" "VSET,-22.75,33.85,-13.35,38.15" "FULL,-21.55,14.75,-28.45,9.35" \
  "TRIG_N,-10.25,14.45,-11.25,11.95" 2>&1 | grep -v "memory leak"
python3 revC_routing_steps/trim_by_hand_6L.py 2>&1 | grep -v "memory leak"     # CHG_EN_J and CHG_DONE_J
cp trigger_revC_work/trigger_board_revC_6L_best_routed_2026-11-30.kicad_pro trigger_board_revC.kicad_pro
python3 layout_trigger_board_revC.py finish 2>&1 | grep -v "memory leak" | tail -2   # pours and silk again on the cleaned copper
python3 run_drc.py trigger_board_revC.kicad_pcb | tail -2; cp drc.rpt trigger_board_revC_drc.rpt
python3 hv_check_revC.py 2>&1 | grep -v "memory leak"
