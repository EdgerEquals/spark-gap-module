import sys, re, pcbnew
sys_path_fix = __import__("sys").path.insert(0, "/home/claude/sg/pcb")
sys.argv_saved = list(sys.argv); sys.argv = [sys.argv[0], "noop"]
import layout_trigger_board_revB as LT
sys.argv = sys.argv_saved
from shapely.ops import unary_union
from shapely.geometry import Point, LineString
b = pcbnew.LoadBoard('/tmp/tb_routed2.kicad_pcb')
HVP = re.compile(r"HV_CAP\d|COIL_PRI\d|DIV\d_D1|DIVOVP_D1|HV_BUS|BOOST_SW|SWS_D1|BUSBAR_SENSE|GAP_CH\d|TOUCH_SW|TOUCH_MID|HV_SEC\d")
r79 = b.FindFootprintByReference("R79")
def check(x, y, rot):
    LT.put(r79, x, y, rot, "B")
    cy = LT.crt_poly(r79)
    bad = []
    for fp in b.GetFootprints():
        if fp is r79: continue
        if fp.GetLayer() == pcbnew.B_Cu or LT.is_tht(fp):
            if cy.intersects(LT.crt_poly(fp)): bad.append("crtyd " + fp.GetReference())
    mypads = LT.pads_poly(r79)
    hvpads = unary_union([Point(LT.P(0,0).x,0).buffer(0)] + [])
    for fp in b.GetFootprints():
        if fp is r79: continue
        for p in fp.Pads():
            if HVP.fullmatch(p.GetNetname()) and (p.IsOnLayer(pcbnew.B_Cu)):
                o = p.GetEffectivePolygon().Outline(0)
                from shapely.geometry import Polygon
                g = Polygon([(pcbnew.ToMM(o.CPoint(i).x) - 100, 100 - pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())])
                d = g.distance(mypads)
                if d < 1.2: bad.append(f"hv {fp.GetReference()}.{p.GetNumber()} {d:.2f}")
    if cy.intersects(unary_union([LT.NOGO_BOTH, LT.HV_KEEP, LT.NOGO_BOT])): bad.append("nogo")
    if not LT.BOARD.contains(cy): bad.append("edge")
    return bad
for cand in [(-22.2, 32.3, 90), (-22.2, 33.0, 90), (-22.3, 31.8, 90), (-22.0, 32.6, 90)]:
    print(cand, check(*cand) or "OK")
