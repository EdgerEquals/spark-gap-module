"""Swap base board J5 (XH-8) for a JST PH-8 (B8B-PH-K) and pull each track end that sat on an old J5 pad to the
matching new pad (2026-11-30, Danny 14:48 "Y"). Usage: swap_j5.py in.kicad_pcb out.kicad_pcb <pin1_x_mm|centre>"""
import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1])
old = b.FindFootprintByReference("J5")
lib = "/usr/share/kicad/footprints/Connector_JST.pretty"
new = pcbnew.FootprintLoad(lib, "JST_PH_B8B-PH-K_1x08_P2.00mm_Vertical")
p1 = old.GetPosition()
oldpads = {p.GetNumber(): (p.GetPosition(), p.GetNetCode(), p) for p in old.Pads()}
if sys.argv[3] == "centre":
    x1 = pcbnew.ToMM(p1.x) + 8.75 - 7.0
else:
    x1 = float(sys.argv[3])
new.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x1), p1.y))
new.SetReference("J5"); new.SetValue(old.GetValue())
new.Reference().SetVisible(old.Reference().IsVisible())
new.Reference().SetTextSize(old.Reference().GetTextSize()); new.Reference().SetTextThickness(old.Reference().GetTextThickness())
new.Reference().SetPosition(pcbnew.VECTOR2I(new.GetPosition().x + pcbnew.FromMM(7.0), old.Reference().GetPosition().y))   # over the PH body's middle
new.Value().SetVisible(False)
new.SetFPID(pcbnew.LIB_ID("Connector_JST", "JST_PH_B8B-PH-K_1x08_P2.00mm_Vertical"))
new.SetPath(old.GetPath())
newpos = {p.GetNumber(): p.GetPosition() for p in new.Pads()}
moved = 0
for t in b.GetTracks():
    if t.GetClass() != "PCB_TRACK": continue
    for num, (pos, net, op) in oldpads.items():
        if t.GetNetCode() != net: continue
        d = newpos[num] - pos                      # carry the end with its pad
        if op.HitTest(t.GetStart()): t.SetStart(t.GetStart() + d); moved += 1
        if op.HitTest(t.GetEnd()): t.SetEnd(t.GetEnd() + d); moved += 1
nets = {num: op.GetNetname() for num, (pos, net, op) in oldpads.items()}
zcs = {num: op.GetZoneConnection() for num, (pos, net, op) in oldpads.items()}
b.Remove(old); b.Add(new)
for p in new.Pads():
    p.SetNet(b.FindNet(nets[p.GetNumber()])); p.SetZoneConnection(zcs[p.GetNumber()])
b.BuildConnectivity()
print("pin1 x", round(x1, 3), "track ends moved", moved, "unconnected", b.GetConnectivity().GetUnconnectedCount(True))
pcbnew.SaveBoard(sys.argv[2], b)
