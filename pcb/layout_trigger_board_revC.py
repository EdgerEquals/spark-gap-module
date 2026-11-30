"""Spark Gap Module, build 1: TOP-PLATE TRIGGER BOARD RevC layout. Claude, 2026-11-29.

RevB's routed board with the RevC gap-sensing parts added (eco_apply.py brought the 37 new parts in, parked):
  * X4, the copper ring under the clamp spacer at the 90 deg bolt (H2, plan (0, 19)), on the bottom face;
  * the 8 x 1.24 M divider R63-R70: a row of four going away from X4, then a column of four going up, hot end at
    the ring; the 30.1 k, clamp, filter and the TLV3201 (U31) at the cold end, bottom face;
  * the touch-off PhotoMOS U32 (AQV258H5A) beside the row, bottom face, its 2 x 499 k in series towards the cold side;
  * the STM32G031 (U30), its supply caps, R73/C60 and the link resistors R60/R61 on the TOP face over the cold end;
    the SWD pads (TP9-TP13) on the top face beside it, so the board can be programmed in place.
J1 is now an 8-way JST PH (2.0 mm), the same length as RevB's 6-way XH, centred on RevB's J1.
Tracks that the new parts land on are taken up; the maze router then routes every new net and the taken-up ones.

    python3 layout_trigger_board_revC.py place    -> trigger_board_revC.kicad_pcb (placed), nets to route in route_nets_revC.txt
    (maze_route.py routes them)
    python3 layout_trigger_board_revC.py finish   -> ISO_GND pours, refs, RevC silkscreen, fill
Plan coordinates as RevB (maths-style, y up, angle 0 = the M5 IN lug).
"""
import json, sys, math, os, gc
import pcbnew
gc.disable()
from shapely.geometry import Point, Polygon, LineString
from shapely import affinity
from shapely.ops import unary_union
sys.argv_saved = list(sys.argv); sys.argv = [sys.argv[0], "noop"]
import layout_trigger_board_revB as LT
sys.argv = sys.argv_saved
sys.path.insert(0, "/home/claude/sg")
import frame as F

NAME = "trigger_board_revC"
OX, OY = 100.0, 100.0
MM = pcbnew.FromMM
P = LT.P
NEW = ["R60", "R61", "R62", "U30", "C55", "C56", "C57", "TP9", "TP10", "TP11", "TP12", "TP13", "X4", "R63", "R64",
       "R65", "R66", "R67", "R68", "R69", "R70", "R71", "D7", "R72", "C58", "U31", "C59", "R73", "C60", "U32", "R74",
       "R75", "R76", "R77", "D8", "R78", "R79"]
HV300_NEW = ["BUSBAR_SENSE"] + ["GAP_CH%d" % i for i in range(1, 8)] + ["TOUCH_SW", "TOUCH_MID"]
BOLT_X4 = LT.BOLTS[1]          # 90 deg (H2)
X4_TAB_DEG = 180.0
# divider: a row of four going away from X4 (horizontal 1206s end to end), then a column of four going up (vertical
# 1206s end to end); the cold end is at the top of the column, away from the hot end. (ref, x, y, rot-hint, pin-1 side)
CHAIN = [("R63", -8.9, 16.7, "H", "R"), ("R64", -14.1, 16.7, "H", "R"), ("R65", -19.3, 16.7, "H", "R"),
         ("R66", -24.5, 16.7, "H", "R"),
         ("R67", -25.0, 21.7, "V", "B"), ("R68", -25.0, 26.9, "V", "B"), ("R69", -25.0, 32.1, "V", "B"),
         ("R70", -25.0, 37.3, "V", "B")]
FIXED_PLACE = {          # ref: (x, y, rot, side)  courtyard centre
    "U32": (-15.5, 22.3, 0, "B"),      # outputs (4 = TOUCH_SW top, 6 = BUSBAR_SENSE bottom) on the right, by X4; 0.7 mm lower than
                                       # first placed (and the row 0.3 mm lower), so RevB's HV_BUS via by D2 (-10.55, 27.25)
                                       # clears U32 pin 4 by 1.0 mm (2026-11-30)
    "U30": (-26.5, 34.5, 90, "F"),     # top face, over the cold end of the divider; pin rows across the board (2026-11-30)
    "R79": (-21.0, 29.8, 0, "B"),      # moved 2026-11-29 after routing: the greedy spot (by R74) sat on channel 2's
                                       # DIV2_D1 route from RevB, which then could not be routed again at 1.0 mm
}
TP_COL = [("TP9", 5.5), ("TP10", 8.0), ("TP11", 10.5), ("TP12", 13.0), ("TP13", 15.5)]
TP_X = -26.5
# greedy: ref -> (anchor ref, anchor pad, side)
GREEDY = {
    "R71": ("R70", "2", "B"), "D7": ("R70", "2", "B"), "R72": ("D7", "3", "B"), "C58": ("R72", "2", "B"),
    "U31": ("D7", "3", "B"), "C59": ("U31", "5", "B"), "R73": ("U30", "11", "F"), "C60": ("R73", "2", "F"),
    "C55": ("U30", "4", "F"), "C56": ("U30", "4", "F"), "C57": ("U30", "6", "F"), "R62": ("U30", "10", "F"),
    "R75": ("U32", "4", "B"), "R76": ("R75", "2", "B"), "R74": ("U32", "1", "B"),
    "R77": ("R76", "2", "B"), "D8": ("R76", "2", "B"), "R78": ("R76", "2", "B"),
    "R60": ("U30", "10", "F"), "R61": ("U30", "9", "F"),
}

RESERVE = [
    ("B", LineString([(-11.45, 29.65), (-12.45, 27.95), (-13.95, 26.55), (-16.45, 27.85), (-17.05, 28.45), (-17.25, 29.05),
                      (-17.25, 30.25), (-17.05, 30.45)]).buffer(1.25)),
    ("FB", Point(-15.55, 29.35).buffer(1.0)),
    ("FB", Point(-10.55, 27.25).buffer(0.4)),
]

import re as _re
HV300_PAT = [r"HV_CAP\d", r"COIL_PRI\d", r"DIV\d_D1", r"DIVOVP_D1", r"HV_BUS", r"BOOST_SW", r"SWS_D1", r"BUSBAR_SENSE",
             r"GAP_CH\d", r"TOUCH_SW", r"TOUCH_MID"]
def is_hv(net):
    return any(_re.fullmatch(p, net or "") for p in HV300_PAT) or (net or "").startswith("HV_SEC")

class PadIndex:
    """Pad outlines with nets and faces, to keep a candidate's pads clear of every other net's pads."""
    def __init__(self):
        self.items = []
    def add_fp(self, fp, dx=0.0, dy=0.0):
        for q in fp.Pads():
            o = q.GetEffectivePolygon().Outline(0)
            g = Polygon([(pcbnew.ToMM(o.CPoint(i).x) - OX + dx, OY - pcbnew.ToMM(o.CPoint(i).y) + dy) for i in range(o.PointCount())]).buffer(0)
            lays = {L for L in ("F", "B") if q.IsOnLayer(pcbnew.F_Cu if L == "F" else pcbnew.B_Cu)}
            if q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH or q.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                lays = {"F", "B"}
            self.items.append((g, q.GetNetname(), lays))
    def ok(self, pads):
        for g, n, lays in pads:
            for h, m, ml in self.items:
                if n and m == n or not (lays & ml):
                    continue
                need = 1.2 if (is_hv(n) or is_hv(m)) else 0.25
                if g.distance(h) < need:
                    return False
        return True

def pad(fp, num):
    best = None
    for q in fp.Pads():
        if q.GetNumber() == num and (best is None or q.GetSize().x * q.GetSize().y > best.GetSize().x * best.GetSize().y):
            best = q
    return best

def pxy(p):
    v = p.GetPosition(); return pcbnew.ToMM(v.x) - OX, OY - pcbnew.ToMM(v.y)

def side_of(fp):
    return "B" if fp.GetLayer() == pcbnew.B_Cu else "F"

def sides_of(fp):
    return ("F", "B") if LT.is_tht(fp) else (side_of(fp),)

def place():
    b = pcbnew.LoadBoard(NAME + ".kicad_pcb")
    fps = {fp.GetReference(): fp for fp in b.GetFootprints()}
    placed = []
    for ref, fp in fps.items():
        if ref in NEW:
            continue
        placed.append((LT.crt_poly(fp), sides_of(fp), False))
    # kept clear for RevB copper that has to pass the new parts (2026-11-30): channel 2's DIV2_D1 run and VDIV2's via
    # beside R16, and the HV_BUS via by D2 that joins the In2 bus
    for sides, g in RESERVE:
        placed.append((g, sides, False))
    PI = PadIndex()
    for ref, fp in fps.items():
        if ref not in NEW:
            PI.add_fp(fp)
    netpads = {}
    def note(fp):
        if fp.GetReference() in NEW:
            PI.add_fp(fp)
        for q in fp.Pads():
            if q.GetNetname():
                netpads.setdefault(q.GetNetname(), []).append(pxy(q))
    for ref, fp in fps.items():
        if ref not in NEW:
            for q in fp.Pads():
                if q.GetNetname():
                    netpads.setdefault(q.GetNetname(), []).append(pxy(q))
    report = []
    # J1 is an 8-way JST PH now (2.0 mm): the same length as RevB's 6-way XH. eco_apply kept pin 1 in place; centre it on
    # the old connector instead (0.75 mm back along its row)
    j1 = fps["J1"]
    p1, p8 = pxy(pad(j1, "1")), pxy(pad(j1, "8"))
    ux, uy = (p8[0] - p1[0]) / 14.0, (p8[1] - p1[1]) / 14.0
    pos = j1.GetPosition()
    j1.SetPosition(pcbnew.VECTOR2I(pos.x - MM(0.75 * ux), pos.y + MM(0.75 * uy)))
    placed = [q for q in placed]
    report.append(("J1 pin 1", [round(v, 2) for v in pxy(pad(j1, "1"))], "pin 8", [round(v, 2) for v in pxy(pad(j1, "8"))]))
    # X4 on the 90 deg bolt (H2), tab pointing along the divider row
    x4 = fps["X4"]
    if x4.GetLayer() != pcbnew.B_Cu:
        x4.Flip(x4.GetPosition(), False)
    x4.SetPosition(P(*BOLT_X4))
    for rot in range(0, 360, 5):
        x4.SetOrientationDegrees(rot)
        tx, ty = pxy(pad(x4, "1"))
        a = math.degrees(math.atan2(ty - BOLT_X4[1], tx - BOLT_X4[0])) % 360
        if abs(a - X4_TAB_DEG) < 2.6:
            break
    report.append(("X4", "tab end", round(tx, 2), round(ty, 2), "rot", rot))
    note(x4)
    # divider
    for ref, x, y, hv_, s1 in CHAIN:
        fp = fps[ref]
        for rot in ((0, 180) if hv_ == "H" else (90, 270)):
            LT.put(fp, x, y, rot, "B")
            (x1, y1), (x2, y2) = pxy(pad(fp, "1")), pxy(pad(fp, "2"))
            if (s1 == "R" and x1 > x2) or (s1 == "L" and x1 < x2) or (s1 == "B" and y1 < y2) or (s1 == "T" and y1 > y2):
                break
        poly = LT.crt_poly(fp)
        ok = LT.legal(poly, ("B",), placed, True, LT.pads_poly(fp))
        placed.append((poly, ("B",), True)); note(fp)
        report.append((ref, x, y, "rot", rot, "ok" if ok else "ILLEGAL"))
    for ref, (x, y, rot, side) in FIXED_PLACE.items():
        fp = fps[ref]
        LT.put(fp, x, y, rot, side)
        poly = LT.crt_poly(fp)
        ok = LT.legal(poly, (side,), placed, ref == "U32", LT.pads_poly(fp))
        placed.append((poly, (side,), ref == "U32")); note(fp)
        report.append((ref, x, y, "ok" if ok else "ILLEGAL"))
    u32 = fps["U32"]
    report.append(("U32 pad 4", [round(v, 2) for v in pxy(pad(u32, "4"))], "pad 1", [round(v, 2) for v in pxy(pad(u32, "1"))]))
    for ref, y in TP_COL:
        fp = fps[ref]
        LT.put(fp, TP_X, y, 0, "F")
        poly = LT.crt_poly(fp)
        ok = LT.legal(poly, ("F",), placed, False, LT.pads_poly(fp))
        placed.append((poly, ("F",), False)); note(fp)
        report.append((ref, TP_X, y, "ok" if ok else "ILLEGAL"))
    # greedy small parts
    for ref, (aref, anum, side) in GREEDY.items():
        fp = fps[ref]
        ap = pad(fps[aref], anum); ax, ay = pxy(ap); anet = ap.GetNetname()
        hv = any(q.GetNetname() in HV300_NEW for q in fp.Pads())
        best = None
        for rot in ((0, 90) if len(list(fp.Pads())) <= 3 else (0, 90, 180, 270)):
            LT.put(fp, 0.0, 0.0, rot, side)
            poly0 = LT.crt_poly(fp); pads0 = LT.pads_poly(fp)
            pp = [(pxy(q), q.GetNetname()) for q in fp.Pads() if q.GetNetname()]
            tmp = PadIndex(); tmp.add_fp(fp); cpads0 = tmp.items
            if ref == "U30":
                grid = [(ix * 0.5, iy * 0.5) for ix in range(-96, 97) for iy in range(-96, 97) if math.hypot(ix * 0.5, iy * 0.5) < 46]
            else:
                grid = [(ax + ix * 0.4, ay + iy * 0.4) for ix in range(-28, 29) for iy in range(-28, 29)]
            for x, y in grid:
                if True:
                    cost = 0.0
                    for (px, py), n in pp:
                        px += x; py += y
                        if n == anet:
                            cost += 3.0 * math.hypot(px - ax, py - ay)
                        else:
                            w = 0.05 if n == "ISO_GND" else (0.4 if n == "TB_3V3" else 1.0)
                            cost += w * min((math.hypot(px - qx, py - qy) for qx, qy in netpads.get(n, [])), default=0.0)
                    if best is not None and cost >= best[0]:
                        continue
                    poly = affinity.translate(poly0, x, y)
                    if not LT.legal(poly, (side,), placed, hv, affinity.translate(pads0, x, y)):
                        continue
                    if not PI.ok([(affinity.translate(g, x, y), n, l) for g, n, l in cpads0]):
                        continue
                    best = (cost, x, y, rot)
        if best is None:
            report.append((ref, "NO PLACE")); LT.put(fp, 0, -70, 0, side); continue
        c, x, y, rot = best
        LT.put(fp, x, y, rot, side)
        placed.append((LT.crt_poly(fp), (side,), hv)); note(fp)
        report.append((ref, round(x, 2), round(y, 2), rot, round(c, 1)))
    for r in report:
        print(" ", r)
    newnets = set()
    for r in NEW:
        for q in fps[r].Pads():
            if q.GetNetname():
                newnets.add(q.GetNetname())
    newnets = sorted(newnets - {"ISO_GND"})
    # take up the tracks and vias the new parts land on
    newpads = []
    for ref in NEW + ["J1"]:
        fp = fps[ref]
        for q in fp.Pads():
            o = q.GetEffectivePolygon().Outline(0)
            g = Polygon([(pcbnew.ToMM(o.CPoint(i).x) - OX, OY - pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())]).buffer(0)
            lays = [L for L in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu) if q.IsOnLayer(L)]
            newpads.append((g, lays, q.GetNetname()))
    ripped, nets = 0, set()
    for t in list(b.GetTracks()):
        if t.Type() == pcbnew.PCB_VIA_T:
            v = t.GetPosition(); g = Point(pcbnew.ToMM(v.x) - OX, OY - pcbnew.ToMM(v.y)).buffer(pcbnew.ToMM(t.GetWidth()) / 2)
            lays = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
        else:
            s, e = t.GetStart(), t.GetEnd()
            g = LineString([(pcbnew.ToMM(s.x) - OX, OY - pcbnew.ToMM(s.y)), (pcbnew.ToMM(e.x) - OX, OY - pcbnew.ToMM(e.y))]).buffer(pcbnew.ToMM(t.GetWidth()) / 2)
            lays = [t.GetLayer()]
        for pg, pl, pn in newpads:
            if set(lays) & set(pl) and pn != t.GetNetname() and g.distance(pg) < 1.05:
                nets.add(t.GetNetname()); b.Remove(t); ripped += 1
                break
    print("tracks/vias taken up:", ripped, "nets:", sorted(nets))
    pcbnew.SaveBoard(NAME + ".kicad_pcb", b)
    fix_classes()
    hv = [n for n in newnets if n in HV300_NEW]
    order = hv + [n for n in newnets if n not in hv] + sorted(nets - set(newnets) - {"ISO_GND"}) + ["ISO_GND"]
    open("route_nets_revC.txt", "w").write(" ".join(order) + "\n")
    print("to route:", len(order), "nets")

def finish():
    """RevB's finish (pours, refs, silkscreen, fill, starved thermals) with the RevC parts and labels."""
    board = pcbnew.LoadBoard(NAME + ".kicad_pcb")
    old_text = [d for d in board.GetDrawings()
                if d.GetClass() in ("PTEXT", "PCB_TEXT") and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)]
    old_zones = [z for z in board.Zones() if not z.GetIsRuleArea()]
    for d in old_text + old_zones:
        board.Remove(d)
    LT._keep_alive.extend(old_text + old_zones)
    for fp in board.GetFootprints():
        if fp.GetReference() in LT.FULL_CONNECT:
            for pad in fp.Pads():
                if pad.GetNetname() == "ISO_GND":
                    pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    LT.pour(board, "ISO_GND", "F.Cu"); LT.pour(board, "ISO_GND", "B.Cu"); LT.pour(board, "ISO_GND", "In1.Cu")
    keep = {"J1", "L1", "X3"} | {f"T{k+1}" for k in range(LT.N_CH)} | {f"Q{k+1}" for k in range(LT.N_CH + 1)} | \
           {f"C{k+1}" for k in range(LT.N_CH)} | {f"D{k+1}" for k in range(LT.N_CH + 1)} | \
           {f"U{i}" for i in range(1, 21)} | {f"TP{i}" for i in range(1, 9)} | {"U30", "U31", "U32", "X4"}   # TP9-13 carry function labels instead
    for fp in board.GetFootprints():
        t = fp.Reference()
        fp.Value().SetVisible(False)
        if fp.GetReference() not in keep:
            t.SetVisible(False)
        else:
            t.SetTextSize(pcbnew.VECTOR2I(MM(0.9), MM(0.9))); t.SetTextThickness(MM(0.13))
    from shapely.geometry import box as sbox
    blocked = {pcbnew.F_SilkS: [], pcbnew.B_SilkS: []}
    for fp in board.GetFootprints():
        for p in fp.Pads():
            o = p.GetEffectivePolygon().Outline(0)
            g = Polygon([(pcbnew.ToMM(o.CPoint(i).x) - OX, OY - pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())]).buffer(0.3)
            if p.IsOnLayer(pcbnew.F_Cu) or p.GetDrillSize().x > 0:
                blocked[pcbnew.F_SilkS].append(g)
            if p.IsOnLayer(pcbnew.B_Cu) or p.GetDrillSize().x > 0:
                blocked[pcbnew.B_SilkS].append(g)
        for L in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            if fp.Reference().IsVisible() and fp.Reference().GetLayer() == L:
                bb = fp.Reference().GetBoundingBox()
                blocked[L].append(sbox(pcbnew.ToMM(bb.GetLeft()) - OX, OY - pcbnew.ToMM(bb.GetBottom()),
                                       pcbnew.ToMM(bb.GetRight()) - OX, OY - pcbnew.ToMM(bb.GetTop())).buffer(0.2))
    via_full, via_hole = [], []          # vias are tented (mask over them); via_ok text may cross a ring but not a hole
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            c = t.GetPosition(); q = Point(pcbnew.ToMM(c.x) - OX, OY - pcbnew.ToMM(c.y))
            via_full.append(q.buffer(pcbnew.ToMM(t.GetWidth()) / 2 + 0.2)); via_hole.append(q.buffer(pcbnew.ToMM(t.GetDrillValue()) / 2 + 0.15))
    for g in board.Groups():
        if g.GetName() == 'CHRONICLES_MARK':
            bb = g.GetBoundingBox()
            blocked[pcbnew.F_SilkS].append(sbox(pcbnew.ToMM(bb.GetLeft()) - OX, OY - pcbnew.ToMM(bb.GetBottom()),
                                                pcbnew.ToMM(bb.GetRight()) - OX, OY - pcbnew.ToMM(bb.GetTop())).buffer(0.3))
    inner = Point(0, 0).buffer(LT.R_BOARD - 1.2, 128)
    def text_wh(text, size):
        """The text's real stroke-font box (the RevB estimate, 0.78 x size per character, ran up to 3 mm short)."""
        tmp = pcbnew.PCB_TEXT(board); tmp.SetText(text)
        tmp.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); tmp.SetTextThickness(MM(size * 0.15))
        bb = tmp.GetBoundingBox(); LT._keep_alive.append(tmp)
        return pcbnew.ToMM(bb.GetWidth()) + 0.2, pcbnew.ToMM(bb.GetHeight()) + 0.2
    def silk(text, x, y, size=1.0, layer=pcbnew.F_SilkS, angle=0, search=True, quiet=False, via_ok=False, dry=False):
        w, h = text_wh(text, size)
        best = None
        for k in range(0, 60 if search else 1):
            for a in range(0, 360, 20 if k else 360):
                cx, cy = x + 0.5 * k * math.cos(math.radians(a)), y + 0.5 * k * math.sin(math.radians(a))
                g = affinity.rotate(sbox(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), angle, origin=(cx, cy))
                if inner.contains(g) and not any(g.intersects(q) for q in blocked[layer]) and \
                        not any(g.intersects(q) for q in (via_hole if via_ok else via_full)):
                    best = (cx, cy, g); break
            if best:
                break
        if best is None:
            if not quiet:
                print("no room for silk text:", text)
            return False
        cx, cy, g = best
        if dry:
            return (cx, cy)
        blocked[layer].append(g.buffer(0.2))
        t = pcbnew.PCB_TEXT(board); t.SetText(text); t.SetPosition(P(cx, cy)); t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(size * 0.15))
        t.SetTextAngleDegrees(angle)
        if layer == pcbnew.B_SilkS:
            t.SetMirrored(True)
        board.Add(t)
        return True
    silk("SPARK GAP B1 TOP PLATE RevC", -20.0, 30.0, 1.0, pcbnew.B_SilkS)
    silk("EMMICo 2026-11", -20.0, 27.5, 0.9, pcbnew.B_SilkS)
    silk("LIVE: AT SEAT (BANK+) POTENTIAL", 0, 41.0, 0.9, pcbnew.B_SilkS)
    for k in range(LT.N_CH):
        hx, hy = LT.COIL[k]["hole"]
        r, a = math.hypot(hx, hy), LT.ang(hx, hy)
        silk(f"HV{k+1}", *LT.polar(r - 5.0, a), 1.2)
        silk(f"CH{k+1}", *LT.polar(30.0, LT.COL_ANG[k] + 8.0), 0.9, pcbnew.B_SilkS)
    silk("IN BANK+", LT.LUG[0] + 1.0, LT.LUG[1] + 8.0, 0.9)
    silk("GAS", LT.PORTS[0][0] - 3.8, LT.PORTS[0][1], 0.9); silk("GAS", LT.PORTS[1][0] - 3.8, LT.PORTS[1][1], 0.9)
    # J1 (PH-8, vertical): the pin-by-pin labels do not fit among J1's neighbours, so the pinout goes on as two lines
    # placed by the search, each starting "J1" (2026-11-30)
    j1 = board.FindFootprintByReference("J1")
    pin = {p.GetNumber(): (pcbnew.ToMM(p.GetPosition().x) - OX, OY - pcbnew.ToMM(p.GetPosition().y)) for p in j1.Pads()}
    mx, my = (pin["1"][0] + pin["8"][0]) / 2, (pin["1"][1] + pin["8"][1]) / 2
    J1TXT = "J1: 15V 0V TRG EN PWM DONE CMD DATA"
    spots = []
    for lay in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        for sx, sy in ((pin["1"][0] - 6.0, pin["1"][1] + 4.0), (mx - 8.0, my + 3.0)):
            q = silk(J1TXT, sx, sy, 0.8, lay, via_ok=True, quiet=True, dry=True)
            if q:
                spots.append((math.hypot(q[0] - mx, q[1] - my) + (0 if lay == pcbnew.F_SilkS else 10), lay, q))
    lay_name = {pcbnew.F_SilkS: "F", pcbnew.B_SilkS: "B"}
    print("J1 pinout label candidates:", [(lay_name[l], round(d, 1), tuple(round(v, 1) for v in q)) for d, l, q in spots])
    d, lay, q = min(spots)                                  # nearest, front preferred
    silk(J1TXT, q[0], q[1], 0.8, lay, search=False, via_ok=True)
    silk("X4 BUSBAR SENSE", BOLT_X4[0] - 9.0, BOLT_X4[1] - 4.5, 0.8, pcbnew.B_SilkS)
    # SWD pads TP9-13: a function label beside each pad, and SWD above the column (2026-11-30)
    for (ref, y), word in zip(TP_COL, ["3V3", "DIO", "CLK", "RST", "0V"]):
        w = text_wh(word, 0.8)[0]
        cands = sorted(((sx * dx, dy) for dx in [0.9 + 0.1 * i for i in range(40)] for dy in [0.1 * k for k in range(-12, 13)]
                        for sx in (1, -1)), key=lambda q: abs(q[0]) + 2 * abs(q[1]) + (0.5 if q[0] < 0 else 0))
        for dx, dy in cands:
            if silk(word, TP_X + dx + math.copysign(w / 2, dx), y + dy, 0.8, search=False, quiet=True, via_ok=True):
                break
        else:
            print("no room for SWD pad label", ref, word)
    silk("SWD", TP_X, TP_COL[-1][1] + 2.2, 0.8)
    silk("GAP SENSE", -20.0, 46.0, 0.8, pcbnew.B_SilkS)
    silk("RH1", *LT.polar(LT.R_BOARD - 3.5, 13.5), 0.9)
    filler = pcbnew.ZONE_FILLER(board); filler.Fill(board.Zones())
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() == "ISO_GND" and fp.GetReference() in LT.SOLID_GND:
                pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    filler = pcbnew.ZONE_FILLER(board); filler.Fill(board.Zones())
    # a ground pad left with a single thermal spoke (neighbouring copper took the others) gets a solid connection
    import re as _re
    for _ in range(3):
        pcbnew.WriteDRCReport(board, "/tmp/_finish_drc.rpt", pcbnew.EDA_UNITS_MILLIMETRES, False)
        starved = [m.groups() for blk in _re.split(r"\n(?=\[)", open("/tmp/_finish_drc.rpt").read())
                   if blk.startswith("[starved_thermal]")
                   for m in [_re.search(r"(?:PTH pad|Pad) (\S+) \[ISO_GND\] of (\S+)", blk)] if m]
        if not starved:
            break
        for num, ref in starved:
            for pad in board.FindFootprintByReference(ref).Pads():
                if pad.GetNumber() == num:
                    pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        print("solid ground connection for starved pads:", sorted(set(starved)))
        filler = pcbnew.ZONE_FILLER(board); filler.Fill(board.Zones())
    pcbnew.SaveBoard(NAME + ".kicad_pcb", board)
    from netclass_pro import fix_pro
    fix_pro(NAME + ".kicad_pcb", LT.CLASS_PATTERNS)
    fix_classes()
    print("tracks+vias:", len(board.GetTracks()))


def fix_classes():
    pro = NAME + ".kicad_pro"
    d = json.load(open(pro))
    pats = d["net_settings"].get("netclass_patterns") or []
    have = {p["pattern"] for p in pats}
    for pat in ["^BUSBAR_SENSE$", "^GAP_CH[0-9]$", "^TOUCH_SW$", "^TOUCH_MID$"]:
        if pat not in have:
            pats.append({"netclass": "HV300", "pattern": pat})
    d["net_settings"]["netclass_patterns"] = pats
    d["net_settings"]["netclass_assignments"] = None
    json.dump(d, open(pro, "w"), indent=2)

if __name__ == "__main__":
    if sys.argv[1] == "place":
        place()
    elif sys.argv[1] == "finish":
        finish()
