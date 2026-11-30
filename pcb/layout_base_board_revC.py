"""Spark Gap Module, build 1: BASE PCB RevC layout (KiCad 7 pcbnew API). Claude, 2026-11-29.

RevB's placement for every RevB part, on a wider tab (y -40..+40 instead of -29..+29.8, starting at x 20), with the RevC
sensing parts added: the trigger-board link isolator U10 beside U8, the OR gate U9, the arc-current CT input (J8),
the fibre receiver U15 at the -y edge with its port over the edge, the comparator U14, the 5 V supply for the receiver,
and USB-C with its own isolated island (J9, U11, U12) joined to the board through U13.
The tab still sits inside the printed base's outline (base y -52..+52); the board's outer box grows from 125 x 72 to
125 x 80.

    python3 layout_base_board_revC.py place     -> base_board_revC.kicad_pcb (placed, outline, zones), .dsn
    (freerouting) base_board_revC.dsn -> base_board_revC.ses
    python3 layout_base_board_revC.py finish    -> imports routes, fills zones, saves

Reads base_board_revC_parts.json (from gen_base_board_revC.py). Plan coordinates are maths-style (y up) about the
stack axis; KiCad's y is down, handled in P().
"""
import json, sys, math, os
import pcbnew
sys.path.insert(0, "/home/claude/sg")
import frame as F
sys.argv_saved = list(sys.argv); sys.argv = [sys.argv[0], "noop"]
import layout_base_board_revB as LB
sys.argv = sys.argv_saved

OX, OY = 100.0, 100.0
MM = pcbnew.FromMM
NAME = "base_board_revC"
TAB_X0, TAB_X1 = 20.0, 89.0
TAB_Y0, TAB_Y1 = -40.0, 40.0
TAB_R = 4.0
P = LB.P
load_fp = LB.load_fp

# ------------------------------------------------------------------ outline
def outline(board):
    R = F.PCB_R
    yj = math.sqrt(R * R - TAB_X0 * TAB_X0)            # 29.93: where x = 20 meets the circle
    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)
    a0 = math.degrees(math.atan2(yj, TAB_X0)); a1 = 360 - a0
    pts = [(R * math.cos(math.radians(a)), R * math.sin(math.radians(a)))
           for a in [a0 + (a1 - a0) * i / 64 for i in range(65)]]
    for a, b in zip(pts[:-1], pts[1:]):
        seg(a, b)
    def fillet(c, a_from, a_to, n=8):
        q = [(c[0] + TAB_R * math.cos(math.radians(a_from + (a_to - a_from) * i / n)),
              c[1] + TAB_R * math.sin(math.radians(a_from + (a_to - a_from) * i / n))) for i in range(n + 1)]
        for a, b in zip(q[:-1], q[1:]):
            seg(a, b)
        return q[0], q[-1]
    x0, x1, y0, y1, r = TAB_X0, TAB_X1, TAB_Y0, TAB_Y1, TAB_R
    seg((x0, -yj), (x0, y0 + r)); fillet((x0 + r, y0 + r), 180, 270)
    seg((x0 + r, y0), (x1 - r, y0)); fillet((x1 - r, y0 + r), 270, 360)
    seg((x1, y0 + r), (x1, y1 - r)); fillet((x1 - r, y1 - r), 0, 90)
    seg((x1 - r, y1), (x0 + r, y1)); fillet((x0 + r, y1 - r), 90, 180)
    seg((x0, y1 - r), (x0, yj))

# ------------------------------------------------------------------ regions
BARRIER = [(30.0, 9.6), (91.0, 9.6), (91.0, 13.4), (36.3, 13.4), (36.3, 41.0), (30.0, 41.0)]
ISO_REGION = [(36.3, 13.4), (91.0, 13.4), (91.0, 41.0), (36.3, 41.0)]
MGJ6_KEEPOUT = LB.MGJ6_KEEPOUT
# Danny's maker's mark (underside silkscreen) sits in this clear ISO_GND patch (his 2026-11-28 15:33 choice): no B.Cu
# track and no via in it, as on RevB. Plan coordinates of RevB's patch (KiCad x 136.30-155.50, y 70.65-86.60).
MARK_PATCH = [(36.3, 13.4), (55.5, 13.4), (55.5, 29.35), (36.3, 29.35)]
# USB island (USB_GND), bottom-left of the tab, joined to the board only through U13 (Si8642BB, 2.5 kVrms).
# The island edge and the 3.8 mm gap round it are set in place() from the parts placed there.
USB_GAP = 3.8
U13_GAP = 3.4
ISO_NETS = LB.ISO_NETS | {"CMD_ISO", "DATA_ISO"}
USB_NETS = {"USB_GND", "VBUS", "CC1", "CC2", "USB_DP_C", "USB_DM_C", "USB_DP", "USB_DM", "USB_3V3", "FT_TXD", "FT_RXD"}
STRADDLE = {"U6": "gnd/iso", "U8": "gnd/iso", "U10": "gnd/iso", "U13": "usb/gnd"}
POWER_NETS = ["+12V_IN", "+12V", "+12V_DCDC", "ISO_15V", "MOT_A_BLU", "MOT_B_PNK", "MOT_C_YEL",
              "MOT_D_ORG", "+5V", "+5V_FIBRE", "CT_A"]
GND_NETS = ["GND", "ISO_GND"]          # routed at 0.3 mm only to join everything; both faces are poured
FINE_NETS = ["USB_GND", "VBUS", "CC1", "CC2", "USB_DP_C", "USB_DM_C", "USB_DP", "USB_DM"]   # 0.5 mm pitch at J9

# ------------------------------------------------------------------ placement (x, y, rot_deg): courtyard centre
# Every RevB part keeps its place on the routed RevB board (base_board_revB.kicad_pcb, after RevB's legalising pass),
# except the ones listed here (absolute) and D1, D2 (1 mm up, clear of the USB island).
REVB_BOARD = "base_board_revB.kicad_pcb"
NUDGE = {"D1": (0.0, 1.0), "D2": (0.0, 1.0)}
PLACE = {}
PLACE.update({
    # moved RevB parts
    "J5": (66.25, 28.0, 0, "F"),           # 8-way (pins 7, 8 to U10), 3 mm above RevB's place; JST PH since 2026-11-30
                                           # (was XH at 68.0: pin 1 kept where it was, 159.25 / 71.475 on the board)
    "R15": (66.6, 19.4, 90, "F"),
    "C14": (79.6, 22.4, 0, "F"), "C15": (84.2, 22.6, 90, "F"),   # above the MGJ6's output pins
    "TP3": (69.5, 22.6, 0, "F"), "TP4": (72.5, 22.6, 0, "F"),
    "R16": (66.5, 4.65, 0, "F"),
    # C16 (15 V in) and C17 (3.3 V out) swap sides so U7 reaches both without a via: the maker's-mark patch takes
    # no via and no B.Cu track
    "C16": (52.6, 23.6, 90, "F"), "C17": (49.6, 23.6, 90, "F"),
    # RevC
    "U10": (70.3, 11.5, 90, "F"),          # Si8642BD beside U8: side 1 low y, side 2 high y
    "U9": (61.0, -6.6, 0, "F"),            # 74LVC1G32 between the buffer (U4) and the one-shot (U5)
    "U13": (52.5, -34.2, 0, "F"),          # Si8642BB: side A (USB) left column, side B right column
    "J9": (28.2, -35.6, 0, "F"),           # USB-C, vertical: the plug goes in from above through the cover
    "U11": (43.6, -35.6, 0, "F"),          # FT230XS
    "J8": (61.2, -36.0, 0, "F"),           # arc-current CT lead
    "U16": (70.6, -25.0, 0, "F"),          # 5 V for the fibre receiver
    "U14": (82.0, -31.6, 0, "F"),          # TLV3202: A = arc current (CT), B = arc light (fibre)
})
U15_PIN1 = (75.0, -30.4)   # HFBR-2526ETZ, rot 180: port over the -y edge (posts 2.0 mm in from the edge, datasheet min 1.85)
FIXED = {"J1", "J2", "J3", "J5", "U2", "U3", "U6", "U8", "U10", "U13", "U14", "U15", "U16", "J9", "J8"}

# small parts placed by the greedy pass, each pulled toward an anchor pad (ref, pad) or toward its nets
GREEDY = {
    "C22": ("U9", "5"), "R17": ("U9", "2"),
    "C23": ("U10", "1"), "R19": ("U10", "5"), "C24": ("U10", "16"), "R18": ("U10", "12"),
    "R20": ("J8", "1"), "R21": ("J8", "1"), "D5": ("U14", "3"),
    "R22": ("U14", "2"), "R23": ("U14", "2"), "C25": ("U14", "8"),
    "C26": ("U16", "3"), "C27": ("U16", "2"), "R24": ("U15", "4"), "C28": ("U15", "4"),
    "C29": ("U15", "1"), "R27": ("C29", "2"), "R25": ("R27", "2"), "R26": ("R27", "2"),
    "D6": ("C29", "2"), "C30": ("D6", "3"), "R30": ("D6", "3"),
    "R28": ("U14", "6"), "R29": ("U14", "6"),
    "U12": ("J9", "A6"), "R33": ("U12", "1"), "R34": ("U12", "3"), "R31": ("J9", "A5"), "R32": ("J9", "B5"),
    "C34": ("U13", "1"), "C35": ("U13", "16"), "R35": ("U13", "13"),
    "C31": ("U11", "12"), "C32": ("U11", "12"), "C33": ("U11", "10"),
}

# ------------------------------------------------------------------ geometry checks
def crt_rect(fp):
    return LB.crt_rect(fp)

def in_board_pt(x, y, m=0.6):
    if math.hypot(x, y) < F.PCB_R - m:
        return True
    if not (TAB_X0 + m <= x <= TAB_X1 - m and TAB_Y0 + m <= y <= TAB_Y1 - m):
        return False
    for cx, cy in ((TAB_X0 + TAB_R, TAB_Y0 + TAB_R), (TAB_X1 - TAB_R, TAB_Y0 + TAB_R),
                   (TAB_X1 - TAB_R, TAB_Y1 - TAB_R), (TAB_X0 + TAB_R, TAB_Y1 - TAB_R)):
        if (x - cx) * (1 if cx > 50 else -1) > 0 and (y - cy) * (1 if cy > 0 else -1) > 0:
            if math.hypot(x - cx, y - cy) > TAB_R - m:
                return False
    return True

def rect_pts(r):
    x0, y0, x1, y1 = r
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    return [(x0, y0), (x1, y0), (x0, y1), (x1, y1), (xm, y0), (xm, y1), (x0, ym), (x1, ym)]

def rects_hit(a, b, gap):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])

ISLAND = None   # set in place(): (x0, y0, x1, y1) of the USB island, gap not included

def legal(ref, r, domain, placed, gap=0.15):
    x0, y0, x1, y1 = r
    for x, y in rect_pts(r):
        if not in_board_pt(x, y):
            return False
        rr = math.hypot(x, y)
        if 26.6 < rr < 39.0:        # cylinder wall, flange (r 36) and the tab cover's arc skirt (r 37..38.6)
            return False
    if LB.rect_hits_circle(r, (0, -F.MOT_SHAFT_OFFSET), F.MOT_BODY_D / 2 + 0.6):
        return False
    if x1 > -8.0 and x0 < 8.0 and y0 < -F.MOT_SHAFT_OFFSET:
        return False
    for c in LB.MECH.values():
        if LB.rect_hits_circle(r, c, 3.6):
            return False
    iso_box = (36.6, 13.7, 92, 42)
    if domain == "iso" and not (y0 >= 13.7 and x0 >= 36.6):
        return False
    if domain in ("gnd", "usb") and rects_hit(r, (30.0, 9.3, 92, 42), 0):
        return False
    if domain == "gnd" and x1 > 76.0 and y1 > -14.3 and y0 < 13.9:      # Murata: nothing between the MGJ6 pin groups
        return False
    if ISLAND is not None:
        ix0, iy0, ix1, iy1 = ISLAND
        inside = x0 >= ix0 and x1 <= ix1 - 0.3 and y0 >= iy0 and y1 <= iy1 - 0.3
        if domain == "usb" and not inside:
            return False
        if domain == "gnd" and rects_hit(r, (ix0 - 5, iy0 - 5, ix1 + USB_GAP - 0.3, iy1 + USB_GAP - 0.3), 0):
            return False
    for q in placed.values():
        if rects_hit(r, q, gap):
            return False
    return True

def domain_of(ref, nets):
    if ref in STRADDLE:
        return "both"
    if nets & USB_NETS:
        return "usb"
    if nets & ISO_NETS:
        return "iso"
    return "gnd"

# ------------------------------------------------------------------ helpers
def set_centre(fp, x, y, rot):
    fp.SetOrientationDegrees(rot)
    c = fp.GetCourtyard(pcbnew.F_CrtYd)
    bb = c.BBox() if c.OutlineCount() else fp.GetBoundingBox(False, False)
    cx, cy = bb.GetCenter().x, bb.GetCenter().y
    pos = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(pos.x + (P(x, y).x - cx), pos.y + (P(x, y).y - cy)))

def pad_xy(pad):
    p = pad.GetPosition()
    return pcbnew.ToMM(p.x) - OX, OY - pcbnew.ToMM(p.y)

NET_W = {"GND": 0.05, "+3V3": 0.4, "+12V": 0.4, "USB_GND": 0.1, "ISO_GND": 0.1}

def greedy(board, parts, placed):
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    nets_of = {p["ref"]: set(n for n in p["pins"].values() if not n.startswith("__")) for p in parts}
    report = []
    for ref in GREEDY:
        fp = fps[ref]
        aref, apad = GREEDY[ref]
        ap = [q for q in fps[aref].Pads() if q.GetNumber() == apad][0]
        ax, ay = pad_xy(ap)
        anet = ap.GetNetname()
        dom = domain_of(ref, nets_of[ref])
        best = None
        rots = (0, 90) if len(list(fp.Pads())) <= 3 else (0, 90, 180, 270)
        for rot in rots:
            set_centre(fp, 0.0, 0.0, rot)
            r0 = crt_rect(fp)
            pads = [(pad_xy(pd), pd.GetNetname()) for pd in fp.Pads() if pd.GetNetname()]
            for ix in range(-56, 57):
                for iy in range(-56, 57):
                    x, y = ax + ix * 0.25, ay + iy * 0.25
                    r = [r0[0] + x, r0[1] + y, r0[2] + x, r0[3] + y]
                    cost = 0.0
                    for (px, py), n in pads:
                        px += x; py += y
                        if n == anet:
                            cost += 3.0 * math.hypot(px - ax, py - ay)
                        else:
                            w = NET_W.get(n, 1.0)
                            d = min((math.hypot(px - qx, py - qy) for qx, qy in NETPADS.get(n, [])), default=0.0)
                            cost += w * d
                    if best is not None and cost >= best[0]:
                        continue
                    if any(rects_hit(r, q, 0.15) for q in placed.values()):
                        continue
                    if not legal(ref, r, dom, placed):
                        continue
                    best = (cost, x, y, rot)
        if best is None:
            fp.SetPosition(P(0, -70)); report.append((ref, "NO PLACE")); continue
        _, x, y, rot = best
        set_centre(fp, x, y, rot)
        placed[ref] = crt_rect(fp)
        for pd in fp.Pads():
            if pd.GetNetname():
                NETPADS.setdefault(pd.GetNetname(), []).append(pad_xy(pd))
        report.append((ref, round(x, 2), round(y, 2), rot, round(best[0], 1)))
    return report

NETPADS = {}

# ------------------------------------------------------------------ place
def place():
    global ISLAND
    parts = json.load(open(NAME + "_parts.json"))
    board = pcbnew.BOARD()
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    ds.m_TrackMinWidth = MM(0.2); ds.m_MinClearance = MM(0.2); ds.m_ViasMinSize = MM(0.6)
    ds.m_MinThroughDrill = MM(0.3); ds.m_CopperEdgeClearance = MM(0.4)
    nets = {}
    for p in parts:
        for n in p["pins"].values():
            if n not in nets and not n.startswith("__"):
                ni = pcbnew.NETINFO_ITEM(board, n); board.Add(ni); nets[n] = ni
    nc_default = ds.m_NetSettings.m_DefaultNetClass
    nc_default.SetTrackWidth(MM(0.25)); nc_default.SetClearance(MM(0.2))
    nc_default.SetViaDiameter(MM(0.6)); nc_default.SetViaDrill(MM(0.3))
    pwr = pcbnew.NETCLASS("Power"); pwr.SetTrackWidth(MM(0.6)); pwr.SetClearance(MM(0.2))
    pwr.SetViaDiameter(MM(0.8)); pwr.SetViaDrill(MM(0.4))
    ds.m_NetSettings.m_NetClasses["Power"] = pwr
    fine = pcbnew.NETCLASS("Fine"); fine.SetTrackWidth(MM(0.2)); fine.SetClearance(MM(0.15))
    fine.SetViaDiameter(MM(0.6)); fine.SetViaDrill(MM(0.3))
    ds.m_NetSettings.m_NetClasses["Fine"] = fine
    gndc = pcbnew.NETCLASS("Gnd"); gndc.SetTrackWidth(MM(0.3)); gndc.SetClearance(MM(0.2))
    gndc.SetViaDiameter(MM(0.6)); gndc.SetViaDrill(MM(0.3))
    ds.m_NetSettings.m_NetClasses["Gnd"] = gndc
    ds.m_MinClearance = MM(0.15)
    outline(board)
    REVB = {fp.GetReference(): (fp.GetPosition(), fp.GetOrientationDegrees()) for fp in pcbnew.LoadBoard(REVB_BOARD).GetFootprints()
            if fp.GetLayer() == pcbnew.F_Cu}
    fps = {}
    for p in parts:
        ref = p["ref"]
        fp = load_fp(p["footprint"])
        lib_, name_ = p["footprint"].split(":"); fp.SetFPID(pcbnew.LIB_ID(lib_, name_))
        fp.SetReference(ref); fp.SetValue(p["value"])
        board.Add(fp); fps[ref] = fp
        for pad in fp.Pads():
            num = pad.GetNumber()
            if num in p["pins"] and not p["pins"][num].startswith("__"):
                pad.SetNet(nets[p["pins"][num]])
        if ref in LB.MECH:
            x, y = LB.MECH[ref]; fp.SetPosition(P(x, y)); continue
        if ref == "U15":
            fp.SetOrientationDegrees(180)
            p1 = [q for q in fp.Pads() if q.GetNumber() == "1"][0].GetPosition()
            pos = fp.GetPosition(); tgt = P(*U15_PIN1)
            fp.SetPosition(pcbnew.VECTOR2I(pos.x + tgt.x - p1.x, pos.y + tgt.y - p1.y)); continue
        if ref in PLACE:
            x, y, rot, side = PLACE[ref]
            set_centre(fp, x, y, rot)
        elif ref in REVB:
            pos, rot = REVB[ref]
            fp.SetOrientationDegrees(rot)
            dx, dy = NUDGE.get(ref, (0.0, 0.0))
            fp.SetPosition(pcbnew.VECTOR2I(pos.x + MM(dx), pos.y - MM(dy)))
    # USB island: from the parts that sit in it (J9, U11) and U13's side-A pad column
    u13a = [pad_xy(q) for q in fps["U13"].Pads() if q.GetNetname() in USB_NETS]
    u13b = [pad_xy(q) for q in fps["U13"].Pads() if q.GetNetname() and q.GetNetname() not in USB_NETS]
    ax = max(x for x, y in u13a) + 0.775          # outer edge of the side-A pads (pad 1.55 long)
    bx = min(x for x, y in u13b) - 0.775
    ISLAND = (23.0, TAB_Y0, round(ax, 2), -29.3)
    global U13_GAP
    U13_GAP = round(bx - ax, 2)
    print("U13 pad gap %.2f mm (side A edge %.2f, side B edge %.2f); island %s" % (bx - ax, ax, bx, ISLAND))
    # legal check of the fixed and moved parts, then the greedy pass
    nets_of = {p["ref"]: set(n for n in p["pins"].values() if not n.startswith("__")) for p in parts}
    placed = {}
    bad = []
    for ref, fp in fps.items():
        if ref in GREEDY:
            fp.SetPosition(P(0, -70)); continue
        r = crt_rect(fp)
        if ref.startswith("H"):
            placed[ref] = r; continue
        if ref == "U15":
            # body only (the port runs over the edge): pads and the body behind the posts
            r = list(r); r[1] = max(r[1], TAB_Y0)
            placed[ref] = r
        else:
            dom = domain_of(ref, nets_of[ref])
            if dom != "both" and not legal(ref, r, dom, placed):
                bad.append(ref)
            placed[ref] = r
        for pd in fp.Pads():
            if pd.GetNetname():
                NETPADS.setdefault(pd.GetNetname(), []).append(pad_xy(pd))
    print("placed parts that break a rule:", bad)
    rep = greedy(board, parts, placed)
    for r in rep:
        print("  greedy", r)
    # rule areas
    LB.keepout(board, BARRIER)
    LB.keepout(board, MGJ6_KEEPOUT, name="MGJ6_BARRIER")
    mark_keepout(board)
    ix0, iy0, ix1, iy1 = ISLAND
    gx0, gx1, gy1 = ix0 - USB_GAP, ix1 + U13_GAP, iy1 + USB_GAP
    gap = [(gx0, iy0 - 1), (ix0, iy0 - 1), (ix0, iy1), (ix1, iy1), (ix1, iy0 - 1), (gx1, iy0 - 1), (gx1, gy1), (gx0, gy1)]
    keepout_ring(board, gap)
    json.dump({"island": [ix0, iy0 - 1, ix1, iy1], "notch": [gx0, iy0 - 1, gx1, gy1]}, open(NAME + "_usb_island.json", "w"))
    usb_breakout(board, fps["J9"])
    u7_links(board, fps)
    annotate(board)
    pcbnew.SaveBoard(NAME + ".kicad_pcb", board)
    fix_classes()
    print("saved; footprints:", len(board.GetFootprints()))
    return board

def usb_breakout(board, fp):
    """J9 (GCT USB4115, two rows of 0.5 mm pads 1.67 mm apart) broken out by hand and locked; the router does the rest.
    Local footprint coordinates (rot 0): A row at y -0.835, B row at +0.835.
      USB_GND: A1-B12 and A12-B1 joined between the rows, each pair tied to the nearest shield pad (S1, plated through).
      VBUS:    A4-B9 and A9-B4 joined between the rows; a via in the gap on the A4-B9 pair.
      D+:      A6 -> between the rows -> B6 (an S at y 0).
      D-:      A7 up to a via, B7 down to a via, the two joined on B.Cu under the connector.
      CC2:     B5 down to a via, then up on B.Cu past the connector to x 1.1, y -3.5 (CC1 leaves A5 on F.Cu)."""
    assert abs(fp.GetOrientationDegrees()) < 0.01
    o = fp.GetPosition()
    def L(x, y):
        return pcbnew.VECTOR2I(o.x + MM(x), o.y + MM(y))
    net = lambda n: board.FindNet(n)
    def trk(pts, n, w, layer=pcbnew.F_Cu):
        for a, b in zip(pts[:-1], pts[1:]):
            t = pcbnew.PCB_TRACK(board); t.SetStart(L(*a)); t.SetEnd(L(*b)); t.SetWidth(MM(w)); t.SetLayer(layer)
            t.SetNet(net(n)); t.SetLocked(True); board.Add(t)
    def via(x, y, n):
        v = pcbnew.PCB_VIA(board); v.SetPosition(L(x, y)); v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3))
        v.SetNet(net(n)); v.SetLocked(True); board.Add(v)
    trk([(-2.75, -0.835), (-2.75, 0.835)], "USB_GND", 0.2); trk([(2.75, -0.835), (2.75, 0.835)], "USB_GND", 0.2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            trk([(2.75 * sx, 0.835 * sy), (2.75 * sx, 1.6 * sy), (2.4 * sx, 2.15 * sy)], "USB_GND", 0.25)
    trk([(-1.25, -0.835), (-1.25, 0.835)], "VBUS", 0.25); trk([(1.25, -0.835), (1.25, 0.835)], "VBUS", 0.25)
    via(-1.25, 0.0, "VBUS")
    trk([(-0.25, -0.835), (-0.25, 0.0), (0.25, 0.0), (0.25, 0.835)], "USB_DP_C", 0.2)
    trk([(0.25, -0.835), (0.25, -1.45), (0.45, -1.95)], "USB_DM_C", 0.2); via(0.45, -1.95, "USB_DM_C")
    trk([(-0.25, 0.835), (-0.25, 1.45), (-0.45, 1.95)], "USB_DM_C", 0.2); via(-0.45, 1.95, "USB_DM_C")
    trk([(0.45, -1.95), (-0.45, 1.95)], "USB_DM_C", 0.2, pcbnew.B_Cu)
    trk([(0.75, 0.835), (0.75, 1.45), (0.95, 1.95)], "CC2", 0.2); via(0.95, 1.95, "CC2")
    trk([(0.95, 1.95), (1.1, 1.5), (1.1, -3.5)], "CC2", 0.2, pcbnew.B_Cu)
    # D+ out of B6, down between the D- and CC2 vias, under the bottom shield pads, to R33 pad 1 (D+ side of the 27R)
    r33 = [q for q in board.FindFootprintByReference("R33").Pads() if q.GetNumber() == "1"][0].GetPosition()
    rx, ry = pcbnew.ToMM(r33.x - o.x), pcbnew.ToMM(r33.y - o.y)
    trk([(0.25, 0.835), (0.25, 3.1), (rx - 0.6, 3.1), (rx, ry)], "USB_DP_C", 0.2)

def u7_links(board, fps):
    """U7 (iso 3.3 V regulator) to its two capacitors on F.Cu, locked: pin 3 (ISO_15V) up to C16, pin 2 (ISO_3V3)
    round the left of pin 1 to C17. Pin 1 (ISO_GND) joins the F.Cu pour from below."""
    def pad(ref, num):
        return [q for q in fps[ref].Pads() if q.GetNumber() == num][0].GetPosition()
    def trk(pts, n, w=0.4):
        for a, b in zip(pts[:-1], pts[1:]):
            t = pcbnew.PCB_TRACK(board); t.SetStart(a); t.SetEnd(b); t.SetWidth(MM(w)); t.SetLayer(pcbnew.F_Cu)
            t.SetNet(board.FindNet(n)); t.SetLocked(True); board.Add(t)
    u3, c16 = pad("U7", "3"), pad("C16", "1")
    trk([u3, pcbnew.VECTOR2I(c16.x, u3.y - (c16.x - u3.x)), c16], "ISO_15V")
    u2, u1, c17 = pad("U7", "2"), pad("U7", "1"), pad("C17", "1")
    xl = u1.x - MM(1.2)
    trk([u2, pcbnew.VECTOR2I(xl, u2.y - MM(0.6)), pcbnew.VECTOR2I(xl, c17.y + MM(0.75)), c17], "ISO_3V3")
    # and on to U8 pin 16 (VDD2), under U7, so nothing else is routed between them (RevB did the same)
    u816 = pad("U8", "16")
    ytop = u816.y - MM(1.05)                       # top end of the pad (KiCad y down)
    trk([u2, pcbnew.VECTOR2I(u2.x + MM(0.9), u2.y + MM(0.9)), pcbnew.VECTOR2I(u816.x - MM(0.8), u2.y + MM(0.9)),
         pcbnew.VECTOR2I(u816.x, ytop + MM(0.8)), pcbnew.VECTOR2I(u816.x, u816.y)], "ISO_3V3")

def mark_keepout(board):
    """B.Cu: no track and no via in Danny's mark patch; the ISO_GND pour stays (the mark sits on clear copper, as on RevB)."""
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls); z.SetZoneName("MARK_PATCH")
    o = z.Outline(); o.NewOutline()
    for x, y in MARK_PATCH:
        o.Append(P(x, y))
    board.Add(z)

def keepout_ring(board, poly):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
    z.SetZoneName("USB_GAP")
    o = z.Outline(); o.NewOutline()
    for x, y in poly:
        o.Append(P(x, y))
    board.Add(z)

def annotate(board):
    def circle(c, r, layer=pcbnew.Dwgs_User, w=0.15):
        sh = pcbnew.PCB_SHAPE(board); sh.SetShape(pcbnew.SHAPE_T_CIRCLE); sh.SetCenter(P(*c))
        sh.SetEnd(P(c[0] + r, c[1])); sh.SetLayer(layer); sh.SetWidth(MM(w)); board.Add(sh)
    def rect(x0, y0, x1, y1, layer=pcbnew.Dwgs_User):
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            sh = pcbnew.PCB_SHAPE(board); sh.SetShape(pcbnew.SHAPE_T_SEGMENT); sh.SetStart(P(*a)); sh.SetEnd(P(*b))
            sh.SetLayer(layer); sh.SetWidth(MM(0.15)); board.Add(sh)
    circle((0, 0), F.CYL_ID / 2); circle((0, 0), F.CYL_OD / 2); circle((0, 0), F.CYL_FLANGE_OD / 2)
    circle((0, 0), 37.0); circle((0, 0), 38.6)        # tab cover's arc skirt
    circle((0, -F.MOT_SHAFT_OFFSET), F.MOT_BODY_D / 2, pcbnew.Cmts_User)
    for x, y in F.STANDOFF_XY:
        circle((x, y), 3.5, pcbnew.Cmts_User)
    rect(-7.5, -F.MOT_HOUSING_REACH, 7.5, -F.MOT_SHAFT_OFFSET - 10, pcbnew.Cmts_User)
    circle((0, 0), 2.5, pcbnew.Cmts_User)
    t = pcbnew.PCB_TEXT(board); t.SetText("28BYJ-48 body above (z 1..20): no parts"); t.SetPosition(P(0, -12))
    t.SetLayer(pcbnew.Cmts_User); t.SetTextSize(pcbnew.VECTOR2I(MM(1.2), MM(1.2))); board.Add(t)
    t = pcbnew.PCB_TEXT(board); t.SetText("fibre port over the edge"); t.SetPosition(P(U15_PIN1[0] - 3.8, -42.5))
    t.SetLayer(pcbnew.Cmts_User); t.SetTextSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0))); board.Add(t)

# ------------------------------------------------------------------ finish
def gnd_poly():
    gx0, gy0, gx1, gy1 = NOTCH
    return [(-40, -41), (gx0, -41), (gx0, gy1), (gx1, gy1), (gx1, -41), (91, -41), (91, 9.6), (30, 9.6), (30, 41), (-40, 41)]

NOTCH = None

ISLAND_FINAL = None

def import_routes():
    board = pcbnew.LoadBoard(NAME + ".kicad_pcb")
    from ses_import import import_ses
    old = [t for t in board.GetTracks() if not t.IsLocked()]      # the locked pre-routes are not in the session
    for t in old:
        board.Remove(t)
    print("removed", len(old), "| SES import (tracks, vias):", import_ses(board, NAME + ".ses"))
    for z in list(board.Zones()):
        if not z.GetIsRuleArea():
            board.Remove(z)
    pcbnew.SaveBoard(NAME + ".kicad_pcb", board)
    fix_classes()

def finish():
    global ISLAND_FINAL
    board = pcbnew.LoadBoard(NAME + ".kicad_pcb")
    from ses_import import import_ses
    if os.environ.get("IMPORT_SES") == "1" and os.path.exists(NAME + ".ses"):
        old = [t for t in board.GetTracks() if not t.IsLocked()]      # the locked J9 breakout is not in the session
        for t in old:
            board.Remove(t)
        print("removed", len(old), "| SES import (tracks, vias):", import_ses(board, NAME + ".ses"))
    d = json.load(open(NAME + "_usb_island.json"))
    global NOTCH
    NOTCH = d["notch"]
    ix0, iy0, ix1, iy1 = d["island"]
    island = [(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)]
    for layer in ("B.Cu", "F.Cu"):
        LB.pour(board, "GND", gnd_poly(), layer)
        LB.pour(board, "ISO_GND", ISO_REGION, layer)
        LB.pour(board, "USB_GND", island, layer)
    silkscreen(board)
    filler = pcbnew.ZONE_FILLER(board); filler.Fill(board.Zones())
    pcbnew.SaveBoard(NAME + ".kicad_pcb", board)
    fix_classes()
    print("tracks:", len(board.GetTracks()))

SILK_REFS = ("J1", "J2", "J3", "J4", "J5", "J6", "J8", "J9", "U2", "U3", "U6", "U8", "U10", "U13", "U15")

def silkscreen(board):
    """References kept for connectors and the main ICs only (the rest stay on F.Fab), labels, as RevB."""
    for fp in board.GetFootprints():
        t = fp.Reference()
        if fp.GetReference() not in SILK_REFS:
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
    silk("SPARK GAP MODULE  BUILD 1  BASE  RevC", 0, -24.0, 1.2, pcbnew.B_SilkS)
    silk("EMMICo 2026-11", 0, -26.2, 1.0, pcbnew.B_SilkS)
    silk("J2: 3 GND  4 TRIG  5 READY(L=ready)  6 RX  7 TX", 0, -29.0, 0.8, pcbnew.B_SilkS)
    silk("TRIGGER BOARD (SEAT POTENTIAL)", 47.0, 37.6, 0.8)
    silk("ISOLATED", 47.0, 11.5, 0.8)
    silk("J9 USB (ISOLATED)", 30.0, -27.4, 0.8)      # in the clear band round the USB island
    silk("J1 12V", 44.0, -28.6, 0.8)
    # ICs: reference in the middle of the body, clear of the pads
    for ref in ("U2", "U3", "U8", "U10", "U13"):
        fp = board.FindFootprintByReference(ref)
        t = fp.Reference(); t.SetPosition(fp.GetPosition()); t.SetTextAngleDegrees(fp.GetOrientationDegrees())
    for ref in ("J9",):
        board.FindFootprintByReference(ref).Reference().SetVisible(False)
    j8 = board.FindFootprintByReference("J8")
    p1 = [q for q in j8.Pads() if q.GetNumber() == "1"][0].GetPosition()
    t = j8.Reference(); t.SetPosition(pcbnew.VECTOR2I(p1.x + MM(1.25), p1.y + MM(1.85)))
    t.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8))); t.SetTextThickness(MM(0.12))
    j8.Value().SetText("CT")

def fix_dsn(fn):
    s = open(fn).read()
    i = s.index("(class kicad_default"); j = s.index("(circuit", i)
    s = s[:i] + " ".join(t for t in s[i:j].split() if t.strip('"') not in POWER_NETS + FINE_NETS + GND_NETS) + "\n      " + s[j:]
    for cname, nets in (("Power", POWER_NETS), ("Fine", FINE_NETS), ("Gnd", GND_NETS)):
        s = s.replace("(class %s\n" % cname, "(class %s " % cname + " ".join('"%s"' % n for n in nets) + "\n", 1)
    open(fn, "w").write(s)

def fix_classes():
    from netclass_pro import fix_pro
    fix_pro(NAME + ".kicad_pcb", {"Power": [n.replace("+", "\\+") for n in POWER_NETS], "Fine": FINE_NETS, "Gnd": GND_NETS})

if __name__ == "__main__":
    if sys.argv[1] == "place":
        b = place()
        print("DSN:", pcbnew.ExportSpecctraDSN(b, NAME + ".dsn"))
        fix_dsn(NAME + ".dsn")
    elif sys.argv[1] == "import":
        import_routes()
    elif sys.argv[1] == "finish":
        finish()
