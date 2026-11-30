"""Spark Gap Module, build 1: TOP-PLATE TRIGGER BOARD RevB layout (KiCad 7 pcbnew API).

    python3 layout_trigger_board_revB.py place   -> trigger_board_revB.kicad_pcb (placed, outline, rule areas), .dsn, plot
    (router)                                      -> routes
    python3 layout_trigger_board_revB.py finish  -> pours, silk, fills, saves

Plan coordinates are maths-style (y up) about the stack axis, angle 0 = the M5 IN lug; KiCad's y is down (P()).
Reads trigger_board_revB_parts.json (from gen_trigger_board_revB.py).

Rules kept from RevA (frame.py values):
  * 6 clamp bolts at r 19, angles 30 + 60k: no copper within 5.5 mm (bolts at BUSBAR potential), no parts within 4 mm.
  * Gasket seal r < 14.5: no vias or holes except the seat and the two ports; nothing on the bottom face.
  * Seat (r 6.5 pad) and ports (r 8.5 at 90/270): top-side parts keep 7.2 mm from the axis and 3.5 mm from port centres.
  * Bank current path lug -> seat (angle -12..+12 deg): solid ISO_GND copper both faces, no parts.
  * Each ZS1052 HV pad: 10 mm to any other copper (net class HV, both faces).
  * 300 V nets: 1.0 mm clearance (IPC-2221B B4, coated board).
Layout of RevB: the five channels sit in the outer ring with their power column (C_k, Q_k, driver) on the
free radial lines between the bolts (60, 120, 180, 240, 300 deg) and the coil running back from it, HV end
leading; the charger, J1 and the 3.3 V supply share the 312..348 deg sector next to the bank strip; the logic and the
dividers are on the bottom face.
"""
import json, sys, math, os
import pcbnew
from shapely.geometry import Point, Polygon, box, LineString
from shapely import affinity
from shapely.ops import unary_union
sys.path.insert(0, "/home/claude/sg")
import frame as F

NAME = "trigger_board_revB"
FPDIR = "/usr/share/kicad/footprints"
LOCAL = {"SparkGap": "/home/claude/sg/pcb/SparkGap.pretty"}
OX, OY = 100.0, 100.0
MM = pcbnew.FromMM
R_BOARD = F.TOP_PLATE_OD_REVB / 2
N_CH = 5
RC = F.TRIG_COIL_R                 # radius of the coil axis (pin 1 .. pin 2)
COL_ANG = [54.0 + 60.0 * k for k in range(N_CH)]   # power column of channel k (6 deg before the bolt mid-line)

def P(x, y):
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY - y))

def polar(r, a):
    return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))

def ang(x, y):
    return math.degrees(math.atan2(y, x)) % 360

BOLTS = [polar(F.GLASS_CLAMP_R, a) for a in F.GLASS_CLAMP_ANGLES]
PORTS = [polar(F.PORT_R, a) for a in F.PORT_ANGLES]
LUG = polar(F.LUG_IN_R, F.LUG_IN_ANGLE)

# ------------------------------------------------------------------ coils: pin 1 just past the power column, HV end leading
HV_LEN = 22.6                      # pin 1 -> the standing diode's hole (outer end of the HV pad)
COIL = {}
for k, a in enumerate(COL_ANG):
    a1 = a + F.TRIG_COIL_PIN1_DA
    p1 = polar(RC, a1)
    d = 2 * math.degrees(math.asin(HV_LEN / (2 * RC)))
    hv_hole = polar(RC, a1 - d)
    rot = math.degrees(math.atan2(hv_hole[1] - p1[1], hv_hole[0] - p1[0]))
    pad2 = (p1[0] + 20 * math.cos(math.radians(rot)), p1[1] + 20 * math.sin(math.radians(rot)))
    COIL[k] = dict(p1=p1, rot=rot, pad2=pad2, hole=hv_hole)
HV_PADS = [LineString([COIL[k]["pad2"], COIL[k]["hole"]]).buffer(1.5) for k in range(N_CH)]

# ------------------------------------------------------------------ placement targets (x, y, rot_deg, side)
def pp(r, a, rot=None, side="F"):
    x, y = polar(r, a)
    return (x, y, (a - 90) if rot is None else rot, side)

def channel_targets(k):
    a = COL_ANG[k]; n = k + 1
    return {
        f"C{n}": pp(33.2, a + 8.0, a + 8.0),            # radial under T pin 3: pad 2 (COIL_PRI) out, pad 1 (HV_CAP) in
        f"Q{n}": pp(24.0, a + 7.0, a + 7.0),            # radial below C: tab (HV_CAP) out to C pad 1, leads in
        f"D{n}": pp(30.0, a - 3.0, a - 3.0 + 90),       # HV_BUS -> HV_CAP_k, beside C on the coil side
        f"U{7 + k}": pp(16.6, a + 6.0, a + 6.0),        # dump driver at the MOSFET's leads, between the bolts
        f"U{21 + k}": pp(42.0, a - 8.5, a - 8.5 + 90, "B"),     # NEED comparator, under the coil body
    }

PLACE = {}
for k in range(N_CH):
    PLACE.update(channel_targets(k))

def divider_targets(parts):
    """Each channel's divider (2 x 10 M, 121 k, 220 pF) on the bottom under its coil body, HV end nearest C_k."""
    out = {}
    for k in range(N_CH):
        a = COL_ANG[k]
        for tag, da in ((f"{k+1}", 0.0), ("OVP", -12.0) if k == 0 else (None, 0)):
            if tag is None:
                continue
            nets = {f"HV_CAP{k+1}", f"DIV{tag}_D1", f"VDIV{tag}" if tag != "OVP" else "VDIV_OVP"}
            chain = [p for p in parts if p["ref"][0] in "RC" and set(p["pins"].values()) & (nets - {f"HV_CAP{k+1}"})]
            hv = [p for p in chain if f"HV_CAP{k+1}" in p["pins"].values()]
            mid = [p for p in chain if p not in hv and p["value"] == "10M"]
            low = [p for p in chain if p not in hv and p not in mid]
            b = a + da
            for p in hv:
                out[p["ref"]] = pp(35.6, b + 2.0, b + 2.0 + 90, "B")
            for p in mid:
                out[p["ref"]] = pp(38.6, b - 1.0, b - 1.0 + 90, "B")
            for i, p in enumerate(low):
                out[p["ref"]] = pp(41.6 + 1.8 * i, b - 3.5, b - 3.5 + 90, "B")
    return out
PLACE.update({
    # charger, J1, 3.3 V: top, 310..348 deg next to the bank strip
    "J1": pp(46.0, 328, 328 - 90),
    "Q6": pp(31.0, 316, 316),
    "D6": pp(38.5, 322, 322 + 90),
    "U6": pp(22.5, 312, 312),
    "L1": pp(34.0, 334, 334, "B"),
    "X3": pp(45.0, 13.5, 0),
    # logic: channel select and charge enable on the bottom round the 300 deg wedge; the charger's own control
    # (flip-flop, watchdog, comparators, NAND) on top in the free corner between Q6, J1 and coil 5, next to the
    # parts it drives and senses. Square to the board axes: the fine-pitch pins then escape cleanly.
    # channel select (counter U16, OR U15, Schmitt pair U5, open-drain U13) on the bottom in the empty 180 deg
    # sector, so the 300 deg sector keeps only the charger, channel 5 and J1; U14 and U3 stay by the charger
    "U16": (-30.0, -1.0, 90, "B"), "U5": (-24.5, -5.5, 0, "B"), "U15": (-24.5, 5.5, 0, "B"),
    "U13": (-36.0, -8.0, 0, "B"),
    "U14": (6.0, -27.0, 0, "B"), "U3": (13.0, -27.0, 0, "B"),
    "U20": (26.0, -29.0, 0, "F"), "U18": (23.5, -33.5, 0, "F"), "U19": (29.5, -34.0, 0, "F"), "U17": (30.5, -29.5, 0, "F"),
    "U1": pp(41.0, 345, 345 + 90, "B"),
    # over-voltage comparator at channel 1
    "U26": pp(26.5, 76, 76 + 90, "B"),
})
MECH_POS = {}
for i, (x, y) in enumerate(BOLTS):
    MECH_POS[f"H{i+1}"] = (x, y)
for i, (x, y) in enumerate(PORTS):
    MECH_POS[f"P{i+1}"] = (x, y)
MECH_POS["X1"] = (0.0, 0.0)
MECH_POS["X2"] = LUG

# ------------------------------------------------------------------ no-go areas
def sector(a0, a1, r0, r1, n=24):
    pts = [polar(r1, a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    pts += [polar(r0, a1 - (a1 - a0) * i / n) for i in range(n + 1)]
    return Polygon(pts)

BOARD = Point(0, 0).buffer(R_BOARD - 0.5, 256)
CROSS_R0, CROSS_R1 = 15.5, 19.5
CURRENT_PATH = sector(-12, 12, 0, R_BOARD + 1)
HV_KEEP = unary_union([g.buffer(F.HV_CLEARANCE + 0.3) for g in HV_PADS])   # pads: 10 mm + 0.3 from the HV copper
NOGO_BOTH = unary_union([Point(b).buffer(5.6) for b in BOLTS] + [Point(LUG).buffer(6.5), CURRENT_PATH])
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

def pads_poly(fp):
    gs = []
    for p in fp.Pads():
        o = p.GetEffectivePolygon().Outline(0)
        gs.append(Polygon([(pcbnew.ToMM(o.CPoint(i).x) - OX, OY - pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())]))
    return unary_union(gs)

def is_tht(fp):
    return any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())

def legal(poly, sides, placed, hv=False, padpoly=None, own_hv=None):
    if not BOARD.contains(poly):
        return False
    if poly.intersects(NOGO_BOTH):
        return False
    if "F" in sides and poly.intersects(NOGO_TOP):
        return False
    if "B" in sides and poly.intersects(NOGO_BOT):
        return False
    pp_ = padpoly if padpoly is not None else poly
    for i, keep in enumerate(HV_KEEP.geoms if hasattr(HV_KEEP, "geoms") else [HV_KEEP]):
        if own_hv is not None and own_hv == i:
            continue
        if pp_.intersects(keep):
            return False
    for q, qs, qhv in placed:
        gap = 0.6 if (hv or qhv) else 0.15
        if set(sides) & set(qs) and poly.distance(q) < gap:
            return False
    return True

def put(fp, x, y, rot, side):
    fp.SetOrientationDegrees(rot)
    if side == "B" and fp.GetLayer() != pcbnew.B_Cu:
        fp.Flip(fp.GetPosition(), False)
        fp.SetOrientationDegrees(rot)
    poly = crt_poly(fp)
    c = poly.centroid
    pos = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(pos.x + MM(x - c.x), pos.y - MM(y - c.y)))

def legalise(fp, sides, placed, hv=False, own_hv=None, step=0.25, nmax=200):
    poly = crt_poly(fp); pads = pads_poly(fp)
    if legal(poly, sides, placed, hv, pads, own_hv):
        return poly, (0, 0)
    for k in range(1, nmax):
        rad = step * k
        for a in range(0, 360, 10):
            dx, dy = rad * math.cos(math.radians(a)), rad * math.sin(math.radians(a))
            q = affinity.translate(poly, dx, dy)
            if legal(q, sides, placed, hv, affinity.translate(pads, dx, dy), own_hv):
                pos = fp.GetPosition()
                fp.SetPosition(pcbnew.VECTOR2I(pos.x + MM(dx), pos.y - MM(dy)))
                return crt_poly(fp), (dx, dy)
    return None, None

def circle_pts(c, r, n=48):
    return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]

def outline(board, n=240):
    pts = circle_pts((0, 0), R_BOARD, n)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(P(*a)); s.SetEnd(P(*b))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)

def rule_area(board, poly_pts, name, tracks=False, vias=True, pour=False, layers=("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True); z.SetDoNotAllowTracks(tracks); z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowCopperPour(pour); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); [ls.AddLayer(board.GetLayerID(l)) for l in layers]; z.SetLayerSet(ls)
    z.SetZoneName(name)
    o = z.Outline(); o.NewOutline()
    for x, y in poly_pts:
        o.Append(P(x, y))
    board.Add(z)

# net classes (regex patterns, written to the .kicad_pro by netclass_pro.fix_pro)
CLASS_PATTERNS = {"Power": ["ISO_GND", "ISO_15V"],
                  "HV300": ["HV_CAP[0-9]", "COIL_PRI[0-9]", "DIV[0-9]_D1", "DIVOVP_D1", "HV_BUS", "BOOST_SW", "SWS_D1"],
                  "HV": ["HV_SEC[0-9]"]}

def setup_rules(board):
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(4)
    board.SetCopperLayerCount(4)
    board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)       # In1: solid ISO_GND plane (not routed)
    board.SetLayerName(pcbnew.In1_Cu, "In1.Cu"); board.SetLayerName(pcbnew.In2_Cu, "In2.Cu")
    ds.SetBoardThickness(MM(F.TOP_PLATE_T))
    # signal rules 0.2 mm track / 0.15 mm space, 0.7/0.4 mm vias (0.4 mm drill keeps 8:1 aspect on 3.2 mm), to escape
    # the fine-pitch logic beside channel 5 (0.25/0.2 with 0.8 mm vias did not route there, 2026-11-10)
    ds.m_TrackMinWidth = MM(0.15); ds.m_MinClearance = MM(0.15); ds.m_ViasMinSize = MM(0.7)
    ds.m_MinThroughDrill = MM(0.4); ds.m_CopperEdgeClearance = MM(0.5)
    ns = ds.m_NetSettings
    d = ns.m_DefaultNetClass
    d.SetTrackWidth(MM(0.2)); d.SetClearance(MM(0.15)); d.SetViaDiameter(MM(0.7)); d.SetViaDrill(MM(0.4))
    for name, w, c, vd, vdr in (("Power", 0.3, 0.2, 0.7, 0.4), ("HV300", 0.4, 1.0, 0.8, 0.4), ("HV", 1.0, 10.0, 0.8, 0.4)):
        nc = pcbnew.NETCLASS(name); nc.SetTrackWidth(MM(w)); nc.SetClearance(MM(c))
        nc.SetViaDiameter(MM(vd)); nc.SetViaDrill(MM(vdr))
        ns.m_NetClasses[name] = nc

def is_hv300(net):
    import re
    return any(re.fullmatch(p, net) for p in CLASS_PATTERNS["HV300"])

def plot_plan(board, fn, lim=None):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    lim = lim or R_BOARD + 2
    fig, axs = plt.subplots(1, 2, figsize=(18, 9))
    for ax, side in zip(axs, ("F", "B")):
        ax.set_aspect("equal"); ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)
        ax.set_title("TOP (F)" if side == "F" else "BOTTOM (B), seen from the top")
        for g, col in ((BOARD, "k"), (NOGO_BOTH, "r"), (NOGO_TOP if side == "F" else NOGO_BOT, "m"), (HV_KEEP, "orange")):
            for gg in getattr(g, "geoms", [g]):
                x, y = gg.exterior.xy; ax.plot(x, y, col, lw=0.6)
        for fp in board.GetFootprints():
            on_b = fp.GetLayer() == pcbnew.B_Cu
            if (side == "B") != on_b and not is_tht(fp):
                continue
            poly = crt_poly(fp)
            x, y = poly.exterior.xy; ax.fill(x, y, alpha=0.3); ax.plot(x, y, lw=0.5)
            c = poly.centroid; ax.text(c.x, c.y, fp.GetReference(), fontsize=5, ha="center", va="center")
            for pad in fp.Pads():
                q = pad.GetPosition(); ax.plot(pcbnew.ToMM(q.x) - OX, OY - pcbnew.ToMM(q.y), "k.", ms=1.5)
    plt.tight_layout(); plt.savefig(fn, dpi=110)

# ------------------------------------------------------------------ automatic targets for the small parts
POWER_NETS = {"ISO_GND", "ISO_15V", "TB_3V3"}

def auto_target(p, fps, placed_refs, side_of):
    """Small two-terminal part: next to the placed part's pad that shares its most specific net."""
    best = None
    for num, net in p["pins"].items():
        if net in POWER_NETS:
            continue
        for ref in placed_refs:
            fp2, p2 = fps[ref]
            for pad in fp2.Pads():
                if pad.GetNetname() == net:
                    q = pad.GetPosition()
                    best = (pcbnew.ToMM(q.x) - OX, OY - pcbnew.ToMM(q.y), ref)
                    break
            if best:
                break
        if best:
            break
    if best is None:   # decoupling: next to the IC it follows in creation order (handled by caller)
        return None
    return best

def place():
    parts = json.load(open(NAME + "_parts.json"))
    board = pcbnew.BOARD()
    nets = {}
    for p in parts:
        for n in p["pins"].values():
            if n not in nets and not n.startswith("__"):
                ni = pcbnew.NETINFO_ITEM(board, n); board.Add(ni); nets[n] = ni
    setup_rules(board)
    outline(board)
    fps = {}
    for p in parts:
        fp = load_fp(p["footprint"])
        fp.SetReference(p["ref"]); fp.SetValue(p["value"])
        board.Add(fp)
        for pad in fp.Pads():
            n = p["pins"].get(pad.GetNumber())
            if n and n in nets:
                pad.SetNet(nets[n])
        fps[p["ref"]] = (fp, p)
    placed, report = [], []
    PLACE.update(divider_targets(parts))
    for p in parts:
        if p["ref"][0] in "RC" and any(n.startswith(("DIV", "VDIV")) for n in p["pins"].values()):
            DIV_BOTTOM.add(p["ref"])
    for ref, (x, y) in MECH_POS.items():
        fp = fps[ref][0]; fp.SetPosition(P(x, y))
        placed.append((crt_poly(fp), "FB", False))
    for k in range(N_CH):
        fp = fps[f"T{k+1}"][0]; fp.SetOrientationDegrees(COIL[k]["rot"]); fp.SetPosition(P(*COIL[k]["p1"]))
        placed.append((crt_poly(fp), "F", True))              # the coil body is on top only
        placed.append((pads_poly(fp).buffer(0.6), "B", True))  # the bottom sees only its leads
    done = set(MECH_POS) | {f"T{k+1}" for k in range(N_CH)}
    for ref in list(PLACE):
        fp, p = fps[ref]
        x, y, rot, side = PLACE[ref]
        put(fp, x, y, rot, side)
        sides = "FB" if is_tht(fp) and ref not in TOP_BODY_THT else side
        hv = any(is_hv300(n) for n in p["pins"].values())
        poly, mv = legalise(fp, sides, placed, hv)
        if poly is None:
            report.append(("FAILED", ref)); placed.append((crt_poly(fp), sides, hv)); continue
        # ICs keep a 0.6 mm routing margin round their courtyard: the small parts placed after them stay clear of
        # the pin ends, so every pin can escape (a ground pin boxed in by a resistor did not route, 2026-11-10)
        placed.append((poly.buffer(0.6) if ref.startswith("U") else poly, sides, hv)); done.add(ref)
        if ref in TOP_BODY_THT:
            placed.append((pads_poly(fp).buffer(0.6), "B", hv))
        if mv != (0, 0):
            report.append((ref, round(mv[0], 1), round(mv[1], 1)))
    # small parts: next to the pad they connect to (decoupling: next to the IC created just before them)
    last_ic = None
    for p in parts:
        ref = p["ref"]
        if ref.startswith("U"):
            last_ic = ref
        if ref in done or ref in PLACE or ref in MECH_POS:
            continue
        fp = fps[ref][0]
        nets = set(p["pins"].values())
        anchor = pad_net = None
        if nets <= POWER_NETS and (last_ic in done or last_ic is None):
            anchor = last_ic or "J1"; pad_net = "TB_3V3" if "TB_3V3" in nets else "ISO_15V"
        else:
            for n in sorted(nets - POWER_NETS):
                for r2 in sorted(done):
                    if r2 in ("X1", "X2") or r2.startswith(("H", "P")):
                        continue
                    if any(pd.GetNetname() == n for pd in fps[r2][0].Pads()):
                        anchor, pad_net = r2, n; break
                if anchor:
                    break
        if anchor is None:
            report.append(("NOANCHOR", ref)); continue
        afp = fps[anchor][0]
        pads = [pd for pd in afp.Pads() if pd.GetNetname() == pad_net]
        if not pads:
            report.append(("NOPAD", ref, anchor, pad_net)); continue
        q = pads[0].GetPosition(); x, y = pcbnew.ToMM(q.x) - OX, OY - pcbnew.ToMM(q.y)
        side = "B" if afp.GetLayer() == pcbnew.B_Cu else "F"
        if ref in DIV_BOTTOM or (is_tht(afp) and ref[0] in "RC"):
            side = "B"
        r_, a_ = math.hypot(x, y), ang(x, y)
        x, y = polar(r_ - 1.6 if r_ > 20 else r_ + 1.6, a_)
        put(fp, x, y, round(a_ / 90.0) * 90.0, side)
        hv = any(is_hv300(n) for n in p["pins"].values())
        poly, mv = legalise(fp, "FB" if is_tht(fp) else side, placed, hv, step=0.2, nmax=300)
        if poly is None:
            report.append(("FAILED", ref)); continue
        placed.append((poly, side, hv)); done.add(ref)
    print("legaliser moves / failures:", report)
    # ---------------- rule areas
    rule_area(board, circle_pts((0, 0), F.GASKET_KEEPOUT_R + 0.5), "GASKET_NO_VIAS", vias=True)
    cp = list(sector(-12, 12, F.SEAT_PAD_D / 2 + 0.3, R_BOARD + 0.5).exterior.coords)[:-1]
    rule_area(board, cp, "BANK_CURRENT_PATH_B", tracks=True, vias=True, pour=False, layers=("B.Cu",))
    for r0, r1 in ((F.SEAT_PAD_D / 2 + 0.3, CROSS_R0), (CROSS_R1, R_BOARD + 0.5)):
        cp = list(sector(-12, 12, r0, r1).exterior.coords)[:-1]
        rule_area(board, cp, "BANK_CURRENT_PATH_F", tracks=True, vias=True, pour=False, layers=("F.Cu",))
    cw = list(sector(-12, 12, CROSS_R0, CROSS_R1).exterior.coords)[:-1]
    rule_area(board, cw, "BANK_PATH_CROSSING_NO_VIAS", tracks=False, vias=True, pour=False, layers=("F.Cu", "In1.Cu", "In2.Cu", "B.Cu"))
    # the strip is solid on both outer faces; In2 tracks may cross under it, but no via may land in it
    cp = list(sector(-12, 12, F.SEAT_PAD_D / 2 + 0.3, R_BOARD + 0.5).exterior.coords)[:-1]
    rule_area(board, cp, "BANK_STRIP_NO_VIAS", tracks=False, vias=True, pour=False, layers=("F.Cu", "In1.Cu", "In2.Cu", "B.Cu"))
    rule_area(board, circle_pts((0, 0), 12.0), "GAS_SIDE_NO_TRACKS", tracks=True, vias=True, pour=False, layers=("B.Cu",))
    for i, b in enumerate(BOLTS):
        rule_area(board, circle_pts(b, F.BOLT_COPPER_KEEPOUT_R / math.cos(math.pi / 48) + 0.01), f"BOLT{i+1}_NO_COPPER",
                  tracks=True, vias=True, pour=True)        # 48-gon drawn round the 5.5 mm circle, not inside it
    # HV pads: no pour, track or via of another net within 10 mm (both faces); the HV class carries the same rule
    for k in range(N_CH):
        g = HV_PADS[k].buffer(F.HV_CLEARANCE + 0.05)
        pts = list(g.simplify(0.02).exterior.coords)[:-1]
        rule_area(board, pts, f"HV{k+1}_KEEPOUT", tracks=True, vias=True, pour=True)
    # ---------------- dump loops pre-routed wide on F.Cu (locked): Q_k tab -> C_k pad 1, C_k pad 2 -> T_k pin 3
    def padpos(ref, num):
        fp = fps[ref][0]
        best = None
        for pad in fp.Pads():
            if pad.GetNumber() == num and (best is None or pad.GetSize().x * pad.GetSize().y > best.GetSize().x * best.GetSize().y):
                best = pad
        return best.GetPosition(), best.GetNet()
    dump_copper = []      # (net, polygon in plate coordinates) for the fan-out clearance check
    def track(a, b, net, w=1.5):
        dump_copper.append((net.GetNetname(), LineString([(pcbnew.ToMM(a.x) - OX, OY - pcbnew.ToMM(a.y)),
                                                          (pcbnew.ToMM(b.x) - OX, OY - pcbnew.ToMM(b.y))]).buffer(w / 2)))
        t = pcbnew.PCB_TRACK(board); t.SetStart(a); t.SetEnd(b); t.SetWidth(MM(w)); t.SetLayer(pcbnew.F_Cu)
        t.SetNet(net); t.SetLocked(True); board.Add(t)
    for k in range(N_CH):
        n = k + 1
        qa, n_hv = padpos(f"Q{n}", "2"); ca, _ = padpos(f"C{n}", "1"); cb, n_pri = padpos(f"C{n}", "2"); ta, _ = padpos(f"T{n}", "3")
        track(qa, ca, n_hv); track(cb, ta, n_pri)

    # ---------------- ISO_GND fan-out: a via beside every SMD ground pad, to the In1 plane (before routing);
    # left unlocked: the router may move them (it re-drops ground vias where a signal needs the room)
    gnd_net = board.FindNet("ISO_GND")
    via_ok = BOARD.buffer(-1.0).difference(unary_union([Point(0, 0).buffer(F.GASKET_KEEPOUT_R + 1.0), CURRENT_PATH,
                                                         HV_KEEP] + [Point(b).buffer(F.BOLT_COPPER_KEEPOUT_R + 0.6) for b in BOLTS]))
    other = []
    for fp, p in fps.values():
        for pad in fp.Pads():
            o = pad.GetEffectivePolygon().Outline(0)
            other.append((pad.GetNetname(), Polygon([(pcbnew.ToMM(o.CPoint(i).x) - OX, OY - pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())])))
    other += dump_copper
    def clr(n):           # clearance this copper needs from ISO_GND, by its net class (+0.05 margin)
        return (1.0 if is_hv300(n) else 0.2) + 0.05
    vias_added = []
    nfan = 0
    for fp, p in fps.values():
        if is_tht(fp):
            continue
        for pad in fp.Pads():
            if pad.GetNetname() != "ISO_GND":
                continue
            q = pad.GetPosition(); px, py = pcbnew.ToMM(q.x) - OX, OY - pcbnew.ToMM(q.y)
            c = fp.GetPosition(); cx, cy = pcbnew.ToMM(c.x) - OX, OY - pcbnew.ToMM(c.y)
            base = math.atan2(py - cy, px - cx) if (px, py) != (cx, cy) else 0.0
            sz = max(pcbnew.ToMM(pad.GetSize().x), pcbnew.ToMM(pad.GetSize().y))
            done_pad = False
            for dist in (sz / 2 + 0.6, sz / 2 + 0.9, sz / 2 + 1.3):
                for da in (0, 30, -30, 60, -60, 90, -90, 120, -120, 180):
                    t = base + math.radians(da)
                    vx, vy = px + dist * math.cos(t), py + dist * math.sin(t)
                    g = Point(vx, vy).buffer(0.4 + 0.25)
                    if not via_ok.contains(g):
                        continue
                    if any(n != "ISO_GND" and Point(vx, vy).buffer(0.35 + clr(n)).intersects(pg) for n, pg in other):
                        continue
                    stub = LineString([(px, py), (vx, vy)])
                    if any(n != "ISO_GND" and stub.buffer(0.2 + clr(n)).intersects(pg) for n, pg in other):
                        continue
                    if any(Point(vx, vy).distance(Point(v)) < 0.7 + 0.2 for v in vias_added):
                        continue
                    if any(g.intersects(q_) for q_, qs, _ in placed if ("F" if fp.GetLayer() == pcbnew.F_Cu else "B") in qs and
                           q_.distance(Point(px, py)) > 0.01 and not q_.contains(Point(px, py))):
                        continue
                    via = pcbnew.PCB_VIA(board); via.SetPosition(P(vx, vy)); via.SetWidth(MM(0.7)); via.SetDrill(MM(0.4))
                    via.SetNet(gnd_net); via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); via.SetLocked(False); board.Add(via)
                    tr = pcbnew.PCB_TRACK(board); tr.SetStart(q); tr.SetEnd(P(vx, vy)); tr.SetWidth(MM(0.4))
                    tr.SetLayer(fp.GetLayer()); tr.SetNet(gnd_net); tr.SetLocked(False); board.Add(tr)
                    vias_added.append((vx, vy)); nfan += 1; done_pad = True
                    break
                if done_pad:
                    break
    print("ground fan-out vias:", nfan)
    return board, fps, placed

AUTO_SIDE = {}
TOP_BODY_THT = {"J1"}   # through-hole parts whose body is on top: the bottom sees only their pads
DIV_BOTTOM = set()   # every divider part goes on the bottom

def pour(board, netname, layer, prio=0):
    z = pcbnew.ZONE(board)
    z.SetLayer(board.GetLayerID(layer)); z.SetNetCode(board.GetNetcodeFromNetname(netname))
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(MM(0.3)); z.SetMinThickness(MM(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(MM(0.35)); z.SetThermalReliefSpokeWidth(MM(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in circle_pts((0, 0), R_BOARD + 0.5, 128):
        o.Append(P(x, y))
    board.Add(z)

_keep_alive = []
SOLID_GND = set()
FULL_CONNECT = {"X1", "X2"} | {f"T{k+1}" for k in range(N_CH)} | {f"Q{k+1}" for k in range(N_CH + 1)} | {f"C{k+1}" for k in range(N_CH)}

def import_routes():
    board = pcbnew.LoadBoard(NAME + ".kicad_pcb")
    from ses_import import import_ses
    print("SES import (tracks, vias):", import_ses(board, NAME + ".ses"))
    pcbnew.SaveBoard(NAME + ".kicad_pcb", board)
    from netclass_pro import fix_pro
    fix_pro(NAME + ".kicad_pcb", CLASS_PATTERNS)

def finish():
    board = pcbnew.LoadBoard(NAME + ".kicad_pcb")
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
    pour(board, "ISO_GND", "F.Cu"); pour(board, "ISO_GND", "B.Cu"); pour(board, "ISO_GND", "In1.Cu")
    keep = {"J1", "L1", "X3"} | {f"T{k+1}" for k in range(N_CH)} | {f"Q{k+1}" for k in range(N_CH + 1)} | \
           {f"C{k+1}" for k in range(N_CH)} | {f"D{k+1}" for k in range(N_CH + 1)} | \
           {r for r in (f"U{i}" for i in range(1, 21))} | {f"TP{i}" for i in range(1, 9)}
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
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            c = t.GetPosition(); g = Point(pcbnew.ToMM(c.x) - OX, OY - pcbnew.ToMM(c.y)).buffer(pcbnew.ToMM(t.GetWidth()) / 2 + 0.2)
            blocked[pcbnew.F_SilkS].append(g); blocked[pcbnew.B_SilkS].append(g)
    inner = Point(0, 0).buffer(R_BOARD - 1.2, 128)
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
    silk("SPARK GAP B1 TOP PLATE RevB", -20.0, 30.0, 1.0, pcbnew.B_SilkS)
    silk("EMMICo 2026-11", -20.0, 27.5, 0.9, pcbnew.B_SilkS)
    silk("LIVE: AT SEAT (BANK+) POTENTIAL", 0, 41.0, 0.9, pcbnew.B_SilkS)
    for k in range(N_CH):
        hx, hy = COIL[k]["hole"]
        r, a = math.hypot(hx, hy), ang(hx, hy)
        silk(f"HV{k+1}", *polar(r - 5.0, a), 1.2)
        silk(f"CH{k+1}", *polar(30.0, COL_ANG[k] + 8.0), 0.9, pcbnew.B_SilkS)
    silk("IN BANK+", LUG[0] + 1.0, LUG[1] + 8.0, 0.9)
    silk("GAS", PORTS[0][0] - 3.8, PORTS[0][1], 0.9); silk("GAS", PORTS[1][0] - 3.8, PORTS[1][1], 0.9)
    j1 = board.FindFootprintByReference("J1").GetPosition()
    silk("J1: 15V 0V TRG EN PWM DONE", pcbnew.ToMM(j1.x) - OX - 6.0, OY - pcbnew.ToMM(j1.y) + 4.0, 0.8)
    silk("RH1", *polar(R_BOARD - 3.5, 13.5), 0.9)
    filler = pcbnew.ZONE_FILLER(board); filler.Fill(board.Zones())
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() == "ISO_GND" and fp.GetReference() in SOLID_GND:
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
    fix_pro(NAME + ".kicad_pcb", CLASS_PATTERNS)
    print("tracks+vias:", len(board.GetTracks()))

def class_nets(board):
    import re
    out = {c: [] for c in CLASS_PATTERNS}
    for name in board.GetNetsByName().keys():
        name = str(name)
        for c, pats in CLASS_PATTERNS.items():
            if any(re.fullmatch(p, name) for p in pats):
                out[c].append(name)
    return out

def fix_dsn(fn, board):
    """KiCad 7's DSN export leaves every net in kicad_default; move them into their classes; HV pads as keep-outs."""
    s = open(fn).read()
    classes = class_nets(board)
    i = s.index("(class kicad_default"); j = s.index("(circuit", i)
    allc = sum(classes.values(), [])
    keep = [t for t in s[i:j].split() if t not in allc]
    s = s[:i] + " ".join(keep) + "\n      " + s[j:]
    for name, nets in classes.items():
        s = s.replace(f"(class {name}\n", f"(class {name} " + " ".join(nets) + "\n")
    s = s.replace("(clearance 10000.1)", "(clearance 200.1)")      # HV: keep-outs below instead of the class clearance
    i = s.index("(keepout")
    ko = ""
    for k in range(N_CH):
        g = HV_PADS[k].buffer(F.HV_CLEARANCE + 0.4)
        pts = " ".join(f"{(OX + x) * 1000:.0f} {-(OY - y) * 1000:.0f}" for x, y in list(g.simplify(0.05).exterior.coords)[:-1])
        ko += "".join(f'(keepout "" (polygon {l} 0  {pts}))\n    ' for l in ("F.Cu", "In2.Cu", "B.Cu"))
    s = s[:i] + ko + s[i:]
    # ISO_GND stays in the netlist: the In1 plane connects every via and through-hole pad; the router joins the rest
    open(fn, "w").write(s)

if __name__ == "__main__":
    if sys.argv[1] == "place":
        board, fps, placed = place()
        pcbnew.SaveBoard(NAME + ".kicad_pcb", board)
        from netclass_pro import fix_pro
        fix_pro(NAME + ".kicad_pcb", CLASS_PATTERNS)
        plot_plan(board, "place_" + NAME + ".png")
        pour(board, "ISO_GND", "In1.Cu")                 # In1 plane: exported to the router as an ISO_GND plane
        pcbnew.SaveBoard(NAME + ".kicad_pcb", board)
        print("DSN:", pcbnew.ExportSpecctraDSN(board, NAME + ".dsn"))
        fix_dsn(NAME + ".dsn", board)
    elif sys.argv[1] == "import":
        import_routes()
    elif sys.argv[1] == "finish":
        finish()
