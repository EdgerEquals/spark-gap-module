"""Import a session into a copy of the placed board (no pours) and report the open connections. Claude 2026-11-29."""
import sys, pcbnew, re, shutil, os, gc, traceback
gc.disable()
from ses_import import import_ses
src, ses = sys.argv[1], sys.argv[2]
try:
  pass
except Exception: pass
tmp = "/tmp/eval_" + os.path.basename(os.path.dirname(os.path.abspath(ses))) + ".kicad_pcb"
b = pcbnew.LoadBoard(src)
for t in [t for t in b.GetTracks() if not t.IsLocked()]:
    b.Remove(t)
import_ses(b, ses)
pcbnew.SaveBoard(tmp, b)
b = pcbnew.LoadBoard(tmp)
pcbnew.WriteDRCReport(b, tmp + ".rpt", pcbnew.EDA_UNITS_MILLIMETRES, True)
t = open(tmp + ".rpt").read()
print(ses, re.findall(r"Found \d+ unconnected", t))
for blk in re.split(r"\n(?=\[)", t):
    if blk.startswith("[unconnected"):
        l = blk.split("\n"); print("   ", l[2].strip()[:70], "||", l[3].strip()[:70])

sys.stdout.flush(); os._exit(0)
