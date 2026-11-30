"""RevC footprints for SparkGap.pretty (trigger board). Claude, 2026-11-29.

SPACER_RING_5mm: X4, the gap-voltage contact (drawn on the front, placed flipped onto the bottom face). An exposed
copper ring under one clamp spacer (brass tube
5.0 OD x 4.1 ID, at barrier/BUSBAR potential), round that bolt's own 3.4 mm non-plated hole (the hole stays in the
bolt's footprint). Ring 4.0 ID (0.3 mm off the hole) to 5.8 OD; a 1.0 mm tab runs out to a 1.0 mm anchor at r 6.3,
outside the bolt's 5.5 mm no-copper circle, where the track joins. The footprint origin is the bolt centre; rotate it
to point the tab at the divider chain.
SMDIP-5_W9.53mm_AQV258: KiCad's SMDIP-6_W9.53mm with pad 5 removed (Panasonic AQV258HA has no pin 5).
"""
import sys, pcbnew
import make_fp_lib as M      # patches FootprintSave to keep local coordinates
MM = pcbnew.FromMM
LIB = M.LIB

fp = M.new_fp("SPACER_RING_5mm", "Gap-voltage contact: exposed B.Cu ring 4.0/5.8 mm under a 5.0 mm clamp spacer, round the bolt's own 3.4 mm hole; tab to r 6.3")
p = pcbnew.PAD(fp)
p.SetAttribute(pcbnew.PAD_ATTRIB_SMD); p.SetShape(pcbnew.PAD_SHAPE_CUSTOM); p.SetAnchorPadShape(pcbnew.PAD_SHAPE_CIRCLE)
p.SetSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0)))
p.SetPosition(pcbnew.VECTOR2I(MM(6.3), 0)); p.SetPos0(pcbnew.VECTOR2I(MM(6.3), 0)); p.SetNumber("1")
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.F_Mask); p.SetLayerSet(ls)   # drawn on the front; placed flipped
p.AddPrimitiveCircle(pcbnew.VECTOR2I(MM(-6.3), 0), MM(2.45), MM(0.9), False)          # ring r 2.0 .. 2.9
p.AddPrimitiveSegment(pcbnew.VECTOR2I(MM(-6.3 + 2.7), 0), pcbnew.VECTOR2I(0, 0), MM(1.0))   # tab
p.SetCustomShapeInZoneOpt(pcbnew.CUST_PAD_SHAPE_IN_ZONE_OUTLINE)
fp.Add(p)
# courtyard: one closed outline, the spacer circle (r 3.2) and the tab (to x 7.05, +-0.75) together
import math as _m
_t0 = _m.asin(0.75 / 3.2)
_pts = [(3.2 * _m.cos(_t0 + k * (2 * _m.pi - 2 * _t0) / 48), 3.2 * _m.sin(_t0 + k * (2 * _m.pi - 2 * _t0) / 48)) for k in range(49)]
_pts += [(7.05, -0.75), (7.05, 0.75)]
s = pcbnew.FP_SHAPE(fp, pcbnew.SHAPE_T_POLY)
s.SetPolyPoints([pcbnew.VECTOR2I(MM(x), MM(y)) for x, y in _pts])
s.SetLayer(pcbnew.F_CrtYd); s.SetWidth(MM(0.05)); s.SetFilled(False); fp.Add(s)
s = pcbnew.FP_SHAPE(fp, pcbnew.SHAPE_T_CIRCLE); s.SetCenter(pcbnew.VECTOR2I(0, 0)); s.SetEnd(pcbnew.VECTOR2I(MM(2.5), 0))
s.SetLayer(pcbnew.F_Fab); s.SetWidth(MM(0.1)); fp.Add(s)          # spacer outline
fp.SetLayer(pcbnew.F_Cu)
pcbnew.FootprintSave(LIB, fp)

src = pcbnew.FootprintLoad("/usr/share/kicad/footprints/Package_DIP.pretty", "SMDIP-6_W9.53mm")
src.SetFPID(pcbnew.LIB_ID("SparkGap", "SMDIP-5_W9.53mm_AQV258"))
src.SetDescription("Panasonic AQV258HA (SMD PhotoMOS, pin 5 absent): KiCad SMDIP-6_W9.53mm with pad 5 removed")
src.Value().SetText("SMDIP-5_W9.53mm_AQV258")
for q in list(src.Pads()):
    if q.GetNumber() == "5":
        src.Remove(q)
pcbnew.FootprintSave(LIB, src)
print("saved", [f for f in pcbnew.FootprintEnumerate(LIB)])
