"""Spark Gap Module, build 1: BASE PCB RevB layout (KiCad 7 pcbnew API). RevA's layout with the isolated supply
changed to the Murata MGJ6D121505SC SIP: the tab is 13 mm longer (x to 89, Danny 2026-11-25 "Lengthen") and the
MGJ6 stands alone in that strip, input pins below the isolation band, output pins above it. Everything else keeps
its RevA place except the parts that belong at the module's pins (C13, FB1 at the input; C14, C15 at the output).

    python3 layout_base_board_revB.py place     -> base_board_revB.kicad_pcb (placed, outline, zones), .dsn
    (freerouting) base_board_revB.dsn -> base_board_revB.ses
    python3 layout_base_board_revB.py finish    -> imports routes, fills zones, saves

Reads base_board_revB_parts.json (from gen_base_board_revB.py) so the netlist has one source.
Plan coordinates are maths-style (y up) about the stack axis; KiCad's y is down, handled in P().
"""
import json, sys, math, os
import pcbnew
sys.path.insert(0, "/home/claude/sg")
import frame as F

FPDIR = "/usr/share/kicad/footprints"
OX, OY = 100.0, 100.0          # board origin (stack axis) in KiCad sheet coords
MM = pcbnew.FromMM
TAB_X1 = F.TAB_X1_REVB         # 89.0 (RevA 76.0)
NAME = "base_board_revB"

def P(x, y):
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY - y))

# ------------------------------------------------------------------ placement (x, y, rot_deg, side)
# rot is KiCad rotation (counter-clockwise on screen). side "F" or "B".
PLACE = {
    # ---- inside the cylinder, +y half-moon (the motor body keeps the -y half clear)
    "J3": (0.0, 21.8, 0, "F"),        # motor 5-pin XH
    "U2": (-12.0, 13.0, 0, "F"),      # MCU
    "C5": (-6.0, 15.0, 90, "F"), "C6": (-6.0, 10.8, 90, "F"),       # MCU decoupling
    "C7": (-17.8, 8.6, 0, "F"),       # NRST
    "R8": (-17.8, 17.5, 0, "F"),      # MCU_RX pull-up
    "U3": (12.5, 12.0, 0, "F"), "C9": (17.8, 17.0, 90, "F"),        # ULN2003A
    "D3": (-3.0, 7.4, 0, "F"), "R1": (-3.0, 9.2, 0, "F"),           # power LED (seen through a window)
    "D4": (3.0, 7.4, 0, "F"), "R9": (3.0, 9.2, 0, "F"),             # status LED
    "U1": (-22.0, 3.5, 0, "F"), "C3": (-22.0, 6.6, 0, "F"), "C4": (-18.4, 3.5, 90, "F"),
    "R2": (-21.0, 12.0, 90, "F"), "R3": (-22.6, 12.0, 90, "F"), "C8": (-21.8, 15.4, 0, "F"),
    # ---- connector tab, non-isolated side (y < 9.6)
    "J1": (43.5, -23.0, 0, "F"),      # Micro-Fit 2x2, 12 V
    "D1": (53.0, -25.5, 0, "F"), "F1": (59.0, -25.5, 0, "F"), "D2": (53.0, -21.0, 180, "F"),
    "C1": (59.0, -21.5, 0, "F"), "C2": (59.0, -18.5, 0, "F"),
    "J2": (70.0, -13.0, 0, "F"),      # 2x4 IDC to the drive board
    "R6": (64.5, -5.0, 90, "F"), "R7": (66.3, -5.0, 90, "F"),
    "Q1": (64.5, -17.0, 90, "F"), "R10": (64.5, -13.0, 90, "F"),
    "J6": (41.5, -11.0, 0, "F"),      # SWD 1x5
    "J4": (51.0, -13.0, 0, "F"), "R4": (56.5, -9.0, 0, "F"), "R5": (56.5, -7.2, 0, "F"),  # SENSE
    "J7": (47.5, -5.0, 0, "F"),       # SPARE 1x6 (not fitted)
    # +12 V filter for the MGJ6 input, below J2 and the module's input end
    "FB1": (76.5, -24.6, 0, "F"), "C13": (81.5, -22.2, 0, "F"),
    "C18": (50.5, 6.8, 0, "F"), "C19": (50.5, 4.4, 0, "F"),
    "U4": (53.5, 1.0, 0, "F"), "C10": (53.5, -1.8, 0, "F"),
    "U5": (57.5, 1.5, 90, "F"), "R13": (61.0, 2.8, 0, "F"), "C11": (61.0, 0.8, 0, "F"),
    "C12": (64.0, 2.5, 90, "F"), "R11": (67.0, 0.8, 0, "F"), "R12": (67.0, 2.6, 0, "F"),
    "R14": (70.0, 1.8, 90, "F"), "R16": (66.5, 6.5, 0, "F"),
    # ---- isolation barrier
    # MGJ6 SIP standing in the RevB strip, label face toward -x. Pins (plan): 1 (81.20, -18.02), 2 (81.20, -15.48),
    # 7 (78.66, -15.48), 8 (78.66, -18.02) below the band; 3 (81.20, 15.00), 6 (78.66, 15.00), 4 (81.20, 17.54),
    # 5 (78.66, 17.54) above it. Body x 76.90..87.80, y -19.68..19.21. Entry is the courtyard centre.
    "U6": (82.35, -0.235, 270, "F"),
    "U8": (58.5, 11.5, 90, "F"),      # Si8641ED: side 1 low y, side 2 high y
    # ---- isolated side (y > 13.4)
    "C14": (75.0, 15.6, 90, "F"), "C15": (75.0, 19.6, 90, "F"),     # at the MGJ6 output pins
    "U7": (50.4, 19.8, 0, "F"),
    "C16": (49.6, 23.6, 90, "F"), "C17": (52.6, 23.6, 90, "F"),
    "C20": (60.0, 19.2, 0, "F"), "C21": (63.5, 19.2, 0, "F"), "R15": (66.5, 18.5, 90, "F"),
    "J5": (66.0, 24.8, 0, "F"),       # 6-pin lead to the top-plate trigger board
    # ---- test points
    "TP1": (53.5, -4.0, 0, "F"), "TP2": (61.0, -2.0, 0, "F"), "TP3": (70.0, 18.5, 0, "F"),
    "TP4": (73.0, 18.5, 0, "F"), "TP7": (-4.5, 13.0, 0, "F"), "TP8": (-4.5, 10.5, 0, "F"), "TP5": (48.0, -18.5, 0, "F"), "TP6": (48.0, -21.5, 0, "F"),
}
MECH = {   # mounting holes
    "H1": (F.CYL_FIX_R * math.cos(math.radians(45)), F.CYL_FIX_R * math.sin(math.radians(45))),
    "H2": (F.CYL_FIX_R * math.cos(math.radians(135)), F.CYL_FIX_R * math.sin(math.radians(135))),
    "H3": (F.CYL_FIX_R * math.cos(math.radians(225)), F.CYL_FIX_R * math.sin(math.radians(225))),
    "H4": (F.CYL_FIX_R * math.cos(math.radians(315)), F.CYL_FIX_R * math.sin(math.radians(315))),
    "H5": F.STANDOFF_XY[0], "H6": F.STANDOFF_XY[1],
}

def load_fp(fpid):
    lib, name = fpid.split(":")
    d = "/home/claude/sg/pcb" if lib == "SparkGap" else FPDIR
    fp = pcbnew.FootprintLoad(os.path.join(d, lib + ".pretty"), name)
    if fp is None:
        raise RuntimeError("footprint not found: " + fpid)
    return fp

def outline(board):
    """Circle R36 merged with the connector tab (rectangle with rounded outer corners)."""
    R = F.PCB_R
    y0, y1, x1, cr = F.TAB_Y0, F.TAB_Y1, TAB_X1, F.TAB_CORNER_R
    xj = math.sqrt(R * R - y1 * y1)                    # where the tab's top edge meets the circle
    xj0 = math.sqrt(R * R - y0 * y0)                   # ... and its bottom edge
    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)
    def arc(c, start, end):        # KiCad arc: centre, start, end (clockwise on screen = ccw in maths after flip)
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetCenter(P(*c)); s.SetStart(P(*start)); s.SetEnd(P(*end))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)
    # big arc from (xj, y1) anticlockwise (maths) round to (xj, y0)
    a0 = math.degrees(math.atan2(y1, xj)); a1 = 360 + math.degrees(math.atan2(y0, xj0))
    pts = [(R * math.cos(math.radians(a)), R * math.sin(math.radians(a)))
           for a in [a0 + (a1 - a0) * i / 64 for i in range(65)]]
    for a, b in zip(pts[:-1], pts[1:]):
        seg(a, b)
    def fillet(c, a_from, a_to, n=8):
        q = [(c[0] + cr * math.cos(math.radians(a_from + (a_to - a_from) * i / n)),
              c[1] + cr * math.sin(math.radians(a_from + (a_to - a_from) * i / n))) for i in range(n + 1)]
        for a, b in zip(q[:-1], q[1:]):
            seg(a, b)
    seg((xj0, y0), (x1 - cr, y0))
    fillet((x1 - cr, y0 + cr), -90, 0)
    seg((x1, y0 + cr), (x1, y1 - cr))
    fillet((x1 - cr, y1 - cr), 0, 90)
    seg((x1 - cr, y1), (xj, y1))

def keepout(board, poly, layers=("F.Cu", "B.Cu"), name="BARRIER"):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); [ls.AddLayer(board.GetLayerID(l)) for l in layers]; z.SetLayerSet(ls)
    z.SetZoneName(name)
    o = z.Outline(); o.NewOutline()
    for x, y in poly:
        o.Append(P(x, y))
    board.Add(z)

def pour(board, netname, poly, layer, prio=0):
    z = pcbnew.ZONE(board)
    z.SetLayer(board.GetLayerID(layer)); z.SetNetCode(board.GetNetcodeFromNetname(netname))
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(MM(0.3)); z.SetMinThickness(MM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(MM(0.3)); z.SetThermalReliefSpokeWidth(MM(0.4))
    o = z.Outline(); o.NewOutline()
    for x, y in poly:
        o.Append(P(x, y))
    board.Add(z)

BARRIER = [(30.0, 9.6), (91.0, 9.6), (91.0, 13.4), (36.3, 13.4), (36.3, 32.0), (30.0, 32.0)]   # isolation band on the tab
ISO_REGION = [(36.3, 13.4), (91.0, 13.4), (91.0, 32.0), (36.3, 32.0)]
# Murata's recommended layout: no copper on any layer under the module between its input and output pin groups
MGJ6_KEEPOUT = [(76.4, -14.0), (88.3, -14.0), (88.3, 13.6), (76.4, 13.6)]

ISO_NETS = {"ISO_GND", "ISO_15V", "ISO_3V3", "ISO_NEG5", "TRIG_ISO", "CHG_EN_ISO", "CHG_PWM_ISO", "CHG_DONE_ISO"}
STRADDLE = {"U6", "U8"}
FIXED = {"J1", "J2", "J3", "J5", "U2", "U3", "U6", "U8"}

def crt_rect(fp):
    """Courtyard bbox in plan coords (x0, y0, x1, y1)."""
    c = fp.GetCourtyard(pcbnew.F_CrtYd)
    bb = c.BBox() if c.OutlineCount() else fp.GetBoundingBox(False, False)
    x0 = pcbnew.ToMM(bb.GetLeft()) - OX; x1 = pcbnew.ToMM(bb.GetRight()) - OX
    y0 = OY - pcbnew.ToMM(bb.GetBottom()); y1 = OY - pcbnew.ToMM(bb.GetTop())
    return [x0, y0, x1, y1]

def inside_board(r):
    x0, y0, x1, y1 = r
    m = 0.6
    for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        in_circle = math.hypot(x, y) < F.PCB_R - m
        in_tab = (x > 0 and F.TAB_Y0 + m < y < F.TAB_Y1 - m and x < TAB_X1 - m
                  and math.hypot(min(x, 30), y) > 0)
        if not (in_circle or (in_tab and x >= math.sqrt(max(F.PCB_R**2 - F.TAB_Y1**2, 0)) - 0.01)):
            if not in_circle:
                return False
    return True

def rect_hits_circle(r, c, rad):
    x0, y0, x1, y1 = r
    nx, ny = min(max(c[0], x0), x1), min(max(c[1], y0), y1)
    return math.hypot(nx - c[0], ny - c[1]) < rad

def legal(ref, r, domain, placed):
    x0, y0, x1, y1 = r
    if not inside_board(r):
        return False
    # cylinder wall and flange ring: nothing between r = 26.6 and 36.4, except on the tab beyond x = 36.6
    for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1), ((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1), (x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)):
        rr = math.hypot(x, y)
        if 26.6 < rr < 36.6 and x < 36.6:
            return False
    # motor body, cable housing, standoffs, fixing holes
    if rect_hits_circle(r, (0, -F.MOT_SHAFT_OFFSET), F.MOT_BODY_D / 2 + 0.6):
        return False
    if x1 > -8.0 and x0 < 8.0 and y0 < -F.MOT_SHAFT_OFFSET:
        return False
    for c in list(MECH.values()):
        if rect_hits_circle(r, c, 3.6):
            return False
    # isolation domains on the tab
    if domain == "iso" and not (y0 >= 13.7 and x0 >= 36.6):
        return False
    if domain == "gnd" and x1 > 29.7 and y1 > 9.3:
        return False
    for q in placed.values():
        if not (x1 + 0.1 <= q[0] or q[2] + 0.1 <= x0 or y1 + 0.1 <= q[1] or q[3] + 0.1 <= y0):
            return False
    return True

def legalise(board, parts):
    nets_of = {p["ref"]: set(p["pins"].values()) for p in parts}
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    placed, moved = {}, []
    order = sorted(fps, key=lambda r: (r not in FIXED, r.startswith("H"), -len(nets_of.get(r, ())), r))
    for ref in order:
        fp = fps[ref]
        r = crt_rect(fp)
        if ref.startswith("H"):
            placed[ref] = r; continue
        domain = "both" if ref in STRADDLE else ("iso" if nets_of[ref] & ISO_NETS else "gnd")
        if ref in FIXED:
            if not legal(ref, r, domain, placed):
                print("FIXED part not legal:", ref, [round(v, 1) for v in r])
            placed[ref] = r; continue
        if legal(ref, r, domain, placed):
            placed[ref] = r; continue
        best = None
        for k in range(1, 120):
            rad = 0.25 * k
            for a in range(0, 360, 15):
                dx, dy = rad * math.cos(math.radians(a)), rad * math.sin(math.radians(a))
                rr = [r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy]
                if legal(ref, rr, domain, placed):
                    best = (dx, dy); break
            if best:
                break
        if best is None:
            print("COULD NOT LEGALISE", ref); placed[ref] = r; continue
        pos = fp.GetPosition()
        fp.SetPosition(pcbnew.VECTOR2I(pos.x + MM(best[0]), pos.y - MM(best[1])))
        placed[ref] = crt_rect(fp); moved.append((ref, round(best[0], 2), round(best[1], 2)))
    print("moved:", moved)

def place():
    parts = json.load(open(NAME + "_parts.json"))
    board = pcbnew.BOARD()
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    ds.m_TrackMinWidth = MM(0.2); ds.m_MinClearance = MM(0.2); ds.m_ViasMinSize = MM(0.6)
    ds.m_MinThroughDrill = MM(0.3); ds.m_CopperEdgeClearance = MM(0.4)
    # nets
    nets = {}
    for p in parts:
        for n in p["pins"].values():
            if n not in nets and not n.startswith("__"):
                ni = pcbnew.NETINFO_ITEM(board, n); board.Add(ni); nets[n] = ni
    # net classes: power wider
    nc_default = ds.m_NetSettings.m_DefaultNetClass
    nc_default.SetTrackWidth(MM(0.25)); nc_default.SetClearance(MM(0.2))
    nc_default.SetViaDiameter(MM(0.6)); nc_default.SetViaDrill(MM(0.3))
    pwr = pcbnew.NETCLASS("Power"); pwr.SetTrackWidth(MM(0.6)); pwr.SetClearance(MM(0.25))
    pwr.SetViaDiameter(MM(0.8)); pwr.SetViaDrill(MM(0.4))
    ds.m_NetSettings.m_NetClasses["Power"] = pwr
    for n in ("+12V_IN", "+12V", "+12V_DCDC", "GND", "ISO_GND", "ISO_15V",
              "MOT_A_BLU", "MOT_B_PNK", "MOT_C_YEL", "MOT_D_ORG"):
        ds.m_NetSettings.m_NetClassPatternAssignments.push_back(
            pcbnew.NETCLASS_PATTERN_ASSIGNMENT(n, "Power")) if hasattr(pcbnew, "NETCLASS_PATTERN_ASSIGNMENT") else None
    outline(board)
    missing = []
    for p in parts:
        ref = p["ref"]
        fp = load_fp(p["footprint"])
        lib_, name_ = p["footprint"].split(":"); fp.SetFPID(pcbnew.LIB_ID(lib_, name_))
        fp.SetReference(ref); fp.SetValue(p["value"])
        board.Add(fp)
        for pad in fp.Pads():
            num = pad.GetNumber()
            if num in p["pins"] and not p["pins"][num].startswith("__"):
                pad.SetNet(nets[p["pins"][num]])   # no-connect pins get no net: RevA's layout gave them one
                                                    # shared net "__NOCONNECT" and the router joined them (2026-11-25)
        if ref in MECH:
            x, y = MECH[ref]; fp.SetPosition(P(x, y)); continue
        if ref not in PLACE or PLACE[ref] is None:
            missing.append(ref); continue
        x, y, rot, side = PLACE[ref]
        # centre the footprint's courtyard on (x, y)
        fp.SetOrientationDegrees(rot)
        bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox() if fp.GetCourtyard(pcbnew.F_CrtYd).OutlineCount() else fp.GetBoundingBox(False, False)
        cx, cy = bb.GetCenter().x, bb.GetCenter().y
        pos = fp.GetPosition()
        fp.SetPosition(pcbnew.VECTOR2I(pos.x + (P(x, y).x - cx), pos.y + (P(x, y).y - cy)))
        if side == "B":
            fp.Flip(fp.GetPosition(), False)
    if missing:
        print("NOT PLACED:", missing)
    legalise(board, parts)
    # keepout for the isolation barrier; pours
    keepout(board, BARRIER)
    keepout(board, MGJ6_KEEPOUT, name="MGJ6_BARRIER")
    R = F.PCB_R + 1
    circ = [(R * math.cos(math.radians(a)), R * math.sin(math.radians(a))) for a in range(0, 360, 5)]
    # GND pour on B.Cu everywhere except the isolated corner; ISO_GND pour on B.Cu in the isolated corner
    gnd_poly = [(-40, -40), (91, -40), (91, 9.6), (33, 9.6), (33, 40), (-40, 40)]
    # assembly references on Dwgs.User: cylinder wall, flange, motor body, ears, cable housing, glass clamp circle
    def circle(c, r, layer=pcbnew.Dwgs_User, w=0.15):
        sh = pcbnew.PCB_SHAPE(board); sh.SetShape(pcbnew.SHAPE_T_CIRCLE); sh.SetCenter(P(*c))
        sh.SetEnd(P(c[0] + r, c[1])); sh.SetLayer(layer); sh.SetWidth(MM(w)); board.Add(sh)
    def rect(x0, y0, x1, y1, layer=pcbnew.Dwgs_User):
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            sh = pcbnew.PCB_SHAPE(board); sh.SetShape(pcbnew.SHAPE_T_SEGMENT); sh.SetStart(P(*a)); sh.SetEnd(P(*b))
            sh.SetLayer(layer); sh.SetWidth(MM(0.15)); board.Add(sh)
    circle((0, 0), F.CYL_ID / 2); circle((0, 0), F.CYL_OD / 2); circle((0, 0), F.CYL_FLANGE_OD / 2)
    circle((0, -F.MOT_SHAFT_OFFSET), F.MOT_BODY_D / 2, pcbnew.Cmts_User)
    for x, y in F.STANDOFF_XY:
        circle((x, y), 3.5, pcbnew.Cmts_User)
    rect(-7.5, -F.MOT_HOUSING_REACH, 7.5, -F.MOT_SHAFT_OFFSET - 10, pcbnew.Cmts_User)
    circle((0, 0), 2.5, pcbnew.Cmts_User)    # shaft
    t = pcbnew.PCB_TEXT(board); t.SetText("28BYJ-48 body above (z 1..20): no parts"); t.SetPosition(P(0, -12))
    t.SetLayer(pcbnew.Cmts_User); t.SetTextSize(pcbnew.VECTOR2I(MM(1.2), MM(1.2))); board.Add(t)
    pcbnew.SaveBoard(NAME + ".kicad_pcb", board)
    fix_classes()
    print("saved; footprints:", len(board.GetFootprints()))
    return board

GND_POLY = [(-40, -40), (91, -40), (91, 9.6), (30, 9.6), (30, 40), (-40, 40)]

def finish():
    board = pcbnew.LoadBoard(NAME + ".kicad_pcb")
    from ses_import import import_ses
    if os.path.exists(NAME + ".ses") and not any(t for t in board.GetTracks()):
        print("SES import (tracks, vias):", import_ses(board, NAME + ".ses"))
    pour(board, "GND", GND_POLY, "B.Cu")
    pour(board, "ISO_GND", ISO_REGION, "B.Cu")
    pour(board, "GND", GND_POLY, "F.Cu")
    pour(board, "ISO_GND", ISO_REGION, "F.Cu")
    # silkscreen: keep IC / connector references, hide small-part and hole references (they stay on F.Fab)
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        t = fp.Reference()
        if ref not in ("J1", "J2", "J3", "J4", "J5", "J6", "U2", "U3", "U6", "U8"):
            t.SetVisible(False)
        else:
            t.SetTextSize(pcbnew.VECTOR2I(MM(0.9), MM(0.9))); t.SetTextThickness(MM(0.13))
    def silk(text, x, y, size=1.0, layer=pcbnew.F_SilkS, angle=0):
        t = pcbnew.PCB_TEXT(board); t.SetText(text); t.SetPosition(P(x, y)); t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(size * 0.15))
        t.SetTextAngleDegrees(angle)
        if layer == pcbnew.B_SilkS:
            t.SetMirrored(True)
        board.Add(t)
    silk("SPARK GAP MODULE  BUILD 1  BASE  RevB", 0, -24.0, 1.2, pcbnew.B_SilkS)
    silk("EMMICo 2026-11", 0, -26.2, 1.0, pcbnew.B_SilkS)
    silk("J2: 3 GND  4 TRIG  5 READY(L=ready)  6 RX  7 TX", 52.5, -27.6, 0.8, pcbnew.B_SilkS)
    silk("12V", 43.5, -27.8, 0.9)
    silk("DRIVE BOARD J7", 70.0, -25.2, 0.8)
    silk("TRIGGER BOARD (SEAT POTENTIAL)", 64.0, 29.0, 0.8)
    silk("ISOLATED", 70.0, 11.5, 0.8)
    for xa, xb in ((48.2, 52.4), (64.6, 66.0)):
        sh = pcbnew.PCB_SHAPE(board); sh.SetShape(pcbnew.SHAPE_T_SEGMENT); sh.SetStart(P(xa, 11.5)); sh.SetEnd(P(xb, 11.5))
        sh.SetLayer(pcbnew.F_SilkS); sh.SetWidth(MM(0.2)); board.Add(sh)
    silk("MGJ6", 72.0, 0.0, 0.9, angle=90)
    filler = pcbnew.ZONE_FILLER(board); filler.Fill(board.Zones())
    pcbnew.SaveBoard(NAME + ".kicad_pcb", board)
    fix_classes()
    print("tracks:", len(board.GetTracks()))

POWER_NETS = ["+12V_IN", "+12V", "+12V_DCDC", "GND", "ISO_GND", "ISO_15V", "MOT_A_BLU", "MOT_B_PNK", "MOT_C_YEL", "MOT_D_ORG"]

def fix_dsn(fn):
    """KiCad 7's DSN export puts every net in kicad_default; move the Power nets into their class so the router
    uses the Power width and clearance (RevA's routes were made at the default rules)."""
    s = open(fn).read()
    i = s.index("(class kicad_default"); j = s.index("(circuit", i)
    s = s[:i] + " ".join(t for t in s[i:j].split() if t not in POWER_NETS) + "\n      " + s[j:]
    s = s.replace("(class Power\n", "(class Power " + " ".join('"%s"' % n if n.startswith("+") else n for n in POWER_NETS) + "\n", 1)
    open(fn, "w").write(s)

def fix_classes():
    from netclass_pro import fix_pro
    fix_pro(NAME + ".kicad_pcb", {"Power": [n.replace("+", "\\+") for n in POWER_NETS]})

if __name__ == "__main__":
    if sys.argv[1] == "place":
        b = place()
        print("DSN:", pcbnew.ExportSpecctraDSN(b, NAME + ".dsn"))
        fix_dsn(NAME + ".dsn")
    elif sys.argv[1] == "finish":
        finish()
