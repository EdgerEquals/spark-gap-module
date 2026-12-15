"""Rev two (diaphragm-seal layout): section through the stack on the XZ plane (y = 0), from frame2.py. Claude, 2026-12-15.
Colours by potential: BANK+ red, OUT orange, ground grey, insulators blue, glass cyan, boards green.
    python3 cad2/section2.py -> cad2/section2.png
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import frame2 as F
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon

BANK, OUT, GND, INS, GLASS, PCB, PRINT = "#d9534f", "#f0a030", "#9aa0a6", "#6fa8dc", "#9fe0f0", "#5cb85c", "#d8d0c0"
fig, ax = plt.subplots(figsize=(13, 11))

def rect(x0, x1, z0, z1, c, lab=None, **kw):
    ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc=c, ec="k", lw=0.6, **kw))
def sym(r0, r1, z0, z1, c, **kw):           # a body of revolution cut on the axis plane: both halves
    rect(-r1, -r0, z0, z1, c, **kw); rect(r0, r1, z0, z1, c, **kw)
def note(x, z, t, tx, tz, ha="left"):
    ax.annotate(t, (x, z), (tx, tz), fontsize=8, ha=ha, va="center", arrowprops=dict(arrowstyle="-", lw=0.5, color="#444"))

# case floor, fan, bottom sink
rect(-62, 190, F.Z_FLOOR - 3, F.Z_FLOOR, PRINT)
rect(-F.FAN_W/2, F.FAN_W/2, F.Z_FAN_BOT, F.Z_FAN_BOT + F.FAN_T, "#555555", alpha=0.35)
rect(-F.SINK_W/2, F.SINK_W/2, -F.SINK_BASE_T, 0, GND)
pitch = 6.0
for k in range(-4, 5):
    x = k * pitch
    rect(x - 0.75, x + 0.75, F.Z_FIN_BOT, -F.SINK_BASE_T, GND)
# pad, slug, collar
rect(-F.PAD_W/2, F.PAD_W/2, 0, F.PAD_T, INS)
rect(-F.SLUG_D/2, F.SLUG_D/2, F.Z_SLUG_BOT, F.Z_SLUG_TOP, BANK)
sym(F.COLLAR_BORE/2, F.COLLAR_OD/2, F.Z_COLLAR_BOT, F.Z_COLLAR_TOP, BANK, alpha=0.55)
# trigger pin bore through slug and post; IN lug tapped hole on +X
rect(-F.TRIG_BORE_D/2, F.TRIG_BORE_D/2, F.TRIG_EXIT_Z - 1.6, F.Z_POST_TOP - F.TRIG_PIN_RECESS, "white")
rect(-F.TRIG_PIN_D/2, F.TRIG_PIN_D/2, F.TRIG_EXIT_Z - 1.6, F.Z_POST_TOP - F.TRIG_PIN_RECESS, "#333333")
rect(F.SLUG_D/2 - 10, F.SLUG_D/2, F.IN_LUG_Z - 2.5, F.IN_LUG_Z + 2.5, "white")
rect(F.SLUG_D/2, F.SLUG_D/2 + 12, F.IN_LUG_Z - 0.5, F.IN_LUG_Z + 0.5, "#b87333")      # lug tongue
# post, glass, gaskets
rect(-F.POST_D/2, F.POST_D/2, F.Z_SLUG_TOP, F.Z_POST_TOP, BANK)
rect(-F.TRIG_BORE_D/2, F.TRIG_BORE_D/2, F.Z_SLUG_TOP, F.Z_POST_TOP - F.TRIG_PIN_RECESS, "white")
rect(-F.TRIG_PIN_D/2, F.TRIG_PIN_D/2, F.Z_SLUG_TOP, F.Z_POST_TOP - F.TRIG_PIN_RECESS, "#333333")
sym(F.GASKET_ID/2, F.GASKET_OD/2, F.Z_SLUG_TOP, F.Z_TUBE_BOT, "#222222")
sym(F.TUBE_ID/2, F.TUBE_OD/2, F.Z_TUBE_BOT, F.Z_TUBE_TOP, GLASS)
sym(F.GASKET_ID/2, F.GASKET_OD/2, F.Z_TUBE_TOP, F.Z_SEAT_BOT, "#222222")
# seat plate, disc gasket, disc, spacer plate (OUT)
sym(F.SEAT_PLATE_HOLE/2, F.SEAT_PLATE_OD/2, F.Z_SEAT_BOT, F.Z_SEAT_TOP, OUT)
sym(F.DISC_GASKET_ID/2, F.DISC_GASKET_OD/2, F.Z_SEAT_TOP, F.Z_DISC_BOT, "#222222")
rect(-F.DISC_OD/2, F.DISC_OD/2, F.Z_DISC_BOT, F.Z_DISC_TOP, "#b04000")
sym(F.DISC_SPAN/2, F.SPACER_PLATE_OD/2, F.Z_DISC_TOP, F.Z_SPACER_TOP, OUT)
rect(-F.BUTTON_D/2, F.BUTTON_D/2, F.Z_DISC_BOT - F.BUTTON_L, F.Z_DISC_BOT, OUT)
# top sink (40 x 40, fins along Y = planes of constant x)
rect(-F.TOP_SINK_W/2, F.TOP_SINK_W/2, F.Z_TOP_SINK_BOT, F.Z_TOP_SINK_BOT + F.TOP_SINK_BASE_T, OUT)
for k in (-3, -2, -1, 1, 2, 3):
    x = k * F.TOP_SINK_FIN_PITCH
    rect(x - F.TOP_SINK_FIN_T/2, x + F.TOP_SINK_FIN_T/2, F.Z_TOP_SINK_BOT + F.TOP_SINK_BASE_T, F.Z_TOP_SINK_FIN_TOP, OUT)
# pushrod, follower, cam, camshaft
rect(-F.PUSHROD_D/2, F.PUSHROD_D/2, F.Z_DISC_TOP, F.Z_DISC_TOP + F.PUSHROD_L, INS)
rect(-5, 5, F.Z_DISC_TOP + F.PUSHROD_L, F.Z_FOLLOWER_TOP - F.FOLLOWER_BRG[1]/2 + 1, PRINT)
ax.add_patch(Circle((0, F.Z_FOLLOWER_TOP - F.FOLLOWER_BRG[1]/2), F.FOLLOWER_BRG[1]/2, fc=GND, ec="k", lw=0.6))
ax.add_patch(Circle((0, F.Z_CAMSHAFT), F.CAM_BASE_R + F.TRAVEL / 2, fc=GND, ec="k", lw=0.6, alpha=0.8))
ax.add_patch(Circle((0, F.Z_CAMSHAFT), F.CAMSHAFT_D/2, fc="#333333", ec="k", lw=0.6))
# trigger board and PEEK tubes / rod at 180 deg
rect(-F.TB_OD/2, -F.TB_HOLE_D/2, F.Z_TB_BOT, F.Z_TB_TOP, PCB); rect(F.TB_HOLE_D/2, F.TB_OD/2, F.Z_TB_BOT, F.Z_TB_TOP, PCB)
xr = -F.ROD_R * math.cos(math.radians(45))
rect(xr - F.PEEK_TUBE_OD/2, xr + F.PEEK_TUBE_OD/2, 0, F.Z_TB_BOT, INS)
rect(xr - F.PEEK_TUBE_OD/2, xr + F.PEEK_TUBE_OD/2, F.Z_TB_TOP, F.Z_SEAT_BOT, INS)
rect(xr - 0.75, xr + 0.75, -F.SINK_BASE_T + 0.0, F.Z_SPACER_TOP + 4, "#555555")
rect(xr - 3.2, xr + 3.2, F.Z_SPACER_TOP, F.Z_SPACER_TOP + 2.4, "#555555")     # nut on its PEEK shoulder washer
# base board beside, on standoffs
rect(F.BB_X0, F.BB_X0 + F.BB_W, F.Z_BB_TOP - 1.6, F.Z_BB_TOP, PCB)
rect(F.BB_X0 + 10, F.BB_X0 + 22, F.Z_BB_TOP, F.Z_BB_TOP + 10, "#3c763d", alpha=0.6)   # MGJ6 envelope (indicative)
# labels
note(0, F.Z_FAN_BOT + 7, "60 mm PWM fan, blowing up (firmware: off when cool, ramps with heat)", 40, -36)
note(20, -15, "bottom heatsink 60 x 60, fins along Y (ground)", 40, -20)
note(18, 0.5, "AlN pad 40 x 40 x 1 (insulator + heat path)", 40, -6)
note(-18, 10, "split collar 30 bore\n(board-to-slug clamp)", -78, 8, ha="right")
note(10, 12, "slug Ø30 x 25, copper (BANK+)", 40, 9)
note(F.SLUG_D/2 + 8, F.IN_LUG_Z, "M5 IN lug (bank lead; CT on it)", 40, 22)
note(-40, 18, "trigger board 100 round, 30.6 hole", -78, 22, ha="right")
note(-23, 30, "PEEK tubes on M3 rods (4 at r 33, 45/135/225/315 deg;\nhard stops); section shows the 135/225 pair projected", -78, 34, ha="right")
note(0, 36, "post Ø10 x 12 + trigger pin", 40, 33)
note(12, 42, "glass 25 x 2 x 20, FKM gaskets 26/22", 40, 42)
note(-28, 50, "seat plate 4 mm Al, hole 22 (OUT)", -78, 49, ha="right")
note(-18, 53.1, "disc CuCrZr 0.25, span 34, on FKM ring 34/40", -78, 54.5, ha="right")
note(4, 44, "button Ø8, lapped to length\n(gap 0.35 at flat, 0.4 travel)", 40, 50)
note(-30, 56, "spacer plate 4 mm (clamps the disc rim)", -78, 60, ha="right")
note(17, 75, "top heatsink 40 x 40 (OUT), thermal tape", 40, 72)
note(1.5, 70, "alumina pushrod Ø4", 40, 64)
note(4, F.Z_FOLLOWER_TOP - 5, "623 follower in a printed fork", 40, F.Z_FOLLOWER_TOP - 3)
note(8, F.Z_CAMSHAFT, "cam (0.4 lift / 300 deg) on 5 mm D-shaft,\n625 bearings in the case walls, 28BYJ-48 at -Y", 40, F.Z_CAMSHAFT + 3)
note(F.BB_X0 + 60, F.Z_BB_TOP, "base board 125 x 80, beside the sink (+X)", 70, -28)
ax.set_xlim(-175, 195); ax.set_ylim(F.Z_FLOOR - 6, F.Z_CAMSHAFT + 16); ax.set_aspect("equal")
ax.set_xlabel("x (mm)"); ax.set_ylabel("z (mm)")
ax.set_title("Spark Gap build 1 rev two (diaphragm seal): section on y = 0, draft 2026-12-15\n"
             "red BANK+, orange OUT, grey ground, blue insulators, cyan glass, green boards", fontsize=10)
ax.grid(True, lw=0.2)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "section2.png")
plt.savefig(out, dpi=130, bbox_inches="tight")
print(out)
