"""Spark Gap Module, build 1: GASKETS at both glass-tube ends, and the CLAMP SPACERS that set their squeeze. Claude, 2026-11-26.

    python3 gaskets.py  ->  out/gasket.step / .stl / .dxf, out/clamp_spacer.step, gaskets_sheet.png / .pdf

  - two FKM rings 26 / 22 x 1.5 (punched from sheet), between barrier and glass and between glass and top plate
  - six brass tube spacers 5.0 x 0.45 on the six M3 clamp bolts, each cut to the glass tube's measured length + 2.0:
    the top plate bottoms on them, so each gasket ends at 1.0 mm (33 % squeeze) whatever the bolt torque, and the
    glass never carries more than the gasket force
  - clamp bolts: M3 socket cap, 71 mm under the head (cut from M3 x 75), with a DIN 9021 washer on the printed backer
    (file revision 1, 2026-12-04: trigger board RevD is 1.68 mm with the 10 mm backer on top, cad/backer.py; was 62 mm
    from M3 x 65 on the 3.2 mm plate)
All numbers from frame.py (and carrier.py for the guide sleeve). Status: Recommended (Claude's design); nothing measured.
"""
import os, sys, math
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "out")
import frame as F
import carrier as C
from housing import hdim, vdim

def gasket(t=F.GASKET_FREE_T):
    return cq.Workplane("XY").circle(F.GASKET_OD / 2).circle(F.GASKET_ID / 2).extrude(t)

def spacer():
    return cq.Workplane("XY").circle(F.SPACER_OD / 2).circle(F.SPACER_ID / 2).extrude(F.SPACER_L)

def checks():
    rg_i, rg_o = F.GASKET_ID / 2, F.GASKET_OD / 2
    out = {}
    out["squeeze: free 1.5 to 1.0 (%)"] = 100 * (F.GASKET_FREE_T - F.GASKET_T) / F.GASKET_FREE_T
    out["seal width on the glass end, 2.0 wall (mm)"] = F.TUBE_OD / 2 - max(rg_i, F.TUBE_ID_NOM / 2)
    out["seal width on the glass end, 1.5 wall (mm)"] = F.TUBE_OD / 2 - max(rg_i, F.TUBE_OD / 2 - 1.5)
    out["gasket ID to the guide sleeve OD, radial (mm)"] = rg_i - C.SLEEVE_OD / 2
    out["gasket ID to the gas-port hole edge, radial (mm)"] = rg_i - (F.PORT_R + 1.5)
    out["gasket OD inside the top plate's keep-out r 14.5 by (mm)"] = F.GASKET_KEEPOUT_R - rg_o
    out["spacer to the glass OD (mm)"] = F.GLASS_CLAMP_R - F.SPACER_OD / 2 - F.TUBE_OD / 2
    out["spacer inside the top plate's 5.51 mm bolt keep-out by (mm)"] = 5.51 - F.SPACER_OD / 2
    tip = F.Z_BACKER_TOP + F.CLAMP_WASHER_T - F.CLAMP_BOLT_L          # RevD: the bolt head sits on the printed backer
    out["clamp bolt tip above the collar hole floor (mm)"] = tip - (F.CYL_H - F.HOUSING_CLAMP_HOLE_L)
    out["clamp bolt thread in the 5.7 insert (mm)"] = F.CYL_H - tip
    # stack: barrier top + spacer = top plate bottom
    out["barrier top + spacer - top plate bottom (mm, 0 = closes)"] = F.Z_BARRIER_TOP + F.SPACER_L - F.Z_TOP_PLATE_BOT
    return out

def sheet(ck):
    fig = plt.figure(figsize=(16.5, 11.7))
    # gasket plan
    ax = fig.add_axes([0.02, 0.55, 0.22, 0.38]); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Circle((0, 0), F.GASKET_OD / 2, fc="#424242", ec="#000", lw=0.8))
    ax.add_patch(Circle((0, 0), F.GASKET_ID / 2, fc="white", ec="#000", lw=0.8))
    ax.add_patch(Circle((0, 0), F.TUBE_OD / 2, fc="none", ec="#4fc3f7", lw=0.7, ls="--"))
    ax.add_patch(Circle((0, 0), F.TUBE_ID_NOM / 2, fc="none", ec="#4fc3f7", lw=0.7, ls="--"))
    hdim(ax, -F.GASKET_OD / 2, F.GASKET_OD / 2, 16, f"Ø{F.GASKET_OD:.1f} ±0.3")
    hdim(ax, -F.GASKET_ID / 2, F.GASKET_ID / 2, -2.5, f"Ø{F.GASKET_ID:.1f} ±0.3", off=-2.2)
    ax.text(0, -18, f"FKM {F.GASKET_FREE_T} mm sheet, 2 off (+2 spares)\nblue dashed: glass tube Ø{F.TUBE_OD:.0f} / Ø{F.TUBE_ID_NOM:.0f} (nominal)", ha="center", fontsize=7.5)
    ax.set_xlim(-18, 18); ax.set_ylim(-22, 20); ax.set_title("GASKET (2 off)", fontsize=10)
    # spacer
    sx = fig.add_axes([0.25, 0.55, 0.12, 0.38]); sx.set_aspect("equal"); sx.axis("off")
    L = F.SPACER_L
    sx.add_patch(Rectangle((-F.SPACER_OD / 2, 0), (F.SPACER_OD - F.SPACER_ID) / 2, L, fc="#c9a227", ec="#222", lw=0.7, hatch="///"))
    sx.add_patch(Rectangle((F.SPACER_ID / 2, 0), (F.SPACER_OD - F.SPACER_ID) / 2, L, fc="#c9a227", ec="#222", lw=0.7, hatch="///"))
    vdim(sx, F.SPACER_OD / 2 + 2.5, 0, L, f"{L:.1f} ±0.05 = tube length + 2.0", off=0.8)
    hdim(sx, -F.SPACER_OD / 2, F.SPACER_OD / 2, L + 2.5, f"Ø{F.SPACER_OD:.1f}")
    sx.text(0, -5, f"brass tube {F.SPACER_OD:.1f} × {(F.SPACER_OD - F.SPACER_ID) / 2:.2f}\n(ID {F.SPACER_ID:.1f}), 6 off;\nends square, deburred", ha="center", fontsize=7.5)
    sx.set_xlim(-12, 16); sx.set_ylim(-12, L + 7); sx.set_title("CLAMP SPACER (6 off)", fontsize=10)
    # stack details (r-z half sections, true scale, magnified)
    def detail(axd, z0, z1, title, top):
        axd.set_aspect("equal"); axd.axis("off")
        R = lambda r0, r1, za, zb, fc, **k: axd.add_patch(Rectangle((r0, za), r1 - r0, zb - za, fc=fc, ec="#222", lw=0.6, **k))
        R(0, F.CYL_OD / 2, F.CYL_H - F.COLLAR_T, F.CYL_H, "#b0bec5")
        R(F.GLASS_CLAMP_R - 2.3, F.GLASS_CLAMP_R + 2.3, F.CYL_H - 5.7, F.CYL_H, "#c9a227")
        R(0, F.PLATE_OD / 2, F.Z_BARRIER_BOT, F.Z_BARRIER_TOP, "#c9a227", hatch="///")
        gz = F.Z_BARRIER_TOP if not top else F.Z_TUBE_TOP
        R(F.GASKET_ID / 2, F.GASKET_OD / 2, gz, gz + F.GASKET_T, "#424242")
        axd.add_patch(Rectangle((F.GASKET_ID / 2, gz), (F.GASKET_OD - F.GASKET_ID) / 2, F.GASKET_FREE_T, fc="none", ec="#e53935", lw=0.8, ls="--"))
        R(F.TUBE_ID_NOM / 2, F.TUBE_OD / 2, F.Z_TUBE_BOT, F.Z_TUBE_TOP, "#b3e5fc")
        R(C.SLEEVE_ID / 2, C.SLEEVE_OD / 2, F.Z_BARRIER_TOP, C.SLEEVE_TOP, "#90caf9")
        R(0, 50, F.Z_TOP_PLATE_BOT, F.Z_TOP_PLATE_TOP, "#2e7d32", alpha=0.8)
        R(0, F.SEAT_OD / 2, F.Z_SEAT_FACE, F.Z_TOP_PLATE_TOP + 1.0, "#c9a227")
        R(F.PORT_R - 1.5, F.PORT_R + 1.5, F.Z_TOP_PLATE_BOT, F.Z_TOP_PLATE_TOP, "white")
        R(F.GLASS_CLAMP_R - F.SPACER_OD / 2, F.GLASS_CLAMP_R - F.SPACER_ID / 2, F.Z_BARRIER_TOP, F.Z_BARRIER_TOP + F.SPACER_L, "#c9a227", hatch="///")
        R(F.GLASS_CLAMP_R + F.SPACER_ID / 2, F.GLASS_CLAMP_R + F.SPACER_OD / 2, F.Z_BARRIER_TOP, F.Z_BARRIER_TOP + F.SPACER_L, "#c9a227", hatch="///")
        tip = F.Z_BACKER_TOP + F.CLAMP_WASHER_T - F.CLAMP_BOLT_L          # RevD: the bolt head sits on the printed backer
        R(F.GLASS_CLAMP_R - 1.5, F.GLASS_CLAMP_R + 1.5, tip, F.Z_TOP_PLATE_TOP + F.WASHER_T, "#546e7a")
        R(F.GLASS_CLAMP_R - 3.5, F.GLASS_CLAMP_R + 3.5, F.Z_TOP_PLATE_TOP, F.Z_TOP_PLATE_TOP + F.WASHER_T, "#9e9e9e")
        R(F.GLASS_CLAMP_R - 2.75, F.GLASS_CLAMP_R + 2.75, F.Z_TOP_PLATE_TOP + F.WASHER_T, F.Z_TOP_PLATE_TOP + F.WASHER_T + 3.0, "#546e7a")
        axd.set_xlim(6, 26); axd.set_ylim(z0, z1); axd.set_title(title, fontsize=9)
        axd.axvline(F.GLASS_CLAMP_R, color="#999", lw=0.4, ls="-.")
    d1 = fig.add_axes([0.39, 0.55, 0.28, 0.38]); detail(d1, F.Z_BARRIER_BOT - 7.5, F.Z_TUBE_BOT + 4, "LOWER END (r–z, true scale)", False)
    d1.text((F.TUBE_ID_NOM + F.TUBE_OD) / 4, F.Z_TUBE_BOT + 2.6, "glass", fontsize=7, ha="center")
    d1.text(6.3, F.Z_BARRIER_TOP + 0.3, "sleeve", fontsize=6.5)
    d1.annotate("gasket 1.0\n(red dashed:\nfree 1.5)", xy=(F.GASKET_OD / 2, F.Z_BARRIER_TOP + 0.5), xytext=(13.4, F.Z_TUBE_BOT + 1.6),
                fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
    d1.text(F.GLASS_CLAMP_R + 3.0, F.Z_BARRIER_TOP + 2.2, "spacer\non bolt", fontsize=7)
    d1.text(20.5, F.Z_BARRIER_BOT - 0.9, "barrier 1.5", fontsize=7, va="top")
    d1.text(22.5, F.CYL_H - 4, "collar\n+ insert", fontsize=7)
    d2 = fig.add_axes([0.68, 0.55, 0.30, 0.38]); detail(d2, F.Z_TUBE_TOP - 4.5, F.Z_TOP_PLATE_TOP + 4.5, "UPPER END (r–z, true scale)", True)
    d2.text(F.TUBE_ID_NOM / 2 + 0.2, F.Z_TUBE_TOP - 2.5, "glass", fontsize=7)
    d2.text(6.2, F.Z_TOP_PLATE_TOP + 1.3, "seat", fontsize=7)
    d2.text(F.PORT_R - 1.4, F.Z_TOP_PLATE_TOP + 0.6, "port", fontsize=6.5)
    d2.text(13.6, F.Z_TOP_PLATE_TOP - 1.9, "top plate 3.2", fontsize=7, color="white")
    d2.text(F.GLASS_CLAMP_R + 3.0, F.Z_TOP_PLATE_TOP + 1.5, "M3 + washer", fontsize=7)
    vdim(d2, 14.6, F.Z_TUBE_TOP, F.Z_TUBE_TOP + F.GASKET_T, "1.0", off=0.3, fs=6.5)
    # notes
    nx = fig.add_axes([0.02, 0.03, 0.96, 0.48]); nx.axis("off")
    left = [
        "SPARK GAP MODULE  build 1   GASKETS (2 off) and CLAMP SPACERS (6 off)",
        "",
        f"Gasket: FKM (fluoroelastomer, Viton type) sheet {F.GASKET_FREE_T} mm, 70–75 Shore A; ring Ø{F.GASKET_OD:.0f} / Ø{F.GASKET_ID:.0f}.",
        "  Cut with 26 mm and 22 mm hollow (arch) punches on end grain or a nylon block, or by waterjet from",
        "  gasket.dxf. Laser only at a shop set up for fluorinated materials: they give off hydrogen fluoride.",
        "  Not silicone: silicone vapour turns to silicon dioxide on arcing contacts (relay makers warn against it",
        "  near contacts), and this gap is an arcing contact in a closed tube.",
        "  Clean with isopropanol; no grease (grease outgasses into the argon). Faces dry and flat.",
        "",
        "Why spacers: six M3 bolts squeeze the glass between two soft rings with nothing to stop them. Each bolt",
        "  gets a brass tube spacer cut to the tube's measured length + 2.0 mm, so the top plate lands on the",
        "  six spacers and each gasket ends at exactly 1.0 mm (33 % squeeze from 1.5) whatever the torque.",
        "  Uneven tightening can no longer tilt the top plate or crack the glass.",
        "",
        "Clamp bolts: 6 × M3 socket cap, 71 mm under the head (cut from M3 × 75; A2 stainless or brass),",
        "  DIN 9021 washer (3.2 × 9 × 0.8) under each head, on the printed backer. They run backer sleeve →",
        "  top plate → spacer → barrier → collar insert (RevD, cad/backer.py).",
    ]
    right = [
        "Assembly: barrier on the collar (tab over the 0° groove) → PTFE washer, inner hub, guide sleeve →",
        "  lower gasket centred on the barrier → glass (ground end down) → upper gasket → top plate, the",
        "  six bolts through it with a spacer on each → tighten in a star pattern until the top plate sits",
        "  on all six spacers (a 0.05 mm feeler will not enter); then a further 1/8 turn each.",
        "Measure the glass first: length at 3 places 120° apart; ends square within 0.1 mm. Cut all six",
        "  spacers to the mean + 2.0 mm, ±0.05 (file or lathe; check with calipers).",
        "",
        "Checks (numbers from frame.py and carrier.py):",
    ] + [f"  {k}: {v:.2f}" for k, v in ck.items()] + [
        "",
        "Files: gasket.dxf (profile), gasket.step / .stl, clamp_spacer.step from cad/gaskets.py.",
        "Status: Recommended (Claude, 2026-11-26); nothing measured. Sources for the material notes: spec §12.",
    ]
    for i, line in enumerate(left):
        nx.text(0, 1 - i * 0.055, line, fontsize=8.4, weight="bold" if i == 0 else "normal", va="top")
    for i, line in enumerate(right):
        nx.text(0.52, 1 - i * 0.055, line, fontsize=8.4, va="top")
    fig.savefig(os.path.join(HERE, "gaskets_sheet.png"), dpi=110)
    fig.savefig(os.path.join(HERE, "gaskets_sheet.pdf"))

if __name__ == "__main__":
    g, sp = gasket(), spacer()
    print("gasket valid", g.val().isValid(), "volume %.0f mm3" % g.val().Volume(), "| spacer valid", sp.val().isValid())
    ck = checks()
    for k, v in ck.items():
        print("%-62s %.2f" % (k, v))
    sheet(ck)
    cq.exporters.export(g, os.path.join(OUT, "gasket.step"))
    cq.exporters.export(g.section(F.GASKET_FREE_T / 2), os.path.join(OUT, "gasket.dxf"))
    cq.exporters.export(g, os.path.join(OUT, "gasket.stl"), tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(sp, os.path.join(OUT, "clamp_spacer.step"))
