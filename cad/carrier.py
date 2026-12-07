"""Spark Gap Module, build 1: carrier mechanism (CadQuery).

    python3 carrier.py  ->  STEP + STL for each part, and a combined section STEP

Parts (all dims from frame.py; Recommended, Claude 2026-11-09):
  carrier        printed in unfilled PA12 by MJF (Danny 2026-12-07 16:27; no carbon fill near the arc): keyed, M3 brass heat-set insert at the bottom, cone socket on top,
                 braid groove opposite the keyway, spring counterbore underneath
  guide_sleeve   printed: sits on the barrier inside the glass, key rib for the carrier, bearing ring for the
                 inner hub, two O-ring grooves (light grip on the glass: stops the sleeve turning, centres it),
                 braid slot down to the barrier
  inner_hub      printed: diametric 12x3 magnet face-down on a PTFE washer, M3 hex-head bolt captive above it
  outer_hub      printed: on the 28BYJ-48 double-D shaft, diametric 12x3 magnet on top, 0.5 mm under the barrier
  cone           turned brass: 90 deg point, 1.5 mm flat tip, 10 mm band (braid soldered here), 5 mm shank
Z positions are absolute stack heights (Z = 0 at the base PCB top).
"""
import os, sys, math
import cadquery as cq
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import frame as F

# ---------------------------------------------------------------- numbers
TUBE_ID = F.TUBE_ID_NOM                    # CONFIRM: measured ID drives everything below
SLEEVE_OD = TUBE_ID - 0.6                  # 20.4
SLEEVE_ID = F.CARRIER_OD + 0.4             # 18.8
CARRIER_OD = F.CARRIER_OD                  # 18.4
ORING_ROOT = SLEEVE_OD - 2 * 0.75          # 18.9 groove root; O-ring 18 x 1.0 (ID x CS)
KEY_W, KEY_H = 1.8, 1.0                    # rib on the sleeve
KEYWAY_W, KEYWAY_D = 2.2, 1.3              # slot in the carrier
BRAID_W, BRAID_D = 2.6, 1.2

Z_HUB_BOT = F.Z_INNER_MAG_BOT              # 36.0 (hub sits on the 0.5 mm PTFE washer)
HUB_BASE_H = 4.0                           # magnet pocket 3.0 + 1.0 floor
HUB_H = HUB_BASE_H                         # (kept for the sleeve bearing ring height)
TOWER_D, TOWER_TOP = 7.0, 52.0             # rotating spline tower on the hub
Z_HUB_TOP = TOWER_TOP
D_BORE_FLOOR = 39.5                        # D-bore floor (0.5 mm over the magnet)

# differential screw: M3 x 0.5 in a fixed nut (sleeve bridge), M2 x 0.4 in the carrier -> 0.1 mm per turn
P_FIXED, P_CARRIER = 0.5, 0.4
TRAVEL_TURNS = 6                           # +/- turns about nominal
SCREW_TRAVEL = TRAVEL_TURNS * P_FIXED      # +/- 3.0 mm of screw travel
D_LEN, M3_LEN, M2_LEN = 9.0, 13.0, 10.4    # D-flat (spline) | M3 x 0.5 | M2 x 0.4
Z_SCREW_BOT = D_BORE_FLOOR + SCREW_TRAVEL  # 42.5 nominal
Z_D_TOP = Z_SCREW_BOT + D_LEN              # 51.5
Z_M3_TOP = Z_D_TOP + M3_LEN                # 64.5
Z_M2_TOP = Z_M3_TOP + M2_LEN               # 74.9
D_TOP_OF_FLAT = Z_SCREW_BOT - SCREW_TRAVEL + D_LEN - 0.1   # 48.4: the screw's round M3 part never reaches the flat
BRIDGE_BOT, BRIDGE_T = 55.5, 6.0           # fixed nut web in the sleeve (M3 x 5.7 brass insert)
BRIDGE_TOP = BRIDGE_BOT + BRIDGE_T         # 61.5

WORK_OFFSET = 0.20                         # axial back-off from "home" at the working gap (~0.14 mm gap)
CONE_APEX = F.Z_SEAT_FACE + (F.SEAT_CSK_D / 2)    # countersink apex (90 deg) = 89.7
CONE_BAND_H, CONE_SHANK_D, CONE_SHANK_L = 2.0, 5.0, 4.0
cone_h_sharp = F.CONE_BASE_D / 2                  # 5.0 for a 90 deg point
cone_h = cone_h_sharp - F.CONE_TIP_FLAT_D / 2     # 4.25 with the flat
Z_CONE_BASE = CONE_APEX - cone_h_sharp - WORK_OFFSET    # 84.5
Z_CARRIER_TOP = Z_CONE_BASE - CONE_BAND_H               # 82.5
Z_CARRIER_BOT = 68.0
CARRIER_H = Z_CARRIER_TOP - Z_CARRIER_BOT               # 14.5
SLEEVE_TOP = 79.0
INSERT_D, INSERT_L = 3.2, 4.0              # M2 heat-set insert in the carrier (e.g. 4.0 long, 3.2 hole)
M3_INSERT_D, M3_INSERT_L = 4.0, 5.7        # M3 heat-set insert in the bridge

# ---------------------------------------------------------------- parts
def carrier():
    c = (cq.Workplane("XY").circle(CARRIER_OD / 2).extrude(CARRIER_H))
    c = c.cut(cq.Workplane("XY").center(CARRIER_OD / 2 - KEYWAY_D / 2 + 0.01, 0).rect(KEYWAY_D, KEYWAY_W).extrude(CARRIER_H))
    c = c.cut(cq.Workplane("XY").center(-(CARRIER_OD / 2 - BRAID_D / 2 + 0.01), 0).rect(BRAID_D, BRAID_W).extrude(CARRIER_H))
    c = c.cut(cq.Workplane("XY").circle(3.5).extrude(0.5))                                   # spring seat (shallow)
    c = c.cut(cq.Workplane("XY").workplane(offset=0.5).circle(INSERT_D / 2).extrude(INSERT_L + 0.3))   # M2 insert
    c = c.cut(cq.Workplane("XY").circle(1.2).extrude(CARRIER_H))                             # M2 screw clearance, through
    c = c.cut(cq.Workplane("XY").workplane(offset=CARRIER_H - CONE_SHANK_L - 0.5).circle(CONE_SHANK_D / 2 + 0.05).extrude(CONE_SHANK_L + 1))
    c = c.edges("%CIRCLE and >Z").chamfer(0.3)
    return c.translate((0, 0, Z_CARRIER_BOT))

def guide_sleeve():
    h = SLEEVE_TOP - F.Z_BARRIER_TOP
    s = cq.Workplane("XY").circle(SLEEVE_OD / 2).circle(SLEEVE_ID / 2).extrude(h)
    # bearing ring for the hub base (bottom 5 mm): ID 16.4
    s = s.union(cq.Workplane("XY").circle(SLEEVE_ID / 2 + 0.01).circle(F.INNER_HUB_D / 2 + 0.2).extrude(HUB_BASE_H + 1.0))
    # fixed-nut bridge: web with an 8 mm boss for the M3 insert, four gas holes
    zb = BRIDGE_BOT - F.Z_BARRIER_TOP
    web = cq.Workplane("XY").workplane(offset=zb).circle(SLEEVE_ID / 2 + 0.01).extrude(BRIDGE_T)
    web = web.cut(cq.Workplane("XY").workplane(offset=zb).circle(M3_INSERT_D / 2).extrude(BRIDGE_T))
    for a in (45, 135, 225, 315):
        web = web.cut(cq.Workplane("XY").workplane(offset=zb).center(6.2 * math.cos(math.radians(a)), 6.2 * math.sin(math.radians(a)))
                      .circle(1.4).extrude(BRIDGE_T))
    web = web.cut(cq.Workplane("XY").workplane(offset=zb + BRIDGE_T - 0.5).circle(3.5).circle(M3_INSERT_D / 2).extrude(0.5))  # spring seat
    s = s.union(web)
    # key rib on +X, from the bridge top to the sleeve top
    rib_x = SLEEVE_ID / 2 - KEY_H / 2
    zr = BRIDGE_TOP - F.Z_BARRIER_TOP
    s = s.union(cq.Workplane("XY").workplane(offset=zr).center(rib_x + 0.05, 0).rect(KEY_H + 0.1, KEY_W).extrude(h - zr))
    # braid slot on -X, from the bottom to above the carrier's lowest position (also notches the bridge)
    s = s.cut(cq.Workplane("XY").center(-(SLEEVE_OD / 2), 0).rect(4.0, 3.2).extrude(Z_CARRIER_BOT + 2.0 - F.Z_BARRIER_TOP))
    for zg in (4.0, h - 4.0):
        s = s.cut(cq.Workplane("XY").workplane(offset=zg - 0.6).circle(SLEEVE_OD / 2 + 1).circle(ORING_ROOT / 2).extrude(1.2))
    for a in (90, 270):        # gas passages through the bearing ring
        s = s.cut(cq.Workplane("XZ").center(0, 2.5).circle(1.0).extrude(SLEEVE_OD, both=True).rotate((0, 0, 0), (0, 0, 1), a))
    return s.translate((0, 0, F.Z_BARRIER_TOP))

def inner_hub():
    hb = cq.Workplane("XY").circle(F.INNER_HUB_D / 2).extrude(HUB_BASE_H)
    hb = hb.union(cq.Workplane("XY").circle(TOWER_D / 2).extrude(TOWER_TOP - Z_HUB_BOT))
    hb = hb.cut(cq.Workplane("XY").circle(F.MAG_D / 2 + 0.05).extrude(F.MAG_T))                 # magnet pocket, open below
    zf = D_BORE_FLOOR - Z_HUB_BOT
    zd = D_TOP_OF_FLAT - Z_HUB_BOT
    dbore = (cq.Workplane("XY").workplane(offset=zf).circle(1.55).extrude(zd - zf)
             .intersect(cq.Workplane("XY").workplane(offset=zf).center(-0.25, 0).rect(3.2, 3.2).extrude(zd - zf)))
    hb = hb.cut(dbore)                                                                                # D bore 3.1 / flat (spline)
    hb = hb.cut(cq.Workplane("XY").workplane(offset=zd).circle(1.6).extrude(TOWER_TOP - D_TOP_OF_FLAT))   # round above: M3 passes
    return hb.translate((0, 0, Z_HUB_BOT))

def diff_screw(turns=0.0):
    """Turned 303 stainless: D-flat 3.0/2.5 (spline into the hub), M3 x 0.5 (fixed nut), M2 x 0.4 (carrier)."""
    z0 = Z_SCREW_BOT + turns * P_FIXED
    d = (cq.Workplane("XY").circle(1.5).extrude(D_LEN)
         .intersect(cq.Workplane("XY").center(-0.25, 0).rect(2.5 + 0.5, 3.2).extrude(D_LEN)))
    sc = d.union(cq.Workplane("XY").workplane(offset=D_LEN).circle(1.5).extrude(M3_LEN))
    sc = sc.union(cq.Workplane("XY").workplane(offset=D_LEN + M3_LEN).circle(1.0).extrude(M2_LEN))
    return sc.translate((0, 0, z0))

def outer_hub():
    z_bot = F.Z_MOTOR_FACE + 2.5
    h = F.Z_OUTER_MAG_TOP - z_bot
    o = cq.Workplane("XY").circle(F.OUTER_HUB_D / 2).extrude(h)
    bore_l = F.Z_SHAFT_TIP - z_bot
    dd = (cq.Workplane("XY").circle(F.MOT_SHAFT_D / 2 + 0.05).extrude(bore_l)
          .intersect(cq.Workplane("XY").rect(F.MOT_SHAFT_FLATS + 0.05, 10).extrude(bore_l)))
    o = o.cut(dd)
    o = o.cut(cq.Workplane("XY").workplane(offset=h - F.MAG_T).circle(F.MAG_D / 2 + 0.05).extrude(F.MAG_T))
    o = o.cut(cq.Workplane("YZ").workplane(offset=0).center(0, 3.0).circle(0.8).extrude(10))    # M2 grub screw onto a flat
    return o.translate((0, 0, z_bot))

def cone():
    c = cq.Workplane("XY").circle(CONE_SHANK_D / 2).extrude(CONE_SHANK_L).translate((0, 0, -CONE_SHANK_L))
    c = c.union(cq.Workplane("XY").circle(F.CONE_BASE_D / 2).extrude(CONE_BAND_H))
    tip = (cq.Workplane("XY").workplane(offset=CONE_BAND_H).circle(F.CONE_BASE_D / 2)
           .workplane(offset=cone_h).circle(F.CONE_TIP_FLAT_D / 2).loft())
    c = c.union(tip)
    c = c.cut(cq.Workplane("XY").workplane(offset=0.6).circle(F.CONE_BASE_D / 2 + 1).circle(F.CONE_BASE_D / 2 - 0.5).extrude(0.8))  # braid wrap groove
    return c.translate((0, 0, Z_CARRIER_TOP))

def seat():
    """Reference only: 12 mm brass seat with 90 deg countersink facing down and the trigger-pin bore."""
    body_h = F.SEAT_PROUD + F.TOP_PLATE_T + 1.0
    s = cq.Workplane("XY").circle(F.SEAT_OD / 2).extrude(body_h)
    csk = cq.Workplane("XY").circle(F.SEAT_CSK_D / 2).workplane(offset=F.SEAT_CSK_D / 2).circle(0.01).loft()
    s = s.cut(csk)
    s = s.cut(cq.Workplane("XY").circle(1.1).extrude(body_h))     # alumina sleeve for the 1 mm tungsten pin
    return s.translate((0, 0, F.Z_SEAT_FACE))

PARTS = {"carrier": carrier, "guide_sleeve": guide_sleeve, "inner_hub": inner_hub, "diff_screw": diff_screw,
         "outer_hub": outer_hub, "cone": cone, "seat_ref": seat}

if __name__ == "__main__":
    import os
    os.makedirs("out", exist_ok=True)
    solids = {}
    for name, fn in PARTS.items():
        sh = fn()
        solids[name] = sh
        cq.exporters.export(sh, f"out/{name}.step")
        cq.exporters.export(sh, f"out/{name}.stl", tolerance=0.02, angularTolerance=0.1)
        bb = sh.val().BoundingBox()
        print(f"{name:13s} OD {bb.xlen:6.2f}  z {bb.zmin:6.2f}..{bb.zmax:6.2f}  vol {sh.val().Volume():8.1f} mm3")
    # interference checks between neighbours
    pairs = [("carrier", "guide_sleeve"), ("inner_hub", "guide_sleeve"), ("cone", "carrier"), ("cone", "seat_ref"),
             ("carrier", "inner_hub"), ("diff_screw", "inner_hub"), ("diff_screw", "cone")]
    for a, b in pairs:
        v = solids[a].intersect(solids[b]).val().Volume() if solids[a].intersect(solids[b]).vals() else 0.0
        print(f"overlap {a} / {b}: {v:.3f} mm3")
    print(f"Z: hub {Z_HUB_BOT}..{Z_HUB_TOP}, bridge {BRIDGE_BOT}..{BRIDGE_TOP}, carrier {Z_CARRIER_BOT}..{Z_CARRIER_TOP}, cone base {Z_CONE_BASE:.2f}")
    # travel checks at both ends: screw moves 0.5/turn, carrier 0.1/turn
    for t in (-TRAVEL_TURNS, 0, TRAVEL_TURNS):
        zs = Z_SCREW_BOT + t * P_FIXED; zc = Z_CARRIER_BOT + t * (P_FIXED - P_CARRIER)
        d_top, m3_top, m2_top = zs + D_LEN, zs + D_LEN + M3_LEN, zs + D_LEN + M3_LEN + M2_LEN
        ins_bot, ins_top = zc + 0.5, zc + 0.5 + INSERT_L
        print(f"turns {t:+d}: screw bot {zs:.1f} (floor {D_BORE_FLOOR}), D engaged {min(d_top, D_TOP_OF_FLAT) - zs:.1f} mm, "
              f"D top {d_top:.1f} < bridge {BRIDGE_BOT}: {d_top < BRIDGE_BOT}, M3 spans nut: {zs + D_LEN <= BRIDGE_BOT and m3_top >= BRIDGE_TOP}, "
              f"M3 top {m3_top:.1f} < carrier bot {zc:.2f}: {m3_top < zc}, M2 in insert: {m3_top <= ins_bot and m2_top >= ins_top}, "
              f"M2 top {m2_top:.1f} < socket bottom {zc + CARRIER_H - CONE_SHANK_L - 0.5:.1f}: {m2_top < zc + CARRIER_H - CONE_SHANK_L - 0.5}")
    print(f"gap per turn {(P_FIXED - P_CARRIER) * math.sin(math.radians(45)) * 1000:.1f} um, per full step "
          f"{(P_FIXED - P_CARRIER) * math.sin(math.radians(45)) / 2048 * 1e6:.1f} nm; gap range +/- "
          f"{TRAVEL_TURNS * (P_FIXED - P_CARRIER) * math.sin(math.radians(45)):.2f} mm about the working point")
