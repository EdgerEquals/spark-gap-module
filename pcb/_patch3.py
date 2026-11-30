s = open("layout_trigger_board_revB.py").read()
a = s.index("def class_nets(board):")
s = s[:a] + '''def pour(board, netname, layer, prio=0):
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
    pour(board, "ISO_GND", "F.Cu"); pour(board, "ISO_GND", "B.Cu")
    keep = {"J1", "L1", "X3"} | {f"T{k+1}" for k in range(N_CH)} | {f"Q{k+1}" for k in range(N_CH + 1)} | \\
           {f"C{k+1}" for k in range(N_CH)} | {f"D{k+1}" for k in range(N_CH + 1)} | \\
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
    pcbnew.SaveBoard(NAME + ".kicad_pcb", board)
    from netclass_pro import fix_pro
    fix_pro(NAME + ".kicad_pcb", CLASS_PATTERNS)
    print("tracks+vias:", len(board.GetTracks()))

''' + s[a:]
s = s.replace('''        fix_dsn(NAME + ".dsn", board)''', '''        fix_dsn(NAME + ".dsn", board)
    elif sys.argv[1] == "import":
        import_routes()
    elif sys.argv[1] == "finish":
        finish()''')
open("layout_trigger_board_revB.py", "w").write(s)
print("ok")
