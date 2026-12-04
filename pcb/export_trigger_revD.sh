#!/bin/sh
# Fabrication outputs for trigger board RevD (kicad-cli, KiCad 7), 6 layers at 1.6 mm with a specified stack (Danny 2026-12-03 19:17, 2026-12-04 12:31).
# Origin: the board centre (aux origin 100, 100).
set -e
B=trigger_board_revD.kicad_pcb
mkdir -p fab_trigger_revD
rm -f fab_trigger_revD/*
kicad-cli pcb export gerbers -o fab_trigger_revD/ -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts \
    --subtract-soldermask --use-drill-file-origin $B
kicad-cli pcb export drill -o fab_trigger_revD/ --format excellon --drill-origin plot --excellon-separate-th \
    --excellon-units mm --generate-map --map-format gerberx2 $B
kicad-cli pcb export pos -o trigger_board_revD_CPL.csv --format csv --units mm --side both --use-drill-file-origin $B
for side in F B; do
    if [ $side = F ]; then L=F.Cu,F.Silkscreen,F.Mask,Edge.Cuts; else L=B.Cu,B.Silkscreen,B.Mask,Edge.Cuts; fi
    kicad-cli pcb export svg -o trigger_revD_render_$side.svg -l $L --page-size-mode 2 --exclude-drawing-sheet \
        $( [ $side = B ] && echo --mirror ) $B
    rsvg-convert -w 1600 -b white trigger_revD_render_$side.svg -o trigger_revD_render_$side.png
done
for L in In2 In3 In4; do      # the inner signal layers, for review (In1 is the solid ISO_GND plane)
    kicad-cli pcb export svg -o trigger_revD_render_$L.svg -l $L.Cu,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet $B
    rsvg-convert -w 1600 -b white trigger_revD_render_$L.svg -o trigger_revD_render_$L.png
done
ls -la fab_trigger_revD trigger_board_revD_CPL.csv
