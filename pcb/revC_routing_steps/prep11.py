import sys, re; sys.path.insert(0, "/home/claude/sg/pcb")
import pcbnew
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
MM = pcbnew.FromMM
plan = lambda v: (round(pcbnew.ToMM(v.x) - 100, 3), round(100 - pcbnew.ToMM(v.y), 3))
P = lambda x, y: pcbnew.VECTOR2I(MM(100 + x), MM(100 - y))
b = pcbnew.LoadBoard('/tmp/tb_placed11.kicad_pcb'); keep = []
# X4 with the closed courtyard
old = b.FindFootprintByReference("X4"); pos, ori, net = old.GetPosition(), old.GetOrientation(), old.Pads()[0].GetNet()
new = pcbnew.FootprintLoad("SparkGap.pretty", "SPACER_RING_5mm"); new.SetFPID(pcbnew.LIB_ID("SparkGap", "SPACER_RING_5mm"))
new.SetReference("X4"); new.SetValue(old.GetValue()); new.Reference().SetVisible(old.Reference().IsVisible()); new.Value().SetVisible(False)
b.Add(new); new.SetPosition(pos); new.Flip(pos, False); new.SetOrientation(ori)
for p in new.Pads(): p.SetNet(net)
b.Remove(old); keep.append(old)
# HV_BUS pre-route on In2: D2's via, then west to the In2 run toward D3 and east to the In2 run toward D1
hv = b.FindNet("HV_BUS")
have = [(t.GetClass(), plan(t.GetStart()), plan(t.GetEnd()), t.GetLayer()) for t in b.GetTracks() if t.GetNetname() == "HV_BUS"]
print("HV_BUS near:", [h for h in have if h[1][1] > 5 and h[1][0] < 12])
add = []
def via(x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(MM(0.8)); v.SetDrill(MM(0.4)); v.SetNet(hv); v.SetLocked(True); b.Add(v); add.append(v)
def trk(a, c, layer=pcbnew.In2_Cu):
    t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(MM(0.4)); t.SetLayer(layer); t.SetNet(hv); t.SetLocked(True); b.Add(t); add.append(t)
if not any(h[0] == "PCB_VIA" and h[1] == (-10.55, 27.25) for h in have): via(-10.55, 27.25)
trk((-10.55, 27.25), (-26.25, 13.15))
if not any(h[0] != "PCB_VIA" and {h[1], h[2]} == {(-10.55, 27.25), (-5.65, 26.75)} for h in have): trk((-10.55, 27.25), (-5.65, 26.75))
trk((-5.65, 26.75), (10.45, 27.95))
# copper of other nets the pre-route would break: pads must clear it (report), unlocked copper is taken up
HVP = re.compile(r"HV_CAP\d|COIL_PRI\d|DIV\d_D1|DIVOVP_D1|HV_BUS|BOOST_SW|SWS_D1|HV_SEC\d|BUSBAR_SENSE|GAP_CH\d|TOUCH_SW|TOUCH_MID")
LAY = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)
def geo(t):
    if t.GetClass() == "PCB_VIA":
        return [(L, Point(plan(t.GetPosition())).buffer(pcbnew.ToMM(t.GetWidth()) / 2)) for L in LAY if L != pcbnew.In1_Cu]
    return [(t.GetLayer(), LineString([plan(t.GetStart()), plan(t.GetEnd())]).buffer(pcbnew.ToMM(t.GetWidth()) / 2))]
G = [(L, g) for t in add for L, g in geo(t)]
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() == "HV_BUS": continue
        o = p.GetEffectivePolygon().Outline(0)
        pg = Polygon([plan(o.CPoint(i)) for i in range(o.PointCount())])
        for L, g in G:
            if p.IsOnLayer(L) and pg.distance(g) < 1.0:
                print("PAD TOO CLOSE", fp.GetReference(), p.GetNumber(), p.GetNetname(), round(pg.distance(g), 2))
dead, rip = [], {}
for t in list(b.GetTracks()):
    n = t.GetNetname()
    if n == "HV_BUS" or t in add: continue
    if any(L == L2 and g.distance(g2) < 1.0 + 0.02 for L, g in geo(t) for L2, g2 in G):
        if t.IsLocked(): print("LOCKED TOO CLOSE", n, t.GetClass()); continue
        dead.append(t); rip[n] = rip.get(n, 0) + 1
for t in dead: b.Remove(t); keep.append(t)
print("pre-route items", len(add), "ripped", rip)
# lock the 300 V copper; take the outer pours off (finish pours them again)
HV = re.compile(r"HV_CAP\d|COIL_PRI\d|DIV\d_D1|DIVOVP_D1|HV_BUS|BOOST_SW|SWS_D1|HV_SEC\d")
for t in b.GetTracks():
    if HV.fullmatch(t.GetNetname()): t.SetLocked(True)
for z in list(b.Zones()):
    if not z.GetIsRuleArea() and [b.GetLayerName(l) for l in z.GetLayerSet().Seq()] in (["F.Cu"], ["B.Cu"]):
        b.Remove(z); keep.append(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard('/home/claude/sg/pcb/trigger_board_revC.kicad_pcb', b)
nets = open('/home/claude/sg/pcb/route_nets_revC.txt').read().split()
open('/tmp/route11_nets.txt', 'w').write(" ".join([n for n in nets if n != "ISO_GND"] + sorted(set(rip) - set(nets) - {"ISO_GND"}) + ["ISO_GND"]))
