"""Base board RevB: the router boxed U5 pin 3 (TRIG_EN) in with a GND track run under the pin ends from pin 1 to
pin 4. Take that run out (pin 1 reaches the F.Cu GND pour instead) and drop TRIG_EN from pin 3 to a via on its
B.Cu track, which passes 1.6 mm below the pin. Claude, 2026-11-25."""
import pcbnew
from maze_route import save_keep_classes
B = "base_board_revB.kicad_pcb"
b = pcbnew.LoadBoard(B); mm = pcbnew.ToMM; MM = pcbnew.FromMM
def at(p, x, y): return abs(mm(p.x) - x) < 0.02 and abs(mm(p.y) - y) < 0.02
gone = 0
for t in list(b.GetTracks()):
    if t.GetClass() == "PCB_VIA" or t.GetNetname() != "GND" or t.GetLayer() != pcbnew.F_Cu:
        continue
    s, e = t.GetStart(), t.GetEnd()
    ends = {(round(mm(s.x), 2), round(mm(s.y), 2)), (round(mm(e.x), 2), round(mm(e.y), 2))}
    if ends in ({(156.53, 101.55), (158.32, 101.55)}, {(156.53, 101.55), (156.53, 100.2)}, {(158.32, 101.55), (158.47, 101.4)}):
        b.Remove(t); gone += 1
net = b.FindNet("TRIG_EN")
v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(157.731), MM(101.848))); v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3)); v.SetNet(net); b.Add(v)
t = pcbnew.PCB_TRACK(b); t.SetLayer(pcbnew.F_Cu); t.SetWidth(MM(0.25)); t.SetNet(net)
t.SetStart(pcbnew.VECTOR2I(MM(157.825), MM(100.2))); t.SetEnd(pcbnew.VECTOR2I(MM(157.731), MM(101.848))); b.Add(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
save_keep_classes(B, b)
print("removed GND segments:", gone)
