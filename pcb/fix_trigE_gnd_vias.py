"""Trigger board RevE: ground vias for the thermistor block (Claude, 2026-12-09).
After routing, three ISO_GND pads sat on pour islands that reach no other ISO_GND copper (KiCad DRC, unconnected
items / starved thermal): RT1 pad 2 (underside, the B.Cu piece between SEL1 and NEED_OK), C61 pad 2 and C62 pad 2 (top,
boxed in by the NTC_COIL and NTC_SEAT tracks at U30). Each gets one ISO_GND via (0.76 / 0.4, as RevD) to the In1
plane, with a short track from the pad, at the nearest spot that keeps 0.2032 mm (the 2 oz outer-layer space) from
every other net's copper on every layer and sits outside every no-via rule area; the pads join the pour solid.
Where no such spot lies within 2.5 mm (RT1: SEL1, NEED_OK and DUMP_GATE1_DRV hem it in, the gasket's no-via circle is
r 15), the via goes inside the pad's own pour piece, which then carries the joint (no track).
    python3 fix_trigE_gnd_vias.py trigger_board_revE.kicad_pcb
"""
import sys, math, pcbnew
from shapely.geometry import Point, LineString, Polygon
import place_search as S
MM, T = pcbnew.FromMM, pcbnew.ToMM
SP, VIA_D, VIA_DRILL, TW = 0.2032, 0.76, 0.40, 0.30
PADS = (("RT1", "2"), ("C61", "2"), ("C62", "2"))
LAYERS = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu)
path = sys.argv[1]
b = pcbnew.LoadBoard(path)
edge = S.outline(b).buffer(-0.5 - VIA_D / 2)
novia = [S.poly_of(z.Outline()) for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]

def items():
    """(net, layer or None for all layers, geometry) of every pad, track and via."""
    out = []
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            out.append((t.GetNetname(), None, Point(T(t.GetPosition().x), T(t.GetPosition().y)).buffer(T(t.GetWidth()) / 2)))
        else:
            out.append((t.GetNetname(), t.GetLayer(), LineString([(T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y))]).buffer(T(t.GetWidth()) / 2)))
    for f in b.GetFootprints():
        for p in f.Pads():
            for L in LAYERS:
                if p.IsOnLayer(L):
                    out.append((p.GetNetname(), L, S.pad_poly(p, L)))
            if p.GetDrillSize().x > 0:
                out.append(("__hole", None, Point(T(p.GetPosition().x), T(p.GetPosition().y)).buffer(T(p.GetDrillSize().x) / 2)))
    return out

F = {f.GetReference(): f for f in b.GetFootprints()}
for ref, num in PADS:
    pad = [p for p in F[ref].Pads() if p.GetNumber() == num][0]
    assert pad.GetNetname() == "ISO_GND"
    pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    L = pcbnew.B_Cu if F[ref].IsFlipped() else pcbnew.F_Cu
    px, py = T(pad.GetPosition().x), T(pad.GetPosition().y)
    its = items()
    best = None
    for i in range(-50, 51):
        for j in range(-50, 51):
            x, y = px + i * 0.05, py + j * 0.05
            d = math.hypot(x - px, y - py)
            if d < 0.6 or (best and d >= best[0]):
                continue
            v = Point(x, y).buffer(VIA_D / 2)
            if not edge.contains(Point(x, y)) or any(v.intersects(r) for r in novia):
                continue
            trk = LineString([(px, py), (x, y)]).buffer(TW / 2)
            ok = True
            for net, lay, g in its:
                if net == "ISO_GND" and net != "__hole":
                    if lay is None and g.distance(v) < 0.2:          # keep apart from other ISO_GND vias
                        ok = False; break
                    continue
                if g.distance(v) < SP or ((lay is None or lay == L) and g.distance(trk) < SP):
                    ok = False; break
            if ok:
                best = (d, x, y)
    piece_only = False
    if not best:                     # inside the pad's own fill piece on its layer
        z = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "ISO_GND" and z.IsOnLayer(L)][0]
        f = z.GetFilledPolysList(L)
        for k in range(f.OutlineCount()):
            o = f.Outline(k)
            pc = Polygon([(T(o.CPoint(q).x), T(o.CPoint(q).y)) for q in range(o.PointCount())]).buffer(0)
            if pc.contains(Point(px, py)):
                break
        inner = pc.buffer(-VIA_D / 2)
        x0, y0, x1, y1 = pc.bounds
        for i in range(int((x1 - x0) / 0.05) + 1):
            for j in range(int((y1 - y0) / 0.05) + 1):
                x, y = x0 + i * 0.05, y0 + j * 0.05
                d = math.hypot(x - px, y - py)
                if (best and d >= best[0]) or not inner.contains(Point(x, y)):
                    continue
                v = Point(x, y).buffer(VIA_D / 2)
                if any(v.intersects(r) for r in novia):
                    continue
                if all(g.distance(v) >= (0.2 if net == "ISO_GND" else SP) for net, lay, g in its if lay is None or lay != L or net != "ISO_GND"):
                    best = (d, x, y)
        piece_only = True
    assert best, f"no via spot for {ref}.{num}"
    d, x, y = best
    via = pcbnew.PCB_VIA(b); via.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); via.SetWidth(MM(VIA_D)); via.SetDrill(MM(VIA_DRILL))
    via.SetNet(pad.GetNet()); b.Add(via)
    if not piece_only:
        t = pcbnew.PCB_TRACK(b); t.SetStart(pad.GetPosition()); t.SetEnd(pcbnew.VECTOR2I(MM(x), MM(y))); t.SetWidth(MM(TW))
        t.SetLayer(L); t.SetNet(pad.GetNet()); b.Add(t)
    print(f"{ref}.{num}: ISO_GND via at ({x:.2f}, {y:.2f}), {d:.2f} mm from the pad, r {math.hypot(x - 100, y - 100):.2f} from the seat's axis",
          "(in the pad's pour piece)" if piece_only else "(track from the pad)")
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
