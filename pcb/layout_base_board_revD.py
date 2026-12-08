"""Spark Gap Module, build 1: BASE PCB RevD layout, as an engineering change on the routed RevC board.
Claude, 2026-12-08, after Danny 13:01 "Y" (D7 at U15's place, M2.5 screw through the tab).

    python3 eco_apply.py base_board_revC.kicad_pcb base_board_revD_parts.json /tmp/revD_eco.kicad_pcb
    python3 layout_base_board_revD.py place   -> base_board_revD.kicad_pcb (placed, light nets ripped), _route.dsn
    (freerouting) base_board_revD_route.dsn -> base_board_revD_route.ses
    python3 layout_base_board_revD.py finish  -> imports the new routes only, refills the pours, silkscreen, saves

Everything outside the arc-light circuit keeps RevC's place and copper. D7 (IF-D91B) sits where U15 did, its body front
face on the board edge (KiCad y 140 = plan y -40), the nut over the edge. The light parts and D5 (moved to make room
for U17 beside U14) are placed by a small greedy search; every other part is fixed. Old copper on the changed nets,
on the moved parts' pads and in D7's holes is ripped; Freerouting routes only what is open, with RevC's tracks locked.
"""
import sys, os, json, math
import pcbnew
from shapely.geometry import Polygon, box, Point

MM, T = pcbnew.FromMM, pcbnew.ToMM
NAME = "base_board_revD"
ECO = "/tmp/revD_eco.kicad_pcb"
D7_AT = (172.0, 134.33)              # lead-row centre, KiCad mm; rotation 180 puts the nut toward +y (the edge, y 140)
SCREW = (172.0, 129.25)              # D7's tab hole (5.08 behind the leads)
NUT_R = 3.2                          # B.Cu keep-out round the M2.5 nut under the board (5 mm A/F nut + margin)
MOVE = ["U17", "R27", "C29", "C27", "C28", "R25", "R26", "R24", "C26", "R28", "R36", "D5"]
PLACE = {   # KiCad mm, rotation. TIA in a row beside D7 at the height of its cathode (LIGHT_IN runs straight along y 134.3)
    "R27": (177.75, 135.0, 270), "C29": (179.40, 135.0, 270), "U17": (182.45, 135.3, 180),
    "C27": (181.30, 137.95, 0),                       # at U17's V+
    "C28": (186.20, 134.35, 0), "R26": (186.20, 136.0, 0),   # LIGHT_REF at U17's +IN
    "R28": (186.36, 131.5, 270), "R25": (187.98, 131.5, 90), # the chain, beside U14's pin 6 (LIGHT_TH)
    "R24": (179.20, 125.45, 90), "C26": (180.85, 125.45, 90), # +3V3_FIBRE filter, by U14's +3V3
    "R36": (183.40, 125.45, 0),                       # peak-detector feed, at D6's anode
    "D5": (164.50, 128.80, 0),                        # CT clamp, moved to the CT input side (R21) to make room
}
RIP_NETS = {"LIGHT_IN", "LIGHT_OUT", "LIGHT_REF", "LIGHT_TH", "LIGHT_PKIN", "+3V3_FIBRE",
            "+5V", "+5V_FIBRE", "LIGHT_AC", "LIGHT_BIAS"}
GAP = 0.15
REGION = {r: (174.0, 119.5, 188.9, 139.9) for r in MOVE}
REGION.update({"R25": (160.0, 119.5, 188.9, 139.9), "R26": (160.0, 119.5, 188.9, 139.9),
               "C26": (160.0, 119.5, 188.9, 139.9)})
W = {"LIGHT_IN": 6.0, "LIGHT_OUT": 2.0, "LIGHT_REF": 2.0, "+3V3_FIBRE": 1.5, "LIGHT_TH": 1.0, "LIGHT_PKIN": 3.0,
     "+3V3": 0.6, "CT_SIG": 1.0, "GND": 0.0}
SPECIAL = {("C27", "+3V3_FIBRE"): 6.0, ("C28", "LIGHT_REF"): 6.0}   # bypass caps hug U17's pins

def fps(b):
    return {f.GetReference(): f for f in b.GetFootprints()}

def court(fp):
    bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    if bb.GetWidth() == 0:
        fp.BuildCourtyardCaches()
        bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    return box(T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))

def outline(b):
    ps = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(ps)
    o = ps.Outline(0)
    return Polygon([(T(o.CPoint(i).x), T(o.CPoint(i).y)) for i in range(o.PointCount())])

def pads_xy(fp):
    return [(T(p.GetPosition().x), T(p.GetPosition().y), p.GetNetname()) for p in fp.Pads() if p.GetNetname()]

def place():
    b = pcbnew.LoadBoard(ECO)
    F = fps(b)
    fix_fpids(b)
    d7 = F["D7"]
    d7.SetOrientationDegrees(180); d7.SetPosition(pcbnew.VECTOR2I(MM(D7_AT[0]), MM(D7_AT[1])))
    d7.Reference().SetVisible(True)
    # ---- rip-up
    moved = set(MOVE) | {"D7"}           # D6 stays put: only its anode net changed (old LIGHT_AC, ripped by net)
    kill = {}
    tracks = list(b.GetTracks())
    for t in tracks:
        if t.GetNetname() in RIP_NETS:
            kill[t.m_Uuid.AsString()] = t
    for ref in moved:
        for pad in F[ref].Pads():
            for t in tracks:                         # any net: a different net here is the old netlist's copper
                pts = [t.GetPosition()] if t.GetClass() == "PCB_VIA" else [t.GetStart(), t.GetEnd()]
                if any(pad.HitTest(p) for p in pts):
                    kill[t.m_Uuid.AsString()] = t
    # copper in D7's way: its pads and holes (both faces), the nut under the board (B.Cu)
    holes = [(T(p.GetPosition().x), T(p.GetPosition().y), T(max(p.GetSize().x, p.GetDrillSize().x)) / 2) for p in d7.Pads()]
    for t in tracks:
        if t.GetClass() == "PCB_VIA":
            g = Point(T(t.GetPosition().x), T(t.GetPosition().y)).buffer(T(t.GetWidth()) / 2)
            layers = ("F.Cu", "B.Cu")
        else:
            g = Polygon() if t.GetStart() == t.GetEnd() else None
            from shapely.geometry import LineString
            g = LineString([(T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y))]).buffer(T(t.GetWidth()) / 2)
            layers = (b.GetLayerName(t.GetLayer()),)
        for x, y, r in holes:
            if g.distance(Point(x, y)) < r + 0.25 and t.GetNetname() not in ("",):
                own = any(p.GetNetname() == t.GetNetname() and math.hypot(T(p.GetPosition().x) - x, T(p.GetPosition().y) - y) < 0.01
                          for p in d7.Pads())
                if not own:
                    kill[t.m_Uuid.AsString()] = t
        if "B.Cu" in layers and g.distance(Point(*SCREW)) < NUT_R:
            kill[t.m_Uuid.AsString()] = t
    open_nets = sorted({t.GetNetname() for t in kill.values()} | {p.GetNetname() for r in moved for p in F[r].Pads()} - {""})
    json.dump(open_nets, open("/tmp/revD_open_nets.json", "w"))
    for t in kill.values():
        b.Delete(t)
    print("ripped", len(kill), "on", len(open_nets), "nets")
    dangling(b, set(RIP_NETS) | set(open_nets) | {"CT_SIG", "+3V3", "+12V", "GND"})
    if os.environ.get("RIP_ONLY"):
        pcbnew.SaveBoard("/tmp/revD_ripped.kicad_pcb", b); return
    # ---- placement (by hand, checked: courtyards 0.15 apart and inside the outline less 0.25)
    F = fps(b)
    for ref, (x, y, rot) in PLACE.items():
        F[ref].SetOrientationDegrees(rot); F[ref].SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    edge = outline(b).buffer(-0.25)
    cs = {r: court(f) for r, f in F.items() if court(f).intersects(box(150, 110, 195, 150))}
    bad = []
    for r in PLACE:
        if not edge.contains(cs[r]):
            bad.append((r, "edge"))
        for q, c in cs.items():
            if q != r and cs[r].distance(c) < GAP and not (q in PLACE and q < r):
                bad.append((r, q, round(cs[r].distance(c), 2)))
    print("placement problems:", bad)
    # ---- B.Cu keep-out for the nut (tracks and vias; the GND pour may stay)
    ko = pcbnew.ZONE(b); ko.SetIsRuleArea(True); ko.SetDoNotAllowTracks(True); ko.SetDoNotAllowVias(True)
    ko.SetDoNotAllowCopperPour(False); ko.SetDoNotAllowPads(False); ko.SetDoNotAllowFootprints(False)
    ko.SetLayer(pcbnew.B_Cu); ko.SetZoneName("D7_NUT")
    ol = ko.Outline(); ol.NewOutline()
    for i in range(32):
        a = 2 * math.pi * i / 32
        ol.Append(MM(SCREW[0] + NUT_R * math.cos(a)), MM(SCREW[1] + NUT_R * math.sin(a)))
    b.Add(ko)
    b.BuildConnectivity()
    pcbnew.SaveBoard(NAME + ".kicad_pcb", b)
    for ext in (".kicad_pro", ".kicad_dru"):
        if os.path.exists("base_board_revC" + ext):
            import shutil; shutil.copy("base_board_revC" + ext, NAME + ext)
    # routing copy: no copper pours, every existing track locked
    r = pcbnew.LoadBoard(NAME + ".kicad_pcb")
    for z in list(r.Zones()):
        if not z.GetIsRuleArea():
            r.Delete(z)
    for t in r.GetTracks():
        t.SetLocked(True)
    pcbnew.SaveBoard("/tmp/" + NAME + "_route.kicad_pcb", r)
    print("DSN:", pcbnew.ExportSpecctraDSN(r, NAME + "_route.dsn"))

def fix_fpids(b):
    """Parts the ECO loaded from a library file carry only the footprint name; give them library:name as the netlist has."""
    want = {p["ref"]: p["footprint"] for p in json.load(open(NAME + "_parts.json"))}
    for f in b.GetFootprints():
        w = want.get(f.GetReference())
        if w and str(f.GetFPID().GetUniStringLibId()) != w:
            lib, name = w.split(":"); f.SetFPID(pcbnew.LIB_ID(lib, name))

def dangling(b, nets):
    """Delete track ends that lead nowhere, on the given nets, until none are left."""
    while True:
        tracks = [t for t in b.GetTracks() if t.GetNetname() in nets]
        pads = [p for f in b.GetFootprints() for p in f.Pads()]
        ends = {}
        for t in tracks:
            if t.GetClass() == "PCB_VIA":
                continue
            for p in (t.GetStart(), t.GetEnd()):
                ends.setdefault((p.x, p.y, t.GetNetname()), []).append(t)
        vias = [t for t in tracks if t.GetClass() == "PCB_VIA"]
        kill = {}
        for t in tracks:
            if t.GetClass() == "PCB_VIA":
                if t.GetNetname() == "GND":
                    continue
                n = sum(1 for u in tracks if u.GetClass() != "PCB_VIA" and u.GetNetname() == t.GetNetname()
                        and (t.HitTest(u.GetStart()) or t.HitTest(u.GetEnd())))
                if n < 2 and not any(p.GetNetname() == t.GetNetname() and p.HitTest(t.GetPosition()) for p in pads):
                    kill[t.m_Uuid.AsString()] = t
                continue
            for p in (t.GetStart(), t.GetEnd()):
                k = (p.x, p.y, t.GetNetname())
                if len(ends[k]) > 1:
                    continue
                if any(v.GetNetname() == t.GetNetname() and v.HitTest(p) for v in vias):
                    continue
                if any(pd.GetNetname() == t.GetNetname() and pd.HitTest(p) for pd in pads):
                    continue
                if any(u is not t and u.GetClass() != "PCB_VIA" and u.GetNetname() == t.GetNetname() and u.HitTest(p)
                       for u in tracks):
                    continue
                kill[t.m_Uuid.AsString()] = t
        if not kill:
            return
        for t in kill.values():
            b.Delete(t)
        print("  dangling removed", len(kill))

def finish():
    from ses_import import import_ses
    b = pcbnew.LoadBoard(NAME + ".kicad_pcb")
    key = lambda t: (t.GetClass(), b.GetLayerName(t.GetLayer()), t.GetNetname(),
                     tuple(sorted([(t.GetStart().x // 1000, t.GetStart().y // 1000), (t.GetEnd().x // 1000, t.GetEnd().y // 1000)])))
    have = {key(t) for t in b.GetTracks()}
    scratch = pcbnew.LoadBoard(NAME + ".kicad_pcb")
    for t in list(scratch.GetTracks()):
        scratch.Delete(t)
    print("SES import (scratch):", import_ses(scratch, NAME + "_route.ses"))
    open_nets = set(json.load(open("/tmp/revD_open_nets.json")))
    old_tr = [t for t in b.GetTracks() if t.GetNetname() in open_nets]
    def covered(t):
        """True if this session item lies on copper the board already has (Freerouting re-cut a locked track)."""
        if t.GetClass() == "PCB_VIA":
            return any(u.GetClass() == "PCB_VIA" and u.GetNetname() == t.GetNetname() and u.GetPosition() == t.GetPosition() for u in old_tr)
        s_, e_ = t.GetStart(), t.GetEnd()
        m_ = pcbnew.VECTOR2I((s_.x + e_.x) // 2, (s_.y + e_.y) // 2)
        same = [u for u in old_tr if u.GetClass() != "PCB_VIA" and u.GetNetname() == t.GetNetname() and u.GetLayer() == t.GetLayer()]
        return all(any(u.HitTest(p, 0) for u in same) for p in (s_, e_, m_))
    new = 0
    for t in scratch.GetTracks():
        if t.GetNetname() not in open_nets or key(t) in have or covered(t):
            continue
        c = t.Duplicate(); c.SetNet(b.FindNet(t.GetNetname())); b.Add(c); new += 1
    print("new tracks/vias:", new)
    silkscreen(b)
    filler = pcbnew.ZONE_FILLER(b); filler.Fill(b.Zones())
    pcbnew.SaveBoard(NAME + ".kicad_pcb", b)

def silkscreen(b):
    """RevC's rule: references on silk for connectors and main ICs only; D7 takes U15's place in that list."""
    F = fps(b)
    for r in ("U17", "R36"):
        F[r].Reference().SetVisible(False)
    t = F["D7"].Reference(); t.SetVisible(True)
    t.SetPosition(pcbnew.VECTOR2I(MM(172.0), MM(131.9))); t.SetTextAngleDegrees(0)
    t.SetTextSize(pcbnew.VECTOR2I(MM(0.9), MM(0.9))); t.SetTextThickness(MM(0.13))
    for d in b.GetDrawings():
        if d.GetClass() in ("PTEXT", "PCB_TEXT"):
            s = d.GetText()
            if "BASE  RevC" in s:
                d.SetText(s.replace("RevC", "RevD"))
            elif s.strip() == "EMMICo 2026-11":
                d.SetText("EMMICo 2026-12")

if __name__ == "__main__":
    {"place": place, "finish": finish}[sys.argv[1]]()
