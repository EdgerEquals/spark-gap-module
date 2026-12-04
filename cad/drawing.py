"""Dimensioned part sheet: brass cone and seat (turned), printed carrier. Half-profiles about the axis."""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frame as F
import carrier as C

fig, axes = plt.subplots(1, 4, figsize=(19, 8.5), gridspec_kw={"width_ratios": [1, 1, 1.15, 0.8]})
BR, PR = "#e3c565", "#ffe9a8"

def full(ax, half, col):
    """Mirror a half-profile [(r, z)] to a full section."""
    pts = half + [(-r, z) for r, z in reversed(half)]
    ax.add_patch(MPoly(pts, closed=True, fc=col, ec="#222", lw=0.8))

def hdim(ax, x0, x1, y, text, off=0.6):
    ax.annotate("", xy=(x0, y), xytext=(x1, y), arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text((x0 + x1) / 2, y + off, text, ha="center", fontsize=8)

def vdim(ax, x, y0, y1, text, off=0.5):
    ax.annotate("", xy=(x, y0), xytext=(x, y1), arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text(x + off, (y0 + y1) / 2, text, va="center", fontsize=8, rotation=90)

# ---------------- cone
ax = axes[0]
r5, rs, rt = F.CONE_BASE_D / 2, C.CONE_SHANK_D / 2, F.CONE_TIP_FLAT_D / 2
L, B, H = C.CONE_SHANK_L, C.CONE_BAND_H, C.cone_h
half = [(0, -L), (rs, -L), (rs, 0), (r5, 0), (r5, 0.6), (r5 - 0.5, 0.6), (r5 - 0.5, 1.4), (r5, 1.4), (r5, B), (rt, B + H), (0, B + H)]
full(ax, half, BR)
hdim(ax, -r5, r5, -0.7, "band Ø10.00 ±0.02", off=-0.9)
hdim(ax, -rs, rs, -L - 1.2, "Ø5.00 -0/-0.03 x 4.0 (Loctite 638)")
hdim(ax, -rt, rt, B + H + 0.5, "flat Ø1.5")
vdim(ax, 6.6, -L, 0, f"{L:.1f}")
vdim(ax, 6.6, 0, B, "2.0")
vdim(ax, 6.6, B, B + H, f"{H:.2f}")
ax.text(1.6, B + H / 2 + 0.3, "90° ±0.25° incl.\nRa 0.8 on flank", fontsize=8)
ax.text(-7.6, 1.0, "braid groove\n0.8 w x 0.5 d", fontsize=7.5)
ax.set_title("CONE  brass CZ121 (or C110 copper), turned, 1 off + spares\nflank coaxial with shank within 0.02", fontsize=9)
ax.set_xlim(-9, 9); ax.set_ylim(-8.5, 8.5); ax.set_aspect("equal"); ax.axis("off")
ax.axvline(0, color="#999", lw=0.5, ls="-.")

# ---------------- seat (mates with the cone; soldered into the FR-4 top plate)
ax = axes[1]
R = F.SEAT_OD / 2; hgt = F.SEAT_PROUD + F.TOP_PLATE_T + 1.0; mouth = F.SEAT_CSK_D / 2
# profile: outer cylinder, countersink from the bottom face, 2.2 mm bore through
half = [(1.1, hgt), (R, hgt), (R, 0), (mouth, 0), (1.1, mouth - 1.1)]
for sgn in (1, -1):        # two halves: the 2.2 mm bore runs right through
    ax.add_patch(MPoly([(sgn * r, z) for r, z in half], closed=True, fc=BR, ec="#222", lw=0.8))
hdim(ax, -R, R, hgt + 0.6, "Ø12.00 -0.02/-0.05 (into 12.1 plated hole, soldered)")
hdim(ax, -mouth, mouth, -1.0, "csk mouth Ø10.40, 90° ±0.25° incl.")
vdim(ax, R + 0.8, 0, hgt, f"{hgt:.1f}")
ax.text(-R, hgt - 1.6, f"top 1.0 above plate\nplate {F.TOP_PLATE_T:.2f} (RevD)\n3.0 below plate", fontsize=7.5, ha="left")
ax.text(0.2, mouth + 1.0, "Ø2.2 through\n(alumina sleeve,\n1.0 W pin)", fontsize=7.5)
ax.set_title("SEAT  brass CZ121 (or C110), turned\ncsk coaxial with OD within 0.02; Ra 0.8 in csk", fontsize=9)
ax.set_xlim(-9, 9); ax.set_ylim(-3, 10); ax.set_aspect("equal"); ax.axis("off")
ax.axvline(0, color="#999", lw=0.5, ls="-.")

# ---------------- carrier
ax = axes[2]
Rc = C.CARRIER_OD / 2; Hc = C.CARRIER_H
ax.add_patch(MPoly([(-Rc, 0), (Rc, 0), (Rc, Hc), (-Rc, Hc)], closed=True, fc=PR, ec="#222", lw=0.8))
cav = [(-3.5, 0), (3.5, 0), (3.5, 0.5), (C.INSERT_D / 2, 0.5), (C.INSERT_D / 2, 0.5 + C.INSERT_L + 0.3), (1.2, 0.5 + C.INSERT_L + 0.3),
       (1.2, Hc - C.CONE_SHANK_L - 0.5), (2.55, Hc - C.CONE_SHANK_L - 0.5), (2.55, Hc), (-2.55, Hc), (-2.55, Hc - C.CONE_SHANK_L - 0.5),
       (-1.2, Hc - C.CONE_SHANK_L - 0.5), (-1.2, 0.5 + C.INSERT_L + 0.3), (-C.INSERT_D / 2, 0.5 + C.INSERT_L + 0.3),
       (-C.INSERT_D / 2, 0.5), (-3.5, 0.5)]
ax.add_patch(MPoly(cav, closed=True, fc="white", ec="#222", lw=0.6))
hdim(ax, -Rc, Rc, -1.6, f"Ø{C.CARRIER_OD:.2f}  = measured tube ID − 2.6")
vdim(ax, Rc + 0.8, 0, Hc, f"{Hc:.1f}")
ax.text(3.8, 0.0, "Ø7.0 x 0.5 spring seat", fontsize=7.5)
ax.text(2.0, 2.6, "Ø3.2 x 4.3 for an M2 x 4.0\nbrass heat-set insert", fontsize=7.5)
ax.text(1.5, 7.0, "Ø2.4 through", fontsize=7.5)
ax.text(2.9, Hc - 2.2, "Ø5.10 x 4.5 cone socket", fontsize=7.5)
ax.text(-Rc + 0.2, Hc + 1.0, "keyway 2.2 w x 1.3 d full length (+X)\nbraid groove 2.6 w x 1.2 d full length (−X)\n0.3 chamfers", fontsize=7.5)
ax.set_title("CARRIER  printed (PA12 MJF or PA-CF)\ndry/bake before sealing in argon; insert square to the axis", fontsize=9)
ax.set_xlim(-13, 14); ax.set_ylim(-4, 20); ax.set_aspect("equal"); ax.axis("off")
ax.axvline(0, color="#999", lw=0.5, ls="-.")

# ---------------- differential screw
ax = axes[3]
DL, M3L, M2L = C.D_LEN, C.M3_LEN, C.M2_LEN
prof = [(0, 0), (1.5, 0), (1.5, DL + M3L), (1.0, DL + M3L), (1.0, DL + M3L + M2L), (0, DL + M3L + M2L)]
full(ax, prof, "#b0bec5")
ax.plot([1.25, 1.25], [0, DL], color="#222", lw=0.8)        # the flat (seen edge-on)
for z0, z1, p in ((DL, DL + M3L, 0.5), (DL + M3L, DL + M3L + M2L, 0.4)):
    zz = z0 + 0.3
    while zz < z1 - 0.2:
        ax.plot([-1.5 if p == 0.5 else -1.0, 1.5 if p == 0.5 else 1.0], [zz, zz + p / 2], color="#555", lw=0.3); zz += p
vdim(ax, 2.6, 0, DL, f"{DL:.1f}  Ø3.0, flat to 2.75 (spline)")
vdim(ax, 2.6, DL, DL + M3L, f"{M3L:.1f}  M3 x 0.5-6g")
vdim(ax, 2.6, DL + M3L, DL + M3L + M2L, f"{M2L:.1f}  M2 x 0.4-6g")
ax.set_title("DIFFERENTIAL SCREW  303 stainless, turned\nboth threads right-hand, coaxial within 0.02;\nnet 0.1 mm per turn = 70.7 µm of gap", fontsize=9)
ax.set_xlim(-5, 11); ax.set_ylim(-2, 34); ax.set_aspect("equal"); ax.axis("off")
ax.axvline(0, color="#999", lw=0.5, ls="-.")

fig.suptitle("Spark Gap Module build 1: turned electrodes and printed carrier (Recommended; all dimensions mm; "
             "Claude 2026-11-09)\nWorking gap = axial back-off × sin 45° (0.20 mm back-off ≈ 0.14 mm gap). "
             "Differential 0.5/0.4: 70.7 µm of gap per turn, 0.035 µm per 28BYJ-48 full step, ±0.42 mm of gap range (±6 turns).", fontsize=10)
plt.tight_layout(rect=(0, 0, 1, 0.92))
plt.savefig("parts_sheet_cone_seat_carrier.png", dpi=150)
plt.savefig("parts_sheet_cone_seat_carrier.pdf")
print("ok")
