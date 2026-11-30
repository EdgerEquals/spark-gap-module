"""Stitching vias for a 2-layer board's ground pours: every pour island too small to reach a pad of its net on its own
layer gets a via to the other layer's connected pour, so the copper stays instead of being removed. Claude, 2026-11-29.

    python3 stitch_vias.py board.kicad_pcb NET[,NET...] [min_area_mm2]
Vias 0.6 / 0.3 mm. A via goes only where it sits 0.35 mm inside both layers' pour (so every clearance already holds)
and outside every rule area that forbids vias. Run after the pours exist; refills and saves."""
import sys, gc, pcbnew
gc.disable()
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
sys.path.insert(0, ".")
from maze_route import save_keep_classes
fn, nets = sys.argv[1], sys.argv[2].split(",")
amin = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0
mm = pcbnew.ToMM
b = pcbnew.LoadBoard(fn)
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)

def polys(sps):
    out = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i)
        pts = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
        holes = [[(mm(sps.Hole(i, h).CPoint(k).x), mm(sps.Hole(i, h).CPoint(k).y)) for k in range(sps.Hole(i, h).PointCount())]
                 for h in range(sps.HoleCount(i))]
        if len(pts) > 2:
            out.append(Polygon(pts, holes).buffer(0))
    return out

no_via = []
for z in b.Zones():
    if z.GetIsRuleArea() and z.GetDoNotAllowVias():
        o = z.Outline().Outline(0)
        no_via.append(Polygon([(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]).buffer(0.5))
no_via = unary_union(no_via) if no_via else Polygon()

def fill(keep_islands):
    for z in b.Zones():
        if not z.GetIsRuleArea():
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER if keep_islands else pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())

added = 0
for rnd in range(3):
    fill(True)
    new = 0
    for net in nets:
        anchors = {L: [] for L in LAYERS}           # copper of this net that is not pour: pads, tracks, vias
        for fp in b.GetFootprints():
            for q in fp.Pads():
                if q.GetNetname() == net:
                    o = q.GetEffectivePolygon().Outline(0)
                    g = Polygon([(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]).buffer(0)
                    for L in LAYERS:
                        if q.IsOnLayer(L):
                            anchors[L].append(g)
        for t in b.GetTracks():
            if t.GetNetname() != net:
                continue
            if t.Type() == pcbnew.PCB_VIA_T:
                p = t.GetPosition(); g = Point(mm(p.x), mm(p.y)).buffer(mm(t.GetWidth()) / 2)
                for L in LAYERS:
                    anchors[L].append(g)
            else:
                from shapely.geometry import LineString
                g = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)
                anchors[t.GetLayer()].append(g)
        A = {L: unary_union(v) for L, v in anchors.items()}
        fills = {L: [] for L in LAYERS}
        for z in b.Zones():
            if z.GetIsRuleArea() or z.GetNetname() != net:
                continue
            for L in LAYERS:
                if z.IsOnLayer(L):
                    fills[L] += polys(z.GetFilledPolysList(L))
        conn = {L: unary_union([p for p in fills[L] if p.intersects(A[L])]) for L in LAYERS}
        for L in LAYERS:
            other = LAYERS[1] if L == LAYERS[0] else LAYERS[0]
            for p in fills[L]:
                if p.area < amin or p.intersects(A[L]):
                    continue
                spot = p.buffer(-0.35 - 0.3).intersection(conn[other].buffer(-0.35 - 0.3)).difference(no_via)
                if spot.is_empty:
                    continue
                pt = spot.representative_point()
                v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(pt.x), pcbnew.FromMM(pt.y)))
                v.SetWidth(pcbnew.FromMM(0.6)); v.SetDrill(pcbnew.FromMM(0.3)); v.SetNet(b.FindNet(net)); b.Add(v)
                new += 1
    added += new
    print("round", rnd, "vias added", new)
    if not new:
        break
fill(False)
save_keep_classes(fn, b)
print("stitching vias:", added)
sys.stdout.flush()
import os; os._exit(0)
