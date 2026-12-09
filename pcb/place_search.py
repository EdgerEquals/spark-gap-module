"""Find legal spots for small SMD parts on a routed board (Claude, 2026-12-09, trigger board RevE).
A spot is legal when the part's courtyard keeps GAP from every other courtyard on its side, stays inside the outline
less EDGE, avoids every rule area on its copper layer, and its pads keep CLR from copper of other nets on that layer
(tracks, vias, pads, holes). Pads may land on copper of their own net. Lower cost = nearer the targets.
"""
import math, pcbnew
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
T, MM = pcbnew.ToMM, pcbnew.FromMM
GAP, EDGE, CLR = 0.15, 0.5, 0.25

def poly_of(shape):
    out = []
    for i in range(shape.OutlineCount()):
        o = shape.Outline(i)
        pts = [(T(o.CPoint(k).x), T(o.CPoint(k).y)) for k in range(o.PointCount())]
        if len(pts) >= 3: out.append(Polygon(pts).buffer(0))
    return unary_union(out) if out else Polygon()

def outline(b):
    ps = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ps); return poly_of(ps)

def pad_poly(p, layer):
    ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, layer, 0, MM(0.005)); return poly_of(ps)

def copper(b, layer):
    """[(net, geometry)] on one copper layer, holes included as netless."""
    items = []
    for t in b.GetTracks():
        n = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            items.append((n, Point(T(t.GetPosition().x), T(t.GetPosition().y)).buffer(T(t.GetWidth()) / 2)))
        elif t.GetLayer() == layer:
            items.append((n, LineString([(T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y))]).buffer(T(t.GetWidth()) / 2)))
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(layer):
                items.append((p.GetNetname(), pad_poly(p, layer)))
            if p.GetDrillSize().x > 0:
                items.append(("__hole", Point(T(p.GetPosition().x), T(p.GetPosition().y)).buffer(T(p.GetDrillSize().x) / 2 + 0.1)))
    return items

def rule_areas(b, layer):
    """Rule areas that forbid parts or pads (a no-tracks or no-vias area does not stop a part sitting there)."""
    return [poly_of(z.Outline()) for z in b.Zones() if z.GetIsRuleArea() and z.IsOnLayer(layer)
            and (z.GetDoNotAllowFootprints() or z.GetDoNotAllowPads() or z.GetDoNotAllowTracks())]   # no-track areas: a pad there could not be reached

def courtyards(b, side, skip):
    out = []
    for f in b.GetFootprints():
        if f.GetReference() in skip or f.IsFlipped() != (side == "B"):
            continue
        out.append(poly_of(f.GetCourtyard(pcbnew.B_CrtYd if side == "B" else pcbnew.F_CrtYd)))
    return out

def search(b, fp, box_, targets, rots=(0, 90, 180, 270), step=0.25, side="F", extra_obst=(), weights=None):
    """targets: {pad number: (x, y)} the pad should be near. Returns sorted [(cost, x, y, rot)]."""
    layer = pcbnew.B_Cu if side == "B" else pcbnew.F_Cu
    edge = outline(b).buffer(-EDGE)
    cy = [c for c in courtyards(b, side, {fp.GetReference()}) if not c.is_empty] + list(extra_obst)
    cu = copper(b, layer); ra = rule_areas(b, layer)
    res = []
    x0, y0, x1, y1 = box_
    for rot in rots:
        fp.SetOrientationDegrees(rot); fp.SetPosition(pcbnew.VECTOR2I(0, 0))
        c0 = poly_of(fp.GetCourtyard(pcbnew.F_CrtYd)) if not fp.IsFlipped() else poly_of(fp.GetCourtyard(pcbnew.B_CrtYd))
        pads0 = [(p.GetNumber(), p.GetNetname(), pad_poly(p, layer)) for p in fp.Pads()]
        from shapely import affinity
        nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
        for i in range(nx):
            for j in range(ny):
                x, y = x0 + i * step, y0 + j * step
                c = affinity.translate(c0, x, y)
                if not edge.contains(c) or any(c.distance(o) < GAP for o in cy) or any(c.intersects(r) for r in ra):
                    continue
                ok = True
                for num, net, pg in pads0:
                    g = affinity.translate(pg, x, y)
                    for n2, g2 in cu:
                        if n2 != net and g.distance(g2) < CLR:
                            ok = False; break
                    if not ok: break
                if not ok:
                    continue
                cost = 0.0
                for num, net, pg in pads0:
                    if num in targets:
                        cx, cy_ = pg.centroid.x + x, pg.centroid.y + y
                        cost += (weights or {}).get(num, 1.0) * math.hypot(cx - targets[num][0], cy_ - targets[num][1])
                res.append((round(cost, 3), round(x, 3), round(y, 3), rot))
    res.sort()
    return res
