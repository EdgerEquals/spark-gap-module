"""Spark Gap Module, build 1: shared mechanical frame (single source of truth).

Status: Recommended / Derived (Claude, 2026-11-09). Nothing here is measured.
Every dimension marked CONFIRM must be checked on the real part before ordering.

Coordinates: stack axis = Z through (0, 0). Z = 0 is the TOP surface of the base PCB.
Plan view: +Y is the side away from the stepper's cable housing; the connector tab is on +X.
Units: mm.
"""
from math import hypot

# ---------------- base PCB ----------------
PCB_T = 1.6
PCB_R = 36.0                    # round part of the base PCB (= cylinder flange OD 72)
TAB_X0, TAB_X1 = 20.0, 76.0     # connector tab, rectangle merged with the circle
TAB_X1_REVB = 89.0              # base PCB RevB: tab 13 mm longer for the MGJ6 SIP (Danny 2026-11-25 "Lengthen")
TAB_Y0, TAB_Y1 = -29.0, 29.8     # RevA, RevB
TAB_X0_REVC = 20.0              # base PCB RevC (2026-11-29): tab y -40..+40 from x 20, R4 corners; the outer box grows 125 x 72 -> 125 x 80
TAB_Y0_REVC, TAB_Y1_REVC = -40.0, 40.0
TAB_CORNER_R = 4.0

# cylinder -> PCB -> base fixing: 4 x M3 on a 65 mm circle at 45/135/225/315 deg
CYL_FIX_R = 32.5
CYL_FIX_ANGLES = (45, 135, 225, 315)

# ---------------- stepper (28BYJ-48, 12 V) ----------------
MOT_BODY_D = 28.0               # Supported (vendor listings)
MOT_BODY_H = 19.0               # Supported (vendor listings)
MOT_SHAFT_OFFSET = 8.0          # body centre is at (0, -8): CONFIRM on the part
MOT_EAR_PITCH = 35.0            # Supported (vendor listings)
MOT_EAR_HOLE_D = 4.2
MOT_SHAFT_D = 5.0               # double-D, 3.0 across flats (CONFIRM)
MOT_SHAFT_FLATS = 3.0
MOT_SHAFT_ABOVE_FACE = 10.0     # shaft tip above the mounting face incl. boss: CONFIRM
MOT_HOUSING_REACH = 26.1        # cable housing corner from the axis (Derived estimate): CONFIRM
STANDOFF_L = 20.0               # M3 F-F standoffs, PCB top -> motor ears
STANDOFF_XY = [(+MOT_EAR_PITCH / 2, -MOT_SHAFT_OFFSET), (-MOT_EAR_PITCH / 2, -MOT_SHAFT_OFFSET)]
Z_MOTOR_FACE = STANDOFF_L                       # ears / mounting face
Z_SHAFT_TIP = Z_MOTOR_FACE + MOT_SHAFT_ABOVE_FACE  # 30.0

# ---------------- magnetic coupling ----------------
MAG_D, MAG_T = 12.0, 3.0        # NdFeB, DIAMETRICALLY magnetised (both discs)
OUTER_HUB_D = 16.0
Z_OUTER_MAG_TOP = Z_SHAFT_TIP + 0.5 + MAG_T      # 33.5 (0.5 mm hub floor over shaft tip)
AIR_GAP = 0.5
BARRIER_T = 1.5                 # brass
Z_BARRIER_BOT = Z_OUTER_MAG_TOP + AIR_GAP        # 34.0
Z_BARRIER_TOP = Z_BARRIER_BOT + BARRIER_T        # 35.5
PTFE_WASHER_T = 0.5
Z_INNER_MAG_BOT = Z_BARRIER_TOP + PTFE_WASHER_T  # 36.0
MAG_FACE_GAP = Z_INNER_MAG_BOT - Z_OUTER_MAG_TOP # 2.5 face to face

# ---------------- printed cylinder (motor housing) ----------------
CYL_OD, CYL_ID = 58.0, 54.0
CYL_FLANGE_OD, CYL_FLANGE_T = 72.0, 4.0
CYL_H = Z_BARRIER_BOT                            # 34.0, PCB top to barrier underside
COLLAR_T = 7.0                                   # top collar carrying the glass clamp inserts
COLLAR_BORE_D = 20.0                             # clears the 16 mm outer hub
GLASS_CLAMP_R = 19.0                             # 6 x M3 on a 38 mm circle (spec)
GLASS_CLAMP_N = 6
# housing details (Claude 2026-11-26, Recommended). Printed collar-face-down, so every overhang is 45 deg or bridged by the collar.
HOUSING_DOOR_ANGLES = (90, 270)  # full-height doors (z 0 to the collar): +Y shows the LEDs and reaches J3; -Y clears the
                                 # stepper's cable housing (reach 26.1 against the 27 bore, CONFIRM) and lets its lead out
HOUSING_WINDOW_ANGLES = (0, 180) # windows with a 45 deg V bottom: air, and a 0.9 mm key to the outer hub's M2 grub screw (z 25.5)
HOUSING_OPEN_W = 20.0            # chord width of the doors and windows: 2.5 mm each side of the 15 mm cable housing
HOUSING_WINDOW_Z0 = 12.0         # window V apex; the V meets the straight sides at z 22
HOUSING_SKIRT_Z = 11.0           # 45 deg skirt from the flange rim (r 36, z 4) up to the wall (r 29, z 11)
HOUSING_BOSS_W = 9.0             # fixing bosses at the four 65 mm circle holes, 45 deg tops (z + r <= 44)
HOUSING_INSERT_HOLE_D = 4.0      # M3 x 5.7 heat-set insert (4.6 OD knurl), same part as the carrier bridge
HOUSING_FIX_HOLE_L = 6.5         # flange bosses, blind from below
HOUSING_CLAMP_HOLE_L = 6.0       # collar, blind from the top: floor at z 28, 1 mm above the collar underside
# ---------------- printed base (Claude 2026-11-26, Recommended) ----------------
BASE_R = 52.0                    # round end, concentric with the stack: the base covers the 100 mm top plate's footprint
BASE_X1 = 95.0                   # +X end (board ends at 89)
BASE_CORNER_R = 8.0
BASE_Z0 = -9.6                   # underside; the top is z 0, flush with the board's top face
BASE_RECESS_CLR = 0.3            # board recess = board outline + 0.3, 1.6 deep
BASE_POCKET_D = 3.5              # under every through-hole part (from pcb/export_base_pockets.py); trim leads to 2.5 or less
BASE_HEAD_POCKET = (7.0, 3.5)    # under the motor-standoff screw heads (H5, H6): diameter, depth
BASE_CBORE = (6.5, 3.5)          # housing screws (H1-H4) from below: M3 x 12 socket cap, head 3.5 up into the base
BASE_LIP_Y = ((21.0, 25.5), (-24.7, -21.0))   # two lips over the board's +X edge hold the tab end down
BASE_LIP_X0, BASE_LIP_GAP, BASE_LIP_TOP = 88.0, 0.3, 1.3
BASE_MOUNT = ((-16.0, 44.0), (-16.0, -44.0), (60.0, 44.0), (60.0, -44.0))   # M3 x 5.7 heat-set inserts from below, to screw it down
BASE_MOUNT_HOLE_L = 6.5
BASE_FEET = ((-40.0, 18.0), (-40.0, -18.0), (88.0, 44.0), (88.0, -44.0))   # recesses for 10 mm self-adhesive bumpers
BASE_FOOT = (10.5, 1.0)
BASE_COVER_INSERTS = ((42.0, 44.5), (42.0, -44.5), (84.0, 44.5), (84.0, -44.5))   # M3 x 5.7 heat-set, from the top, for the tab cover
                                 # (RevC 2026-11-29: y +/-34.5 -> +/-44.5, outside the wider board)
# ---------------- tab cover (Danny 2026-11-26 08:41 "Cover"; design Claude, Recommended) ----------------
COVER_R0 = 37.0                  # -X edge: an arc concentric with the stack, 1 mm outside the housing flange (r 36)
COVER_X1 = 94.3                  # +X edge (the base ends at 95; the lips end at 92)
COVER_Y = 42.0                   # +/- edges, on the base top outside the board (RevC board y -40 .. 40; RevB 32.0)
COVER_DECK = (4.0, 6.0)          # deck underside / top; CONFIRM no surface-mount part on the tab stands above 3.5 mm
COVER_SKIRT_T = 1.6              # skirts round the edge, down to z 0 (board top = base top)
COVER_CUT_CLR = 0.4              # cut-outs = part courtyard + 0.4 (J1, J2, J4, J5, J6, J7 and the MGJ6 come up through)
COVER_CUT_REFS = ("J1", "J2", "J4", "J5", "J6", "J7", "J8", "J9", "U6", "D7")   # RevC adds the CT lead (J8), USB-C (J9), fibre receiver; RevD: the receiver is D7 (IF-D91B), was U15
COVER_TP_HOLE = 2.5              # probe holes over TP1-TP6 (2.5 mm: no finger gets in)
COVER_POSTS = ((41.0, 11.5), (60.0, -12.0), (47.0, 34.0), (88.0, 32.0))   # 3 mm posts down to the board (RevC: U10 now sits
                                 # where RevB's (70, 11.5) post was; two more over the wider tab)
COVER_POST_D = 3.0
COVER_BOSS_D = 8.0               # fixing bosses at BASE_COVER_INSERTS: M3 x 8 socket cap, counterbore 6.0 x 3.2

# ---------------- glass section ----------------
PLATE_OD = 46.0                                  # barrier plate and FR-4 top plate
TUBE_OD, TUBE_L = 25.0, 50.0
TUBE_WALL_NOM = 2.0                              # CONFIRM: measure; carrier OD follows the ID
TUBE_ID_NOM = TUBE_OD - 2 * TUBE_WALL_NOM        # 21.0
GASKET_T = 1.0                                   # FKM, compressed thickness, set by the clamp spacers (2026-11-26; was silicone)
Z_TUBE_BOT = Z_BARRIER_TOP + GASKET_T            # 36.5
Z_TUBE_TOP = Z_TUBE_BOT + TUBE_L                 # 86.5
TOP_PLATE_T = 1.68                               # FR-4, trigger board RevD: six layers on the specified stack (5 x 0.28 dielectric,
                                                 # 2 oz outer, 1 oz inner), ordered as 1.6 mm; Danny 2026-12-04 12:31. RevB/RevC: 3.2
Z_TOP_PLATE_BOT = Z_TUBE_TOP + GASKET_T          # 87.5
Z_TOP_PLATE_TOP = Z_TOP_PLATE_BOT + TOP_PLATE_T  # 89.18 (RevD; 90.7 with the 3.2 mm RevC)
# gaskets and clamp (Claude 2026-11-26, Recommended)
GASKET_OD, GASKET_ID = 26.0, 22.0                # FKM rings, standard 26 and 22 mm hollow punches
GASKET_FREE_T = 1.5                              # FKM sheet 1.5 mm, 70-75 Shore A; squeezed to GASKET_T (33 %)
SPACER_OD, SPACER_ID = 5.0, 4.1                  # brass tube 5.0 x 0.45 over each M3 clamp bolt: a hard stop
SPACER_L = TUBE_L + 2 * GASKET_T                 # 52.0; cut each to the measured tube length + 2.0
CLAMP_BOLT_L = 71.0                              # M3 socket cap, under-head length (cut from M3 x 75), DIN 9021 washer under the head on
                                                 # the backer (RevD). RevC: 62.0 (cut from M3 x 65) on the 3.2 mm plate
WASHER_T = 0.5
# printed backer on the trigger board's top face (Danny 2026-12-04 12:19 idea, 12:23 "Y", 12:31 "Y" to pockets): it takes the
# gasket's lift that the 1.6 mm board cannot (cad/lid_plate_check.py), bearing on the board over the gasket; pocketed over the
# top-side parts; brass sleeves at the six bolts carry the bolt load on metal (Claude, Recommended)
BACKER_T = 10.0                                  # printed PC-FR (UL 94 V-0) by PCBWay (Danny 2026-12-07 16:13, 16:19); about 2.5x the 3.2 mm FR-4 plate in bending
BACKER_R = 17.0                                  # disc over the gasket (r 11..13); inside the M5 lug's terminal and the coils
BACKER_BOSS_R = 5.0                              # bosses round the six clamp bolts, under the DIN 9021 washers
BACKER_SLEEVE_OD, BACKER_SLEEVE_ID = 5.0, 4.1    # same brass tube as the clamp spacers, cut to BACKER_T
BACKER_CORE_R = 4.0                              # through bore over the seat for the trigger pin's lead and its potting
BACKER_FILLET_R, BACKER_FILLET_H = 7.25, 1.2     # counterbore underneath: the seat (r 6.0) stands 1.0 above the board, fillet to r 6.5
BACKER_PORT_D = 3.4                              # the gas-port tubes (3.0) pass up through the backer
BACKER_PORT_CB_D, BACKER_PORT_CB_H = 5.6, 1.0    # counterbore underneath for the tube's epoxy fillet
BACKER_POCKET_CLR, BACKER_POCKET_EXTRA = 0.3, 0.5   # pocket = courtyard + 0.3; depth = part height + 0.5
CLAMP_WASHER_T, CLAMP_WASHER_OD = 0.8, 9.0       # DIN 9021 M3 (3.2 x 9 x 0.8) on the backer: bears on the sleeve and the boss
Z_BACKER_BOT = Z_TOP_PLATE_TOP                   # the backer sits on the board's top face
Z_BACKER_TOP = Z_BACKER_BOT + BACKER_T           # 99.18

# ---------------- electrodes ----------------
SEAT_OD = 12.0                   # brass insert, 90 deg countersink facing down
SEAT_PROUD = 3.0                 # how far the seat stands below the top plate
Z_SEAT_FACE = Z_TOP_PLATE_BOT - SEAT_PROUD       # 84.5, countersink mouth
SEAT_CSK_D = 10.4                # countersink mouth diameter
CONE_BASE_D = 10.0               # brass cone, 90 deg point
CONE_TIP_FLAT_D = 1.5
TRIG_PIN_D = 1.0                 # tungsten, in an alumina sleeve on the axis

# ---------------- carrier mechanism ----------------
SCREW = "M3x0.5"                 # plain, captive in the inner hub
SCREW_PITCH = 0.5
CARRIER_CLEAR = 0.6              # diametral clearance to the measured tube ID
GUIDE_SLEEVE_WALL = 1.0          # printed sleeve inside the glass, keyed
CARRIER_OD = TUBE_ID_NOM - 2 * GUIDE_SLEEVE_WALL - 0.6   # 18.4 at the nominal 21.0 ID
INNER_HUB_D = 16.0

if __name__ == "__main__":
    import math
    print(f"magnet face gap {MAG_FACE_GAP:.2f} mm; cylinder height {CYL_H:.1f} mm")
    print(f"tube z {Z_TUBE_BOT:.1f}..{Z_TUBE_TOP:.1f}; top plate z {Z_TOP_PLATE_BOT:.1f}..{Z_TOP_PLATE_TOP:.1f}")
    print(f"carrier OD {CARRIER_OD:.2f} at tube ID {TUBE_ID_NOM:.1f}")
    print(f"gap per screw turn {SCREW_PITCH*math.sin(math.radians(45))*1000:.0f} um; "
          f"per full step (2048/turn) {SCREW_PITCH*math.sin(math.radians(45))/2048*1e3:.3f} um")
    # motor envelope vs cylinder bore
    print(f"motor housing reach {MOT_HOUSING_REACH} vs cylinder inner radius {CYL_ID/2}")

# ---------------- top plate (FR-4 trigger board), Revision 1 additions (Claude 2026-11-09) ----------------
TOP_PLATE_OD = 64.0             # larger than the 46 mm barrier: room for the trigger circuit outside the bolt circle
GLASS_CLAMP_ANGLES = tuple(30 + 60 * k for k in range(6))   # bolts at 30, 90, ... so 0 deg (lug) and 180 deg are clear
BOLT_HOLE_D = 3.4
BOLT_COPPER_KEEPOUT_R = 5.5     # washer 6 mm + 2.5 mm creepage: bolts sit at barrier (BUSBAR) potential
SEAT_HOLE_D = 12.1              # plated, seat soldered in
SEAT_PAD_D = 13.0                # 0.45 mm ring; the pours carry the current. 17 mm would cut the port holes at r 7..10
GASKET_KEEPOUT_R = 14.5         # no vias or holes (other than seat and ports) inside the gasket's outer edge: gas seal
LUG_IN_R, LUG_IN_ANGLE = 25.0, 0.0      # M5 IN lug (BANK+), plated 5.3 mm hole
LUG_HOLE_D, LUG_PAD_D = 5.3, 11.0
PORT_R, PORT_ANGLES = 8.5, (90.0, 270.0)   # flush ports: non-plated 3.0 mm holes, nylon/PTFE tubes epoxied in
PORT_HOLE_D = 3.0
HV_CLEARANCE = 10.0             # creepage from the coil's HV pad to any other copper (routed slot helps)

# ---------------- barrier plate (Claude 2026-11-26, after Danny's "Top": no gas port in the barrier) ----------------
LUG_OUT_ANGLE = 0.0             # M5 OUT lug under the M5 IN lug: both cables leave on +X, the arc loop stays small
LUG_OUT_R = 35.0                # hole centre; the nut (8 AF) and M5 washer clear the 58 mm cylinder below
BARRIER_TAB_W = 14.0            # tab width; it leaves the disc at x 21.9, clear of the +/-30 deg bolt holes (x <= 18.2)
BARRIER_TAB_END_R = 7.0         # full radius round the lug hole
BRAID_PAD = (-10.0, -8.5, -1.2, 1.2)   # x0, x1, y0, y1 on the barrier top, under the guide sleeve's braid slot

# ---------------- top plate RevB: five ZS1052 coils taking turns (Danny 2026-11-09 18:25 "Redesign") ----------------
TOP_PLATE_OD_REVB = 100.0       # Derived from the RevB layout (trigger board RevB); RevA was 64.0
TRIG_COIL_R = 43.5              # coil axis radius (pin 1 .. HV pad); RevB layout
TRIG_COIL_PIN1_DA = 6.0         # pin 1 sits this many degrees past its channel's power column
