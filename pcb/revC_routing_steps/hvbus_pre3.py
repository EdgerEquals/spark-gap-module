import sys, re; sys.path.insert(0, "/home/claude/sg/pcb")
import pcbnew, itertools
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
f = lambda v: (round(pcbnew.ToMM(v.x) - 100, 2), round(100 - pcbnew.ToMM(v.y), 2))
b = pcbnew.LoadBoard(sys.argv[1])
L = {pcbnew.F_Cu: "F", pcbnew.In2_Cu: "In2", pcbnew.B_Cu: "B"}
padsF, padsAll, padsTH = [], [], []
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() == "HV_BUS": continue
        o = p.GetEffectivePolygon().Outline(0)
        pg = Polygon([(pcbnew.ToMM(o.CPoint(i).x) - 100, 100 - pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())])
        padsAll.append(pg)
        if p.IsOnLayer(pcbnew.F_Cu): padsF.append(pg)
        if p.GetDrillSize().x > 0: padsTH.append(pg)
lk = {"F": [], "In2": [], "B": [], "all": []}
for t in b.GetTracks():
    if t.GetNetname() == "HV_BUS" or not t.IsLocked(): continue
    if t.GetClass() == "PCB_VIA": lk["all"].append(Point(f(t.GetPosition())).buffer(pcbnew.ToMM(t.GetWidth()) / 2))
    else: lk[L.get(t.GetLayer(), "x")].append(LineString([f(t.GetStart()), f(t.GetEnd())]).buffer(pcbnew.ToMM(t.GetWidth()) / 2))
PF = unary_union(padsF + lk["F"] + lk["all"]); PA = unary_union(padsAll + lk["F"] + lk["In2"] + lk["B"] + lk["all"]); PI = unary_union(padsTH + lk["In2"] + lk["all"])
ra = []
for z in b.Zones():
    if z.GetIsRuleArea() and z.GetDoNotAllowVias():
        o = z.Outline().Outline(0)
        ra.append(Polygon([(pcbnew.ToMM(o.CPoint(i).x) - 100, 100 - pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())]))
RA = unary_union(ra)
D2 = (-12.62, 28.79); J = (-10.55, 27.25)
out = []
for vx, vy in itertools.product([x / 10 for x in range(-220, -10, 2)], [y / 10 for y in range(200, 400, 2)]):
    v = Point(vx, vy).buffer(0.4)
    if PA.distance(v) < 1.05 or RA.intersects(v): continue
    fs = LineString([D2, (vx, vy)]).buffer(0.2); ins = LineString([(vx, vy), J]).buffer(0.2)
    dF = PF.distance(fs) if Point(D2).distance(Point(vx, vy)) > 0.5 else 9
    if dF < 1.05: continue
    if PI.distance(ins) < 1.05: continue
    out.append((round(Point(vx, vy).distance(Point(D2)) + Point(vx, vy).distance(Point(J)), 2), vx, vy))
out.sort(); print(out[:12])
for vx, vy in [(-10.55, 27.25), (-9.5, 27.0), (-9.0, 28.0), (-11.5, 27.8), (-8.0, 27.0)]:
    v = Point(vx, vy).buffer(0.4)
    fs = LineString([D2, (vx, vy)]).buffer(0.2); ins = LineString([(vx, vy), J]).buffer(0.2)
    print((vx, vy), "via-any", round(PA.distance(v), 2), "via in rule area", RA.intersects(v), "Fstub", round(PF.distance(fs), 2), "In2stub", round(PI.distance(ins), 2))
