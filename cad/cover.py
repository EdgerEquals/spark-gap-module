"""Spark Gap Module, build 1: TAB COVER over the base board's connector tab. Claude, 2026-11-26, after Danny's "Cover".
File revision 1 (2026-11-29): for base board RevC (tab y -40..+40); cut-outs added for J8 (CT lead), J9 (USB-C) and U15
(fibre receiver, its port over the edge); four posts; the deck label reads SEAT (the isolated side sits at the seat's
potential; revision 0 wrongly said BUSBAR).
File revision 2 (2026-11-30): J5's cut-out follows the board's J5, now a JST PH-8 (Danny 14:48 "Y").
File revision 3 (2026-12-08): for base board RevD. The fibre cut-out follows D7 (IF-D91B, was U15); its nut stands
about 10.7 mm past the board edge. Material ASA, printed by PCBWay (Danny 2026-12-07 16:36).

    python3 cover.py  ->  out/tab_cover.step / .stl, tab_cover_sheet.png / .pdf

A printed deck 4 mm above the board (z 4.0 - 6.0) over the whole tab, from an arc 1 mm outside the housing flange to the
base's +X end. Every connector and the MGJ6 come up through their own cut-outs (part courtyard + 0.4), so plugs go in
and out with the cover on; everything else on the tab, the isolated side's copper included, is under the deck.
Skirts close the edges down to the board / base top; four posts carry the deck on the board; four M3 x 8 screws hold it
to heat-set inserts in the base top. Probe holes over TP1-TP6. A groove on the deck marks the isolation band.
All numbers from frame.py and base_pockets.py. Status: Recommended (Claude's design); nothing measured.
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

Z0, Z1 = F.COVER_DECK
R0, X1, YE = F.COVER_R0, F.COVER_X1, F.COVER_Y
ST = F.COVER_SKIRT_T

def region(r0, x1, ye, z0, h):
    """Plan region {r >= r0, |y| <= ye, x <= x1, x >= 0} extruded from z0 by h."""
    box = cq.Workplane("XY").box(x1, 2 * ye, h).translate((x1 / 2, 0, z0 + h / 2))
    return box.cut(cq.Workplane("XY").circle(r0).extrude(h + 2).translate((0, 0, z0 - 1)))

def footprint():
    """The cover's plan outline as a 2D region at z 0 (for drawings)."""
    return region(R0, X1, YE, 0, 1)

def solid():
    deck = region(R0, X1, YE, Z0, Z1 - Z0)
    # skirts: the outer band of the region, down to z 0
    outer = region(R0, X1, YE, 0, Z0 + 0.01)
    inner = region(R0 + ST, X1 - ST, YE - ST, -1, Z0 + 2)
    s = deck.union(outer.cut(inner))
    # posts onto the board
    for x, y in F.COVER_POSTS:
        s = s.union(cq.Workplane("XY").center(x, y).circle(F.COVER_POST_D / 2).extrude(Z0 + 0.01))
    # fixing bosses, holes, counterbores
    for x, y in F.BASE_COVER_INSERTS:
        s = s.union(cq.Workplane("XY").center(x, y).circle(F.COVER_BOSS_D / 2).extrude(Z1))
        s = s.union(cq.Workplane("XY").box(F.COVER_BOSS_D, abs(y) - (YE - ST) + 0.01, Z1)
                    .translate((x, math.copysign((abs(y) + YE - ST) / 2, y), Z1 / 2)))
    for x, y in F.BASE_COVER_INSERTS:
        s = s.cut(cq.Workplane("XY").center(x, y).circle(F.BOLT_HOLE_D / 2).extrude(Z1 + 1))
        s = s.cut(cq.Workplane("XY").workplane(offset=Z1 - 3.2).center(x, y).circle(3.0).extrude(4))
    # cut-outs round the connectors and the MGJ6
    c = F.COVER_CUT_CLR
    for ref in F.COVER_CUT_REFS:
        x0, x1, y0, y1 = P.COURTYARDS[ref]
        s = s.cut(cq.Workplane("XY").box(x1 - x0 + 2 * c, y1 - y0 + 2 * c, 20).translate(((x0 + x1) / 2, (y0 + y1) / 2, 0)))
    # probe holes
    for ref, (x, y) in sorted(P.TESTPOINTS.items()):
        if math.hypot(x, y) > R0:
            s = s.cut(cq.Workplane("XY").center(x, y).circle(F.COVER_TP_HOLE / 2).extrude(20).translate((0, 0, -5)))
    # isolation band marker: 1.0 wide, 0.4 deep groove along the middle of the band (y 9.6 .. 13.4), on the deck top
    xs = (R0 + ST + 0.5, P.COURTYARDS["U6"][0] - c - 0.8)
    s = s.cut(cq.Workplane("XY").box(xs[1] - xs[0], 1.0, 0.8).translate(((xs[0] + xs[1]) / 2, 11.5, Z1)))
    # label on the isolated side
    try:
        for txt, yy in (("ISOLATED", 26.6), ("SEAT", 22.4)):
            lab = (cq.Workplane("XY").workplane(offset=Z1 - 0.5).center(43.0, yy)
                   .text(txt, 3.0, 1.0, kind="bold", halign="center", valign="center"))
            s = s.cut(lab)
    except Exception as e:
        print("label skipped:", e)
    return s

def checks(s):
    import base as BS, housing as HS, barrier as B
    v = s.val()
    out = {"one valid solid (1 = yes)": float(v.isValid() and len(s.solids().vals()) == 1)}
    # 1. anything of the cover below the deck (skirts, posts, bosses) against every part courtyard on the board
    low = s.intersect(cq.Workplane("XY").box(300, 300, Z0).translate((0, 0, Z0 / 2))).val()
    worst = (1e9, "")
    for ref, (x0, x1, y0, y1) in P.COURTYARDS.items():
        if x1 < 15:
            continue
        hcy = 3.5   # courtyard prism as tall as the deck allows (the CONFIRM item)
        bx = cq.Workplane("XY").box(x1 - x0, y1 - y0, hcy).translate(((x0 + x1) / 2, (y0 + y1) / 2, hcy / 2)).val()
        d = low.distance(bx)
        if d < worst[0]:
            worst = (d, ref)
    out["skirts/posts/bosses to nearest courtyard (mm), " + worst[1]] = worst[0]
    # 2. deck against every courtyard prism up to 3.5 mm (parts not in a cut-out must fit under the deck)
    deck_d = min(v.distance(cq.Workplane("XY").box(x1 - x0, y1 - y0, 3.5).translate(((x0 + x1) / 2, (y0 + y1) / 2, 1.75)).val())
                 for ref, (x0, x1, y0, y1) in P.COURTYARDS.items() if x1 > 15 and ref not in F.COVER_CUT_REFS)
    out["deck over the low parts (3.5 mm prisms) (mm)"] = deck_d
    # 3. tall parts in their cut-outs: courtyard prisms 30 mm tall
    cut_d = min(v.distance(cq.Workplane("XY").box(P.COURTYARDS[r][1] - P.COURTYARDS[r][0], P.COURTYARDS[r][3] - P.COURTYARDS[r][2], 30)
                           .translate(((P.COURTYARDS[r][0] + P.COURTYARDS[r][1]) / 2, (P.COURTYARDS[r][2] + P.COURTYARDS[r][3]) / 2, 15)).val())
                for r in F.COVER_CUT_REFS)
    out["connectors and MGJ6 in their cut-outs (mm)"] = cut_d
    out["motor housing (mm)"] = v.distance(HS.solid().val())
    out["barrier and its tab (mm)"] = v.distance(B.solid().translate((0, 0, F.Z_BARRIER_BOT)).val())
    base = BS.solid()
    out["overlap with the base (mm3)"] = s.intersect(base).val().Volume() if s.intersect(base).solids().vals() else 0.0
    return out

def sheet(s, vol, ck):
    PL = "#bbdefb"
    fig = plt.figure(figsize=(16.5, 11.7))
    ax = fig.add_axes([0.02, 0.30, 0.62, 0.65]); ax.set_aspect("equal"); ax.axis("off")
    fs = cut_faces(s, "Z", Z1 - 0.2, lambda f: f.Center().z > Z1 - 0.2)
    draw_faces(ax, fs, lambda p: (p.X(), p.Y()), PL, lw=0.7)
    ax.add_patch(MPoly(P.OUTLINE, closed=True, fc="none", ec="#2e7d32", lw=0.7, ls="--"))
    for ref in F.COVER_CUT_REFS:
        x0, x1, y0, y1 = P.COURTYARDS[ref]
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, "MGJ6" if ref == "U6" else ref, ha="center", va="center", fontsize=7)
    for ref, (x, y) in P.TESTPOINTS.items():
        if math.hypot(x, y) > R0:
            ax.text(x + 1.6, y + 1.2, ref, fontsize=6, color="#555")
    for x, y in F.COVER_POSTS:
        ax.add_patch(Circle((x, y), F.COVER_POST_D / 2, fc="none", ec="#6a1b9a", lw=0.7, ls=":"))
    ax.add_patch(Circle((0, 0), F.CYL_FLANGE_OD / 2, fc="none", ec="#777", lw=0.6, ls="-."))
    ax.add_patch(Circle((0, 0), 50.0, fc="none", ec="#bbb", lw=0.5, ls="-."))
    ax.axhline(0, color="#999", lw=0.5, ls="-."); ax.axvline(0, color="#999", lw=0.5, ls="-.")
    ax.add_patch(Rectangle((30, 9.6), 61, 3.8, fc="#ffccbc", ec="none", alpha=0.5, zorder=0))
    ax.text(-30, 11.0, "isolation band y 9.6–13.4\n(groove on the deck)", fontsize=6.5, color="#bf360c")
    hdim(ax, 0, X1, YE + 9, f"{X1:.1f} axis → +X edge")
    vdim(ax, X1 + 3, -YE, YE, f"{2 * YE:.0f}")
    ax.annotate(f"−X edge: R{R0:.0f} arc, 1 mm outside the\nhousing flange (R{F.CYL_FLANGE_OD / 2:.0f})", xy=(R0 * math.cos(math.radians(150 - 180 + 180 - 150)), 0),
                xytext=(-48, -34), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.annotate(f"4 × M3 × 8 socket cap into inserts in the base\n(counterbore Ø6 × 3.2)", xy=(84, -34.5), xytext=(50, -52),
                fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.annotate(f"cut-outs: courtyard + {F.COVER_CUT_CLR}", xy=(70, -10), xytext=(78, -48), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.annotate(f"probe holes Ø{F.COVER_TP_HOLE}", xy=P.TESTPOINTS["TP3"], xytext=(76, 38), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.annotate(f"posts Ø{F.COVER_POST_D:.0f} to the board\n(one on the isolation band)", xy=F.COVER_POSTS[0], xytext=(-6, 40), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.text(-50, -60, "blue: deck (top at z 6); dashed green: board outline; dot-dash: housing flange Ø72 and top plate Ø100", fontsize=6.8, color="#555")
    ax.set_xlim(-55, 105); ax.set_ylim(-64, 52); ax.set_title("TAB COVER: plan from above", fontsize=10)
    # sections
    for k, (yy, title) in enumerate(((11.5, "A–A  at y +11.5 (isolation band): posts, groove, skirts"),
                                     (-20.0, "B–B  at y −20: J1, J4, J2 and MGJ6 cut-outs"))):
        bx = fig.add_axes([0.02, 0.17 - k * 0.13, 0.62, 0.12]); bx.axis("off"); bx.set_aspect("equal")
        r = s.translate((0, -yy, 0))
        draw_faces(bx, cut_faces(r, "Y", 0.0, lambda f: f.Center().y > 0), lambda p: (p.X(), p.Z()), "#64b5f6", hatch="///")
        bx.add_patch(Rectangle((15, -1.6), 74, 1.6, fc="#a5d6a7", ec="#2e7d32", lw=0.4))
        bx.set_xlim(-55, 105); bx.set_ylim(-3, 8); bx.set_title(title + "   (board shaded)", fontsize=8)
    vdim(bx, X1 + 2, 0, Z1, f"{Z1:.0f}", off=0.6)
    # notes
    nx = fig.add_axes([0.65, 0.03, 0.34, 0.92]); nx.axis("off")
    notes = [
        "SPARK GAP MODULE  build 1   TAB COVER   1 off",
        "Danny 2026-11-26 08:41: \"Cover\". Design: Claude (Recommended).",
        "File revision 3 (2026-12-08): base board RevD; D7 fibre cut-out.",
        "",
        "Material: ASA (PCBWay, FDM); 0.2 mm layers, 3 perimeters, 30 % infill.",
        f"  Volume {vol / 1000:.1f} cm³. Print it deck-top face DOWN: no supports.",
        "",
        "A deck 4 mm above the board covers the whole tab, the isolated",
        "  side's copper and parts included. J1, J2, J4-J9, the MGJ6 and",
        "  the fibre receiver come up through their own cut-outs, so every",
        "  plug and the fibre go in and out with the cover on. The MGJ6's",
        "  pins are under its own body, so nothing live shows round it.",
        "Probe holes Ø2.5 over TP1–TP6: a probe gets in, a finger does not.",
        "Skirts close every edge down to the board or the base top; four",
        "  Ø3 posts carry the deck on the board (one on the isolation band,",
        "  where there is no copper).",
        "The groove marks the isolation band; ISOLATED / SEAT is cut",
        "  0.5 mm into the deck over the isolated side.",
        "",
        "Fixing: 4 × M3 × 8 socket cap through the corner bosses into",
        "  M3 × 5.7 heat-set inserts in the base top (base file revision 3).",
        "  They sit outside the top plate's 100 mm circle, so a screwdriver",
        "  reaches them with the stack built.",
        "",
        "Checks from the model:",
    ] + [f"  {k}: {v:.2f}" for k, v in ck.items()] + [
        "",
        "CONFIRM: no surface-mount part on the tab stands above 3.5 mm",
        "  (the tallest packages there are SOIC-16W and SMA).",
        "",
        "Files: tab_cover.step / .stl from cad/cover.py; cut-outs and",
        "  posts from the board's courtyards (pcb/export_base_pockets.py),",
        "  all other numbers from frame.py. Status: Recommended",
        "  (Claude, 2026-11-26; revisions 2026-11-29, -30, 12-08); nothing measured.",
    ]
    for i, line in enumerate(notes):
        nx.text(0, 1 - i * 0.0245, line, fontsize=8.2, weight="bold" if i == 0 else "normal", va="top")
    fig.savefig(os.path.join(HERE, "tab_cover_sheet.png"), dpi=110)
    fig.savefig(os.path.join(HERE, "tab_cover_sheet.pdf"))

if __name__ == "__main__":
    s = solid()
    v = s.val()
    print("valid", v.isValid(), "solids", len(s.solids().vals()), "volume %.0f mm3" % v.Volume())
    bb = v.BoundingBox(); print("bbox x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
    ck = checks(s)                 # before the exports: meshing for the STL upsets OCCT's validity check
    for k, val in ck.items():
        print("%-62s %.2f" % (k, val))
    sheet(s, v.Volume(), ck)
    cq.exporters.export(s, os.path.join(OUT, "tab_cover.step"))
    cq.exporters.export(s, os.path.join(OUT, "tab_cover.stl"), tolerance=0.02, angularTolerance=0.1)
