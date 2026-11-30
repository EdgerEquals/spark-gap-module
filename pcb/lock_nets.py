"""Lock (or unlock) every track and via of the named nets, keeping the project's net-class patterns (Claude, 2026-11-10).
    python3 lock_nets.py board.kicad_pcb [--unlock] NET ..."""
import sys, pcbnew
sys.path.insert(0, "/home/claude/sg/pcb")
from maze_route import save_keep_classes
path = sys.argv[1]; unlock = "--unlock" in sys.argv; nets = set(a for a in sys.argv[2:] if a != "--unlock")
b = pcbnew.LoadBoard(path); n = 0
for t in b.GetTracks():
    if t.GetNetname() in nets:
        t.SetLocked(not unlock); n += 1
save_keep_classes(path, b)
print(("unlocked" if unlock else "locked"), n)
