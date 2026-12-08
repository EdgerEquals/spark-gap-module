"""Write SparkGap.pretty/IF-D91B.kicad_mod from Industrial Fiber Optics' IF-D91B data sheet, Figure 4 (case outline),
read 2026-12-08 from the copy Danny sent (ifd91b-1809.pdf). Controlling dimension: inch.

Frame: top view, origin at the centre of the lead row, fibre nut toward -y. Pin 1 (anode) at +x: the drawing's
bottom view has pin 1 on the left with the nut at the top, and a top view mirrors left and right.
  G = 2.54 BSC   lead pitch (pins 1 and 2)
  N = 2.54 BSC   locating feet row to lead row (feet nearer the nut)
  W = 5.08 BSC   locating feet apart (datums Y, Z); D = 1.52-1.63 dia, U = 0.83-1.06 long
  J = 7.62 BSC   feet row to the tab's mounting hole; Q = 3.05-3.30 dia
  X = 10.10-10.68 feet row to the back of the tab;  V = 7.49-7.75 tab width;  B = 8.64-9.14 body width
  A = 23.24-25.27 nut tip to back of tab;  R = 10.48-10.99 nut length;  S = 6.98 BSC seating plane to fibre axis
  C = 9.91-10.41 height;  E = 4.19-4.70 tab height;  F, H = 0.43-0.58 square leads;  K = 9.0 min lead length
Body front face (where the nut starts): feet row - (A - X - R) = 3.13 mm nominal (1.57 to 4.69 over tolerances).
The body-to-tab step (y +2.3) is scaled from the drawing, not dimensioned.
"""
import uuid
def t(): return str(uuid.uuid4())
FEET_Y, HOLE_Y = -2.54, 5.08
TAB_BACK = FEET_Y + 10.68                 # max X
FRONT = FEET_Y - (24.255 - 10.39 - 10.735) # nominal body front face, -5.67
NUT_TIP_NOM = FRONT - 10.735               # -16.41
NUT_TIP_MAX = FEET_Y - (25.27 - 10.10)     # -17.71 worst case forward
STEP = 2.3
BW, VW, NUT_D = 9.14 / 2, 7.75 / 2, 9.0 / 2
L = []
def line(a, b, layer, w):
    L.append(f'  (fp_line (start {a[0]:.3f} {a[1]:.3f}) (end {b[0]:.3f} {b[1]:.3f}) (stroke (width {w}) (type default)) (layer "{layer}") (tstamp {t()}))')
def poly(pts, layer, w):
    for a, b in zip(pts, pts[1:] + pts[:1]):
        line(a, b, layer, w)
# Fab: body + tab, and the nut beyond the front face
body = [(-BW, FRONT), (BW, FRONT), (BW, STEP), (VW, STEP), (VW, TAB_BACK), (-VW, TAB_BACK), (-VW, STEP), (-BW, STEP)]
poly(body, "F.Fab", 0.1)
poly([(-NUT_D, NUT_TIP_NOM), (NUT_D, NUT_TIP_NOM), (NUT_D, FRONT), (-NUT_D, FRONT)], "F.Fab", 0.1)
L.append(f'  (fp_text user "board edge: body front face" (at 0 {FRONT - 0.8:.3f}) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.08))) (tstamp {t()}))')
L.append(f'  (fp_text user "fibre axis 6.98 above board" (at 0 {NUT_TIP_NOM + 4:.3f}) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.08))) (tstamp {t()}))')
# Silk: the outline on the board only (front face to back of tab), offset 0.15 outside
o = 0.15
silk = [(-BW - o, FRONT + 0.3), (BW + o, FRONT + 0.3), (BW + o, STEP + o), (VW + o, STEP + o), (VW + o, TAB_BACK + o),
        (-VW - o, TAB_BACK + o), (-VW - o, STEP + o), (-BW - o, STEP + o)]
for a, b in zip(silk[1:], silk[2:] + silk[:1]):      # leave the front edge open (it sits on the board edge)
    line(a, b, "F.SilkS", 0.12)
L.append(f'  (fp_circle (center 3.3 0) (end 3.55 0) (stroke (width 0.12) (type default)) (fill solid) (layer "F.SilkS") (tstamp {t()}))')
# Courtyard: whole envelope, worst-case nut tip, +0.25
c = 0.25
poly([(-BW - c, NUT_TIP_MAX - c), (BW + c, NUT_TIP_MAX - c), (BW + c, TAB_BACK + c), (-BW - c, TAB_BACK + c)], "F.CrtYd", 0.05)
pads = [
  f'  (pad "1" thru_hole rect (at 1.27 0) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask") (tstamp {t()}))',
  f'  (pad "2" thru_hole circle (at -1.27 0) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask") (tstamp {t()}))',
  f'  (pad "" np_thru_hole circle (at 2.54 {FEET_Y}) (size 1.9 1.9) (drill 1.9) (layers "*.Cu" "*.Mask") (tstamp {t()}))',
  f'  (pad "" np_thru_hole circle (at -2.54 {FEET_Y}) (size 1.9 1.9) (drill 1.9) (layers "*.Cu" "*.Mask") (tstamp {t()}))',
  f'  (pad "" np_thru_hole circle (at 0 {HOLE_Y}) (size 2.7 2.7) (drill 2.7) (layers "*.Cu" "*.Mask") (tstamp {t()}))',
]
out = f'''(footprint "IF-D91B" (version 20221018) (generator pcbnew)
  (layer "F.Cu")
  (descr "Industrial Fiber Optics IF-D91B connector-less 1 mm POF photodiode, horizontal, fibre along -y; leads 2.54 pitch (1 anode, 2 cathode), two 1.6 mm locating feet (NPTH 1.9), M2.5 hole through the tab (NPTH 2.7). Data sheet Figure 4.")
  (tags "fibre optic photodiode POF IF-D91B")
  (attr through_hole)
  (fp_text reference "REF**" (at -6.2 0 90) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))) (tstamp {t()}))
  (fp_text value "IF-D91B" (at 0 {STEP + 1.2:.2f}) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))) (tstamp {t()}))
''' + "\n".join(L + pads) + "\n)\n"
open("SparkGap.pretty/IF-D91B.kicad_mod", "w").write(out)
print("front", round(FRONT, 2), "nut tip nom", round(NUT_TIP_NOM, 2), "max", round(NUT_TIP_MAX, 2), "tab back", round(TAB_BACK, 2))
print("on-board depth (front face to tab back):", round(TAB_BACK - FRONT, 2), "; overhang beyond front face:", round(FRONT - NUT_TIP_NOM, 2), "nom,", round(FRONT - NUT_TIP_MAX, 2), "worst")
