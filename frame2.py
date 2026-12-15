"""Spark Gap Module, build 1 rev two: diaphragm-seal layout. Shared mechanical frame (single source of truth).

Claude, 2026-12-15. Status: Recommended / Derived unless a line names Danny's decision. Nothing here is measured.
Layout adopted by Danny 2026-12-11 10:06 (Drive note "Spark Gap update 2026-12-11 - disc seal and slug layout") and
refined 2026-12-15 16:41-17:18 (docs/DECISIONS_pending_2026-11-30.md): cam drive, 0.4 mm travel on a flat disc, slug
sealed to the glass, AlN pad to a grounded sink with a firmware fan, trigger board 100 mm round clamped to the slug,
base board beside the sink, gas in through the slug and out through the top.
Rev one (frame.py, moving cone on a carrier) is kept unchanged for the record.

Coordinates: stack axis = Z through (0, 0). Z = 0 is the TOP face of the bottom heatsink's base (under the AlN pad).
+X is toward the base board (beside the sink). Units: mm. CONFIRM = check on the real part before ordering.

Potentials: SLUG, bottom post, trigger board (floats) = BANK+ (IN). Seat plate, disc, top button, spacer plate, top
heatsink = OUT. Bottom heatsink, tie rods, camshaft, motor, case hardware = ground. Glass, AlN pad and the PEEK parts
are the insulators between them.
"""
import math

# ---------------- bottom heatsink and fan (Danny 17:08: sized for clean firing, firmware caps ring mode) ----------------
SINK_W = 60.0                    # stock extruded aluminium, cut to 60 x 60; part number Open
SINK_BASE_T = 6.0                # base under the pad (z -6 .. 0)
SINK_FIN_H = 20.0                # fins point down (z -26 .. -6), run along Y so the air leaves at +/-Y, not toward the base board
FAN_W, FAN_T = 60.0, 15.0        # 12 V 4-wire PWM fan under the fins, blowing up (z -41 .. -26); Danny 16:50: firmware-controlled
FAN_INLET_GAP = 10.0             # fan underside to the case floor grille
Z_SINK_TOP = 0.0
Z_FIN_BOT = -SINK_BASE_T - SINK_FIN_H               # -26
Z_FAN_BOT = Z_FIN_BOT - FAN_T                       # -41
Z_FLOOR = Z_FAN_BOT - FAN_INLET_GAP                 # -51, case floor (inner face)

# ---------------- AlN pad (insulator and heat path; Danny 16:45 "sounds ok") ----------------
PAD_W, PAD_T = 40.0, 1.0         # AlN (or alumina) plate 40 x 40 x 1.0, thermal grease both faces
Z_PAD_TOP = Z_SINK_TOP + PAD_T   # 1.0

# ---------------- slug (BANK+), sealed to the glass on its own (Danny 16:45) ----------------
SLUG_D, SLUG_L = 30.0, 25.0      # stock copper rod (C110 or CuCrZr), cut and faced; the glass and its gasket sit on its top face
Z_SLUG_BOT = Z_PAD_TOP           # 1.0
Z_SLUG_TOP = Z_SLUG_BOT + SLUG_L # 26.0
# drillings (no lathe work): axial trigger-pin bore on the axis, radial exits above the trigger board
TRIG_BORE_D = 2.2                # alumina sleeve (2.2 OD) round the 1.0 tungsten pin, as rev one
TRIG_EXIT_Z, TRIG_EXIT_ANGLE = 21.0, 180.0   # radial bore for the trigger lead's alumina sleeve (-X), 3.2 mm
TRIG_EXIT_D = 3.2
GAS_IN_R, GAS_IN_ANGLE = 7.5, 270.0           # axial gas hole between the post (r 5) and the gasket (r 11), from the face down
GAS_IN_D = 1.5
GAS_IN_EXIT_Z = 23.0                         # meets a radial hole from the side holding a 3 mm copper tube stub
GAS_STUB_OD = 3.0
IN_LUG_Z, IN_LUG_ANGLE = 22.5, 0.0           # M5 tapped radial hole for the bank's IN lead (+X, toward the bank cable); CT on that lead
IN_LUG_THREAD = "M5"

# ---------------- bottom electrode post (BANK+) ----------------
POST_D, POST_L = 10.0, 12.0      # stock rod soldered to the slug's face; arc face lapped flat; trigger pin on the axis, recessed 0.4
Z_POST_TOP = Z_SLUG_TOP + POST_L # 38.0
TRIG_PIN_D, TRIG_PIN_RECESS = 1.0, 0.4

# ---------------- glass and gaskets (as rev one: borosilicate 25 x 2, FKM 26/22 rings) ----------------
TUBE_OD, TUBE_WALL = 25.0, 2.0   # CONFIRM wall
TUBE_ID = TUBE_OD - 2 * TUBE_WALL   # 21.0
TUBE_L = 20.0                    # rev one 50; the gap now sits mid-tube (post 12, button about 14.65)
GASKET_OD, GASKET_ID = 26.0, 22.0
GASKET_FREE_T, GASKET_T = 1.5, 1.0
Z_TUBE_BOT = Z_SLUG_TOP + GASKET_T     # 27.0
Z_TUBE_TOP = Z_TUBE_BOT + TUBE_L      # 47.0
Z_SEAT_BOT = Z_TUBE_TOP + GASKET_T    # 48.0

# ---------------- top: seat plate, disc gasket, disc, spacer plate (all OUT) ----------------
SEAT_PLATE_T, SEAT_PLATE_OD = 4.0, 74.0   # laser-cut aluminium, hole = gasket ID so the glass gasket seals on it
SEAT_PLATE_HOLE = GASKET_ID               # 22.0
Z_SEAT_TOP = Z_SEAT_BOT + SEAT_PLATE_T    # 52.0
DISC_GASKET_OD, DISC_GASKET_ID = 40.0, 34.0   # FKM ring, 1.5 -> 1.0; its bore sets the disc's free span (Danny 12-11: 30-35);
                                          # 3 mm wide: about 1 kN at 3 MPa, so three M3 rods hold it
DISC_GASKET_T = 1.0
DISC_T, DISC_OD = 0.25, 44.0              # CuCrZr (C18150), laser-cut or punched (Danny 16:49)
DISC_SPAN = DISC_GASKET_ID                # 34.0
Z_DISC_BOT = Z_SEAT_TOP + DISC_GASKET_T   # 53.0
Z_DISC_TOP = Z_DISC_BOT + DISC_T          # 53.25
SPACER_PLATE_T, SPACER_PLATE_OD = 4.0, 74.0   # laser-cut aluminium, bore = DISC_SPAN, clamps the disc's rim; 4 mm so it
                                          # stays flat between three rods
Z_SPACER_TOP = Z_DISC_TOP + SPACER_PLATE_T   # 57.25
STOP_RING_L = DISC_GASKET_T + DISC_T      # 1.25: brass ring at each rod between seat plate and spacer plate (hard stop)

# ---------------- top electrode button (OUT), soldered to the disc's underside (Danny 16:49) ----------------
BUTTON_D = 8.0                   # stock rod; smaller than the post to keep the disc's centre boss small (stiffness)
GAP_AT_FLAT = 0.35               # starting gap with the disc flat; set at assembly by lapping the button to length (Danny 17:18)
BUTTON_L = Z_DISC_BOT - (Z_POST_TOP + GAP_AT_FLAT)   # 14.65 nominal; cut long, lap to the measured stack
TRAVEL = 0.40                    # cam lift = gap travel (Danny 17:18), downward from flat; touch-off finds zero

# ---------------- top heatsink (OUT): stuck to the spacer plate with thermal tape; cools the top electrode ----------------
TOP_SINK_W, TOP_SINK_BASE_T, TOP_SINK_FIN_H = 40.0, 5.0, 20.0   # stock 40 x 40 (inside the rods); fins along Y (vertical planes)
                                 # Open: natural convection only (estimate 60-90 C at 2-4 W) or air from the fan
TOP_SINK_FIN_T, TOP_SINK_FIN_PITCH = 1.5, 6.0                   # CONFIRM on the chosen extrusion; the pushrod passes the centre gap
Z_TOP_SINK_BOT = Z_SPACER_TOP              # 57.25
Z_TOP_SINK_FIN_TOP = Z_TOP_SINK_BOT + TOP_SINK_BASE_T + TOP_SINK_FIN_H   # 82.25

# ---------------- tie rods (ground) and spacers ----------------
ROD_R = 33.0                     # four rods: inside the 60 mm bottom sink, outside the 40 x 40 top sink's corners, the disc gasket
                                 # (r 20) and the collar (r 22.5)
ROD_ANGLES = (45.0, 135.0, 225.0, 315.0)   # IN lug at 0, trigger exit at 180 (20 kV lead 23 mm from the nearest rod), gas at 270
ROD_THREAD = "M3"                # steel studs, tapped 6 deep into the bottom sink's base (drill and tap: the only threads besides IN)
PEEK_TUBE_OD, PEEK_TUBE_ID = 6.0, 3.2   # insulating hard stops: sink -> trigger board -> seat plate
PEEK_SLEEVE_OD = 5.0             # through the seat plate and spacer plate: rod (ground) insulated from OUT parts
TOP_WASHER = "PEEK shoulder washer M3 + steel washer + M3 nut on the spacer plate"

# ---------------- trigger board (BANK+), 100 mm round (Danny 17:05) ----------------
TB_OD, TB_T = 100.0, 1.68
TB_HOLE_D = 30.6                 # slug clearance
Z_TB_BOT = 17.0                  # B-side parts (<= 3 mm) stand 14 mm above the sink's top face
Z_TB_TOP = Z_TB_BOT + TB_T       # 16.68
PEEK_A_L = Z_TB_BOT - Z_SINK_TOP              # 15.0
PEEK_B_L = Z_SEAT_BOT - Z_TB_TOP              # 31.32; cut to the measured glass stack (hard stop for the glass gaskets)
COLLAR_BORE, COLLAR_OD, COLLAR_W = 30.0, 45.0, 13.0   # bottom face 4 mm above the grounded sink   # board-to-slug joint (Danny 16:58 "clamp"): stock split collar under the
Z_COLLAR_TOP = Z_TB_BOT                               # board, its face on the board's bottom BANK+ ring. Open: see the note
Z_COLLAR_BOT = Z_COLLAR_TOP - COLLAR_W                # 4.0

# ---------------- cam drive (Danny 16:41 cam, 16:48 no belt, 17:18 0.4 mm) ----------------
PUSHROD_D = 4.0                  # alumina rod: insulates OUT from the grounded cam and breaks the heat path
FOLLOWER_BRG = (3.0, 10.0, 4.0)  # 623ZZ on an M3 pin in a printed fork on the pushrod's top
CAM_BASE_R, CAM_T = 10.0, 3.0    # laser-cut steel, spiral rise of TRAVEL over 300 deg, flat dwell back
CAM_RISE_DEG = 300.0
Z_FOLLOWER_TOP = Z_TOP_SINK_FIN_TOP + 2.0 + FOLLOWER_BRG[1]   # follower bearing top, 2 mm above the fins
Z_CAMSHAFT = Z_FOLLOWER_TOP + CAM_BASE_R                      # camshaft axis (along Y)
CAMSHAFT_D = 5.0                 # stock 5 mm D-shaft; 625ZZ bearings (5 x 16 x 5) in the case walls at +/-Y
CAM_BRG = (5.0, 16.0, 5.0)
MOTOR = "28BYJ-48 12 V on the -Y case wall, shaft on the camshaft axis, stock 5-5 mm coupler"
MOT_BODY_D, MOT_BODY_H, MOT_SHAFT_OFFSET = 28.0, 19.0, 8.0
PUSHROD_L = (Z_FOLLOWER_TOP - FOLLOWER_BRG[1] / 2 - 4.0) - Z_DISC_TOP   # to the fork's underside

# ---------------- base board (Danny 16:54: beside the sink, 125 x 80 kept) ----------------
BB_W, BB_H = 125.0, 80.0
BB_X0 = TB_OD / 2 + 8.0          # its -X edge 8 mm outside the trigger board's rim
Z_BB_TOP = Z_FLOOR + 8.0 + 1.6   # on 8 mm standoffs from the case floor

def per_step_um(lift=TRAVEL, deg=CAM_RISE_DEG, steps=2048):
    return lift / (steps * deg / 360.0) * 1000.0

if __name__ == "__main__":
    print(f"slug z {Z_SLUG_BOT}..{Z_SLUG_TOP}; post top {Z_POST_TOP}; glass {Z_TUBE_BOT}..{Z_TUBE_TOP}; seat plate {Z_SEAT_BOT}..{Z_SEAT_TOP}")
    print(f"disc {Z_DISC_BOT}..{Z_DISC_TOP}, span {DISC_SPAN}; button length {BUTTON_L:.2f}; top sink fins to {Z_TOP_SINK_FIN_TOP}")
    print(f"camshaft z {Z_CAMSHAFT}; pushrod length {PUSHROD_L:.1f}; {per_step_um():.3f} um per full step")
    print(f"PEEK tubes A {PEEK_A_L}, B {PEEK_B_L:.2f}; collar z {Z_COLLAR_BOT}..{Z_COLLAR_TOP}")
    print(f"rod to slug air {ROD_R - SLUG_D/2 - 1.5:.1f}; rod tube to collar {ROD_R - COLLAR_OD/2 - PEEK_TUBE_OD/2:.1f}")
    for a in ROD_ANGLES:
        x, y = ROD_R*math.cos(math.radians(a)), ROD_R*math.sin(math.radians(a))
        print(f"rod {a:.0f}: ({x:.1f}, {y:.1f}) outside top sink: {max(abs(x), abs(y)) - 1.5 > TOP_SINK_W/2}")
