"""2026-11-30, trigger board RevC (6 layers): the last open net, TRIG_J, and the stacked ground vias.
Input: the board after the forced routes (trigger_revC_work/trigger_board_revC_6L_forced_TRIGJ-open_2026-11-30.kicad_pcb).
- The forced CNT_Q5 route had left a via at (-26.65, 3.95) with four short bottom stubs. It sat where RevB's TRIG_J via
  had been, and TRIG_J's two islands (J1.3 with RevB's In2 run; R1.1 with its bottom stub) could not meet.
- Out: that via and its five stubs. In: RevB's CNT_Q5 via at its own B/In2 junction (-26.48, 3.85), and a TRIG_J via
  at (-27.2, 4.62) on R1.1's stub with a 0.15 mm In2 link to RevB's In2 run. RevB's own TRIG_J spot (-27.05, 4.65)
  is 0.13 mm from the new test pad TP9 on the top face; (-27.2, 4.62) is 0.24 mm from it (8 mil needed).
- Out: the second of two stacked ISO_GND vias at (-28.65, 30.15) and the 0.3 mm In4 link between them
  (holes 0.3 mm apart; the other via already reaches the In1 plane).
Coordinates are the layout's (board centre origin, y up). Usage: python3 fix_trigj_6L.py in.kicad_pcb out.kicad_pcb"""
import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1])
def K(x, y): return pcbnew.VECTOR2I(pcbnew.FromMM(100 + x), pcbnew.FromMM(100 - y))
def L(p): return (round(pcbnew.ToMM(p.x) - 100, 2), round(100 - pcbnew.ToMM(p.y), 2))
junk = {((-26.65, 3.95), (-26.55, 3.85)), ((-26.55, 3.75), (-26.65, 3.75)), ((-26.65, 3.75), (-26.75, 3.85)),
        ((-26.75, 3.85), (-26.75, 3.95)), ((-26.75, 3.95), (-26.65, 3.95))}
rm = []
for t in b.GetTracks():
    n = t.GetNetname()
    if t.GetClass() == "PCB_VIA":
        if (n == "CNT_Q5" and L(t.GetPosition()) == (-26.65, 3.95)) or (n == "ISO_GND" and L(t.GetPosition()) == (-28.65, 30.15)):
            rm.append(t)
    else:
        se = (L(t.GetStart()), L(t.GetEnd()))
        if n == "CNT_Q5" and (se in junk or se[::-1] in junk):
            rm.append(t)
        if n == "ISO_GND" and t.GetLayer() == pcbnew.In4_Cu and set(se) == {(-28.65, 29.85), (-28.65, 30.15)}:
            rm.append(t)
        if n == "TRIG_J" and t.GetLayer() == pcbnew.B_Cu and se == ((-27.55, 4.55), (-27.05, 4.65)):
            t.SetEnd(K(-27.2, 4.62))
for t in rm:
    b.Remove(t)
def via(x, y, net):
    v = pcbnew.PCB_VIA(b); v.SetPosition(K(x, y)); v.SetWidth(pcbnew.FromMM(0.76)); v.SetDrill(pcbnew.FromMM(0.4))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(b.FindNet(net)); v.SetLocked(True); b.Add(v)
via(-26.48, 3.85, "CNT_Q5"); via(-27.2, 4.62, "TRIG_J")
t = pcbnew.PCB_TRACK(b); t.SetStart(K(-27.2, 4.62)); t.SetEnd(K(-27.05, 4.65)); t.SetWidth(pcbnew.FromMM(0.2))
t.SetLayer(pcbnew.In2_Cu); t.SetNet(b.FindNet("TRIG_J")); t.SetLocked(True); b.Add(t)
b.BuildConnectivity()
print("removed", len(rm), "unconnected", b.GetConnectivity().GetUnconnectedCount(True))
pcbnew.SaveBoard(sys.argv[2], b)
