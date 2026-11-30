"""Spark Gap Module, build 1: BARRIER PLATE (CadQuery + matplotlib drawing). Claude, 2026-11-26.

    python3 barrier.py  ->  out/barrier_plate.step / .stl / .dxf, barrier_plate_sheet.png / .pdf

Brass disc 46 x 1.5 between the motor housing collar (below) and the glass tube's lower gasket (above):
  - gas wall: no hole inside the gasket (the magnetic coupling works through it; both gas ports are in the top
    plate, Danny 2026-11-25 "Top")
  - 6 x 3.4 clamp-bolt holes on the 38 mm circle at 30 + 60k deg (frame.GLASS_CLAMP_ANGLES)
  - M5 OUT lug tab on +X (0 deg), under the top plate's M5 IN lug, so both arc cables leave on the same side
  - braid pad on the top face under the guide sleeve's braid slot (-X): the cone's 2 mm copper braid is soldered here
All numbers from frame.py. Status: Recommended (Claude's design); nothing measured.
"""
import os, sys, math
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Circle, Rectangle
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))       # frame.py sits one folder up
OUT = os.path.join(HERE, "out")
import frame as F

R = F.PLATE_OD / 2                       # 23.0
T = F.BARRIER_T                          # 1.5
W = F.BARRIER_TAB_W                      # 14.0
RL = F.LUG_OUT_R                         # 35.0
RE = F.BARRIER_TAB_END_R                 # 7.0
HOLE_M3, HOLE_M5 = F.BOLT_HOLE_D, F.LUG_HOLE_D
GASKET_OD, GASKET_ID = F.GASKET_OD, F.GASKET_ID                 # 26.0 / 22.0 (gaskets drawn 2026-11-26)
BX0, BX1, BY0, BY1 = F.BRAID_PAD

def outline_2d():
    """Disc plus the +X tab with a full radius round the lug hole (plan, mm)."""
    x_join = math.sqrt(R * R - (W / 2) ** 2)
    disc = cq.Workplane("XY").circle(R)
    tab = cq.Workplane("XY").center((x_join + RL) / 2, 0).rect(RL - x_join, W)
    end = cq.Workplane("XY").center(RL, 0).circle(RE)
    return disc.extrude(T).union(tab.extrude(T)).union(end.extrude(T))

def solid():
    s = outline_2d()
    for a in F.GLASS_CLAMP_ANGLES:
        x, y = F.GLASS_CLAMP_R * math.cos(math.radians(a)), F.GLASS_CLAMP_R * math.sin(math.radians(a))
        s = s.cut(cq.Workplane("XY").center(x, y).circle(HOLE_M3 / 2).extrude(T))
    s = s.cut(cq.Workplane("XY").center(RL, 0).circle(HOLE_M5 / 2).extrude(T))
    return s

def export():
    s = solid()
    cq.exporters.export(s, os.path.join(OUT, "barrier_plate.step"))
    cq.exporters.export(s, os.path.join(OUT, "barrier_plate.stl"))
    cq.exporters.export(s.section(T / 2), os.path.join(OUT, "barrier_plate.dxf"))
    bb = s.val().BoundingBox()
    return s, (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zlen), s.val().Volume()

def hdim(ax, x0, x1, y, text, off=0.9, fs=8):
    ax.annotate("", xy=(x0, y), xytext=(x1, y), arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text((x0 + x1) / 2, y + off, text, ha="center", fontsize=fs)

def vdim(ax, x, y0, y1, text, off=0.9, fs=8):
    ax.annotate("", xy=(x, y0), xytext=(x, y1), arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text(x + off, (y0 + y1) / 2, text, va="center", fontsize=fs, rotation=90)

def sheet(mass_g, bbox):
    BR = "#e3c565"
    fig = plt.figure(figsize=(16.5, 11.7))                  # A3 landscape
    ax = fig.add_axes([0.03, 0.17, 0.60, 0.76]); ax.set_aspect("equal"); ax.axis("off")
    # plan outline
    x_join = math.sqrt(R * R - (W / 2) ** 2)
    a0 = math.degrees(math.asin((W / 2) / R))
    th = [math.radians(a0 + i * (360 - 2 * a0) / 300) for i in range(301)]
    pts = [(R * math.cos(t), R * math.sin(t)) for t in th]
    pts += [(x_join, -W / 2), (RL, -W / 2)]
    pts += [(RL + RE * math.cos(math.radians(a)), RE * math.sin(math.radians(a))) for a in range(-90, 91, 3)]
    pts += [(RL, W / 2), (x_join, W / 2)]
    ax.add_patch(MPoly(pts, closed=True, fc=BR, ec="#222", lw=1.0))
    for a in F.GLASS_CLAMP_ANGLES:
        x, y = F.GLASS_CLAMP_R * math.cos(math.radians(a)), F.GLASS_CLAMP_R * math.sin(math.radians(a))
        ax.add_patch(Circle((x, y), HOLE_M3 / 2, fc="white", ec="#222", lw=0.8))
    ax.add_patch(Circle((RL, 0), HOLE_M5 / 2, fc="white", ec="#222", lw=0.8))
    # reference circles: gasket seat (sealing face), PTFE washer / hub, bolt circle
    for d, ls, lab, ang in ((GASKET_OD, "--", f"gasket seat Ø{GASKET_OD:.1f} / Ø{GASKET_ID:.1f}: sealing face, Ra ≤ 1.6, no marks", 118),
                            (GASKET_ID, "--", None, 0), (F.INNER_HUB_D, ":", "PTFE washer Ø16 under the inner hub", 62),
                            (2 * F.GLASS_CLAMP_R, "-.", None, 0)):
        ax.add_patch(Circle((0, 0), d / 2, fc="none", ec="#555", lw=0.6, ls=ls))
        if lab:
            t = math.radians(ang)
            ax.annotate(lab, xy=(d / 2 * math.cos(t), d / 2 * math.sin(t)), xytext=(-46, 30 if ang > 90 else 21),
                        fontsize=7.5, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.add_patch(Rectangle((BX0, BY0), BX1 - BX0, BY1 - BY0, fc="#b87333", ec="#222", lw=0.6, hatch="////"))
    ax.annotate("braid pad (top face): x −10.0…−8.5, y ±1.2\ntin, then solder the cone's 2 mm braid flat;\nfillet ≤ 0.3 high, nothing inside r 8.4 (hub)",
                xy=(BX0, 0), xytext=(-48, -19), fontsize=7.5, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.axhline(0, color="#999", lw=0.5, ls="-."); ax.axvline(0, color="#999", lw=0.5, ls="-.")
    # dimensions
    hdim(ax, -R, R, -R - 4.5, f"Ø{F.PLATE_OD:.1f} ±0.1")
    hdim(ax, 0, RL, -R - 9.5, f"{RL:.1f} ±0.1 to the M5 hole")
    hdim(ax, 0, RL + RE, -R - 14.5, f"{RL + RE:.1f} overall from the axis")
    vdim(ax, RL + RE + 3.0, -W / 2, W / 2, f"tab {W:.1f}")
    ax.text(RL, RE + 1.2, f"Ø{HOLE_M5:.1f}  M5 OUT lug (BUSBAR)\nR{RE:.1f} full round", ha="center", fontsize=8)
    a = 30
    ax.annotate(f"6 × Ø{HOLE_M3:.1f} on Ø{2 * F.GLASS_CLAMP_R:.1f} PCD ±0.1\nat 30°, 90°, … 330° (60° apart)",
                xy=(F.GLASS_CLAMP_R * math.cos(math.radians(a)), F.GLASS_CLAMP_R * math.sin(math.radians(a))),
                xytext=(12, 30), fontsize=8, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.text(-3, 26.5, "+X (0°) = base-board tab side; cut A–A on the X axis", fontsize=7, color="#555")
    for xa, dx in ((-R - 7, 0), (RL + RE + 7, 0)):
        ax.annotate("", xy=(xa, 3.0), xytext=(xa, 0), arrowprops=dict(arrowstyle="-|>", lw=1.0))   # looking +Y: +X to the right in A-A
        ax.text(xa, -3.2, "A", fontsize=11, weight="bold", ha="center")
    ax.set_xlim(-52, 52); ax.set_ylim(-42, 36)
    ax.set_title("BARRIER PLATE: plan, top face (the gas side) up", fontsize=10)
    # section A-A (along X, thickness exaggerated x4)
    bx = fig.add_axes([0.03, 0.04, 0.60, 0.12]); bx.axis("off")
    k = 4.0
    segs = [(-R, -HOLE_M3 / 2 * 0), (R, 0)]
    bx.add_patch(Rectangle((-R, 0), R + RL - HOLE_M5 / 2, T * k, fc=BR, ec="#222", lw=0.8))
    bx.add_patch(Rectangle((RL + HOLE_M5 / 2, 0), RE - HOLE_M5 / 2, T * k, fc=BR, ec="#222", lw=0.8))
    bx.add_patch(Rectangle((BX0, T * k), BX1 - BX0, 0.3 * k, fc="#b87333", ec="#222", lw=0.4))
    bx.text(-R, T * k + 2.0, "section A–A along X (thickness drawn ×4)", fontsize=8)
    vdim(bx, RL + RE + 2.5, 0, T * k, f"{T:.2f} ±0.05", off=0.8)
    bx.text(-16, -3.2, "flat within 0.10 over Ø46 (sets the 0.5 mm magnet air gap below and the gasket seal above)", fontsize=8)
    bx.set_xlim(-52, 52); bx.set_ylim(-5, 9); bx.set_aspect("equal")
    # notes
    nx = fig.add_axes([0.65, 0.04, 0.33, 0.89]); nx.axis("off")
    notes = [
        "SPARK GAP MODULE  build 1   BARRIER PLATE   1 off (+1 spare)",
        "Material: brass CZ108 (CuZn37) sheet 1.5 mm, or CZ121; non-magnetic.",
        "Process: laser, waterjet or CNC from the DXF; deburr all edges.",
        f"Mass about {mass_g:.0f} g (brass 8.5 g/cm³).",
        "",
        "Tolerances unless shown: ±0.1 mm; holes +0.1/0.",
        "Top face inside Ø26: sealing face for the lower gasket, Ra ≤ 1.6,",
        "  no scratches across it, no stamping or engraving there.",
        "Bottom face: rests on the printed housing collar; the outer magnet",
        "  spins 0.5 mm below. Nothing may stand proud of it (no burrs, no",
        "  solder, no part marks).",
        "No hole inside the gasket: this plate is the gas wall. Both gas",
        "  ports are in the top plate (Danny 2026-11-25, \"Top\").",
        "",
        "Electrical: this plate is the cone-side terminal (M5 OUT = BUSBAR).",
        "  Arc current: cone → 2 mm braid → braid pad → plate → M5 OUT lug.",
        "  The six clamp bolts touch it and sit at the same potential (the",
        "  trigger board keeps 5.5 mm of copper clearance round them).",
        "  M5 OUT is on +X, under the top plate's M5 IN lug, so both arc",
        "  cables leave on the same side and the current loop stays small.",
        "  Tighten the lug nut holding the tab: it overhangs the housing.",
        "",
        "Braid pad: tin the pad, then solder the braid flat (Sn96.5Ag3Cu0.5,",
        "  or Sn63Pb37); keep the fillet within the pad, ≤ 0.3 mm high and",
        "  outside r 8.4, where the inner hub turns. Clean off the flux:",
        "  it is inside the gas.",
        "",
        "Assembly order (bottom up): housing collar (6 × M3 heat-set inserts)",
        "  → barrier plate (tab on +X) → PTFE washer Ø16 → inner hub →",
        "  guide sleeve (braid slot on −X, over the pad) → lower gasket →",
        "  glass → upper gasket → top plate; 6 × M3 bolts through all.",
        "",
        "Files: barrier_plate.dxf (profile), .step, .stl; from cad/barrier.py",
        "  (all numbers from frame.py). Status: Recommended (Claude's design,",
        "  2026-11-26); nothing measured.",
    ]
    for i, line in enumerate(notes):
        nx.text(0, 1 - i * 0.027, line, fontsize=8.6, family="DejaVu Sans", weight="bold" if i == 0 else "normal", va="top")
    fig.savefig(os.path.join(HERE, "barrier_plate_sheet.png"), dpi=110)
    fig.savefig(os.path.join(HERE, "barrier_plate_sheet.pdf"))

if __name__ == "__main__":
    s, bb, vol = export()
    mass = vol / 1000 * 8.5
    print("bbox x %.2f..%.2f y %.2f..%.2f t %.2f  volume %.0f mm3  mass %.1f g" % (*bb, vol, mass))
    sheet(mass, bb)
