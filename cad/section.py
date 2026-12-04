"""Half-section (XZ plane) of the build-1 stack from the CAD parts plus simple placeholder solids.
Draws to section.png / section.svg with key dimensions. Status: Recommended layout, Derived numbers."""
import os, sys, math
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frame as F
import carrier as C

def ring(od, idd, z0, h):
    w = cq.Workplane("XY").circle(od / 2)
    if idd:
        w = w.circle(idd / 2)
    return w.extrude(h).translate((0, 0, z0))

# placeholder solids for the parts not modelled yet
glass = ring(F.TUBE_OD, F.TUBE_ID_NOM, F.Z_TUBE_BOT, F.TUBE_L)
import barrier as B
barrier = B.solid().translate((0, 0, F.Z_BARRIER_BOT))          # drawn 2026-11-26: disc + M5 OUT tab on +X
lug_out = ring(10.0, 5.3, F.Z_BARRIER_BOT - 1.0, 1.0).translate((F.LUG_OUT_R, 0, 0))
braid = (cq.Workplane('XY').box(F.BRAID_PAD[1] - F.BRAID_PAD[0], F.BRAID_PAD[3] - F.BRAID_PAD[2], 0.3)
         .translate(((F.BRAID_PAD[0] + F.BRAID_PAD[1]) / 2, 0, F.Z_BARRIER_TOP + 0.15)))
top_plate = ring(F.TOP_PLATE_OD_REVB, F.SEAT_OD, F.Z_TOP_PLATE_BOT, F.TOP_PLATE_T)   # trigger board RevD: 100 mm, 1.68 mm
import backer as BK
backer = BK.solid().translate((0, 0, F.Z_BACKER_BOT))                                    # printed backer (RevD)
# RevB trigger board, schematic: five ZS1052 coils (body 16 x 8 x 8, KiCad footprint note) on a 41.5 mm axis radius.
# Coil T3's pin end is on the section plane at 180 deg; its long axis is tangential, so the cut shows its 8 mm width.
coil = (cq.Workplane("XY").box(8.0, 16.0, 8.0).translate((-(F.TRIG_COIL_R - 1.5 + 4.0), 0, F.Z_TOP_PLATE_TOP + 4.0)))
lug_in = ring(10.0, 5.3, F.Z_TOP_PLATE_TOP, 1.0).translate((F.LUG_IN_R, 0, 0))
gasket_lo = ring(F.GASKET_OD, F.GASKET_ID, F.Z_BARRIER_TOP, F.GASKET_T)   # FKM 26/22, drawn 2026-11-26
gasket_hi = ring(F.GASKET_OD, F.GASKET_ID, F.Z_TUBE_TOP, F.GASKET_T)
spacer = ring(F.SPACER_OD, F.SPACER_ID, F.Z_BARRIER_TOP, F.SPACER_L).translate((F.GLASS_CLAMP_R, 0, 0))   # on the clamp bolt, drawn in plane
ptfe = ring(F.INNER_HUB_D, 3.4, F.Z_BARRIER_TOP, F.PTFE_WASHER_T)
mag_out = ring(F.MAG_D, 0, F.Z_OUTER_MAG_TOP - F.MAG_T, F.MAG_T)
mag_in = ring(F.MAG_D, 0, F.Z_INNER_MAG_BOT, F.MAG_T)
screw = C.diff_screw(0)
ins_m3 = ring(C.M3_INSERT_D + 0.4, 3.0, C.BRIDGE_BOT + 0.15, C.M3_INSERT_L)
ins_m2 = ring(C.INSERT_D + 0.4, 2.0, C.Z_CARRIER_BOT + 0.5, C.INSERT_L)
import base as BS
pcb = BS.board()           # base board outline (round part + tab), from base_pockets.py (RevC since 2026-11-29)
base = BS.solid()          # drawn 2026-11-26
import cover as CV
cover = CV.solid()         # tab cover, Danny 2026-11-26 "Cover"
# cylinder: wall + flange + top collar (bore 20, inserts on the 38 mm circle)
import housing as HS
cyl = HS.solid()          # drawn 2026-11-26: the y = 0 cut passes through the 0/180 deg windows
# motor (offset body) and standoffs
motor = cq.Workplane("XY").circle(F.MOT_BODY_D / 2).extrude(F.MOT_BODY_H).translate((0, -F.MOT_SHAFT_OFFSET, 1.0))
shaft = ring(F.MOT_SHAFT_D, 0, F.Z_MOTOR_FACE, F.MOT_SHAFT_ABOVE_FACE)
bolt = ring(3.0, 0, F.Z_BACKER_TOP + F.CLAMP_WASHER_T - F.CLAMP_BOLT_L, F.CLAMP_BOLT_L).translate((F.GLASS_CLAMP_R, 0, 0))   # M3 x 71 under the head, DIN 9021 washer on the backer
insert = ring(4.6, 3.0, F.CYL_H - 6.0, 5.7).translate((F.GLASS_CLAMP_R, 0, 0))
PIN_TIP_Z = C.CONE_APEX - 0.4          # recessed 0.4 mm into the apex bore, 0.55 mm above the cone's flat
pin = ring(F.TRIG_PIN_D, 0, PIN_TIP_Z, 8.0)

ITEMS = [
    ("printed base", base, "#cfd8dc"), ("tab cover (printed)", cover, "#90caf9"), ("PCB (FR-4)", pcb, "#2e7d32"), ("motor housing (printed)", cyl, "#b0bec5"), ("28BYJ-48", motor, "#9e9e9e"),
    ("shaft", shaft, "#616161"), ("outer hub", C.outer_hub(), "#ffcc80"), ("magnets (diametric)", mag_out, "#d32f2f"),
    ("", mag_in, "#d32f2f"), ("barrier 1.5 brass", barrier, "#c9a227"), ("PTFE washer", ptfe, "#eeeeee"),
    ("inner hub", C.inner_hub(), "#ffcc80"), ("differential screw 0.5/0.4", screw, "#546e7a"), ("brass inserts M3 / M2", ins_m3, "#c9a227"), ("", ins_m2, "#c9a227"), ("guide sleeve", C.guide_sleeve(), "#90caf9"),
    ("carrier", C.carrier(), "#ffe082"), ("cone (brass)", C.cone(), "#c9a227"), ("glass 25x50", glass, "#b3e5fc"),
    ("gaskets (FKM)", gasket_lo, "#455a64"), ("", gasket_hi, "#455a64"), ("clamp spacer (brass tube)", spacer, "#d4a017"), ("trigger board RevD 1.68 FR-4", top_plate, "#2e7d32"), ("printed backer", backer, "#9e9e9e"),
    ("seat (brass)", C.seat(), "#c9a227"), ("W trigger pin", pin, "#212121"), ("M3 clamp bolt", bolt, "#546e7a"),
    ("heat-set insert", insert, "#c9a227"), ("ZS1052 trigger coil (T3 of 5)", coil, "#6d4c41"),
    ("M5 IN lug (BANK+)", lug_in, "#c9a227"),
    ("M5 OUT lug (BUSBAR)", lug_out, "#b8860b"), ("braid solder on pad", braid, "#8d6e63"),
]

def section_polys(shape):
    """Intersect with a thin slab at y = 0 and return XZ outlines of the cut faces."""
    slab = cq.Workplane("XY").box(400, 0.02, 400).translate((0, 0, 50))
    cut = shape.intersect(slab)
    polys = []
    for f in cut.faces("|Y").vals():          # faces normal to Y
        if f.Center().y < 0:
            continue
        from OCP.BRepTools import BRepTools_WireExplorer
        from OCP.BRepAdaptor import BRepAdaptor_Curve
        from OCP.TopAbs import TopAbs_REVERSED
        pts = []
        ex = BRepTools_WireExplorer(f.outerWire().wrapped)
        while ex.More():
            e = ex.Current(); c = BRepAdaptor_Curve(e)
            t0, t1 = c.FirstParameter(), c.LastParameter()
            if e.Orientation() == TopAbs_REVERSED:
                t0, t1 = t1, t0
            n = 1 if c.GetType() == 0 else 24          # 0 = GeomAbs_Line
            for k in range(n + 1):
                p = c.Value(t0 + (t1 - t0) * k / n); pts.append((p.X(), p.Z()))
            ex.Next()
        polys.append(pts)
    return polys

fig, ax = plt.subplots(figsize=(10, 14))
legend = []
for label, shp, col in ITEMS:
    for pts in section_polys(shp):
        ax.add_patch(MPoly(pts, closed=True, facecolor=col, edgecolor="#222", lw=0.4, alpha=0.95))
    if label:
        legend.append(plt.Rectangle((0, 0), 1, 1, fc=col, ec="#222", lw=0.4, label=label))
ax.set_xlim(-55, 60); ax.set_ylim(-12, 102); ax.set_aspect("equal")
ax.axvline(0, color="#999", lw=0.5, ls="-.")
def dim(z, text):
    ax.annotate(text, xy=(-54.0, z), fontsize=7.5, va="center", color="#333")
    ax.plot([-30, -27], [z, z], color="#666", lw=0.5)
for z, t in [(0, "z 0  PCB top"), (F.Z_MOTOR_FACE, f"z {F.Z_MOTOR_FACE:.0f}  motor face (20 mm standoffs)"),
             (F.Z_BARRIER_BOT, f"z {F.Z_BARRIER_BOT:.1f}  barrier (2.5 mm magnet face gap)"),
             (C.Z_HUB_TOP, f"z {C.Z_HUB_TOP:.0f}  hub spline tower top"), (C.BRIDGE_BOT, f"z {C.BRIDGE_BOT:.1f}  fixed-nut bridge (M3 x 0.5)"),
             (C.Z_CARRIER_BOT, f"z {C.Z_CARRIER_BOT:.1f}  carrier bottom (M2 x 0.4)"),
             (C.SLEEVE_TOP, f"z {C.SLEEVE_TOP:.0f}  sleeve top"), (F.Z_SEAT_FACE, f"z {F.Z_SEAT_FACE:.1f}  seat face"),
             (F.Z_TOP_PLATE_TOP, f"z {F.Z_TOP_PLATE_TOP:.1f}  top plate")]:
    dim(z, t)
# HV harness, schematic (out of plane): standing 2CL2FM on each coil's HV pad, 20 kV leads to the pin top
ax.plot([-30.0, -12.0, -0.6], [F.Z_TOP_PLATE_TOP + 17.0, F.Z_TOP_PLATE_TOP + 9.0, PIN_TIP_Z + 8.0], color="#d32f2f", lw=1.6)
ax.annotate("HV leads (20 kV silicone) from the five standing HV diodes\njoin at the pin top (out of plane; potted in RTV)",
            xy=(-12.0, F.Z_TOP_PLATE_TOP + 9.0), xytext=(-52, F.Z_TOP_PLATE_TOP + 8.5), fontsize=7, color="#b71c1c",
            arrowprops=dict(arrowstyle="-", color="#b71c1c", lw=0.5))
ax.annotate(f"trigger board RevD, {F.TOP_PLATE_OD_REVB:.0f} mm, {F.TOP_PLATE_T:.2f} thick; printed backer {F.BACKER_T:.0f} on top", xy=(F.TOP_PLATE_OD_REVB / 2, F.Z_TOP_PLATE_BOT),
            xytext=(30, F.Z_TOP_PLATE_TOP + 6), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
ax.set_title("Spark Gap Module build 1: half-section on the motor axis plane (y = 0)\n"
             "Recommended layout, Derived dimensions, Claude 2026-11-10; barrier, housing, base, tab cover and gaskets drawn 2026-11-26; trigger board RevD (1.68 mm) and printed backer 2026-12-04. Items marked CONFIRM in frame.py are unmeasured.",
             fontsize=9)
ax.legend(handles=legend, loc="upper right", fontsize=7, frameon=True)
ax.set_xlabel("x (mm)"); ax.set_ylabel("z (mm)")
plt.tight_layout()
plt.savefig("section.png", dpi=160); plt.savefig("section.svg")
# whole-stack STEP for viewing
asm = cq.Assembly(name="spark_gap_build1")
for i, (label, shp, col) in enumerate(ITEMS):
    asm.add(shp, name=f"{i:02d}_{(label or 'part').replace(' ', '_')}", color=cq.Color(col))
asm.save("out/assembly_build1_stack.step")
ov = pin.intersect(C.cone()).vals()
print("pin/cone overlap:", ov[0].Volume() if ov else 0.0)
print("ok")
