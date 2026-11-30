import pcbnew, re
b = pcbnew.LoadBoard('/tmp/tb_pre12.kicad_pcb')
HV = re.compile(r"HV_CAP\d|COIL_PRI\d|DIV\d_D1|DIVOVP_D1|HV_BUS|BOOST_SW|SWS_D1|HV_SEC\d")
route = set(open('/tmp/route14_nets.txt').read().split()) - {"ISO_GND"}
n = 0; u = 0
for t in b.GetTracks():
    nm = t.GetNetname()
    if nm in route and not HV.fullmatch(nm):
        u += 0 if t.IsLocked() else 1       # nets the new parts cut: their copper stays movable (RevB's locked pad
                                            # escapes stay locked, or the router loses the way out of fine-pitch pins)
    elif not t.IsLocked():
        t.SetLocked(True); n += 1
print("unlocked (nets to route)", u)
# fine-pitch pins (pitch under 0.8 mm): keep the first segment out of each pad locked, or rerouting the net loses the
# escape the router made for it
from shapely.geometry import Point as _Pt, Polygon as _Poly
fine = []
for fp in b.GetFootprints():
    ps = [p for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    if len(ps) < 5: continue
    pitch = min(((ps[i].GetPosition() - ps[j].GetPosition()).EuclideanNorm() for i in range(len(ps)) for j in range(i + 1, len(ps))), default=9e9) / 1e6
    if pitch < 0.8:
        for p in ps:
            o = p.GetEffectivePolygon().Outline(0)
            fine.append((p.GetNetname(), _Poly([(o.CPoint(i).x / 1e6, o.CPoint(i).y / 1e6) for i in range(o.PointCount())])))
kl = 0
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA" or t.IsLocked(): continue
    for nm, g in fine:
        if nm == t.GetNetname() and (g.contains(_Pt(t.GetStart().x / 1e6, t.GetStart().y / 1e6)) or g.contains(_Pt(t.GetEnd().x / 1e6, t.GetEnd().y / 1e6))):
            t.SetLocked(True); kl += 1; break
print("escape segments locked at fine-pitch pins:", kl)
ds = b.GetDesignSettings(); b.SetCopperLayerCount(6); ds.SetCopperLayerCount(6)
for L, nm in ((pcbnew.In1_Cu, "In1.Cu"), (pcbnew.In2_Cu, "In2.Cu"), (pcbnew.In3_Cu, "In3.Cu"), (pcbnew.In4_Cu, "In4.Cu")):
    b.SetLayerName(L, nm)
b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
for L in (pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu): b.SetLayerType(L, pcbnew.LT_SIGNAL)
k = 0
for z in b.Zones():
    if z.GetIsRuleArea() and z.GetLayerSet().Contains(pcbnew.In2_Cu):
        ls = z.GetLayerSet(); ls.AddLayer(pcbnew.In3_Cu); ls.AddLayer(pcbnew.In4_Cu); z.SetLayerSet(ls); k += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard('/tmp/tb6L2/trigger_board_revC.kicad_pcb', b)
print("locked RevB copper", n, "rule areas extended", k, "layers", b.GetCopperLayerCount())
