"""Custom footprints for the trigger board (SparkGap.pretty)."""
import pcbnew, sys
sys.path.insert(0, "/home/claude/sg")
import frame as F
LIB = "/home/claude/sg/pcb/SparkGap.pretty"
MM = pcbnew.FromMM

_save = pcbnew.FootprintSave
def _save_with_local_coords(lib, fp):
    """KiCad 7 writes a footprint's shapes from their footprint-local (…0) coordinates; shapes made here set only
    the board ones, which saved every outline at zero size (found 2026-11-25). Copy them across before saving."""
    for g in fp.GraphicalItems():
        if hasattr(g, "SetStart0"):
            g.SetStart0(g.GetStart()); g.SetEnd0(g.GetEnd())
    return _save(lib, fp)
pcbnew.FootprintSave = _save_with_local_coords

def new_fp(name, desc):
    fp = pcbnew.FOOTPRINT(None); fp.SetFPID(pcbnew.LIB_ID("SparkGap", name)); fp.SetDescription(desc)
    fp.Reference().SetText("REF**"); fp.Value().SetText(name)
    return fp

def tht_pad(fp, num, x, y, pad_d, drill, plated=True, shape=pcbnew.PAD_SHAPE_CIRCLE):
    p = pcbnew.PAD(fp)
    p.SetAttribute(pcbnew.PAD_ATTRIB_PTH if plated else pcbnew.PAD_ATTRIB_NPTH)
    p.SetShape(shape); p.SetSize(pcbnew.VECTOR2I(MM(pad_d), MM(pad_d)))
    p.SetDrillSize(pcbnew.VECTOR2I(MM(drill), MM(drill)))
    p.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); p.SetPos0(pcbnew.VECTOR2I(MM(x), MM(y))); p.SetNumber(num if plated else "")
    ls = pcbnew.LSET.AllCuMask() if plated else pcbnew.LSET.AllCuMask()
    ls.AddLayer(pcbnew.F_Mask); ls.AddLayer(pcbnew.B_Mask)
    p.SetLayerSet(ls)
    fp.Add(p); return p

def courtyard(fp, r):
    s = pcbnew.FP_SHAPE(fp, pcbnew.SHAPE_T_CIRCLE); s.SetCenter(pcbnew.VECTOR2I(0, 0))
    s.SetEnd(pcbnew.VECTOR2I(MM(r), 0)); s.SetLayer(pcbnew.F_CrtYd); s.SetWidth(MM(0.05)); fp.Add(s)

fp = new_fp("SEAT_12mm_soldered", "Brass seat 12.0 mm OD soldered into a 12.1 mm plated hole; 13 mm pad both sides")
tht_pad(fp, "1", 0, 0, F.SEAT_PAD_D, F.SEAT_HOLE_D); courtyard(fp, F.SEAT_PAD_D / 2 + 0.25); pcbnew.FootprintSave(LIB, fp)

fp = new_fp("LUG_M5", "M5 ring-lug terminal: 5.3 mm plated hole, 11 mm pad both sides")
tht_pad(fp, "1", 0, 0, 11.0, 5.3); courtyard(fp, 5.75); pcbnew.FootprintSave(LIB, fp)

fp = new_fp("PORT_3mm_NPTH", "Gas port: 3.0 mm non-plated hole for a nylon/PTFE tube, epoxied")
tht_pad(fp, "", 0, 0, 3.0, 3.0, plated=False); courtyard(fp, 2.5); pcbnew.FootprintSave(LIB, fp)

fp = new_fp("BOLT_M3_KEEPOUT", "M3 clamp-bolt clearance hole 3.4 mm, non-plated; bolt is at barrier (BUSBAR) potential")
tht_pad(fp, "", 0, 0, 3.4, 3.4, plated=False); courtyard(fp, 3.2); pcbnew.FootprintSave(LIB, fp)
# ZS1052 AC(H): KiCad Transformer_THT:Autotransformer_ZS1052-AC (pins per Excelitas drawing: 1 common, 3 primary,
# 2 HV; e = 5.0, k = 20.0, body 16 x 8 x 8, leads 0.42 sq) with pad 2 enlarged to 2.6 mm for the HV lead joint.
src = pcbnew.FootprintLoad("/usr/share/kicad/footprints/Transformer_THT.pretty", "Autotransformer_ZS1052-AC")
src.SetFPID(pcbnew.LIB_ID("SparkGap", "ZS1052_AC_HVPAD"))
src.SetDescription("Excelitas ZS1052 AC(H) trigger coil; pad 2 (HV) 2.6 mm for the silicone HV lead (derived from KiCad Autotransformer_ZS1052-AC)")
src.Value().SetText("ZS1052_AC_HVPAD")
for p in src.Pads():
    if p.GetNumber() == "2":
        p.SetSize(pcbnew.VECTOR2I(MM(2.6), MM(2.6)))
# drop the silk tick that the 2.6 mm pad would cover (silk near the HV pad)
import math
p2 = [p for p in src.Pads() if p.GetNumber() == "2"][0].GetPosition()
for g in list(src.GraphicalItems()):
    if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() in ("FP_SHAPE", "PCB_SHAPE", "MGRAPHIC"):
        if min(math.hypot(q.x - p2.x, q.y - p2.y) for q in (g.GetStart(), g.GetEnd())) < MM(1.65):
            src.Remove(g)
pcbnew.FootprintSave(LIB, src)
print("ok")

# ---------------- RevB additions (Claude 2026-11-09) ----------------
# ZS1052 with a standing HV OR diode: pad 2 stretched outward to carry a second plated hole for the diode's cathode
# lead, so the coil pin and the diode lead share one HV pad. Hole size from the diode's lead diameter (parts_revB.json).
import json as _json
_pr = _json.load(open("/home/claude/sg/pcb/parts_revB.json"))
_lead = _pr["hv_diode"]["lead_d_mm"]
_hole = round(_lead + 0.4, 1)
src = pcbnew.FootprintLoad(LIB, "ZS1052_AC_HVPAD")
src.SetFPID(pcbnew.LIB_ID("SparkGap", "ZS1052_AC_HVDIODE"))
src.SetDescription(f"Excelitas ZS1052 AC(H) trigger coil; pad 2 (HV) carries a second {_hole} mm hole 2.6 mm outboard "
                   f"for the standing HV diode's cathode lead ({_lead} mm)")
src.Value().SetText("ZS1052_AC_HVDIODE")
p2 = [p for p in src.Pads() if p.GetNumber() == "2"][0]
for _p in src.Pads():   # 2026-11-26, Danny "2" (2 oz outer copper): coil pins 1 and 3 get 1.4 mm pads, a 0.35 mm ring
    if _p.GetNumber() in ("1", "3") and _p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:   # (PCBWay normal tier at 2 oz: 12 mil)
        _p.SetSize(pcbnew.VECTOR2I(MM(1.4), MM(1.4)))
q = tht_pad(src, "2", 0, 0, 3.0, _hole)
q.SetPosition(pcbnew.VECTOR2I(p2.GetPosition().x + MM(2.6), p2.GetPosition().y)); q.SetPos0(pcbnew.VECTOR2I(p2.GetPos0().x + MM(2.6), p2.GetPos0().y))
# copper bridge between the two holes (same pad number): an oval pad spanning both
br = pcbnew.PAD(src); br.SetAttribute(pcbnew.PAD_ATTRIB_SMD); br.SetShape(pcbnew.PAD_SHAPE_OVAL)
br.SetSize(pcbnew.VECTOR2I(MM(5.4), MM(2.6))); br.SetNumber("2")
br.SetPosition(pcbnew.VECTOR2I(p2.GetPosition().x + MM(1.3), p2.GetPosition().y)); br.SetPos0(pcbnew.VECTOR2I(p2.GetPos0().x + MM(1.3), p2.GetPos0().y))
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.F_Mask); br.SetLayerSet(ls); src.Add(br)
for g in src.GraphicalItems():         # stretch the courtyard over the diode hole's 3 mm pad
    if g.GetLayer() == pcbnew.F_CrtYd:
        for get, set_ in ((g.GetStart, g.SetStart), (g.GetEnd, g.SetEnd)):
            v = get()
            if abs(v.x - MM(20.85)) < MM(0.01):
                set_(pcbnew.VECTOR2I(MM(24.35), v.y))
        for get, set_ in ((g.GetStart0, g.SetStart0), (g.GetEnd0, g.SetEnd0)):
            v = get()
            if abs(v.x - MM(20.85)) < MM(0.01):
                set_(pcbnew.VECTOR2I(MM(24.35), v.y))
pcbnew.FootprintSave(LIB, src)

fp = new_fp("HV_BLEED_PAD", "Ground end of the standing HV bleed resistor: one plated hole")
tht_pad(fp, "1", 0, 0, 2.6, round(_pr["hv_bleed"]["lead_d_mm"] + 0.4, 1)); courtyard(fp, 1.55); pcbnew.FootprintSave(LIB, fp)
print("ok RevB")

# Coilcraft MSS1278 / MSS1278H: body 12.0 x 12.0 (12.3 max), recommended land pattern (Coilcraft Doc 322-2 / 1511-2):
# two pads 4.0 x 5.5 mm on 8.5 mm centres. CONFIRM against the current Coilcraft drawing before ordering.
fp = new_fp("L_Coilcraft_MSS1278", "Coilcraft MSS1278/MSS1278H shielded power inductor; land pattern 4.0 x 5.5 on 8.5 mm centres")
for num, x in (("1", -4.25), ("2", 4.25)):
    p = pcbnew.PAD(fp); p.SetAttribute(pcbnew.PAD_ATTRIB_SMD); p.SetShape(pcbnew.PAD_SHAPE_RECT)
    p.SetSize(pcbnew.VECTOR2I(MM(4.0), MM(5.5))); p.SetPosition(pcbnew.VECTOR2I(MM(x), 0)); p.SetPos0(pcbnew.VECTOR2I(MM(x), 0)); p.SetNumber(num)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.F_Mask); ls.AddLayer(pcbnew.F_Paste); p.SetLayerSet(ls)
    fp.Add(p)
for layer, h, w in ((pcbnew.F_Fab, 6.0, 0.1), (pcbnew.F_CrtYd, 6.5, 0.05), (pcbnew.F_SilkS, 6.25, 0.12)):
    pts = [(-h, -h), (h, -h), (h, h), (-h, h)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if layer == pcbnew.F_SilkS and abs(a[0]) == abs(b[0]) == h:
            continue                     # silk only along the pad-free sides
        s = pcbnew.FP_SHAPE(fp, pcbnew.SHAPE_T_SEGMENT); s.SetStart(pcbnew.VECTOR2I(MM(a[0]), MM(a[1])))
        s.SetEnd(pcbnew.VECTOR2I(MM(b[0]), MM(b[1]))); s.SetLayer(layer); s.SetWidth(MM(w)); fp.Add(s)
pcbnew.FootprintSave(LIB, fp)
print("ok MSS1278")

# Murata MGJ6 SIP (MGJ6Dxxxxxx SC): data sheet KDC_MGJ6C-SCDC.I01 page 16 (Danny's upload 2026-11-23).
# 8 pins 0.63 sq in two 2 x 2 groups, 2.54 grid, 35.56 between outer columns; recommended holes 1.20.
# Top view, label (transformer) face toward +y. Back row (4 3 2 1) is 6.6 from the back face; front row (5 6 7 8)
# 2.54 nearer the label face, which is 10.9 from the back face. Body 38.89 long: pin 1 is 1.66 from its end.
# Pins: 1 Dis/Sync, 2 +Vin, 3 15Vout, 4 5VB RTN, 5 5VA RTN/5VB, 6 15V RTN/5VA, 7 -Vin, 8 -Vin.
# Read from the third-angle front and bottom views; the recommended-layout sketch (input group left, label face up)
# is the same pattern turned 180 deg, which checks the handedness.
fp = new_fp("Murata_MGJ6_SIP8", "Murata MGJ6 SIP DC-DC, 8 pins in two 2x2 groups (KDC_MGJ6C page 16); 38.89 x 10.9 x 28.12 mm")
for num, x, y in (("1", 0.0, 0.0), ("2", -2.54, 0.0), ("3", -33.02, 0.0), ("4", -35.56, 0.0),
                  ("8", 0.0, 2.54), ("7", -2.54, 2.54), ("6", -33.02, 2.54), ("5", -35.56, 2.54)):
    p = tht_pad(fp, num, x, y, 1.9, 1.2, shape=pcbnew.PAD_SHAPE_RECT if num == "1" else pcbnew.PAD_SHAPE_CIRCLE)
x0, x1, y0, y1 = -35.56 - 1.67, 1.66, -6.6, 2.54 + 1.76
def _rect(layer, m, w):
    s = pcbnew.FP_SHAPE(fp, pcbnew.SHAPE_T_RECT); s.SetStart(pcbnew.VECTOR2I(MM(x0 - m), MM(y0 - m)))
    s.SetEnd(pcbnew.VECTOR2I(MM(x1 + m), MM(y1 + m))); s.SetLayer(layer); s.SetWidth(MM(w)); fp.Add(s)
_rect(pcbnew.F_Fab, 0.0, 0.1); _rect(pcbnew.F_SilkS, 0.15, 0.12); _rect(pcbnew.F_CrtYd, 0.5, 0.05)
s = pcbnew.FP_SHAPE(fp, pcbnew.SHAPE_T_CIRCLE); s.SetCenter(pcbnew.VECTOR2I(MM(1.3), MM(-1.6)))
s.SetEnd(pcbnew.VECTOR2I(MM(1.5), MM(-1.6))); s.SetLayer(pcbnew.F_SilkS); s.SetWidth(MM(0.15)); fp.Add(s)   # pin-1 dot
fp.Reference().SetPosition(pcbnew.VECTOR2I(MM(-17.8), MM(-2.5))); fp.Value().SetPosition(pcbnew.VECTOR2I(MM(-17.8), MM(0.5)))
pcbnew.FootprintSave(LIB, fp)
