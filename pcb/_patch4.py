s = open("layout_trigger_board_revB.py").read()
ALL = '("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")'
s = s.replace('def rule_area(board, poly_pts, name, tracks=False, vias=True, pour=False, layers=("F.Cu", "B.Cu")):',
              f'def rule_area(board, poly_pts, name, tracks=False, vias=True, pour=False, layers={ALL}):')
s = s.replace('''    ds.SetCopperLayerCount(2)''', '''    ds.SetCopperLayerCount(4)
    board.SetCopperLayerCount(4)
    board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)       # In1: solid ISO_GND plane (not routed)
    board.SetLayerName(pcbnew.In1_Cu, "In1.Cu"); board.SetLayerName(pcbnew.In2_Cu, "In2.Cu")''')
s = s.replace('''    rule_area(board, cw, "BANK_PATH_CROSSING_NO_VIAS", tracks=False, vias=True, pour=False, layers=("F.Cu", "B.Cu"))''',
              f'''    rule_area(board, cw, "BANK_PATH_CROSSING_NO_VIAS", tracks=False, vias=True, pour=False, layers={ALL})
    # the strip is solid on both outer faces; In2 tracks may cross under it, but no via may land in it
    cp = list(sector(-12, 12, F.SEAT_PAD_D / 2 + 0.3, R_BOARD + 0.5).exterior.coords)[:-1]
    rule_area(board, cp, "BANK_STRIP_NO_VIAS", tracks=False, vias=True, pour=False, layers={ALL})''')
# ground fan-out vias: every SMD ISO_GND pad gets a via to the In1 plane before routing
a = s.index("    # ---------------- dump loops pre-routed")
s = s[:a] + '''    # ---------------- ISO_GND fan-out: a via beside every SMD ground pad, to the In1 plane (before routing)
    gnd_net = board.FindNet("ISO_GND")
    via_ok = BOARD.buffer(-1.0).difference(unary_union([Point(0, 0).buffer(F.GASKET_KEEPOUT_R + 1.0), CURRENT_PATH,
                                                         HV_KEEP] + [Point(b).buffer(F.BOLT_COPPER_KEEPOUT_R + 0.6) for b in BOLTS]))
    other = []
    for fp, p in fps.values():
        for pad in fp.Pads():
            o = pad.GetEffectivePolygon().Outline(0)
            other.append((pad.GetNetname(), Polygon([(pcbnew.ToMM(o.CPoint(i).x) - OX, OY - pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())])))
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
            for dist in (sz / 2 + 0.75, sz / 2 + 1.1, sz / 2 + 1.5):
                for da in (0, 30, -30, 60, -60, 90, -90, 120, -120, 180):
                    t = base + math.radians(da)
                    vx, vy = px + dist * math.cos(t), py + dist * math.sin(t)
                    g = Point(vx, vy).buffer(0.4 + 0.25)
                    if not via_ok.contains(g):
                        continue
                    if any(n != "ISO_GND" and g.intersects(pg) for n, pg in other):
                        continue
                    if any(Point(vx, vy).distance(Point(v)) < 0.8 + 0.25 for v in vias_added):
                        continue
                    if any(g.intersects(q_) for q_, qs, _ in placed if ("F" if fp.GetLayer() == pcbnew.F_Cu else "B") in qs and
                           q_.distance(Point(px, py)) > 0.01 and not q_.contains(Point(px, py))):
                        continue
                    via = pcbnew.PCB_VIA(board); via.SetPosition(P(vx, vy)); via.SetWidth(MM(0.8)); via.SetDrill(MM(0.4))
                    via.SetNet(gnd_net); via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); via.SetLocked(True); board.Add(via)
                    tr = pcbnew.PCB_TRACK(board); tr.SetStart(q); tr.SetEnd(P(vx, vy)); tr.SetWidth(MM(0.4))
                    tr.SetLayer(fp.GetLayer()); tr.SetNet(gnd_net); tr.SetLocked(True); board.Add(tr)
                    vias_added.append((vx, vy)); nfan += 1; done_pad = True
                    break
                if done_pad:
                    break
    print("ground fan-out vias:", nfan)
''' + s[a:]
# DSN: In1 is a power layer; pours: also In1
s = s.replace('''    pour(board, "ISO_GND", "F.Cu"); pour(board, "ISO_GND", "B.Cu")''',
              '''    pour(board, "ISO_GND", "F.Cu"); pour(board, "ISO_GND", "B.Cu"); pour(board, "ISO_GND", "In1.Cu")''')
s = s.replace('''        ko += "".join(f'(keepout "" (polygon {l} 0  {pts}))\\n    ' for l in ("F.Cu", "B.Cu"))''',
              '''        ko += "".join(f'(keepout "" (polygon {l} 0  {pts}))\\n    ' for l in ("F.Cu", "In2.Cu", "B.Cu"))''')
open("layout_trigger_board_revB.py", "w").write(s)
t = open("ses_import.py").read()
t = t.replace('layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}', 'layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu}')
open("ses_import.py", "w").write(t)
print("ok")
