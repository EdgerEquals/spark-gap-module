"""Independent copper-spacing check on the trigger board RevC (shapely, not KiCad DRC):
HV pad to any other copper; 300 V nets to other nets (RevC adds the busbar sense ring X4, the gap-sense chain
GAP_CH1..7 and the touch switch U32's output); copper inside the bolt keep-outs, except the X4 ring, which is
meant to sit on its bolt; tracks in the bank strip."""
import pcbnew, math, os, sys
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
sys.path.insert(0, "/home/claude/sg"); import frame as F
b = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else "trigger_board_revC.kicad_pcb"); mm = pcbnew.ToMM
import re
OX = OY = 100.0
LAYERS = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu)   # 6 layers (2026-11-30)
def plan(x, y): return (mm(x) - OX, OY - mm(y))
cu = []   # (net, layer, geom)
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            continue                     # a plain hole (the bolt holes): no copper
        o = p.GetEffectivePolygon().Outline(0)
        g = Polygon([plan(o.CPoint(i).x, o.CPoint(i).y) for i in range(o.PointCount())])
        for L in LAYERS:
            if p.IsOnLayer(L): cu.append((p.GetNetname(), L, g))
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        g = Point(plan(t.GetPosition().x, t.GetPosition().y)).buffer(mm(t.GetWidth()) / 2)
        cu += [(t.GetNetname(), L, g) for L in LAYERS]
    else:
        g = LineString([plan(t.GetStart().x, t.GetStart().y), plan(t.GetEnd().x, t.GetEnd().y)]).buffer(mm(t.GetWidth()) / 2)
        cu.append((t.GetNetname(), t.GetLayer(), g))
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for L in LAYERS:
        if not z.IsOnLayer(L): continue
        f = z.GetFilledPolysList(L)
        for i in range(f.OutlineCount()):
            o = f.Outline(i)
            holes = [[plan(f.Hole(i, h).CPoint(k).x, f.Hole(i, h).CPoint(k).y) for k in range(f.Hole(i, h).PointCount())] for h in range(f.HoleCount(i))]
            cu.append((z.GetNetname(), L, Polygon([plan(o.CPoint(k).x, o.CPoint(k).y) for k in range(o.PointCount())], holes).buffer(0)))
def mind(netset, exclude):
    best = (1e9, None)
    for L in LAYERS:
        A = unary_union([g for n, l, g in cu if l == L and n in netset])
        for n, l, g in cu:
            if l == L and n not in netset and n not in exclude and not A.is_empty:
                d = A.distance(g)
                if d < best[0]: best = (d, n)
    return best
nets = {n for n, l, g in cu if n}
bolts = [(F.GLASS_CLAMP_R * math.cos(math.radians(a)), F.GLASS_CLAMP_R * math.sin(math.radians(a))) for a in F.GLASS_CLAMP_ANGLES]
for hvn in sorted(n for n in nets if n.startswith("HV_SEC")):
    hv = mind({hvn}, set())
    hvpad = unary_union([g for n, l, g in cu if n == hvn])
    print(f"{hvn} pad to other copper: {hv[0]:.2f} mm ({hv[1]}); to bolt centres: {min(hvpad.distance(Point(c)) for c in bolts):.2f} mm; "
          f"to the board edge: {F.TOP_PLATE_OD_REVB / 2 - max(math.hypot(x, y) for x, y in hvpad.exterior.coords):.2f} mm")
HV300 = {n for n in nets if re.fullmatch(r"HV_CAP\d|COIL_PRI\d|DIV\d_D1|DIVOVP_D1|HV_BUS|BOOST_SW|SWS_D1|BUSBAR_SENSE|GAP_CH\d|TOUCH_SW|TOUCH_MID", n)}
worst = (1e9, None)
for n in HV300:
    d = mind({n}, set())
    if d[0] < worst[0]: worst = (d[0], f"{n} - {d[1]}")
print(f"300 V nets, worst spacing: {worst[0]:.2f} mm ({worst[1]})")
CHAIN = {n for n in nets if re.fullmatch(r"BUSBAR_SENSE|GAP_CH\d", n)}
d = mind(CHAIN, set())
print(f"busbar sense ring + chain to any other net: {d[0]:.2f} mm ({d[1]})")
low = (1e9, None)
for n in sorted(CHAIN):
    dd = mind({n}, CHAIN)
    if dd[0] < low[0]: low = (dd[0], f"{n} - {dd[1]}")
print(f"chain nodes to non-chain nets, worst: {low[0]:.2f} mm ({low[1]})")
X4 = (0.0, 19.0)
allcu = unary_union([g for n, l, g in cu if n and n != "BUSBAR_SENSE"])
print(f"copper to bolt centres (keep-out 5.5), the X4 ring excluded: {min(allcu.distance(Point(c)) for c in bolts):.2f} mm")
ring = unary_union([g for n, l, g in cu if n == "BUSBAR_SENSE"])
others = [c for c in bolts if math.hypot(c[0] - X4[0], c[1] - X4[1]) > 1]
print(f"X4 ring: bolt it sits on {[round(c, 1) for c in min(bolts, key=lambda c: math.hypot(c[0]-X4[0], c[1]-X4[1]))]}; "
      f"BUSBAR_SENSE copper to the other bolt centres: {min(ring.distance(Point(c)) for c in others):.2f} mm")
R = F.TOP_PLATE_OD_REVB / 2
strip = Polygon([(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for r, a in
                 [(6.8, -12), (R, -12), (R, 12), (6.8, 12)]])
bt = [n for n, l, g in cu if l == pcbnew.B_Cu and n not in ("ISO_GND", "") and g.intersects(strip)]
ft = [n for n, l, g in cu if l == pcbnew.F_Cu and n not in ("ISO_GND", "") and g.intersects(strip)]
print("non-ground copper in the bank strip: bottom", sorted(set(bt)), "; top", sorted(set(ft)))
gnd_b = unary_union([g for n, l, g in cu if l == pcbnew.B_Cu and n == "ISO_GND"]).intersection(strip)
win = [g for n, l, g in cu if l == pcbnew.F_Cu and n not in ("ISO_GND", "") and g.intersects(strip)]
if win:
    u = unary_union(win).intersection(strip)
    rs = [math.hypot(x, y) for x, y in u.exterior.coords] if u.geom_type == "Polygon" else \
         [math.hypot(x, y) for p in u.geoms for x, y in p.exterior.coords]
    print(f"top crossings lie between r {min(rs):.2f} and {max(rs):.2f} mm (window 15.5..19.5)")
print(f"bottom ground copper in the strip: {gnd_b.area:.0f} of {strip.area:.0f} mm2")
os._exit(0)
