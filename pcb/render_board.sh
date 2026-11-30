#!/bin/bash
# render_board.sh BOARD.kicad_pcb PREFIX : PNG renders of each face, silkscreen drawn over the copper (kicad-cli's SVG
# puts it underneath). Claude 2026-11-29.
B=$1; P=$2
for side in F B; do
    M=$( [ $side = B ] && echo --mirror )
    kicad-cli pcb export svg -o /tmp/r_cu.svg -l $side.Cu,$side.Mask,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet $M $B > /dev/null
    kicad-cli pcb export svg -o /tmp/r_silk.svg -l $side.Silkscreen,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet $M $B > /dev/null
    rsvg-convert -w 1600 /tmp/r_cu.svg -o /tmp/r_cu.png
    rsvg-convert -w 1600 /tmp/r_silk.svg -o /tmp/r_silk.png
    python3 - "$P"_render_$side.png <<'PY'
import sys
from PIL import Image
a = Image.open("/tmp/r_cu.png").convert("RGBA"); s = Image.open("/tmp/r_silk.png").convert("RGBA")
bg = Image.new("RGBA", a.size, (255, 255, 255, 255)); bg.alpha_composite(a); bg.alpha_composite(s)
bg.convert("RGB").save(sys.argv[1])
PY
done
