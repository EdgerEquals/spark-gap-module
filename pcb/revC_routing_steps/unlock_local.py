import sys, re, pcbnew
from shapely.geometry import Point, LineString
src, dst = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
plan = lambda v: (pcbnew.ToMM(v.x) - 100, 100 - pcbnew.ToMM(v.y))
HV = re.compile(r"HV_CAP\d|COIL_PRI\d|DIV\d_D1|DIVOVP_D1|HV_BUS|BOOST_SW|SWS_D1|HV_SEC\d")
centres = []
for ref in ("J1",):
    centres += [Point(plan(p.GetPosition())) for p in b.FindFootprintByReference(ref).Pads()]
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() == "CNT_Q5": centres.append(Point(plan(p.GetPosition())))
R = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0
nets = set(); n = 0
for t in b.GetTracks():
    nm = t.GetNetname()
    if not t.IsLocked() or HV.fullmatch(nm) or nm == "ISO_GND": continue
    g = Point(plan(t.GetPosition())) if t.GetClass() == "PCB_VIA" else LineString([plan(t.GetStart()), plan(t.GetEnd())])
    if any(g.distance(c) < R for c in centres):
        t.SetLocked(False); nets.add(nm); n += 1
pcbnew.SaveBoard(dst, b)
print("unlocked", n, "items of", len(nets), "nets")
old = open('/tmp/route14_nets.txt').read().split()
order = [x for x in old if x != "ISO_GND"] + sorted(nets - set(old)) + ["ISO_GND"]
open('/tmp/route21_nets.txt', 'w').write(" ".join(order)); print(len(order), "nets to route")
