"""Spark Gap Module, build 1: PRINTED BACKER on the trigger board RevD's top face. Claude, 2026-12-04.
Danny 2026-12-04 12:19 ("Can't we relieve the board from stress by gluing it ... to a printed piece? That piece can be as
thick as we want"), 12:23 "Y" (backer on a 1.6 mm board), 12:31 "Y" (pockets over the parts; no part moves).
Status: Recommended (Claude's design); material PC-FR, printed by PCBWay (Danny 2026-12-07 16:13, 16:19). Nothing printed or measured.

    python3 backer.py  ->  out/backer.step / .stl, backer_sheet.png / .pdf; prints the checks

Why: the FKM gasket under the board pushes it up with roughly 450-750 N (estimate). A 1.6 mm board alone would lift
0.46-0.74 mm at the gasket against 0.5 mm of squeeze (cad/lid_plate_check.py), so the seal would go. The backer sits
on the board's top face over the gasket and is held down at the six clamp bolts, so the board bears on it.
No glue: the gasket presses the board into the backer. No silicone anywhere near the gap (2026-11-26).

What it is:
  - a 10 mm disc, r 17, plus bosses r 5 round the six M3 clamp bolts (r 19), from the board's top face up;
  - a counterbore underneath, r 7.25 x 1.2, over the seat (r 6.0, standing 1.0 above the board) and its solder fillet,
    and a through bore r 4.0 above it for the trigger pin's lead and its potting;
  - the two gas-port tubes pass up through it (3.4 holes, counterbored underneath for their epoxy);
  - a pocket over every top-side part under it (courtyard + 0.3, part height + 0.5 deep), so it bears on the board
    everywhere else, the gasket band included;
  - a 2.5 mm probe hole over each test pad under it (TP4);
  - a 5.0 x 0.45 brass sleeve (the clamp-spacer tube, cut to 10.0) in each boss: the bolt load runs washer - sleeve -
    board - spacer on metal, and the DIN 9021 washer also bears on the boss, which holds the backer down.
"""
import os, sys, math
import cadquery as cq
from shapely.geometry import Polygon, Point, box as sbox
from shapely.ops import unary_union
from shapely import affinity
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Circle, Rectangle
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "out")
import frame as F
import backer_pockets as P

T = F.BACKER_T
BOLTS = [(F.GLASS_CLAMP_R * math.cos(math.radians(a)), F.GLASS_CLAMP_R * math.sin(math.radians(a))) for a in F.GLASS_CLAMP_ANGLES]
PORTS = [(F.PORT_R * math.cos(math.radians(a)), F.PORT_R * math.sin(math.radians(a))) for a in F.PORT_ANGLES]
PROBE_D = 2.5
SLEEVE_HOLE_D = F.BACKER_SLEEVE_OD + 0.2

def outline():
    """The backer's plan outline (shapely), frame coordinates."""
    return unary_union([Point(0, 0).buffer(F.BACKER_R, 256)] + [Point(c).buffer(F.BACKER_BOSS_R, 128) for c in BOLTS])

def pockets():
    """[(ref, shapely polygon, depth)] for the parts under the backer; test pads give probe holes instead."""
    out, probes = [], []
    O = outline()
    for ref, (lib, h, pts) in sorted(P.PARTS.items()):
        g = Polygon(pts)
        if not g.intersects(O):
            continue
        if h == 0.0:
            probes.append((ref, P.TESTPADS[ref]))
            continue
        depth = math.ceil((h + F.BACKER_POCKET_EXTRA) * 10) / 10
        out.append((ref, g.buffer(F.BACKER_POCKET_CLR, join_style=2), depth))
    return out, probes

def wp_poly(poly, z0, h):
    pts = list(poly.exterior.coords)[:-1]
    return cq.Workplane("XY").workplane(offset=z0).polyline(pts).close().extrude(h)

def solid():
    O = outline()
    s = wp_poly(O, 0, T)
    s = s.cut(cq.Workplane("XY").circle(F.BACKER_CORE_R).extrude(T + 1).translate((0, 0, -0.5)))
    s = s.cut(cq.Workplane("XY").circle(F.BACKER_FILLET_R).extrude(F.BACKER_FILLET_H + 0.5).translate((0, 0, -0.5)))
    for x, y in PORTS:
        s = s.cut(cq.Workplane("XY").center(x, y).circle(F.BACKER_PORT_D / 2).extrude(T + 1).translate((0, 0, -0.5)))
        s = s.cut(cq.Workplane("XY").center(x, y).circle(F.BACKER_PORT_CB_D / 2).extrude(F.BACKER_PORT_CB_H + 0.5).translate((0, 0, -0.5)))
    for x, y in BOLTS:
        s = s.cut(cq.Workplane("XY").center(x, y).circle(SLEEVE_HOLE_D / 2).extrude(T + 1).translate((0, 0, -0.5)))
    pk, probes = pockets()
    for ref, g, d in pk:
        g2 = g.intersection(O.buffer(1.0))
        for gg in (g2.geoms if g2.geom_type == "MultiPolygon" else [g2]):
            s = s.cut(wp_poly(gg, -0.5, d + 0.5))
    for ref, (x, y) in probes:
        s = s.cut(cq.Workplane("XY").center(x, y).circle(PROBE_D / 2).extrude(T + 1).translate((0, 0, -0.5)))
    return s

def checks():
    O = outline()
    pk, probes = pockets()
    out = {}
    out["pockets"] = len(pk)
    out["deepest pocket (mm)"] = max(d for _, _, d in pk)
    out["backer left over the deepest pocket (mm)"] = T - max(d for _, _, d in pk)
    holes = unary_union([g for _, g, _ in pk] + [Point(0, 0).buffer(F.BACKER_FILLET_R, 128)] +
                        [Point(c).buffer(F.BACKER_PORT_CB_D / 2, 64) for c in PORTS] +
                        [Point(c).buffer(SLEEVE_HOLE_D / 2, 64) for c in BOLTS] +
                        [Point(c).buffer(PROBE_D / 2, 64) for _, c in probes])
    band = Point(0, 0).buffer(F.GASKET_OD / 2, 256).difference(Point(0, 0).buffer(F.GASKET_ID / 2, 256))
    out["contact over the gasket band r 11..13 (%)"] = 100 * band.difference(holes).area / band.area
    out["contact area, whole backer (mm2)"] = O.difference(holes).area
    worst = max((g.intersection(band).area / band.area * 100, r) for r, g, _ in pk)
    out["largest single pocket over the band"] = f"{worst[1]} {worst[0]:.1f} % of the band"
    lug = Polygon(P.OTHER["X2"][1])
    out["backer to the M5 lug's courtyard (mm)"] = O.distance(lug)
    out["boss to an M5 ring terminal (r 6.5 round the lug hole) (mm)"] = O.distance(Point(25.0, 0.0).buffer(6.5))
    out["washer OD over the boss: boss r - washer r (mm)"] = F.BACKER_BOSS_R - F.CLAMP_WASHER_OD / 2
    out["port hole wall to the core bore (mm)"] = F.PORT_R - F.BACKER_PORT_D / 2 - F.BACKER_CORE_R
    out["port counterbore to the fillet counterbore (mm)"] = F.PORT_R - F.BACKER_PORT_CB_D / 2 - F.BACKER_FILLET_R
    tip = F.Z_BACKER_TOP + F.CLAMP_WASHER_T - F.CLAMP_BOLT_L
    out["clamp bolt tip above the collar hole floor (mm)"] = tip - (F.CYL_H - F.HOUSING_CLAMP_HOLE_L)
    out["clamp bolt thread in the 5.7 insert (mm)"] = min(5.7, F.CYL_H - tip)
    out["probe holes"] = ", ".join(r for r, _ in probes)
    # stiffness: plate held at the bolt circle, ring load at the gasket (as cad/lid_plate_check.py);
    # board and backer are stacked, not bonded, so their bending stiffnesses add
    def D(E, t, nu): return E * t ** 3 / (12 * (1 - nu ** 2))
    import numpy as np
    def lift(Dtot, P_, a=F.GLASS_CLAMP_R, bb=(F.GASKET_OD + F.GASKET_ID) / 4, nu=0.3):
        r = np.linspace(0, a, 4001); dr = r[1] - r[0]
        Q = np.where(r > bb, P_ / (2 * np.pi * np.maximum(r, 1e-9)), 0.0)
        f = np.cumsum(-Q / Dtot) * dr
        I = np.cumsum(r * f) * dr
        wp0 = np.where(r > 0, I / np.maximum(r, 1e-9), 0.0)
        wpp0 = np.gradient(wp0, dr)
        C1 = (wpp0[-1] + nu * wp0[-1] / a) / (1 + nu)
        w = np.cumsum(wp0 + C1 * r) * dr; w -= w[-1]
        return abs(w[np.argmin(abs(r - bb))])
    Db = D(20000, F.TOP_PLATE_T, 0.15)
    for E, lab in ((1500, "printed PC, short term (E 1.5 GPa)"), (750, "printed PC, long term (E 0.75 GPa, creep allowance)"),
                   ):
        Dt = Db + D(E, T, 0.35)
        out[f"lift at the gasket, {lab}, 450 / 750 N (um)"] = f"{lift(Dt, 450) * 1000:.0f} / {lift(Dt, 750) * 1000:.0f}"
    out["for reference: 3.2 mm FR-4 plate alone, 450 / 750 N (um)"] = \
        f"{lift(D(20000, 3.2, 0.15), 450) * 1000:.0f} / {lift(D(20000, 3.2, 0.15), 750) * 1000:.0f}"
    return out

def sheet(s, ck):
    fig = plt.figure(figsize=(16.5, 11.7))
    fig.suptitle("SPARK GAP MODULE build 1 - PRINTED BACKER on trigger board RevD (1 off)   Claude 2026-12-04, Recommended; "
                 "not printed", fontsize=11, x=0.02, ha="left")
    O = outline()
    pk, probes = pockets()
    # plan from below (looking up at the face that bears on the board)
    ax = fig.add_axes([0.02, 0.08, 0.46, 0.84]); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("UNDERSIDE (bears on the board), viewed from below: x mirrored", fontsize=9)
    def m(pts): return [(-x, y) for x, y in pts]
    ax.add_patch(MPoly(m(O.exterior.coords), fc="#e0e0e0", ec="#000", lw=1.0))
    band = Point(0, 0).buffer(F.GASKET_OD / 2, 256).difference(Point(0, 0).buffer(F.GASKET_ID / 2, 256))
    ax.add_patch(MPoly(m(band.exterior.coords), fc="#ffcc80", ec="none", alpha=0.6))
    ax.add_patch(Circle((0, 0), F.GASKET_ID / 2, fc="#e0e0e0", ec="none"))
    for ref, g, d in pk:
        g2 = g.intersection(O)
        for gg in (g2.geoms if g2.geom_type == "MultiPolygon" else [g2]):
            if gg.area < 0.05: continue
            ax.add_patch(MPoly(m(gg.exterior.coords), fc="#90caf9", ec="#1565c0", lw=0.5))
        c = g.centroid
        if O.contains(c):
            ax.text(-c.x, c.y, f"{ref}\n{d:.1f}", fontsize=4.6, ha="center", va="center")
    ax.add_patch(Circle((0, 0), F.BACKER_FILLET_R, fc="#bdbdbd", ec="#000", lw=0.5))
    ax.add_patch(Circle((0, 0), F.BACKER_CORE_R, fc="white", ec="#000", lw=0.8))
    for x, y in PORTS:
        ax.add_patch(Circle((-x, y), F.BACKER_PORT_CB_D / 2, fc="#bdbdbd", ec="#000", lw=0.5))
        ax.add_patch(Circle((-x, y), F.BACKER_PORT_D / 2, fc="white", ec="#000", lw=0.6))
    for x, y in BOLTS:
        ax.add_patch(Circle((-x, y), SLEEVE_HOLE_D / 2, fc="white", ec="#000", lw=0.6))
    for ref, (x, y) in probes:
        ax.add_patch(Circle((-x, y), PROBE_D / 2, fc="white", ec="#c62828", lw=0.8))
        ax.text(-x - 3.5, y + 1.6, f"{ref} probe Ø{PROBE_D}", fontsize=5.5, ha="center", color="#c62828")
    ax.text(0, -26.5, "orange: gasket band r 11-13 under the board (the backer must bear here)\n"
            "blue: pockets, label = ref and depth (mm); grey: counterbores (seat fillet 1.2, port epoxy 1.0)",
            ha="center", fontsize=7)
    ax.annotate(f"bore Ø{2 * F.BACKER_CORE_R:.1f} through (trigger pin lead);\ncounterbore Ø{2 * F.BACKER_FILLET_R:.1f} × {F.BACKER_FILLET_H} over the seat\n(seat Ø12 stands 1.0 above the board)",
                xy=(0, 0), xytext=(-12, 22), fontsize=6.5, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.annotate(f"sleeve hole Ø{SLEEVE_HOLE_D:.1f} through (6x on Ø{2 * F.GLASS_CLAMP_R:.0f})", xy=(-BOLTS[0][0], BOLTS[0][1]),
                xytext=(-27, 15), fontsize=6.5, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.annotate(f"port Ø{F.BACKER_PORT_D} through, counterbore Ø{F.BACKER_PORT_CB_D} x {F.BACKER_PORT_CB_H}\n(the port tubes pass up through)",
                xy=(0, PORTS[0][1]), xytext=(6, 21), fontsize=6.5, arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.text(-26.5, 0, "M5 lug side\n(board +x;\nmirrored here)", fontsize=6, ha="center", va="center", color="#555")
    ax.text(26.5, 0, "board −x", fontsize=6, ha="center", color="#555")
    ax.set_xlim(-30, 30); ax.set_ylim(-29, 27)
    # section through x (0 and 180 deg) with the board, gasket, glass, sleeve, washer, bolt
    a2 = fig.add_axes([0.50, 0.50, 0.48, 0.40]); a2.set_aspect("equal"); a2.axis("off")
    a2.set_title("SECTION on the bolt line at 30° (H1), not to scale with the plan (heights in frame z)", fontsize=9)
    zb, zt, zp = F.Z_BACKER_BOT, F.Z_BACKER_TOP, F.Z_TOP_PLATE_BOT
    r_b = F.GLASS_CLAMP_R
    a2.add_patch(Rectangle((0, zp), 26, F.TOP_PLATE_T, fc="#a5d6a7", ec="#000", lw=0.6))
    a2.text(24, zp + 0.3, f"board RevD {F.TOP_PLATE_T} (6 layers)", fontsize=6, ha="right")
    a2.add_patch(Rectangle((F.GASKET_ID / 2, zp - F.GASKET_T), (F.GASKET_OD - F.GASKET_ID) / 2, F.GASKET_T, fc="#424242"))
    a2.text(F.GASKET_OD / 2 + 0.3, zp - 0.8, "FKM gasket", fontsize=6)
    a2.add_patch(Rectangle((F.TUBE_ID_NOM / 2, zp - F.GASKET_T - 5), (F.TUBE_OD - F.TUBE_ID_NOM) / 2, 5, fc="#b3e5fc", ec="#0277bd", lw=0.5))
    a2.add_patch(Rectangle((F.BACKER_CORE_R, zb), F.BACKER_R - F.BACKER_CORE_R, T, fc="#e0e0e0", ec="#000", lw=0.6))
    a2.add_patch(Rectangle((F.BACKER_R, zb), r_b + F.BACKER_BOSS_R - F.BACKER_R, T, fc="#e0e0e0", ec="#000", lw=0.6))
    a2.add_patch(Rectangle((F.BACKER_CORE_R, zb), F.BACKER_FILLET_R - F.BACKER_CORE_R, F.BACKER_FILLET_H, fc="white", ec="#000", lw=0.4))
    a2.add_patch(Rectangle((r_b - SLEEVE_HOLE_D / 2, zb), SLEEVE_HOLE_D, T, fc="white", ec="#000", lw=0.4))
    a2.add_patch(Rectangle((r_b - F.BACKER_SLEEVE_OD / 2, zb), (F.BACKER_SLEEVE_OD - F.BACKER_SLEEVE_ID) / 2, T, fc="#ffd54f", ec="#000", lw=0.4))
    a2.add_patch(Rectangle((r_b + F.BACKER_SLEEVE_ID / 2, zb), (F.BACKER_SLEEVE_OD - F.BACKER_SLEEVE_ID) / 2, T, fc="#ffd54f", ec="#000", lw=0.4))
    a2.add_patch(Rectangle((r_b - F.SPACER_OD / 2, zp - 5), (F.SPACER_OD - F.SPACER_ID) / 2, 5, fc="#ffd54f", ec="#000", lw=0.4))
    a2.add_patch(Rectangle((r_b + F.SPACER_ID / 2, zp - 5), (F.SPACER_OD - F.SPACER_ID) / 2, 5, fc="#ffd54f", ec="#000", lw=0.4))
    a2.add_patch(Rectangle((r_b - F.CLAMP_WASHER_OD / 2, zt), F.CLAMP_WASHER_OD, F.CLAMP_WASHER_T, fc="#9e9e9e", ec="#000", lw=0.4))
    a2.add_patch(Rectangle((r_b - 2.75, zt + F.CLAMP_WASHER_T), 5.5, 3.0, fc="#616161", ec="#000", lw=0.4))
    a2.add_patch(Rectangle((r_b - 1.5, zp - 5), 3.0, zt - zp + 5, fc="#757575", ec="none", alpha=0.6))
    a2.add_patch(Rectangle((0, F.Z_SEAT_FACE), F.SEAT_OD / 2, zp + F.TOP_PLATE_T + 1.0 - F.Z_SEAT_FACE, fc="#c9a227", ec="#000", lw=0.5))
    a2.text(r_b, zt + 4.2, "M3 × 71 socket cap (cut from M3 × 75)\nDIN 9021 washer 3.2 × 9 × 0.8", fontsize=6, ha="center")
    a2.text(r_b + 3.4, zb + T / 2, "brass sleeve\n5.0 × 0.45 × 10.0\n(spacer tube)", fontsize=6, va="center")
    a2.text(r_b + 3.4, zp - 3, "clamp spacer\n(below the board)", fontsize=6, va="center")
    a2.text(F.BACKER_R - 4, zb + T / 2, f"backer {T:.0f}\nPC-FR", fontsize=7, ha="center", va="center")
    a2.text(0.3, F.Z_SEAT_FACE - 1.2, "seat", fontsize=6)
    a2.text(F.TUBE_OD / 2 + 0.3, zp - 4, "glass", fontsize=6, color="#0277bd")
    a2.annotate(f"top z {zt:.2f}", xy=(F.BACKER_R + 1, zt), xytext=(F.BACKER_R + 1.5, zt + 1.5), fontsize=6, arrowprops=dict(arrowstyle="-", lw=0.4))
    a2.annotate(f"board top / backer bottom z {zb:.2f}", xy=(1, zb), xytext=(-12, zb + 6), fontsize=6, arrowprops=dict(arrowstyle="-", lw=0.4))
    a2.set_xlim(-14, 30); a2.set_ylim(zp - 6.5, zt + 6.5)
    # notes and checks
    a3 = fig.add_axes([0.50, 0.02, 0.48, 0.46]); a3.axis("off")
    notes = [
        "MATERIAL: PC-FR, flame-retardant polycarbonate (UL 94 V-0), 100 % infill, printed by PCBWay (Danny 2026-12-07). An insulator:",
        "  no carbon-filled grade (CF is ESD-dissipative; the backer spans BANK+ to BUSBAR). Bake before the first flush.",
        "PRINT: top face down on the bed, so the pockets and counterbores print open, without supports.",
        "  Underside flat within 0.1 mm: check on glass with a feeler gauge.",
        "FIT: conformal-coat the board first (after the seat and the HV harness are on), then fit the backer.",
        "  Sleeves pressed into the bosses, flush with the top. Port tubes up through their holes.",
        "  Bolts: M3 × 71 socket cap with a DIN 9021 washer, through sleeve, board and spacer into the",
        "  collar inserts. Tighten evenly in a star pattern; the board lands on the spacers.",
        "NO GLUE, NO SILICONE: the gasket presses the board up into the backer; nothing bonds them.",
        "HARDWARE (per module): 6 brass sleeves 5.0 × 0.45 × 10.0 (from the clamp-spacer tube),",
        "  6 DIN 9021 M3 washers, 6 M3 × 71 socket caps (replace the 3.2 mm plate's M3 × 62).",
        "",
        "CHECKS (python3 backer.py):",
    ] + [f"  {k}: {v if isinstance(v, str) else round(v, 2)}" for k, v in ck.items()] + [
        "",
        "Gasket force 450-750 N is an estimate (FKM 70-75 A at 33 % squeeze, 3-5 MPa), not a data-sheet value.",
    ]
    a3.text(0, 1, "\n".join(notes), va="top", fontsize=6.6, family="monospace")
    fig.savefig(os.path.join(HERE, "backer_sheet.png"), dpi=110)
    fig.savefig(os.path.join(HERE, "backer_sheet.pdf"))

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    s = solid()
    ck = checks()
    for k, v in ck.items():
        print(f"{k}: {v if isinstance(v, str) else round(v, 3)}")
    vol = s.val().Volume()
    print(f"volume {vol / 1000:.1f} cm3 (about {vol / 1000 * 1.2:.0f} g in PC)")
    cq.exporters.export(s.translate((0, 0, F.Z_BACKER_BOT)), os.path.join(OUT, "backer.step"))
    cq.exporters.export(s, os.path.join(OUT, "backer.stl"), tolerance=0.02, angularTolerance=0.1)
    sheet(s, ck)
