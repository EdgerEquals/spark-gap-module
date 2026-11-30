"""Merge same-net vias that sit closer than the hole-to-hole rule: keep the first, move the second's track
ends onto it, delete the second (Claude, 2026-11-10).   python3 merge_vias.py board.kicad_pcb"""
import sys, math, pcbnew
from maze_route import save_keep_classes
path = sys.argv[1]
b = pcbnew.LoadBoard(path); mm = pcbnew.ToMM
vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
gone, n = set(), 0
for i, a in enumerate(vias):
    if id(a) in gone:
        continue
    for c in vias[i + 1:]:
        if id(c) in gone or c.GetNetname() != a.GetNetname():
            continue
        pa, pc = a.GetPosition(), c.GetPosition()
        gap = math.hypot(mm(pa.x - pc.x), mm(pa.y - pc.y)) - (mm(a.GetDrill()) + mm(c.GetDrill())) / 2
        if gap < 0.25:
            for t in b.GetTracks():
                if t.GetClass() == "PCB_VIA" or t.GetNetname() != c.GetNetname():
                    continue
                if t.GetStart() == pc:
                    t.SetStart(pa)
                if t.GetEnd() == pc:
                    t.SetEnd(pa)
            b.Remove(c); gone.add(id(c)); n += 1
save_keep_classes(path, b)
print("merged vias:", n)
