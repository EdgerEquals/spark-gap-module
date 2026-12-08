#!/bin/sh
# Fabrication outputs for base board RevD (kicad-cli, KiCad 7). Same origin and layers as RevB (export_base_revB.sh).
set -e
B=base_board_revD.kicad_pcb
mkdir -p fab_base_revD
rm -f fab_base_revD/*
kicad-cli pcb export gerbers -o fab_base_revD/ -l F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts \
    --subtract-soldermask --use-drill-file-origin $B
kicad-cli pcb export drill -o fab_base_revD/ --format excellon --drill-origin plot --excellon-separate-th \
    --excellon-units mm --generate-map --map-format gerberx2 $B
kicad-cli pcb export pos -o base_board_revD_CPL.csv --format csv --units mm --side both --use-drill-file-origin $B
for side in F B; do
    if [ $side = F ]; then L=F.Cu,F.Silkscreen,F.Mask,Edge.Cuts; else L=B.Cu,B.Silkscreen,B.Mask,Edge.Cuts; fi
    kicad-cli pcb export svg -o base_revD_render_$side.svg -l $L --page-size-mode 2 --exclude-drawing-sheet \
        $( [ $side = B ] && echo --mirror ) $B
    rsvg-convert -w 1600 -b white base_revD_render_$side.svg -o base_revD_render_$side.png
done
ls -la fab_base_revD base_board_revD_CPL.csv
