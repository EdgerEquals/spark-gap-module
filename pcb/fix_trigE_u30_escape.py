"""Trigger board RevE: open U30 pin 15 (NTC_SEAT) (Claude, 2026-12-09).
RevD has an ISO_GND via at (73.35, 60.75), right above U30's pins 15 and 16, with a B.Cu ISO_GND stub from it that
ends at (72.65, 63.05) on nothing (no pad, via or track there; checked here). The via and the dead stub go; the top
pour and the In1 plane keep their other stitching. Pin 15 then gets a short locked escape straight up to y 60.40,
checked against every other net's copper on F.Cu at 0.2032 mm (the 2 oz outer-layer space)."""
import sys, pcbnew
from shapely.geometry import LineString, Point, Polygon
MM, T = pcbnew.FromMM, pcbnew.ToMM
path = sys.argv[1]
b = pcbnew.LoadBoard(path)
near = lambda q, p: abs(T(q.x) - p[0]) < 0.02 and abs(T(q.y) - p[1]) < 0.02
VIA, MID, END = (73.35, 60.75), (73.55, 60.95), (72.65, 63.05)
via = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "ISO_GND" and near(t.GetPosition(), VIA)]
segs = [t for t in b.GetTracks() if t.GetClass() != "PCB_VIA" and t.GetNetname() == "ISO_GND" and t.GetLayer() == pcbnew.B_Cu
        and ((near(t.GetStart(), VIA) and near(t.GetEnd(), MID)) or (near(t.GetStart(), MID) and near(t.GetEnd(), VIA))
             or (near(t.GetStart(), MID) and near(t.GetEnd(), END)) or (near(t.GetStart(), END) and near(t.GetEnd(), MID)))]
assert len(via) == 1 and len(segs) == 2, (len(via), len(segs))
P_END = pcbnew.VECTOR2I(MM(END[0]), MM(END[1]))
seg_ids = {t.m_Uuid.AsString() for t in segs}
others_at_end = [t for t in b.GetTracks() if t.m_Uuid.AsString() not in seg_ids and t.GetNetname() == "ISO_GND" and (
    (t.GetClass() == "PCB_VIA" and t.HitTest(P_END)) or
    (t.GetClass() != "PCB_VIA" and t.GetLayer() == pcbnew.B_Cu and t.HitTest(P_END)))]
pads_at_end = [p for f in b.GetFootprints() for p in f.Pads() if p.IsOnLayer(pcbnew.B_Cu) and p.GetNetname() == "ISO_GND" and p.HitTest(P_END)]
assert not others_at_end and not pads_at_end, "the stub's far end is joined to something"
for t in segs + via:
    b.Delete(t)
print("removed the dead ISO_GND via at", VIA, "and its B.Cu stub to", END)

other = []
for t in b.GetTracks():
    if t.GetNetname() == "NTC_SEAT": continue
    if t.GetClass() == "PCB_VIA":
        other.append(Point(T(t.GetPosition().x), T(t.GetPosition().y)).buffer(T(t.GetWidth()) / 2))
    elif t.GetLayer() == pcbnew.F_Cu:
        other.append(LineString([(T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y))]).buffer(T(t.GetWidth()) / 2))
for f in b.GetFootprints():
    for p in f.Pads():
        if p.IsOnLayer(pcbnew.F_Cu) and p.GetNetname() != "NTC_SEAT":
            ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, pcbnew.F_Cu, 0, MM(0.005)); o = ps.Outline(0)
            other.append(Polygon([(T(o.CPoint(i).x), T(o.CPoint(i).y)) for i in range(o.PointCount())]))
x, y0, y1 = 73.83, 61.95, 60.40
g = LineString([(x, y0), (x, y1)]).buffer(0.1)
d = min(o.distance(g) for o in other)
assert d >= 0.2032, ("escape", d)
s = pcbnew.PCB_TRACK(b); s.SetLayer(pcbnew.F_Cu); s.SetWidth(MM(0.2)); s.SetNet(b.FindNet("NTC_SEAT"))
s.SetStart(pcbnew.VECTOR2I(MM(x), MM(y0))); s.SetEnd(pcbnew.VECTOR2I(MM(x), MM(y1))); s.SetLocked(True); b.Add(s)
print("NTC_SEAT escape from U30 pin 15 up to y", y1, "; nearest other copper", round(d, 3), "mm")
pcbnew.SaveBoard(path, b)
