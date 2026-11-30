#!/bin/bash
# usage: eval_ses.sh SES  -> imports into base_board_revC (no pours) and prints open connections
cp "$1" base_board_revC.ses
python3 layout_base_board_revC.py import 2>&1 | grep -v "memory leak"
python3 - <<'PY' 2>&1 | grep -v "memory leak"
import pcbnew, re
b = pcbnew.LoadBoard("base_board_revC.kicad_pcb")
pcbnew.WriteDRCReport(b, "/tmp/ev.rpt", pcbnew.EDA_UNITS_MILLIMETRES, True)
t = open("/tmp/ev.rpt").read()
print(re.findall(r"Found \d+ unconnected", t))
for blk in re.split(r"\n(?=\[)", t):
    if blk.startswith("[unconnected"):
        l = blk.split("\n"); print("   ", l[2].strip()[:75], "||", l[3].strip()[:75])
PY
