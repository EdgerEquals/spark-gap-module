#!/bin/sh
# Fabrication outputs for trigger board RevC (kicad-cli, KiCad 7). Origin: the board centre (aux origin 100, 100).
set -e
B=trigger_board_revC.kicad_pcb
mkdir -p fab_trigger_revC
rm -f fab_trigger_revC/*
kicad-cli pcb export gerbers -o fab_trigger_revC/ -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts \
    --subtract-soldermask --use-drill-file-origin $B
kicad-cli pcb export drill -o fab_trigger_revC/ --format excellon --drill-origin plot --excellon-separate-th \
    --excellon-units mm --generate-map --map-format gerberx2 $B
kicad-cli pcb export pos -o trigger_board_revC_CPL.csv --format csv --units mm --side both --use-drill-file-origin $B
for side in F B; do
    if [ $side = F ]; then L=F.Cu,F.Silkscreen,F.Mask,Edge.Cuts; else L=B.Cu,B.Silkscreen,B.Mask,Edge.Cuts; fi
    kicad-cli pcb export svg -o trigger_revC_render_$side.svg -l $L --page-size-mode 2 --exclude-drawing-sheet \
        $( [ $side = B ] && echo --mirror ) $B
    rsvg-convert -w 1600 -b white trigger_revC_render_$side.svg -o trigger_revC_render_$side.png
done
ls -la fab_trigger_revC trigger_board_revC_CPL.csv
