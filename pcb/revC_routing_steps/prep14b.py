import pcbnew
b = pcbnew.LoadBoard('/tmp/tb_pre12.kicad_pcb')
n = 0
for t in b.GetTracks():
    if not t.IsLocked(): t.SetLocked(True); n += 1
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
