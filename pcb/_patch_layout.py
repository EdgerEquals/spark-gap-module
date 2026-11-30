s = open("layout_trigger_board_revB.py").read()
a = s.index("def channel_targets(k):"); b = s.index("MECH_POS = {}")
s = s[:a] + '''def channel_targets(k):
    a = COL_ANG[k]; n = k + 1
    return {
        f"C{n}": pp(33.0, a + 6.5, a + 6.5),            # radial under T pin 3: pad 2 (COIL_PRI) out, pad 1 (HV_CAP) in
        f"Q{n}": pp(26.0, a - 6.0, a - 6.0),            # radial: tab (HV_CAP) out, gate/source leads in
        f"D{n}": pp(28.6, a + 5.5, a + 5.5 + 180),      # HV_BUS (anode, inner) -> HV_CAP_k (cathode, outer)
        f"U{7 + k}": pp(22.4, a + 5.0, a + 5.0),        # dump driver, inner end between the bolts
    }

PLACE = {}
for k in range(N_CH):
    PLACE.update(channel_targets(k))
PLACE.update({
    # charger, J1, 3.3 V: top, 310..348 deg next to the bank strip
    "J1": pp(44.0, 326, 326 - 90),
    "L1": pp(37.5, 341, 341),
    "Q6": pp(27.0, 336, 336 + 180),
    "D6": pp(33.0, 323, 323 + 90),
    "U6": pp(22.6, 330, 330 + 180),
    "X3": pp(44.5, 14.0, 0),
    # fast charger logic: bottom, under the charger
    "U20": pp(30.5, 341, 341 + 90, "B"), "U18": pp(25.0, 344, 344 + 90, "B"), "U19": pp(31.0, 322, 322 + 90, "B"),
    "U17": pp(25.5, 318, 318 + 90, "B"), "U3": pp(21.5, 342, 342 + 90, "B"),
    # slow logic: bottom, 250..290 deg
    "U2": pp(27.5, 270, 270 + 90, "B"), "U12": pp(33.5, 262, 262 + 90, "B"), "U13": pp(33.5, 278, 278 + 90, "B"),
    "U16": pp(22.0, 286, 286 + 90, "B"), "U15": pp(28.5, 296, 296 + 90, "B"), "U14": pp(22.5, 300, 300 + 90, "B"),
    "U5": pp(36.0, 292, 292 + 90, "B"), "U1": pp(38.5, 312, 312 + 90, "B"),
})
''' + s[b:]
a = s.index('    print("legaliser moves / failures:", report)')
s = s[:a] + '''    # small parts: next to the pad they connect to (decoupling: next to the IC created just before them)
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
        if nets <= POWER_NETS and last_ic in done:
            anchor = last_ic; pad_net = "TB_3V3" if "TB_3V3" in nets else "ISO_15V"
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
        put(fp, x, y, a_, side)
        hv = any(is_hv300(n) for n in p["pins"].values())
        poly, mv = legalise(fp, "FB" if is_tht(fp) else side, placed, hv, step=0.2, nmax=150)
        if poly is None:
            report.append(("FAILED", ref)); continue
        placed.append((poly, side, hv)); done.add(ref)
''' + s[a:]
s = s.replace("AUTO_SIDE = {}", "AUTO_SIDE = {}\nDIV_BOTTOM = set()   # every divider part goes on the bottom")
s = s.replace('''    placed, report = [], []
    for ref, (x, y) in MECH_POS.items():''', '''    placed, report = [], []
    for p in parts:
        if p["ref"][0] in "RC" and any(n.startswith(("DIV", "VDIV")) for n in p["pins"].values()):
            DIV_BOTTOM.add(p["ref"])
    for ref, (x, y) in MECH_POS.items():''')
s = s.replace('''    order = list(PLACE) + [p["ref"] for p in parts if p["ref"] not in PLACE and p["ref"] not in MECH_POS
                           and not p["ref"].startswith("T") and p["ref"] in AUTO_SIDE]
''', "")
open("layout_trigger_board_revB.py", "w").write(s)
print("patched")
