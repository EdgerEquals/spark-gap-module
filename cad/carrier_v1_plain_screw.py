"""Spark Gap Module, build 1: carrier mechanism (CadQuery).

    python3 carrier.py  ->  STEP + STL for each part, and a combined section STEP

Parts (all dims from frame.py; Recommended, Claude 2026-11-09):
  carrier        printed (PA12 MJF suggested): keyed, M3 brass heat-set insert at the bottom, cone socket on top,
                 braid groove opposite the keyway, spring counterbore underneath
  guide_sleeve   printed: sits on the barrier inside the glass, key rib for the carrier, bearing ring for the
                 inner hub, two O-ring grooves (light grip on the glass: stops the sleeve turning, centres it),
                 braid slot down to the barrier
  inner_hub      printed: diametric 12x3 magnet face-down on a PTFE washer, M3 hex-head bolt captive above it
  outer_hub      printed: on the 28BYJ-48 double-D shaft, diametric 12x3 magnet on top, 0.5 mm under the barrier
  cone           turned brass: 90 deg point, 1.5 mm flat tip, 10 mm band (braid soldered here), 5 mm shank
Z positions are absolute stack heights (Z = 0 at the base PCB top).
"""
import sys, math
import cadquery as cq
sys.path.insert(0, "/home/claude/sg")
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
HUB_H = 8.0
Z_HUB_TOP = Z_HUB_BOT + HUB_H              # 44.0
WORK_OFFSET = 0.20                         # axial back-off from "home" at the working gap (~0.14 mm gap)
CONE_APEX = F.Z_SEAT_FACE + (F.SEAT_CSK_D / 2)    # countersink apex (90 deg) = 89.7
CONE_BAND_H, CONE_SHANK_D, CONE_SHANK_L = 2.0, 5.0, 6.0
cone_h_sharp = F.CONE_BASE_D / 2                  # 5.0 for a 90 deg point
cone_h = cone_h_sharp - F.CONE_TIP_FLAT_D / 2     # 4.25 with the flat
Z_CONE_BASE = CONE_APEX - cone_h_sharp - WORK_OFFSET    # 84.5
Z_CARRIER_TOP = Z_CONE_BASE - CONE_BAND_H               # 82.5
CARRIER_H = 30.0
Z_CARRIER_BOT = Z_CARRIER_TOP - CARRIER_H               # 52.5
SLEEVE_TOP = 72.0
INSERT_D, INSERT_L = 4.0, 5.7              # M3 heat-set insert (e.g. 5.7 mm long, 4.0 mm hole)

# ---------------------------------------------------------------- parts
def carrier():
    c = (cq.Workplane("XY").circle(CARRIER_OD / 2).extrude(CARRIER_H))
    # keyway on +X, braid groove on -X, full length
    c = c.cut(cq.Workplane("XY").center(CARRIER_OD / 2 - KEYWAY_D / 2 + 0.01, 0).rect(KEYWAY_D, KEYWAY_W).extrude(CARRIER_H))
    c = c.cut(cq.Workplane("XY").center(-(CARRIER_OD / 2 - BRAID_D / 2 + 0.01), 0).rect(BRAID_D, BRAID_W).extrude(CARRIER_H))
    # bottom: spring counterbore 7 x 2, then heat-set insert hole, then screw clearance bore
    c = c.cut(cq.Workplane("XY").circle(3.5).extrude(2.0))
    c = c.cut(cq.Workplane("XY").workplane(offset=2.0).circle(INSERT_D / 2).extrude(INSERT_L + 0.3))
    c = c.cut(cq.Workplane("XY").circle(1.75).extrude(20.0))
    # top: cone shank socket
    c = c.cut(cq.Workplane("XY").workplane(offset=CARRIER_H - CONE_SHANK_L - 0.5).circle(CONE_SHANK_D / 2 + 0.05).extrude(CONE_SHANK_L + 1))
    # small chamfer top and bottom
    c = c.edges("%CIRCLE and >Z").chamfer(0.3)
    return c.translate((0, 0, Z_CARRIER_BOT))

def guide_sleeve():
    h = SLEEVE_TOP - F.Z_BARRIER_TOP
    s = cq.Workplane("XY").circle(SLEEVE_OD / 2).circle(SLEEVE_ID / 2).extrude(h)
    # bearing ring for the inner hub (bottom 9 mm): ID 16.4
    s = s.union(cq.Workplane("XY").circle(SLEEVE_ID / 2 + 0.01).circle(F.INNER_HUB_D / 2 + 0.2).extrude(HUB_H + 1.0))
    # key rib on +X, from above the hub to the top
    rib_x = SLEEVE_ID / 2 - KEY_H / 2
    s = s.union(cq.Workplane("XY").workplane(offset=HUB_H + 1.0).center(rib_x + 0.05, 0).rect(KEY_H + 0.1, KEY_W).extrude(h - HUB_H - 1.0))
    # braid slot on -X, bottom to 26 mm up
    s = s.cut(cq.Workplane("XY").center(-(SLEEVE_OD / 2), 0).rect(4.0, 3.2).extrude(26.0))
    # two O-ring grooves (0.75 deep x 1.2 wide)
    for zg in (4.0, h - 4.0):
        s = s.cut(cq.Workplane("XY").workplane(offset=zg - 0.6).circle(SLEEVE_OD / 2 + 1).circle(ORING_ROOT / 2).extrude(1.2))
    # gas passages through the bearing ring so the hub space isn't a dead pocket
    for a in (90, 270):
        s = s.cut(cq.Workplane("XZ").workplane(offset=0).center(0, 3.0).circle(1.0).extrude(SLEEVE_OD, both=True)
                  .rotate((0, 0, 0), (0, 0, 1), a))
    return s.translate((0, 0, F.Z_BARRIER_TOP))

def inner_hub():
    hb = cq.Workplane("XY").circle(F.INNER_HUB_D / 2).extrude(HUB_H)
    hb = hb.cut(cq.Workplane("XY").circle(F.MAG_D / 2 + 0.05).extrude(F.MAG_T))                    # magnet pocket, open below
    hb = hb.cut(cq.Workplane("XY").workplane(offset=F.MAG_T).polygon(6, 5.6 / math.cos(math.radians(30))).extrude(2.2))  # M3 hex head 5.5 AF x 2
    hb = hb.cut(cq.Workplane("XY").circle(1.65).extrude(HUB_H))                                        # M3 shank
    hb = hb.cut(cq.Workplane("XY").workplane(offset=HUB_H - 1.5).circle(3.2).extrude(1.5))             # spring seat
    return hb.translate((0, 0, Z_HUB_BOT))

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

PARTS = {"carrier": carrier, "guide_sleeve": guide_sleeve, "inner_hub": inner_hub,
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
    pairs = [("carrier", "guide_sleeve"), ("inner_hub", "guide_sleeve"), ("cone", "carrier"), ("cone", "seat_ref"), ("carrier", "inner_hub")]
    for a, b in pairs:
        v = solids[a].intersect(solids[b]).val().Volume() if solids[a].intersect(solids[b]).vals() else 0.0
        print(f"overlap {a} / {b}: {v:.3f} mm3")
    print(f"Z: hub {Z_HUB_BOT}..{Z_HUB_TOP}, carrier {Z_CARRIER_BOT}..{Z_CARRIER_TOP}, cone base {Z_CONE_BASE:.2f}, apex {CONE_APEX:.2f}")
    print(f"spring space hub top -> carrier bottom: {Z_CARRIER_BOT - Z_HUB_TOP:.1f} mm (+ 1.5 + 2.0 counterbores)")
