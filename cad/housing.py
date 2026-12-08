"""Spark Gap Module, build 1: MOTOR HOUSING (printed). CadQuery solid, clearance checks, dimensioned sheet. Claude, 2026-11-26.

    python3 housing.py  ->  out/motor_housing.step / .stl, motor_housing_sheet.png / .pdf

The cylinder round the 28BYJ-48, from the base PCB top (z 0) to the barrier underside (z 34):
  - wall OD 58 / ID 54; flange OD 72 x 4 with a 45 deg skirt up to the wall at z 11
  - four fixing bosses on the 65 mm circle (45/135/225/315 deg): M3 heat-set inserts from below, so the housing and
    the whole sealed gap stack lift off the base PCB as one unit when the 4 screws come out from under the base
  - 7 mm top collar, bore 20 (the outer hub is 16): six M3 heat-set inserts on the 38 mm circle, BLIND (floor at z 28),
    so a clamp bolt can never reach the stepper's ear screws under the 210 and 330 deg holes
  - doors at +Y / -Y (full height), windows at 0 / 180 deg (45 deg V bottoms)
  - a 0 deg alignment groove on the collar: the barrier's M5 OUT tab sits over it
All numbers from frame.py. Status: Recommended (Claude's design); nothing measured.
"""
import os, sys, math
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
OUT = os.path.join(HERE, "out")
import frame as F
from OCP.BRepTools import BRepTools_WireExplorer
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.TopAbs import TopAbs_REVERSED

RO, RI = F.CYL_OD / 2, F.CYL_ID / 2            # 29, 27
RF, TF = F.CYL_FLANGE_OD / 2, F.CYL_FLANGE_T   # 36, 4
H = F.CYL_H                                     # 34
ZC = H - F.COLLAR_T                             # 27, collar underside
W = F.HOUSING_OPEN_W
HW = W / 2
ZV = F.HOUSING_WINDOW_Z0                        # 12
ZVS = ZV + HW                                   # 20.5: V meets the straight sides (45 deg)
RB = F.COLLAR_BORE_D / 2                        # 10
DI = F.HOUSING_INSERT_HOLE_D

def rev(pts):
    """Solid of revolution about Z from an (r, z) polygon."""
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0))

def radial_cutter(profile, angle):
    """Prism through the wall: profile in (tangent, z), extruded radially r 15..45, turned to `angle`."""
    w = cq.Workplane("YZ").polyline(profile).close().extrude(30).translate((15, 0, 0))
    return w.rotate((0, 0, 0), (0, 0, 1), angle)

def solid():
    # wall, flange and its 45 deg skirt, collar: one profile of revolution
    body = rev([(RI, 0), (RF, 0), (RF, TF), (RO, F.HOUSING_SKIRT_Z), (RO, H), (RB, H), (RB, ZC), (RI, ZC)])
    for a in F.CYL_FIX_ANGLES:                                                                     # fixing bosses
        b = (cq.Workplane("XY").center((RI + 0.5 + RF) / 2, 0).rect(RF - RI - 0.5, F.HOUSING_BOSS_W).extrude(15.0)
             .intersect(cq.Workplane("XZ").polyline([(RI, 0), (RF + 1, 0), (RF + 1, 44 - RF - 1), (RI, 44 - RI)]).close()
                        .extrude(F.HOUSING_BOSS_W, both=True))
             .intersect(cq.Workplane("XY").circle(RF - 0.05).extrude(16)))
        body = body.union(b.rotate((0, 0, 0), (0, 0, 1), a + 0.0), tol=1e-4)
    for a in F.HOUSING_DOOR_ANGLES:                                                                # doors
        body = body.cut(radial_cutter([(-HW, -1), (HW, -1), (HW, ZC), (-HW, ZC)], a))
    for a in F.HOUSING_WINDOW_ANGLES:                                                              # windows, V bottom
        body = body.cut(radial_cutter([(0, ZV), (HW, ZVS), (HW, ZC), (-HW, ZC), (-HW, ZVS)], a))
    for a in F.CYL_FIX_ANGLES:                                                                     # fixing inserts, from below
        x, y = F.CYL_FIX_R * math.cos(math.radians(a)), F.CYL_FIX_R * math.sin(math.radians(a))
        body = body.cut(cq.Workplane("XY").center(x, y).circle(DI / 2).extrude(F.HOUSING_FIX_HOLE_L))
    for a in F.GLASS_CLAMP_ANGLES:                                                                 # clamp inserts, blind from the top
        x, y = F.GLASS_CLAMP_R * math.cos(math.radians(a)), F.GLASS_CLAMP_R * math.sin(math.radians(a))
        body = body.cut(cq.Workplane("XY").workplane(offset=H - F.HOUSING_CLAMP_HOLE_L).center(x, y)
                        .circle(DI / 2).extrude(F.HOUSING_CLAMP_HOLE_L + 1))
    body = body.cut(cq.Workplane("XY").workplane(offset=ZC).center(RO, 0).rect(1.2, 1.0).extrude(F.COLLAR_T + 1))  # 0 deg mark
    return body

# ---------------- neighbours, for the clearance check (envelopes from frame.py) ----------------
def neighbours():
    cyl = lambda d, z0, h, x=0.0, y=0.0: cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(h)
    box = lambda x0, x1, y0, y1, z0, z1: cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0).translate(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    yc = -F.MOT_SHAFT_OFFSET
    n = {
        "28BYJ-48 body": cyl(F.MOT_BODY_D, 1.0, F.MOT_BODY_H, 0, yc),
        "ears (to r 3.5 round the holes)": box(-F.MOT_EAR_PITCH / 2 - 3.5, F.MOT_EAR_PITCH / 2 + 3.5, yc - 3.5, yc + 3.5, 19.2, 20.0),
        "cable housing (reach 26.1, CONFIRM)": box(-7.5, 7.5, -F.MOT_HOUSING_REACH, yc - 6.0, 1.0, 20.0),
        "standoffs 5.5 AF": cyl(6.35, 0, F.STANDOFF_L, F.STANDOFF_XY[0][0], yc).union(cyl(6.35, 0, F.STANDOFF_L, F.STANDOFF_XY[1][0], yc)),
        "ear screw heads": cyl(5.5, 20.0, 3.0, F.STANDOFF_XY[0][0], yc).union(cyl(5.5, 20.0, 3.0, F.STANDOFF_XY[1][0], yc)),
        "outer hub (spins)": cyl(F.OUTER_HUB_D, F.Z_MOTOR_FACE + 2.5, F.Z_OUTER_MAG_TOP - F.Z_MOTOR_FACE - 2.5),
        "J3 motor XH-5 with plug": box(-7.45, 7.45, 21.8 - 2.9, 21.8 + 2.9, 0, 9.5),
        "M5 OUT washer and nut": cyl(10.0, F.Z_BARRIER_BOT - 5.0, 5.0, F.LUG_OUT_R, 0),
    }
    return n

# ---------------- drawing helpers ----------------
def wire_pts(wire, proj):
    pts = []
    ex = BRepTools_WireExplorer(wire.wrapped)
    while ex.More():
        e = ex.Current(); c = BRepAdaptor_Curve(e)
        t0, t1 = c.FirstParameter(), c.LastParameter()
        if e.Orientation() == TopAbs_REVERSED:
            t0, t1 = t1, t0
        n = 1 if c.GetType() == 0 else 90
        for k in range(n + 1):
            p = c.Value(t0 + (t1 - t0) * k / n); pts.append(proj(p))
        ex.Next()
    return pts

def cut_faces(shape, normal, at, keep):
    """Faces of `shape` cut by a 0.02 slab normal to `normal` ('Y' or 'Z') at `at`; keep(face) picks one side."""
    if normal == "Y":
        slab = cq.Workplane("XY").box(200, 0.02, 200).translate((0, at, 50))
    else:
        slab = cq.Workplane("XY").box(200, 200, 0.02).translate((0, 0, at))
    cut = shape.intersect(slab)
    return [f for f in cut.faces("|" + normal).vals() if keep(f)]

def draw_faces(ax, faces, proj, fc, ec="#222", lw=0.7, hatch=None):
    for f in faces:
        ax.add_patch(MPoly(wire_pts(f.outerWire(), proj), closed=True, fc=fc, ec=ec, lw=lw, hatch=hatch))
        for iw in f.innerWires():
            ax.add_patch(MPoly(wire_pts(iw, proj), closed=True, fc="white", ec=ec, lw=lw))

def hdim(ax, x0, x1, y, text, off=0.8, fs=7.5):
    ax.annotate("", xy=(x0, y), xytext=(x1, y), arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text((x0 + x1) / 2, y + off, text, ha="center", fontsize=fs)

def vdim(ax, x, y0, y1, text, off=0.8, fs=7.5, left=False):
    ax.annotate("", xy=(x, y0), xytext=(x, y1), arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text(x - off if left else x + off, (y0 + y1) / 2, text, va="center", ha="right" if left else "left", fontsize=fs, rotation=90)

def section_view(ax, s, angle, title):
    """Section through the axis at plan angle `angle` (the right-hand side of the view points to `angle`)."""
    r = s.rotate((0, 0, 0), (0, 0, 1), -angle + 0)    # bring `angle` to +X, cut on y = 0, view from -Y
    fs = cut_faces(r, "Y", 0.0, lambda f: f.Center().y > 0)
    draw_faces(ax, fs, lambda p: (p.X(), p.Z()), "#9ccc65", hatch="///")
    ax.axvline(0, color="#999", lw=0.5, ls="-.")
    ax.set_title(title, fontsize=9); ax.set_aspect("equal"); ax.axis("off")

def sheet(s, vol, checks):
    PL = "#c5e1a5"
    fig = plt.figure(figsize=(16.5, 11.7))
    # A-A: through the windows (0 / 180)
    a1 = fig.add_axes([0.02, 0.53, 0.33, 0.40])
    section_view(a1, s, 0, "A–A  through the windows (0° right, 180° left)")
    hdim(a1, -RO, RO, H + 3.5, f"Ø{F.CYL_OD:.0f} wall (ID {F.CYL_ID:.0f})")
    hdim(a1, -RF, RF, -4.0, f"flange Ø{F.CYL_FLANGE_OD:.0f}", off=-2.6)
    vdim(a1, RF + 3.0, 0, H, f"{H:.1f} PCB top → barrier underside")
    vdim(a1, -RF - 2.0, 0, TF, f"{TF:.0f}", left=True)
    vdim(a1, -RF - 6.0, 0, F.HOUSING_SKIRT_Z, f"skirt to z {F.HOUSING_SKIRT_Z:.0f} (45°)", left=True)
    vdim(a1, RO + 1.5, ZC, H, f"collar {F.COLLAR_T:.0f}", off=0.6)
    a1.annotate(f"window: V apex z {ZV:.0f}, 45° to z {ZVS:.1f},\nstraight to the collar (z {ZC:.0f}); {W:.0f} wide",
                xy=(RI + 1, ZV), xytext=(-21, 6), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
    hdim(a1, -RB, RB, ZC - 3.5, f"bore Ø{F.COLLAR_BORE_D:.0f}", off=-2.4)
    a1.set_xlim(-50, 50); a1.set_ylim(-9, 42)
    # B-B: through the doors (90 / 270) and two collar inserts
    a2 = fig.add_axes([0.35, 0.53, 0.33, 0.40])
    section_view(a2, s, 90, "B–B  through the doors (+Y right, −Y left)")
    vdim(a2, RF + 3.0, 0, ZC, f"door: z 0 → {ZC:.0f}, {W:.0f} wide", off=0.8)
    vdim(a2, -RO - 2.0, H - F.HOUSING_CLAMP_HOLE_L, H, f"{F.HOUSING_CLAMP_HOLE_L:.1f} blind", left=True)
    a2.text(0, 3, "the doors remove the wall\nin this plane (z 0 → 27)", ha="center", fontsize=7, color="#555")
    a2.annotate(f"Ø{DI:.1f} for M3 × 5.7 heat-set insert,\nflush to 0.1 below the top, never proud;\n"
                f"floor at z {H - F.HOUSING_CLAMP_HOLE_L:.0f}: a clamp bolt's tip stops 0.5 above it",
                xy=(F.GLASS_CLAMP_R, H - 2), xytext=(-30, 14), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
    hdim(a2, -F.GLASS_CLAMP_R, F.GLASS_CLAMP_R, H + 3.5, f"insert circle Ø{2 * F.GLASS_CLAMP_R:.0f}")
    a2.set_xlim(-50, 50); a2.set_ylim(-9, 42)
    # C-C: through a fixing boss (45 deg)
    a3 = fig.add_axes([0.68, 0.53, 0.30, 0.40])
    section_view(a3, s, 45, "C–C  through the 45° fixing boss")
    vdim(a3, RF + 2.5, 0, F.HOUSING_FIX_HOLE_L, f"{F.HOUSING_FIX_HOLE_L:.1f} blind", off=0.6)
    a3.annotate(f"Ø{DI:.1f} for M3 × 5.7 insert, from below,\non the Ø{2 * F.CYL_FIX_R:.0f} circle; boss {F.HOUSING_BOSS_W:.0f} wide,\n45° top (prints collar-down)",
                xy=(F.CYL_FIX_R, 3), xytext=(-24, 15), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
    a3.set_xlim(-45, 48); a3.set_ylim(-9, 42)
    # plan at z 33 (collar) and z 2 (flange)
    for k, (zc, title) in enumerate(((33.0, "plan, cut at z 33 (collar), from above"), (2.0, "plan, cut at z 2 (flange), from above"))):
        ax = fig.add_axes([0.02 + k * 0.30, 0.04, 0.29, 0.45])
        fs = cut_faces(s, "Z", zc, lambda f: f.Center().z > zc)
        draw_faces(ax, fs, lambda p: (p.X(), p.Y()), PL)
        ax.axhline(0, color="#999", lw=0.5, ls="-."); ax.axvline(0, color="#999", lw=0.5, ls="-.")
        ax.set_aspect("equal"); ax.axis("off"); ax.set_title(title, fontsize=9)
        ax.set_xlim(-44, 44); ax.set_ylim(-44, 44)
        if zc > 30:
            ax.annotate("0° groove: barrier tab (M5 OUT) goes over it", xy=(RO, 0), xytext=(4, 38), fontsize=7,
                        arrowprops=dict(arrowstyle="-", lw=0.5))
            ax.annotate(f"6 × Ø{DI:.1f} on Ø{2 * F.GLASS_CLAMP_R:.0f}, at 30° + 60°k", xy=(F.GLASS_CLAMP_R * math.cos(math.radians(150)), F.GLASS_CLAMP_R * math.sin(math.radians(150))),
                        xytext=(-42, 36), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
            ax.text(0, -40, "+X = 0° (base-board tab side), +Y = 90°", ha="center", fontsize=7, color="#555")
        else:
            ax.annotate(f"4 × Ø{DI:.1f} on Ø{2 * F.CYL_FIX_R:.0f}, at 45° + 90°k", xy=(F.CYL_FIX_R * math.cos(math.radians(45)), F.CYL_FIX_R * math.sin(math.radians(45))),
                        xytext=(14, 39), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
            hdim(ax, -HW, HW, 33.0, f"{W:.0f}")
            ax.annotate("door +Y: LEDs D3/D4\nand J3 (motor plug)", xy=(0, RO), xytext=(-41, 37), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
            ax.annotate("door −Y: stepper cable\nhousing and its lead", xy=(0, -RO), xytext=(-41, -41), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
    # notes
    nx = fig.add_axes([0.62, 0.03, 0.37, 0.47]); nx.axis("off")
    mass = vol / 1000 * 1.07
    notes = [
        "SPARK GAP MODULE  build 1   MOTOR HOUSING (printed)   1 off",
        "Material: ASA (PCBWay, FDM; not PLA: the stepper warms it and the",
        "  inserts carry the clamp load). 0.2 mm layers, walls solid",
        f"  (5 perimeters), 40 % gyroid elsewhere. Volume {vol / 1000:.1f} cm³ (≈ {mass:.0f} g ASA).",
        "Print collar face DOWN on the bed: the barrier seat comes out",
        "  flat, and every overhang is 45° (skirt, boss tops, window V).",
        "",
        "Inserts: 10 × M3 × 5.7 heat-set (4.6 knurl), Ø4.0 holes.",
        "  Collar: 6 on Ø38, blind, flush to 0.1 below the top, never",
        "  proud (a proud insert tilts the barrier and eats the 0.5 mm",
        "  magnet air gap). Bosses: 4 on Ø65, from below.",
        "",
        "Fixing: 4 × M3 from under the printed base, through the base",
        "  PCB (H1–H4) into the boss inserts. Taking those 4 out lifts",
        "  the housing and the whole sealed gap stack off as one unit;",
        "  the gas seal is not disturbed.",
        "Barrier: its 6 clamp bolts end in the collar inserts; tip at",
        "  least 0.5 mm short of the hole floor (z 28). Tab over the",
        "  0° groove.",
        "Outer hub grub screw (M2, z 25.5): step the shaft round until",
        "  it faces a window or door; 0.9 mm hex key.",
        "Motor lead: out through the −Y door, to J3 at +Y inside or",
        "  outside the wall; shorten and re-crimp an XH-5 if wanted.",
        "",
        "Clearances on the drawing (envelopes from frame.py):",
    ] + [f"  {k}: {v:.2f} mm" for k, v in checks.items()] + [
        "",
        "Files: motor_housing.step / .stl from cad/housing.py (numbers",
        "  from frame.py). Status: Recommended (Claude, 2026-11-26);",
        "  nothing measured.",
    ]
    for i, line in enumerate(notes):
        nx.text(0, 1 - i * 0.026, line, fontsize=8.2, weight="bold" if i == 0 else "normal", va="top")
    fig.savefig(os.path.join(HERE, "motor_housing_sheet.png"), dpi=110)
    fig.savefig(os.path.join(HERE, "motor_housing_sheet.pdf"))

if __name__ == "__main__":
    s = solid()
    cq.exporters.export(s, os.path.join(OUT, "motor_housing.step"))
    cq.exporters.export(s, os.path.join(OUT, "motor_housing.stl"), tolerance=0.02, angularTolerance=0.1)
    v = s.val()
    print("valid", v.isValid(), "solids", len(s.solids().vals()), "volume %.0f mm3" % v.Volume())
    bb = v.BoundingBox(); print("bbox x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
    checks = {}
    for name, n in neighbours().items():
        d = v.distance(n.val())
        checks[name] = d
        print("%-38s %.2f mm" % (name, d))
    sheet(s, v.Volume(), checks)
