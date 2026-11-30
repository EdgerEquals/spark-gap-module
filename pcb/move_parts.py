"""Move footprints of a routed board to the nearest legal spot near a target, rip their nets' tracks.
    python3 move_parts.py REF:x:y:rot:side [...]      (plan coords)"""
import sys, os, math, pcbnew
import layout_trigger_board as LT
from netclass_pro import fix_pro
b = pcbnew.LoadBoard("trigger_board.kicad_pcb")
fps = {fp.GetReference(): fp for fp in b.GetFootprints()}
moves = [a.split(":") for a in sys.argv[1:]]
movers = {m[0] for m in moves}
HV = set(LT.HV300)
def sides_of(fp):
    return "FB" if LT.is_tht(fp) else ("B" if fp.GetLayer() == pcbnew.B_Cu else "F")
def hv_of(fp):
    return any(p.GetNetname() in HV for p in fp.Pads())
placed = [(LT.crt_poly(fp), sides_of(fp), hv_of(fp)) for r, fp in fps.items()
          if r not in movers and r not in LT.MECH_POS]
nets = set()
for ref, x, y, rot, side in moves:
    fp = fps[ref]
    nets |= {p.GetNetname() for p in fp.Pads() if p.GetNetname()}
    if (fp.GetLayer() == pcbnew.B_Cu) != (side == "B"):
        fp.Flip(fp.GetPosition(), False)
    fp.SetOrientationDegrees(float(rot))
    poly = LT.crt_poly(fp); c = poly.centroid
    pos = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(pos.x + pcbnew.FromMM(float(x) - c.x), pos.y - pcbnew.FromMM(float(y) - c.y)))
    poly, mv = LT.legalise(fp, sides_of(fp), placed, hv_of(fp))
    print(ref, "moved by", mv)
    placed.append((poly, sides_of(fp), hv_of(fp)))
nets.discard("ISO_GND")
for t in list(b.GetTracks()):
    if t.GetNetname() in nets and not t.IsLocked():
        b.Remove(t)
pcbnew.SaveBoard("trigger_board.kicad_pcb", b)
fix_pro("trigger_board.kicad_pcb")
print("NETS", " ".join(sorted(nets)))
sys.stdout.flush(); os._exit(0)
