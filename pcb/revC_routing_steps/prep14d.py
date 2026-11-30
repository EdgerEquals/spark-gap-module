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
