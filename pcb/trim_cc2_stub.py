"""Base board RevC: the locked CC2 run under J9 (layout_base_board_revC.usb_breakout) is drawn to y -3.5 (local); the router
joins it part way. Shorten it to the joint so no stub is left. Claude, 2026-11-29."""
import pcbnew, sys
sys.path.insert(0, ".")
from maze_route import save_keep_classes
b = pcbnew.LoadBoard("base_board_revC.kicad_pcb"); mm = pcbnew.ToMM
cc2 = [t for t in b.GetTracks() if t.GetNetname() == "CC2" and t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == pcbnew.B_Cu]
long_ = [t for t in cc2 if abs(mm(t.GetLength()) - 5.0) < 0.01][0]
ends = [p for t in cc2 if t is not long_ for p in (t.GetStart(), t.GetEnd())
        if abs(p.x - long_.GetStart().x) < 2000 and min(long_.GetStart().y, long_.GetEnd().y) <= p.y <= max(long_.GetStart().y, long_.GetEnd().y)]
s, e = long_.GetStart(), long_.GetEnd(); far = s if s.y < e.y else e
join = min(ends, key=lambda p: abs(p.y - far.y))
(long_.SetStart if far == s else long_.SetEnd)(pcbnew.VECTOR2I(far.x, join.y))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); save_keep_classes("base_board_revC.kicad_pcb", b); print("CC2 stub trimmed to", round(mm(join.y), 3))
