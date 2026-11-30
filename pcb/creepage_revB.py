"""Minimum copper spacing between the isolated (seat-potential) domain and everything else.
Pads are taken as their bounding boxes, so the figure is conservative (real spacing >= reported)."""
import pcbnew
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
ISO = {"ISO_GND","ISO_15V","ISO_3V3","ISO_NEG5","TRIG_ISO","CHG_EN_ISO","CHG_PWM_ISO","CHG_DONE_ISO"}
b = pcbnew.LoadBoard("base_board_revB.kicad_pcb")
mm = pcbnew.ToMM
res = {}
for layer, lname in ((pcbnew.F_Cu, "F.Cu"), (pcbnew.B_Cu, "B.Cu")):
    iso, gnd = [], []
    for t in b.GetTracks():
        if not t.IsOnLayer(layer) or not t.GetNetname(): continue
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition(); g = LineString([(mm(p.x), mm(p.y)), (mm(p.x)+1e-4, mm(p.y))]).buffer(mm(t.GetWidth())/2)
        else:
            g = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth())/2)
        (iso if t.GetNetname() in ISO else gnd).append(g)
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if not p.IsOnLayer(layer) or not p.GetNetname(): continue
            bb = p.GetBoundingBox()
            g = box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
            (iso if p.GetNetname() in ISO else gnd).append(g)
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(layer): continue
        fill = z.GetFilledPolysList(layer)
        for i in range(fill.OutlineCount()):
            o = fill.Outline(i)
            pts = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
            (iso if z.GetNetname() in ISO else gnd).append(Polygon(pts).buffer(0))
    res[lname] = round(unary_union(iso).distance(unary_union(gnd)), 2)
print("min copper spacing across the barrier (mm, conservative):", res)
