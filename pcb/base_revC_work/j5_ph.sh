#!/bin/bash
# Base board RevC: J5 from JST XH-8 to PH-8 (Danny 2026-11-30 14:48 "Y"), on the routed board before pours. Run in pcb/.
# Pin 1 stays where it was; pins 2-8 close up from 2.5 to 2.0 mm pitch. J5's nets (not ISO_15V, whose pin did not move)
# are taken up inside the box round J5 and joined again by maze_route.py; nothing else moves.
set -e
W=base_revC_work
python3 $W/swap_j5_ph.py $W/base_board_revC_routed_nopour_XH_2026-11-29.kicad_pcb /tmp/bph.kicad_pcb 159.25 2>&1 | grep -v "memory leak"
python3 $W/rip_j5_box.py /tmp/bph.kicad_pcb /tmp/bph.kicad_pcb 157.5 70.5 178.5 74.0 2>&1 | grep -v "memory leak"
cp base_board_revC.kicad_pro /tmp/bph.kicad_pro
(cd /tmp && MAZE_EDGE_POLY=1 MAZE_HALF=90 MAZE_LAYERS=F.Cu,B.Cu MAZE_NOFORCE=1 \
  python3 /home/claude/sg/pcb/maze_route.py bph.kicad_pcb ISO_GND TRIG_ISO CHG_EN_ISO CHG_PWM_ISO CHG_DONE_ISO CMD_ISO DATA_ISO 2>&1 | grep -v "memory leak" | tail -2)
cp /tmp/bph.kicad_pcb $W/base_board_revC_routed_nopour_PH_2026-11-30.kicad_pcb
