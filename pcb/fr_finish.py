"""Finish a partly routed board with Freerouting (Claude, 2026-11-10).
    python3 fr_finish.py export board.kicad_pcb out.dsn   -> DSN with the existing copper as wiring
    python3 fr_finish.py import board.kicad_pcb in.ses    -> replace every track and via with the session's
"""
import sys, pcbnew
sys.argv_saved = list(sys.argv); sys.argv = [sys.argv[0], "noop"]
import layout_trigger_board_revB as LT
sys.argv = sys.argv_saved
from ses_import import import_ses
from maze_route import save_keep_classes
cmd, path, fn = sys.argv[1:4]
b = pcbnew.LoadBoard(path)
if cmd == "export":
    print("DSN:", pcbnew.ExportSpecctraDSN(b, fn)); LT.fix_dsn(fn, b)
else:
    old = list(b.GetTracks()); nl = sum(1 for t in old if t.IsLocked())
    keep = []
    for t in old:
        keep.append(t); b.Remove(t)
    nt, nv = import_ses(b, fn)
    print("removed", len(old), "(locked", nl, ") imported tracks, vias", nt, nv)
    save_keep_classes(path, b)
