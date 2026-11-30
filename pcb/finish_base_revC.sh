#!/bin/bash
# Base board RevC: from the routed board without pours to the finished board (pours, silk, stub trim, stitching, mark), then DRC.
set -e
cp base_revC_work/base_board_revC_routed_nopour_PH_2026-11-30.kicad_pcb base_board_revC.kicad_pcb   # J5 PH-8 since 2026-11-30 (base_revC_work/j5_ph.sh)
python3 layout_base_board_revC.py finish 2>&1 | grep -v "memory leak" | tail -1
python3 trim_cc2_stub.py 2>&1 | grep -v "memory leak"
python3 stitch_vias.py base_board_revC.kicad_pcb GND,ISO_GND,USB_GND 6 2>&1 | grep -v "memory leak"
python3 add_mark.py base_board_revC.kicad_pcb B 145.9 78.625 ../logo/vignette_base_underside.npy 2>&1 | grep -v "memory leak"
python3 run_drc.py base_board_revC.kicad_pcb | tail -2; cp drc.rpt base_board_revC_drc.rpt
python3 creepage_revC.py 2>&1 | grep -v "memory leak"
