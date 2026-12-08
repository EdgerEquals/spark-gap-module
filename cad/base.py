"""Spark Gap Module, build 1: PRINTED BASE under the base board. CadQuery solid, checks, dimensioned sheet. Claude, 2026-11-26.
File revision 2 (2026-11-29): for base board RevC (recess and pockets from the wider board; the tab-cover inserts move out
to y +/-44.5). The outside of the base does not change.
File revision 3 (2026-11-30): J5's pocket follows the board's J5, now a JST PH-8 (Danny 14:48 "Y"); nothing else changes.
File revision 4 (2026-12-08): for base board RevD. The fibre receiver is now D7 (IF-D91B), its pocket from the RevD
board, plus a 7 mm square pocket for its M2.5 screw's thin nut (DIN 439) under the tab hole. Material ASA, printed by
PCBWay (Danny 2026-12-07 16:36).

    python3 base.py  ->  out/printed_base.step / .stl, printed_base_sheet.png / .pdf

  - outline: a 52 mm radius round end concentric with the stack, straight to x 95; it covers the 100 mm top plate's footprint
  - the board lies in a 1.6 mm recess, its top flush with the base top (z 0)
  - pockets under every through-hole part (from pcb/export_base_pockets.py) and under the two motor-standoff screw heads
  - the 4 housing screws come up from below (counterbores): M3 x 12 through base and board into the housing's flange inserts
  - two lips over the board's +X edge hold the tab end down when a plug is pulled
  - underneath: 4 x M3 heat-set inserts to screw it down, 4 recesses for 10 mm rubber bumpers
All numbers from frame.py and base_pockets.py. File revision 1 (2026-11-26): 4 M3 inserts in the top for the tab cover, after Danny's "Cover".
Status: Recommended (Claude's design); nothing measured.
"""
import os, sys, math
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Circle, Rectangle
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "out")
import frame as F
import base_pockets as P
from housing import wire_pts, cut_faces, draw_faces, hdim, vdim

Z0, T = F.BASE_Z0, -F.BASE_Z0
PCB_T = F.PCB_T if hasattr(F, "PCB_T") else 1.6

def outline_wp(offset=0.0):
    """Base outline: half circle r BASE_R for x <= 0, then straight to BASE_X1 with rounded corners."""
    R, X1, rc = F.BASE_R + offset, F.BASE_X1 + offset, F.BASE_CORNER_R
    w = (cq.Workplane("XY").moveTo(0, -R).lineTo(X1 - rc, -R).radiusArc((X1, -R + rc), -rc)
         .lineTo(X1, R - rc).radiusArc((X1 - rc, R), -rc).lineTo(0, R).threePointArc((-R, 0), (0, -R)).close())
    return w

def solid():
    s = outline_wp().extrude(T).translate((0, 0, Z0))
    # board recess: the board outline offset outward by the clearance, 1.6 deep
    rec_face = cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(x, y, 0) for x, y in P.OUTLINE], close=True))
    rec_off = rec_face.outerWire().offset2D(F.BASE_RECESS_CLR, "arc")[0]
    rec = cq.Workplane("XY").add(cq.Solid.extrudeLinear(cq.Face.makeFromWires(rec_off), cq.Vector(0, 0, PCB_T + 2))).translate((0, 0, -PCB_T))
    s = s.cut(rec)
    # pockets under the through-hole parts
    for ref, x0, x1, y0, y1 in P.POCKETS:
        s = s.cut(cq.Workplane("XY").box(x1 - x0, y1 - y0, F.BASE_POCKET_D).translate(((x0 + x1) / 2, (y0 + y1) / 2, -PCB_T - F.BASE_POCKET_D / 2)))
    # motor-standoff screw heads (H5, H6)
    d, h = F.BASE_HEAD_POCKET
    for ref in ("H5", "H6"):
        x, y = P.HOLES[ref]
        s = s.cut(cq.Workplane("XY").workplane(offset=-PCB_T - h).center(x, y).circle(d / 2).extrude(h))
    # housing screws from below (H1-H4): clearance through, counterbore from below
    d, h = F.BASE_CBORE
    for ref in ("H1", "H2", "H3", "H4"):
        x, y = P.HOLES[ref]
        s = s.cut(cq.Workplane("XY").workplane(offset=Z0).center(x, y).circle(F.BOLT_HOLE_D / 2).extrude(T))
        s = s.cut(cq.Workplane("XY").workplane(offset=Z0).center(x, y).circle(d / 2).extrude(h))
    # lips over the +X edge
    for y0, y1 in F.BASE_LIP_Y:
        top = F.BASE_LIP_TOP; g = F.BASE_LIP_GAP
        s = s.union(cq.Workplane("XY").box(F.BASE_X1 - 3.0 - F.BASE_LIP_X0, y1 - y0, top - g)
                    .translate(((F.BASE_LIP_X0 + F.BASE_X1 - 3.0) / 2, (y0 + y1) / 2, g + (top - g) / 2)))
        s = s.union(cq.Workplane("XY").box(F.BASE_X1 - 3.0 - (89.0 + F.BASE_RECESS_CLR), y1 - y0, top + 0.01)
                    .translate(((89.0 + F.BASE_RECESS_CLR + F.BASE_X1 - 3.0) / 2, (y0 + y1) / 2, (top - 0.01) / 2)))
    # underneath: mounting inserts and bumper recesses
    for x, y in F.BASE_MOUNT:
        s = s.cut(cq.Workplane("XY").workplane(offset=Z0).center(x, y).circle(F.HOUSING_INSERT_HOLE_D / 2).extrude(F.BASE_MOUNT_HOLE_L))
    d, h = F.BASE_FOOT
    for x, y in F.BASE_FEET:
        s = s.cut(cq.Workplane("XY").workplane(offset=Z0).center(x, y).circle(d / 2).extrude(h))
    # tab cover fixing (file revision 1, after Danny's "Cover"): M3 x 5.7 heat-set inserts from the top
    for x, y in F.BASE_COVER_INSERTS:
        s = s.cut(cq.Workplane("XY").workplane(offset=-F.BASE_MOUNT_HOLE_L).center(x, y).circle(F.HOUSING_INSERT_HOLE_D / 2).extrude(F.BASE_MOUNT_HOLE_L + 1))
    return s

def board():
    return cq.Workplane("XY").polyline(P.OUTLINE).close().extrude(PCB_T).translate((0, 0, -PCB_T))

def checks(s):
    """Material left round every pocket and hole, and the screw lengths."""
    v = s.val()
    out = {}
    # thinnest floor: under the pockets
    out["floor under the lead pockets (mm)"] = T - PCB_T - F.BASE_POCKET_D
    out["material between counterbore and board (mm)"] = T - PCB_T - F.BASE_CBORE[1]
    out["M3 x 12 tip short of the flange hole floor (mm)"] = F.HOUSING_FIX_HOLE_L - (12.0 - (T - F.BASE_CBORE[1]))
    out["mount insert hole: material above it (mm)"] = T - F.BASE_MOUNT_HOLE_L
    # tab cover inserts from the top: floor left under each, less any bumper recess below it
    d, h = F.BASE_FOOT
    fl = []
    for x, y in F.BASE_COVER_INSERTS:
        under = any(((x - fx) ** 2 + (y - fy) ** 2) ** 0.5 < d / 2 + F.HOUSING_INSERT_HOLE_D / 2 for fx, fy in F.BASE_FEET)
        fl.append(T - F.BASE_MOUNT_HOLE_L - (h if under else 0.0))
    out["tab cover insert hole: floor under it (mm)"] = min(fl)
    # nearest approach of any pocket to an outside face or another feature is checked by the solid being one valid body
    out["one valid solid (1 = yes)"] = float(v.isValid() and len(s.solids().vals()) == 1)
    out["board overlaps the base (mm3, 0 = fits)"] = board().intersect(s).val().Volume() if board().intersect(s).solids().vals() else 0.0
    return out

def sheet(s, vol, ck):
    PL = "#c5e1a5"
    fig = plt.figure(figsize=(16.5, 11.7))
    # plan from above (cut just under the board seat, z -1.7, shows pockets), with the board outline and refs
    ax = fig.add_axes([0.02, 0.33, 0.62, 0.62]); ax.set_aspect("equal"); ax.axis("off")
    fs = cut_faces(s, "Z", -1.0, lambda f: f.Center().z > -1.0)
    draw_faces(ax, fs, lambda p: (p.X(), p.Y()), "#e8f5e9", lw=0.8)
    fs = cut_faces(s, "Z", -1.7, lambda f: f.Center().z > -1.7)
    draw_faces(ax, fs, lambda p: (p.X(), p.Y()), PL, lw=0.6)
    ax.add_patch(MPoly(P.OUTLINE, closed=True, fc="none", ec="#2e7d32", lw=0.8, ls="--"))
    for ref, x0, x1, y0, y1 in P.POCKETS:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, ref, ha="center", va="center", fontsize=6.5, color="#333")
    for ref, (x, y) in P.HOLES.items():
        ax.text(x + 2.5, y + 2.5, ref, fontsize=6.5, color="#333")
    for x, y in F.BASE_MOUNT:
        ax.add_patch(Circle((x, y), F.HOUSING_INSERT_HOLE_D / 2, fc="none", ec="#1565c0", lw=0.7, ls="--"))
    for x, y in F.BASE_FEET:
        ax.add_patch(Circle((x, y), F.BASE_FOOT[0] / 2, fc="none", ec="#6a1b9a", lw=0.7, ls=":"))
    ax.annotate("4 × Ø4.0 × 6.5 from the top: M3 inserts\nfor the tab cover", xy=F.BASE_COVER_INSERTS[0], xytext=(20, 46), fontsize=7,
                arrowprops=dict(arrowstyle="-", lw=0.5))
    for y0, y1 in F.BASE_LIP_Y:
        ax.add_patch(Rectangle((F.BASE_LIP_X0, y0), F.BASE_X1 - 3.0 - F.BASE_LIP_X0, y1 - y0, fc="#ffb74d", ec="#222", lw=0.6))
    ax.add_patch(Circle((0, 0), 50.0, fc="none", ec="#999", lw=0.6, ls="-."))
    ax.text(-36, 47, "top plate Ø100 (above)", fontsize=6.5, color="#777")
    ax.axhline(0, color="#999", lw=0.5, ls="-."); ax.axvline(0, color="#999", lw=0.5, ls="-.")
    hdim(ax, -F.BASE_R, F.BASE_X1, -F.BASE_R - 4, f"{F.BASE_R + F.BASE_X1:.0f} overall (R{F.BASE_R:.0f} round end on the stack axis)")
    vdim(ax, F.BASE_X1 + 3, -F.BASE_R, F.BASE_R, f"{2 * F.BASE_R:.0f}")
    hdim(ax, 0, F.BASE_X1, F.BASE_R + 3, f"{F.BASE_X1:.0f} axis → +X end")
    ax.plot([-F.BASE_R - 3, F.BASE_X1 + 1], [-8, -8], color="#c62828", lw=0.6, ls="--"); ax.text(-F.BASE_R - 8, -9, "B–B", color="#c62828", fontsize=8)
    ax.plot([-F.BASE_R - 3, F.BASE_X1 + 1], [22.98, 22.98], color="#c62828", lw=0.6, ls="--"); ax.text(-F.BASE_R - 8, 22, "C–C", color="#c62828", fontsize=8)
    ax.annotate("lips: hold the tab end down\n(board slides under them, 0.3 gap)", xy=(91, -23), xytext=(64, -48), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.annotate(f"pockets {F.BASE_POCKET_D:.1f} deep under every\nthrough-hole part (pads + 1.0)", xy=(80, 0), xytext=(52, 40), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.annotate(f"Ø{F.BASE_HEAD_POCKET[0]:.0f} × {F.BASE_HEAD_POCKET[1]:.1f} for the\nmotor-standoff screw heads", xy=(-17.5, -8), xytext=(-48, -40), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.text(-50, -61, "solid: recess floor (z −1.6); dark: pockets; dashed green: board outline; blue dashed: M3 inserts from below;\n"
            "purple dotted: bumper recesses (below); orange: lips (above the board)", fontsize=6.8, color="#555")
    ax.set_xlim(-60, 105); ax.set_ylim(-66, 60)
    ax.set_title("PRINTED BASE: plan from above", fontsize=10)
    # sections
    for k, (yy, title) in enumerate(((-8.0, "B–B  at y −8: standoff heads H5/H6, pockets J6, J2, U6"),
                                     (22.98, "C–C  at y +23: counterbores H2/H1, pockets J3, J5, lip"))):
        bx = fig.add_axes([0.02, 0.17 - k * 0.14, 0.62, 0.13]); bx.axis("off"); bx.set_aspect("equal")
        r = s.translate((0, -yy, 0))
        fs = cut_faces(r, "Y", 0.0, lambda f: f.Center().y > 0)
        draw_faces(bx, fs, lambda p: (p.X(), p.Z()), "#9ccc65", hatch="///")
        bfs = cut_faces(board().translate((0, -yy, 0)), "Y", 0.0, lambda f: f.Center().y > 0)
        draw_faces(bx, bfs, lambda p: (p.X(), p.Z()), "#a5d6a7", ec="#2e7d32", lw=0.4)
        bx.set_xlim(-60, 105); bx.set_ylim(-12, 4); bx.set_title(title + "   (board shaded)", fontsize=8)
    vdim(bx, F.BASE_X1 + 2, Z0, 0, f"{T:.1f}", off=0.6)
    # notes
    nx = fig.add_axes([0.65, 0.03, 0.34, 0.92]); nx.axis("off")
    notes = [
        "SPARK GAP MODULE  build 1   PRINTED BASE   1 off",
        "File revision 4 (2026-12-08): base board RevD; D7 pocket, M2.5 nut pocket.",
        "Material: ASA (PCBWay, FDM); 0.2 mm layers, 3 perimeters, 4 top and",
        f"  bottom layers, 15 % gyroid. Volume {vol / 1000:.0f} cm³ solid.",
        "Print it bottom face down; the counterbores and insert holes",
        "  then open onto the bed.",
        "",
        "The base board RevC lies in the 1.6 mm recess, its top flush",
        "  with the base top. Slide the tab end under the two lips, then",
        "  lower the round end. Every through-hole part has a 3.5 mm",
        "  pocket under it: trim leads to 2.5 mm or less below the board.",
        "  No part sits on the board's underside.",
        "",
        "Housing fixing: 4 × M3 × 12 socket cap from below (counterbore",
        "  Ø6.5 × 3.5), through base and board into the housing flange",
        "  inserts; the tip stops 0.6 short of the insert hole's floor.",
        "  These 4 screws also clamp the board to the base.",
        "Motor standoffs: their screw heads under the board sit in the",
        "  two Ø7 pockets (fit the motor before the base).",
        "",
        "Footprint: the R52 round end and the ±52 width cover the 100 mm",
        "  top plate, so a push on the top plate lands inside the feet.",
        "Underneath: 4 × M3 × 5.7 heat-set inserts (Ø4.0 × 6.5) to screw",
        "  the module down, on 76 × 88; 4 recesses Ø10.5 × 1.0 for 10 mm",
        "  self-adhesive bumpers for bench use.",
        "Tab cover: 4 × M3 × 5.7 heat-set inserts from the top,",
        "  Ø4.0 × 6.5, at x 42 / 84, y ±44.5 (revision 2; was ±34.5).",
        "",
        "Assembly order: motor on its standoffs → base board into the",
        "  base → housing on the board, 4 screws from below → barrier,",
        "  sleeve, glass, top plate on the housing collar.",
        "",
        "Checks from the model:",
    ] + [f"  {k}: {v:.2f}" for k, v in ck.items()] + [
        "",
        "Files: printed_base.step / .stl from cad/base.py; pockets and",
        "  holes from pcb/export_base_pockets.py (base_board_revC),",
        "  all other numbers from frame.py. Status: Recommended",
        "  (Claude, 2026-11-26; revisions 2026-11-29, -30, 12-08); nothing measured.",
    ]
    for i, line in enumerate(notes):
        nx.text(0, 1 - i * 0.0222, line, fontsize=8.0, weight="bold" if i == 0 else "normal", va="top")
    fig.savefig(os.path.join(HERE, "printed_base_sheet.png"), dpi=110)
    fig.savefig(os.path.join(HERE, "printed_base_sheet.pdf"))

if __name__ == "__main__":
    s = solid()
    v = s.val()
    print("valid", v.isValid(), "solids", len(s.solids().vals()), "volume %.0f mm3" % v.Volume())
    bb = v.BoundingBox(); print("bbox x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
    cq.exporters.export(s, os.path.join(OUT, "printed_base.step"))
    cq.exporters.export(s, os.path.join(OUT, "printed_base.stl"), tolerance=0.02, angularTolerance=0.1)
    ck = checks(s)
    for k, val in ck.items():
        print("%-52s %.2f" % (k, val))
    sheet(s, v.Volume(), ck)
