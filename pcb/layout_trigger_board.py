"""Spark Gap Module, build 1: TOP-PLATE TRIGGER BOARD layout (KiCad 7 pcbnew API).

    python3 layout_trigger_board.py place   -> trigger_board.kicad_pcb (placed, outline, rule areas), .dsn, place plot
    (freerouting) trigger_board.dsn -> trigger_board.ses
    python3 layout_trigger_board.py finish  -> imports routes, pours, silk, fills, saves

Plan coordinates are maths-style (y up) about the stack axis, angle 0 = the M5 IN lug; KiCad's y is down (P()).
Reads trigger_board_parts.json (from gen_trigger_board.py) so the netlist has one source.

Rules this layout keeps (frame.py values):
  * 6 clamp bolts at r 19, angles 30 + 60k: no copper within 5.5 mm (bolts are at BUSBAR potential), no parts within 4 mm.
  * Gasket seal r < 14.5: no vias or holes except the seat and the two ports; nothing on the bottom face.
  * Seat (r 6.5 pad) and ports (r 8.5 at 90/270): top-side parts keep 7.2 mm from the axis and 3.5 mm from port centres.
  * Bank current path lug -> seat (angle -12..+12 deg): solid ISO_GND copper both faces, no parts.
  * ZS1052 HV pad: 10 mm to any other copper (net class HV, both faces).
  * 300 V nets (HV_CAP, BOOST_SW, COIL_PRI, divider taps): 1.0 mm clearance (IPC-2221B B4: the board is conformal coated).
"""
import json, sys, math, os
import pcbnew
from shapely.geometry import Point, Polygon, box
from shapely import affinity
from shapely.ops import unary_union
sys.path.insert(0, "/home/claude/sg")
import frame as F

FPDIR = "/usr/share/kicad/footprints"
LOCAL = {"SparkGap": "/home/claude/sg/pcb/SparkGap.pretty"}
OX, OY = 100.0, 100.0
MM = pcbnew.FromMM
R_BOARD = F.TOP_PLATE_OD / 2

def P(x, y):
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY - y))

def polar(r, a):
    return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))

BOLTS = [polar(F.GLASS_CLAMP_R, a) for a in F.GLASS_CLAMP_ANGLES]
PORTS = [polar(F.PORT_R, a) for a in F.PORT_ANGLES]
LUG = polar(F.LUG_IN_R, F.LUG_IN_ANGLE)

# T1 anchored on its pin 1 (footprint origin); orientation 99 deg puts pin 2 (HV) at r 30, angle 172 deg:
# 13.5 mm from the bolt centres (10.5 mm to the washers), body 4.45 mm from the 210 deg bolt (nut 3.2 mm).
T1_PIN1, T1_ROT = (-26.58, -15.58), 99.0
HV_PAD = (T1_PIN1[0] + 20 * math.cos(math.radians(T1_ROT)), T1_PIN1[1] + 20 * math.sin(math.radians(T1_ROT)))

# ------------------------------------------------------------------ placement targets (x, y, rot_deg, side)
def pp(r, a, rot=None, side="F"):
    """Target at polar (r, a) with a tangential default rotation."""
    x, y = polar(r, a)
    return (x, y, (a - 90) if rot is None else rot, side)

PLACE = {
    # ---------------- big parts first
    "J1": pp(28.2, 62),
    "C1": (-19.6, -20.6, 100, "F"),    # TOP between T1 pin 3 and Q1's tab
    "Q1": pp(25.5, 240, 150),          # TOP, tangential at the 240 deg mid-angle: tab (HV_CAP) toward C1
    "Q2": pp(25.5, 300, 210),          # TOP, tangential at the 300 deg mid-angle: tab (BOOST_SW) toward D1
    "L1": pp(25.3, 300, 30, "B"),      # BOTTOM under Q2
    "D1": pp(28.5, 271, None, "B"),    # BOTTOM between L1 (BOOST_SW) and node A
    "U4": pp(27.6, 122, None),         # TOP outer ring, 122 deg: TLC555
    "U2": pp(19.6, 120, 30, "B"),      # BOTTOM 120 deg wedge: LMV393 (dividers send VDIV/VDIV2 up the corridor)
    # ---------------- TOP wedges: gate drivers inside the FETs
    "U7": pp(18.6, 242, 0), "R26": pp(20.8, 250, 0),
    "U6": pp(18.6, 298, 0), "R24": pp(20.8, 290, 0),
    # their decoupling and gate pull-downs on the bottom, under them (short via to VDD), to free the top channel
    "C21": pp(17.6, 236, 90, "B"), "C22": pp(17.6, 244, 90, "B"), "R27": pp(20.4, 240, 0, "B"),
    "C19": pp(17.6, 296, 90, "B"), "C20": pp(17.6, 304, 90, "B"), "R25": pp(20.4, 300, 0, "B"),
    # ---------------- TOP upper half: 3.3 V, inputs, oscillator and gating
    "U1": pp(27.6, 30, 120), "C6": pp(27.8, 21, 120), "C7": pp(25.0, 38, 120),
    "R2": pp(16.8, 54, 0), "R3": pp(16.8, 66, 0), "R4": pp(19.2, 54, 0), "R5": pp(19.2, 66, 0),
    "R6": pp(21.6, 54, 0), "R7": pp(21.6, 66, 0), "R8": pp(23.6, 60, 0),
    "TP5": pp(26.8, 92),
    "R22": pp(22.4, 112, 0), "R23": pp(22.4, 120, 0), "C14": pp(22.4, 128, 0), "C15": pp(19.6, 116, 0),
    "C16": pp(19.6, 124, 0),
    # U5 (inverters) and U3 (AND) on the bottom, where vias are allowed
    "U5": pp(19.0, 60, 30, "B"), "C17": pp(16.4, 52, 0, "B"), "TP1": pp(16.4, 68, 0, "B"),
    "U3": pp(27.6, 93, None, "B"), "C18": pp(25.0, 100, 0, "B"),
    # ---------------- BOTTOM upper half: set-point filter
    "R9": pp(28.0, 104, None, "B"), "C8": pp(28.0, 110, None, "B"), "R10": pp(28.0, 116, None, "B"),
    "C9": pp(28.0, 122, None, "B"), "R11": pp(28.0, 128, None, "B"), "R12": pp(28.0, 134, None, "B"),
    # ---------------- BOTTOM lower-left: dividers (outer ring), comparator parts (wedge)
    # chains run HV end outward: A = R13 (226) -> R14 -> VDIV (~238); B = R16 (256) -> R17 -> VDIV2 (~244)
    "R13": pp(28.4, 228, None, "B"), "R14": pp(28.4, 236, None, "B"),
    "R17": pp(28.4, 246, None, "B"), "R16": pp(28.4, 254, None, "B"),
    # comparator support next to U2 (120 deg wedge, bottom): divider low ends, reference, pull-up, decoupling
    "R15": pp(16.4, 112, 0, "B"), "C10": pp(16.4, 106, 0, "B"),
    "R18": pp(16.4, 128, 0, "B"), "C11": pp(16.4, 134, 0, "B"),
    "R19": pp(22.6, 112, 0, "B"), "R20": pp(22.6, 128, 0, "B"), "C12": pp(23.2, 120, 0, "B"),
    "R21": pp(19.6, 106, 90, "B"), "C13": pp(19.6, 134, 90, "B"),
    "TP3": pp(15.5, 120, 0, "B"),
    # ---------------- BOTTOM lower-right: 15 V reservoir by L1
    "C2": pp(28.8, 320, None, "B"), "C3": pp(28.8, 327, None, "B"), "C4": pp(28.8, 334, None, "B"),
    "C5": pp(26.2, 340, None, "B"), "R1": pp(26.0, 331, None, "B"),
    "TP2": pp(17.5, 292, 0, "B"), "TP4": pp(29.0, 342, 0, "B"),
}
GROUP_TARGET = {}
MECH_POS = {}
for i, (x, y) in enumerate(BOLTS):
    MECH_POS[f"H{i+1}"] = (x, y)
for i, (x, y) in enumerate(PORTS):
    MECH_POS[f"P{i+1}"] = (x, y)
MECH_POS["X1"] = (0.0, 0.0)
MECH_POS["X2"] = LUG

# ------------------------------------------------------------------ geometry of the no-go areas
def sector(a0, a1, r0, r1, n=24):
    pts = [polar(r1, a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    pts += [polar(r0, a1 - (a1 - a0) * i / n) for i in range(n + 1)]
    return Polygon(pts)

BOARD = Point(0, 0).buffer(R_BOARD - 0.5, 128)
CROSS_R0, CROSS_R1 = 15.5, 19.5      # top-layer tracks may cross the bank-current strip here
CURRENT_PATH = sector(-12, 12, 0, R_BOARD + 1)
NOGO_BOTH = unary_union([Point(b).buffer(5.6) for b in BOLTS] + [Point(LUG).buffer(6.5), CURRENT_PATH,
                         Point(HV_PAD).buffer(10.5)])
NOGO_TOP = unary_union([Point(0, 0).buffer(7.2)] + [Point(p).buffer(3.5) for p in PORTS])
NOGO_BOT = Point(0, 0).buffer(15.0)

def load_fp(fpid):
    lib, name = fpid.split(":")
    path = LOCAL.get(lib, os.path.join(FPDIR, lib + ".pretty"))
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise RuntimeError("footprint not found: " + fpid)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp

def crt_poly(fp):
    """Courtyard outline (front or back) as a shapely polygon in plan coords."""
    fp.BuildCourtyardCaches()
    for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        c = fp.GetCourtyard(layer)
        if c.OutlineCount():
            o = c.Outline(0)
            pts = [(pcbnew.ToMM(o.CPoint(i).x) - OX, OY - pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())]
            return Polygon(pts).buffer(0)
    bb = fp.GetBoundingBox(False, False)
    return box(pcbnew.ToMM(bb.GetLeft()) - OX, OY - pcbnew.ToMM(bb.GetBottom()),
               pcbnew.ToMM(bb.GetRight()) - OX, OY - pcbnew.ToMM(bb.GetTop()))

def is_tht(fp):
    return any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())

def legal(poly, sides, placed, hv=False):
    if not BOARD.contains(poly):
        return False
    if poly.intersects(NOGO_BOTH):
        return False
    if "F" in sides and poly.intersects(NOGO_TOP):
        return False
    if "B" in sides and poly.intersects(NOGO_BOT):
        return False
    for q, qs, qhv in placed:
        gap = 0.6 if (hv or qhv) else 0.15         # 300 V class: courtyards carry >= 0.25 mm each, so pads >= 1.0 mm
        if set(sides) & set(qs) and poly.distance(q) < gap:
            return False
    return True

def put(fp, x, y, rot, side):
    fp.SetOrientationDegrees(rot)
    if side == "B":
        fp.Flip(fp.GetPosition(), False)
    poly = crt_poly(fp)
    c = poly.centroid
    pos = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(pos.x + MM(x - c.x), pos.y - MM(y - c.y)))

# two-terminal parts in a chain: (net that must sit at the lower plan angle, net at the higher angle)
CHAIN = {"R13": ("HV_CAP", "DIVA_D1"), "R14": ("DIVA_D1", "VDIV"),
         "R17": ("VDIV2", "DIVB_D1"), "R16": ("DIVB_D1", "HV_CAP")}

def orient_chain(fp, low_net, high_net):
    ang = {}
    for pad in fp.Pads():
        p = pad.GetPosition()
        ang[pad.GetNetname()] = math.degrees(math.atan2(OY - pcbnew.ToMM(p.y), pcbnew.ToMM(p.x) - OX)) % 360
    if ang[low_net] > ang[high_net]:
        fp.SetOrientationDegrees(fp.GetOrientationDegrees() + 180)

def legalise(fp, sides, placed, hv=False):
    poly = crt_poly(fp)
    if legal(poly, sides, placed, hv):
        return poly, (0, 0)
    for k in range(1, 160):
        rad = 0.25 * k
        for a in range(0, 360, 10):
            dx, dy = rad * math.cos(math.radians(a)), rad * math.sin(math.radians(a))
            q = affinity.translate(poly, dx, dy)
            if legal(q, sides, placed, hv):
                pos = fp.GetPosition()
                fp.SetPosition(pcbnew.VECTOR2I(pos.x + MM(dx), pos.y - MM(dy)))
                return crt_poly(fp), (dx, dy)
    return None, None

def outline(board, n=180):
    """Circle as 180 segments: Freerouting stalls on a true circle boundary (2 deg facets, 6 um sagitta)."""
    pts = circle_pts((0, 0), R_BOARD, n)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(P(*a)); s.SetEnd(P(*b))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)

def rule_area(board, poly_pts, name, tracks=False, vias=True, pour=False, layers=("F.Cu", "B.Cu")):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True); z.SetDoNotAllowTracks(tracks); z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowCopperPour(pour); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); [ls.AddLayer(board.GetLayerID(l)) for l in layers]; z.SetLayerSet(ls)
    z.SetZoneName(name)
    o = z.Outline(); o.NewOutline()
    for x, y in poly_pts:
        o.Append(P(x, y))
    board.Add(z)

def circle_pts(c, r, n=48):
    return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]

HV300 = ["HV_CAP", "BOOST_SW", "COIL_PRI", "DIVA_D1", "DIVB_D1"]
POWER = ["ISO_GND", "ISO_15V"]

def setup_rules(board):
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    ds.SetBoardThickness(MM(F.TOP_PLATE_T))
    ds.m_TrackMinWidth = MM(0.2); ds.m_MinClearance = MM(0.2); ds.m_ViasMinSize = MM(0.8)
    ds.m_MinThroughDrill = MM(0.4); ds.m_CopperEdgeClearance = MM(0.5)
    ns = ds.m_NetSettings
    d = ns.m_DefaultNetClass
    d.SetTrackWidth(MM(0.25)); d.SetClearance(MM(0.2)); d.SetViaDiameter(MM(0.8)); d.SetViaDrill(MM(0.4))
    def cls(name, width, clear, nets):
        nc = pcbnew.NETCLASS(name); nc.SetTrackWidth(MM(width)); nc.SetClearance(MM(clear))
        nc.SetViaDiameter(MM(0.8)); nc.SetViaDrill(MM(0.4))
        ns.m_NetClasses[name] = nc
        for n in nets:
            ni = board.FindNet(n)
            if ni:
                ni.SetNetClass(nc)
        return nc
    cls("Power", 0.4, 0.2, POWER)
    cls("HV300", 0.4, 1.0, HV300)   # IPC-2221B B4 (coated, 301-500 V) = 0.8 mm
    cls("HV", 1.0, 10.0, ["HV_SEC"])
    for n in POWER:
        ns.m_NetClassPatternAssignments.push_back(pcbnew.NETCLASS_PATTERN_ASSIGNMENT(n, "Power")) \
            if hasattr(pcbnew, "NETCLASS_PATTERN_ASSIGNMENT") else None

def place():
    parts = json.load(open("trigger_board_parts.json"))
    board = pcbnew.BOARD()
    nets = {}
    for p in parts:
        for n in p["pins"].values():
            if n not in nets:
                ni = pcbnew.NETINFO_ITEM(board, n); board.Add(ni); nets[n] = ni
    setup_rules(board)
    outline(board)
    fps = {}
    for p in parts:
        fp = load_fp(p["footprint"])
        fp.SetReference(p["ref"]); fp.SetValue(p["value"])
        board.Add(fp)
        for pad in fp.Pads():
            if pad.GetNumber() in p["pins"]:
                pad.SetNet(nets[p["pins"][pad.GetNumber()]])
        fps[p["ref"]] = (fp, p)
    placed, report = [], []
    # fixed: mechanical, T1
    for ref, (x, y) in MECH_POS.items():
        fp = fps[ref][0]; fp.SetPosition(P(x, y))
    fp = fps["T1"][0]; fp.SetOrientationDegrees(T1_ROT); fp.SetPosition(P(*T1_PIN1))
    placed.append((crt_poly(fp), "FB", True))
    # listed parts first, then the rest by group; big parts first
    def area(ref):
        return crt_poly(fps[ref][0]).area
    listed = [r for r in PLACE if r in fps]
    rest = [r for r in fps if r not in PLACE and r not in MECH_POS and r != "T1"]
    rest.sort(key=lambda r: -area(r))
    count = {}
    for ref in listed + rest:
        fp, p = fps[ref]
        if ref in PLACE:
            x, y, rot, side = PLACE[ref]
        else:
            report.append(("UNLISTED", ref)); continue
        put(fp, x, y, rot, side)
        if ref in CHAIN:
            orient_chain(fp, *CHAIN[ref])
        sides = "FB" if is_tht(fp) else side
        hv = bool(set(p["pins"].values()) & set(HV300))
        poly, mv = legalise(fp, sides, placed, hv)
        if poly is None:
            report.append(("FAILED", ref)); placed.append((crt_poly(fp), sides, hv)); continue
        placed.append((poly, sides, hv))
        if mv != (0, 0):
            report.append((ref, round(mv[0], 1), round(mv[1], 1)))
    print("legaliser moves / failures:", report)
    # rule areas: no vias inside the gasket seal; no copper near the bolts
    rule_area(board, circle_pts((0, 0), F.GASKET_KEEPOUT_R + 0.5), "GASKET_NO_VIAS", vias=True)
    # bank-current path lug -> seat: no tracks or vias of any net (the ISO_GND pours fill it solid on both faces)
    # B.Cu: solid over the whole strip. F.Cu: solid except a crossing window r 15.5..19.5 where top-layer tracks may
    # cross (the bottom face then carries the bank current alone over 4 mm of length).
    cp = list(sector(-12, 12, F.SEAT_PAD_D / 2 + 0.3, R_BOARD + 0.5).exterior.coords)[:-1]
    rule_area(board, cp, "BANK_CURRENT_PATH_B", tracks=True, vias=True, pour=False, layers=("B.Cu",))
    for r0, r1 in ((F.SEAT_PAD_D / 2 + 0.3, CROSS_R0), (CROSS_R1, R_BOARD + 0.5)):
        cp = list(sector(-12, 12, r0, r1).exterior.coords)[:-1]
        rule_area(board, cp, "BANK_CURRENT_PATH_F", tracks=True, vias=True, pour=False, layers=("F.Cu",))
    cw = list(sector(-12, 12, CROSS_R0, CROSS_R1).exterior.coords)[:-1]
    rule_area(board, cw, "BANK_PATH_CROSSING_NO_VIAS", tracks=False, vias=True, pour=False, layers=("F.Cu", "B.Cu"))
    # bottom face inside the tube (r < 12): the gas side, no tracks (ISO_GND pour only)
    rule_area(board, circle_pts((0, 0), 12.0), "GAS_SIDE_NO_TRACKS", tracks=True, vias=True, pour=False, layers=("B.Cu",))
    # dump loop pre-routed wide on F.Cu: Q1 tab -> C1 (HV_CAP), C1 -> T1 pin 3 (COIL_PRI); ~15 A for ~3 us
    def padpos(ref, num):
        fp = fps[ref][0]
        best = None
        for pad in fp.Pads():
            if pad.GetNumber() == num and (best is None or pad.GetSize().x * pad.GetSize().y > best.GetSize().x * best.GetSize().y):
                best = pad
        return best.GetPosition(), best.GetNet()
    def track(a, b, net, w=1.5):
        t = pcbnew.PCB_TRACK(board); t.SetStart(a); t.SetEnd(b); t.SetWidth(MM(w)); t.SetLayer(pcbnew.F_Cu)
        t.SetNet(net); t.SetLocked(True); board.Add(t)
    qa, n_hv = padpos("Q1", "2"); ca, _ = padpos("C1", "1"); cb, n_pri = padpos("C1", "2"); ta, _ = padpos("T1", "3")
    track(qa, ca, n_hv); track(cb, ta, n_pri)
    for i, b in enumerate(BOLTS):
        rule_area(board, circle_pts(b, F.BOLT_COPPER_KEEPOUT_R), f"BOLT{i+1}_NO_COPPER", tracks=True, vias=True, pour=True)
    pcbnew.SaveBoard("trigger_board.kicad_pcb", board)
    from netclass_pro import fix_pro
    fix_pro("trigger_board.kicad_pcb")
    plot_plan(board, "place_trigger.png")
    return board

def plot_plan(board, fn):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(16, 8))
    for ax, side in zip(axs, ("F", "B")):
        ax.set_aspect("equal"); ax.set_xlim(-34, 34); ax.set_ylim(-34, 34)
        ax.set_title("TOP (F)" if side == "F" else "BOTTOM (B), seen from the top")
        for g, col in ((BOARD, "k"), (NOGO_BOTH, "r"), (NOGO_TOP if side == "F" else NOGO_BOT, "m")):
            geoms = getattr(g, "geoms", [g])
            for gg in geoms:
                x, y = gg.exterior.xy; ax.plot(x, y, col, lw=0.6)
        for fp in board.GetFootprints():
            on_b = fp.GetLayer() == pcbnew.B_Cu
            if (side == "B") != on_b and not is_tht(fp):
                continue
            poly = crt_poly(fp)
            x, y = poly.exterior.xy; ax.fill(x, y, alpha=0.3); ax.plot(x, y, lw=0.5)
            c = poly.centroid; ax.text(c.x, c.y, fp.GetReference(), fontsize=6, ha="center", va="center")
            for pad in fp.Pads():
                pp = pad.GetPosition(); ax.plot(pcbnew.ToMM(pp.x) - OX, OY - pcbnew.ToMM(pp.y), "k.", ms=2)
    plt.tight_layout(); plt.savefig(fn, dpi=110)

def pour(board, netname, layer, prio=0):
    z = pcbnew.ZONE(board)
    z.SetLayer(board.GetLayerID(layer)); z.SetNetCode(board.GetNetcodeFromNetname(netname))
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(MM(0.3)); z.SetMinThickness(MM(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(MM(0.35)); z.SetThermalReliefSpokeWidth(MM(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in circle_pts((0, 0), R_BOARD + 0.5, 96):
        o.Append(P(x, y))
    board.Add(z)

_keep_alive = []
SOLID_GND = {"C6", "C17", "C20"}
FULL_CONNECT = {"X1", "X2", "T1", "Q1", "Q2", "C1"}      # bank current and dump current: no thermal spokes

def import_routes():
    board = pcbnew.LoadBoard("trigger_board.kicad_pcb")
    from ses_import import import_ses
    print("SES import (tracks, vias):", import_ses(board, "trigger_board.ses"))
    pcbnew.SaveBoard("trigger_board.kicad_pcb", board)
    from netclass_pro import fix_pro
    fix_pro("trigger_board.kicad_pcb")

def finish():
    board = pcbnew.LoadBoard("trigger_board.kicad_pcb")
    old_text = [d for d in board.GetDrawings()
                if d.GetClass() in ("PTEXT", "PCB_TEXT") and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)]
    old_zones = [z for z in board.Zones() if not z.GetIsRuleArea()]
    for d in old_text + old_zones:
        board.Remove(d)
    _keep_alive.extend(old_text + old_zones)
    for fp in board.GetFootprints():
        if fp.GetReference() in FULL_CONNECT:
            for pad in fp.Pads():
                if pad.GetNetname() == "ISO_GND":
                    pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    pour(board, "ISO_GND", "F.Cu"); pour(board, "ISO_GND", "B.Cu")
    # silkscreen: keep IC / connector / power references, hide the small parts (they stay on the Fab layers)
    keep = {"J1", "T1", "U1", "U2", "U3", "U4", "U5", "U6", "U7", "Q1", "Q2", "L1", "D1", "C1",
            "TP1", "TP2", "TP3", "TP4", "TP5"}
    for fp in board.GetFootprints():
        t = fp.Reference()
        if fp.GetReference() not in keep:
            t.SetVisible(False)
        else:
            t.SetTextSize(pcbnew.VECTOR2I(MM(0.9), MM(0.9))); t.SetTextThickness(MM(0.13))
    for fp in board.GetFootprints():
        fp.Value().SetVisible(False)
        if fp.GetReference() in ("TP1", "TP2", "TP3", "TP4", "TP5", "T1"):
            fp.Reference().SetVisible(False)
    # pad / hole / edge keep-outs for text, per silk side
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
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            c = t.GetPosition(); g = Point(pcbnew.ToMM(c.x) - OX, OY - pcbnew.ToMM(c.y)).buffer(pcbnew.ToMM(t.GetWidth()) / 2 + 0.2)
            blocked[pcbnew.F_SilkS].append(g); blocked[pcbnew.B_SilkS].append(g)
    inner = Point(0, 0).buffer(R_BOARD - 1.2, 96)
    def silk(text, x, y, size=1.0, layer=pcbnew.F_SilkS, angle=0, search=True):
        w, h = 0.78 * size * len(text) + 0.4, size + 0.4
        best = None
        for k in range(0, 60 if search else 1):
            for a in range(0, 360, 20 if k else 360):
                cx, cy = x + 0.5 * k * math.cos(math.radians(a)), y + 0.5 * k * math.sin(math.radians(a))
                g = affinity.rotate(sbox(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), angle, origin=(cx, cy))
                if inner.contains(g) and not any(g.intersects(q) for q in blocked[layer]):
                    best = (cx, cy, g); break
            if best:
                break
        if best is None:
            print("no room for silk text:", text); return
        cx, cy, g = best
        blocked[layer].append(g.buffer(0.2))
        t = pcbnew.PCB_TEXT(board); t.SetText(text); t.SetPosition(P(cx, cy)); t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(size * 0.15))
        t.SetTextAngleDegrees(angle)
        if layer == pcbnew.B_SilkS:
            t.SetMirrored(True)
        board.Add(t)
    silk("SPARK GAP B1 TOP PLATE RevA", 0, -24.0, 1.0, pcbnew.B_SilkS)
    silk("EMMICo 2026-11", 0, -26.0, 0.9, pcbnew.B_SilkS)
    silk("LIVE: AT SEAT (BANK+) POTENTIAL", 0, 22.0, 0.9, pcbnew.B_SilkS)
    silk("HV", HV_PAD[0] + 3.0, HV_PAD[1] - 3.0, 1.4)
    silk("IN BANK+", LUG[0] - 2.0, LUG[1] + 8.0, 0.9)
    silk("GAS", PORTS[0][0] - 3.8, PORTS[0][1], 0.9); silk("GAS", PORTS[1][0] - 3.8, PORTS[1][1], 0.9)
    silk("J1: 15V 0V TRG EN PWM DONE", *polar(23.0, 40), 0.8, pcbnew.F_SilkS, 62 - 90)
    filler = pcbnew.ZONE_FILLER(board); filler.Fill(board.Zones())
    for fp in board.GetFootprints():       # pads the pour can reach with one spoke only: connect solid
        for pad in fp.Pads():
            if pad.GetNetname() == "ISO_GND" and fp.GetReference() in SOLID_GND:
                pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    filler = pcbnew.ZONE_FILLER(board); filler.Fill(board.Zones())
    pcbnew.SaveBoard("trigger_board.kicad_pcb", board)
    from netclass_pro import fix_pro
    fix_pro("trigger_board.kicad_pcb")
    print("tracks+vias:", len(board.GetTracks()))

def fix_dsn(fn):
    """KiCad 7's DSN export leaves every net in kicad_default; move them into their classes."""
    s = open(fn).read()
    classes = {"Power": POWER, "HV300": HV300, "HV": ["HV_SEC"]}
    i = s.index("(class kicad_default"); j = s.index("(circuit", i)
    allc = sum(classes.values(), [])
    keep = [t for t in s[i:j].split() if t not in allc]
    s = s[:i] + " ".join(keep) + "\n      " + s[j:]
    for name, nets in classes.items():
        s = s.replace(f"(class {name}\n", f"(class {name} " + " ".join(nets) + "\n")
    # the router gets the HV pad's 10 mm as a keep-out instead of a class clearance (the class stays for KiCad DRC)
    s = s.replace("(clearance 10000.1)", "(clearance 200.1)")
    # Freerouting 1.9 cannot leave a pad whose class clearance is 1.5 mm when the next pad is 1.8 mm away (1206):
    # route the 300 V class at 1.0 mm here; KiCad DRC checks the real 1.5 mm afterwards
    s = s.replace("(clearance 1500.1)", "(clearance 1000.1)")
    i = s.index("(keepout"); 
    pts = " ".join(f"{(OX + x) * 1000:.0f} {-(OY - y) * 1000:.0f}" for x, y in circle_pts(HV_PAD, F.HV_CLEARANCE + 1.3, 48))
    ko = "".join(f'(keepout "" (polygon {l} 0  {pts}))\n    ' for l in ("F.Cu", "B.Cu"))
    s = s[:i] + ko + s[i:]
    # ISO_GND is left to the pours (both faces) and stitching vias: drop it from the router's netlist
    i = s.index("(net ISO_GND"); j = s.index(")\n    )", i) + 7
    s = s[:i] + s[j:]
    s = s.replace(" ISO_GND ", " ")
    open(fn, "w").write(s)

if __name__ == "__main__":
    if sys.argv[1] == "place":
        b = place()
        print("DSN:", pcbnew.ExportSpecctraDSN(b, "trigger_board.dsn"))
        fix_dsn("trigger_board.dsn")
    elif sys.argv[1] == "import":
        import_routes()
    elif sys.argv[1] == "finish":
        finish()
