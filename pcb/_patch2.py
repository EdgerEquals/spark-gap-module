s = open("layout_trigger_board_revB.py").read()
a = s.index('    print("legaliser moves / failures:", report)')
s = s[:a] + '''    print("legaliser moves / failures:", report)
    # ---------------- rule areas
    rule_area(board, circle_pts((0, 0), F.GASKET_KEEPOUT_R + 0.5), "GASKET_NO_VIAS", vias=True)
    cp = list(sector(-12, 12, F.SEAT_PAD_D / 2 + 0.3, R_BOARD + 0.5).exterior.coords)[:-1]
    rule_area(board, cp, "BANK_CURRENT_PATH_B", tracks=True, vias=True, pour=False, layers=("B.Cu",))
    for r0, r1 in ((F.SEAT_PAD_D / 2 + 0.3, CROSS_R0), (CROSS_R1, R_BOARD + 0.5)):
        cp = list(sector(-12, 12, r0, r1).exterior.coords)[:-1]
        rule_area(board, cp, "BANK_CURRENT_PATH_F", tracks=True, vias=True, pour=False, layers=("F.Cu",))
    cw = list(sector(-12, 12, CROSS_R0, CROSS_R1).exterior.coords)[:-1]
    rule_area(board, cw, "BANK_PATH_CROSSING_NO_VIAS", tracks=False, vias=True, pour=False, layers=("F.Cu", "B.Cu"))
    rule_area(board, circle_pts((0, 0), 12.0), "GAS_SIDE_NO_TRACKS", tracks=True, vias=True, pour=False, layers=("B.Cu",))
    for i, b in enumerate(BOLTS):
        rule_area(board, circle_pts(b, F.BOLT_COPPER_KEEPOUT_R), f"BOLT{i+1}_NO_COPPER", tracks=True, vias=True, pour=True)
    # HV pads: no pour, track or via of another net within 10 mm (both faces); the HV class carries the same rule
    for k in range(N_CH):
        g = HV_PADS[k].buffer(F.HV_CLEARANCE - 1.5)
        pts = list(g.simplify(0.05).exterior.coords)[:-1]
        rule_area(board, pts, f"HV{k+1}_KEEPOUT", tracks=True, vias=True, pour=True)
    # ---------------- dump loops pre-routed wide on F.Cu (locked): Q_k tab -> C_k pad 1, C_k pad 2 -> T_k pin 3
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
    for k in range(N_CH):
        n = k + 1
        qa, n_hv = padpos(f"Q{n}", "2"); ca, _ = padpos(f"C{n}", "1"); cb, n_pri = padpos(f"C{n}", "2"); ta, _ = padpos(f"T{n}", "3")
        track(qa, ca, n_hv); track(cb, ta, n_pri)
''' + s[a + len('    print("legaliser moves / failures:", report)'):]

a = s.index('if __name__ == "__main__":')
s = s[:a] + '''def class_nets(board):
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
    s = s[:i] + " ".join(keep) + "\\n      " + s[j:]
    for name, nets in classes.items():
        s = s.replace(f"(class {name}\\n", f"(class {name} " + " ".join(nets) + "\\n")
    s = s.replace("(clearance 10000.1)", "(clearance 200.1)")      # HV: keep-outs below instead of the class clearance
    i = s.index("(keepout")
    ko = ""
    for k in range(N_CH):
        g = HV_PADS[k].buffer(F.HV_CLEARANCE - 1.5 + 1.3)
        pts = " ".join(f"{(OX + x) * 1000:.0f} {-(OY - y) * 1000:.0f}" for x, y in list(g.simplify(0.05).exterior.coords)[:-1])
        ko += "".join(f'(keepout "" (polygon {l} 0  {pts}))\\n    ' for l in ("F.Cu", "B.Cu"))
    s = s[:i] + ko + s[i:]
    i = s.index("(net ISO_GND"); j = s.index(")\\n    )", i) + 7     # ISO_GND is left to the pours
    s = s[:i] + s[j:]
    s = s.replace(" ISO_GND ", " ")
    open(fn, "w").write(s)

''' + s[a:]
s = s.replace('''        board, fps, placed = place()
        pcbnew.SaveBoard(NAME + ".kicad_pcb", board)
        plot_plan(board, "place_" + NAME + ".png")''', '''        board, fps, placed = place()
        pcbnew.SaveBoard(NAME + ".kicad_pcb", board)
        from netclass_pro import fix_pro
        fix_pro(NAME + ".kicad_pcb", CLASS_PATTERNS)
        plot_plan(board, "place_" + NAME + ".png")
        print("DSN:", pcbnew.ExportSpecctraDSN(board, NAME + ".dsn"))
        fix_dsn(NAME + ".dsn", board)''')
open("layout_trigger_board_revB.py", "w").write(s)
print("ok")
