"""2026-11-30: two dangling ends that trim_dangling_ends.py could not decide, cut back by hand to the joint they carry.
CHG_EN_J: RevB's bottom track ran on to J1's old pin 4; the new route joins it at (35.85, -23.75).
CHG_DONE_J: RevB's In2 track ran on past the new In2 route's end at (-7.15, 15.65)."""
import pcbnew
P = "trigger_board_revC.kicad_pcb"; b = pcbnew.LoadBoard(P)
def L(v): return (round(pcbnew.ToMM(v.x) - 100, 2), round(100 - pcbnew.ToMM(v.y), 2))
def K(x, y): return pcbnew.VECTOR2I(pcbnew.FromMM(100 + x), pcbnew.FromMM(100 - y))
for t in b.GetTracks():
    if t.GetClass() != "PCB_TRACK": continue
    k = (t.GetNetname(), L(t.GetStart()), L(t.GetEnd()))
    if k == ("CHG_EN_J", (35.45, -23.55), (36.05, -24.15)): t.SetEnd(K(35.85, -23.75)); print("CHG_EN_J trimmed")
    if k == ("CHG_DONE_J", (-7.25, 15.45), (-7.35, 17.55)): t.SetStart(K(-7.15, 15.65)); print("CHG_DONE_J trimmed")
b.BuildConnectivity(); print("unconnected", b.GetConnectivity().GetUnconnectedCount(True))
pcbnew.SaveBoard(P, b)
