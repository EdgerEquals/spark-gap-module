"""Take up J5's nets' tracks that touch the box round J5 (KiCad mm), so the router can rejoin them to the PH pads.
ISO_15V (pin 1, which did not move) and every other net are left alone."""
import pcbnew, sys
from shapely.geometry import box, LineString
b = pcbnew.LoadBoard(sys.argv[1]); j = b.FindFootprintByReference("J5")
nets = {p.GetNetname() for p in j.Pads()} - {"ISO_15V"}
x0, y0, x1, y1 = [float(v) for v in sys.argv[3:7]]
B = box(x0, y0, x1, y1); rm = []
mm = pcbnew.ToMM
for t in b.GetTracks():
    if t.GetNetname() not in nets: continue
    if t.GetClass() == "PCB_VIA":
        if B.contains(LineString([(mm(t.GetPosition().x), mm(t.GetPosition().y))]*2).centroid): rm.append(t)
        continue
    if LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).intersects(B):
        rm.append(t)
for t in rm: b.Remove(t)
print("taken up", len(rm), sorted({t.GetNetname() for t in rm}))
pcbnew.SaveBoard(sys.argv[2], b)
