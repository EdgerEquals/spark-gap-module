"""Delete unlocked tracks/vias that take part in clearance violations (KiCad DRC), so maze_route.py can redo them.

    python3 rip_violations.py board.kicad_pcb      -> prints the nets touched
"""
import sys, re, pcbnew
from shapely.geometry import Point, LineString
from netclass_pro import fix_pro

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
pcbnew.WriteDRCReport(b, "/tmp/rip_drc.rpt", pcbnew.EDA_UNITS_MILLIMETRES, False)
txt = open("/tmp/rip_drc.rpt").read()
mm = pcbnew.ToMM
hits = []
for blk in re.split(r"\n(?=\[)", txt):
    if not (blk.startswith("[clearance") or blk.startswith("[hole_clearance") or blk.startswith("[copper_edge")
            or blk.startswith("[track_dangling") or blk.startswith("[solder_mask_bridge")):
        continue
    for x, y, kind, net in re.findall(r"@\(([\d.\-]+) mm, ([\d.\-]+) mm\): (Track|Via) \[([^\]]*)\]", blk):
        hits.append((float(x), float(y), kind, net))
dead, nets = set(), set()
for t in list(b.GetTracks()):
    if t.IsLocked():
        continue
    for x, y, kind, net in hits:
        if t.GetNetname() != net:
            continue
        if t.GetClass() == "PCB_VIA":
            if kind == "Via" and Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).distance(Point(x, y)) < 0.02:
                dead.add(t); nets.add(net)
        elif kind == "Track":
            s, e = t.GetStart(), t.GetEnd()
            if LineString([(mm(s.x), mm(s.y)), (mm(e.x), mm(e.y))]).distance(Point(x, y)) < 0.02:
                dead.add(t); nets.add(net)
for t in dead:
    b.Remove(t)
pcbnew.SaveBoard(path, b)
fix_pro(path)
print(len(dead), "items removed; nets:", " ".join(sorted(nets)))
