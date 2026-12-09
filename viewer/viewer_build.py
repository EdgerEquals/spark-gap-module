"""Spark Gap Module build 1: assemble every drawn part in place, check them against each other, and write the viewer's
model file (same binary format as the Knob Module CAD viewer). Claude, 2026-11-26.
File revision 1 (2026-11-29): item numbers, exploded offsets and balloon anchors from items_build1.py; bolts, nuts and
inserts split so each explodes on its own.
File revision 4 (2026-12-09): trigger board RevE (thermistors RT1 at the seat, RT2 at T2).
File revision 3 (2026-12-08): base board RevD (D7 IF-D91B at U15's place). File revision 2 (2026-12-07): base board RevC and trigger board RevD (1.68 mm, six layers) from pcb/export_viewer_boards.py;
the printed backer (cad/backer.py) with its six brass sleeves; clamp bolts M3 x 71 on DIN 9021 washers on the backer.

    python3 viewer_build.py  ->  model.bin, model.txt (base64 of gzip), clashes.txt

Frame coordinates throughout (z up the stack, +X toward the base board's tab). The viewer is y-up, so each vertex is
written as (y, z, x): a pure rotation, so the viewer's x / y / z read as frame y / z / x and the page relabels them.
Board parts are envelopes: courtyard box x nominal package height (marked as such in each part's material line).
"""
import os, sys, math, json, gzip, base64, struct, time, itertools
import cadquery as cq
HERE = os.path.dirname(os.path.abspath(__file__))
SG = os.path.dirname(HERE)
sys.path.insert(0, SG); sys.path.insert(0, os.path.join(SG, "cad"))
import frame as F
import carrier as C
import barrier as B
import housing as HS
import base as BS
import cover as CV
import base_pockets as BP
import backer as BK
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE, TopAbs_REVERSED
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp

def ring(od, idd, z0, h, x=0.0, y=0.0):
    w = cq.Workplane("XY").circle(od / 2)
    if idd > 0:
        w = w.circle(idd / 2)
    return w.extrude(h).translate((x, y, z0))

def hexprism(af, z0, h, x=0.0, y=0.0):
    return cq.Workplane("XY").polygon(6, af / math.cos(math.radians(30))).extrude(h).translate((x, y, z0))

def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0).translate(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))

def union_all(ws):
    s = ws[0]
    for w in ws[1:]:
        s = s.union(w)
    return s

def polar(r, a):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))

PARTS, GROUPS = [], []
def group(gid, name):
    GROUPS.append({"id": gid, "name": name})
def add(name, shape, group, mat, color, kind="plastic", clear=False, check=True):
    PARTS.append({"n": name, "shape": shape, "g": group, "m": mat, "c": color, "k": kind, "t": clear, "check": check})

PRINTED = "ASA, printed by PCBWay (FDM)"
BRASS, STEEL = "brass", "steel (A2 stainless)"
# ---------------------------------------------------------------- groups
group("base", "Base and cover")
group("bb", "Base board RevD")
group("motor", "Stepper and magnets")
group("housing", "Motor housing")
group("cell", "Gas cell and clamp")
group("gap", "Gap mechanism")
group("tb", "Trigger board RevE and backer")
group("term", "M5 terminals")

# ---------------------------------------------------------------- base and cover
add("Printed base", BS.solid(), "base", PRINTED, "#cfd8dc")
add("Tab cover", CV.solid(), "base", PRINTED, "#90caf9")
Z0 = F.BASE_Z0
seat = Z0 + F.BASE_CBORE[1]
add("Housing screws M3 × 12 from below (×4)",
    union_all([ring(2.9, 0, seat, 12.0, *BP.HOLES[h]).union(ring(5.5, 0, seat - 3.0, 3.0, *BP.HOLES[h])) for h in ("H1", "H2", "H3", "H4")]),
    "base", STEEL, "#78909c", "steel")
add("Cover screws M3 × 8 (×4)",
    union_all([ring(2.9, 0, 2.8 - 8.0, 8.0, x, y).union(ring(5.5, 0, 2.8, 3.0, x, y)) for x, y in F.BASE_COVER_INSERTS]),
    "base", STEEL, "#78909c", "steel")
add("Cover inserts M3 × 5.7 in the base top (×4)",
    union_all([ring(4.0, 3.0, -5.7, 5.7, x, y) for x, y in F.BASE_COVER_INSERTS]), "base", BRASS, "#c9a227", "brass")
add("Mounting inserts M3 × 5.7 under the base (×4)",
    union_all([ring(4.0, 3.0, Z0, 5.7, x, y) for x, y in F.BASE_MOUNT]), "base", BRASS, "#c9a227", "brass")

# ---------------------------------------------------------------- boards (from pcb/export_viewer_boards.py)
BOARDS = json.load(open(os.path.join(SG, "cad", "viewer_boards.json")))
SKIP = ("MountingHole", "TestPoint", "BOLT_M3_KEEPOUT", "HV_BLEED_PAD", "LUG_M5", "PORT_3mm", "SEAT_12mm", "SPACER_RING")
def pkg(fp):
    """(nominal height mm, colour, source of the height)."""
    table = [("Murata_MGJ6", 28.12, "#1b1b1b", "MGJ6 data sheet body height"),
             ("JST_XH", 7.0, "#f5f0e1", "JST XH header height"), ("JST_PH", 6.0, "#f5f0e1", "nominal, JST PH vertical header"),
             ("HFBR", 10.0, "#424242", "nominal, Versatile Link housing"), ("IF-D91B", 10.41, "#1b1b1b", "IF-D91B data sheet, C max"),
             ("USB_C", 7.0, "#9e9e9e", "nominal"),
             ("SMDIP", 3.9, "#263238", "nominal"), ("TSSOP", 1.2, "#263238", "JEDEC MO-153 maximum"),
             ("Micro-Fit", 9.5, "#212121", "nominal"), ("IDC-Header", 8.9, "#212121", "nominal"),
             ("PinHeader", 8.5, "#212121", "nominal (2.5 body + 6.0 pin)"),
             ("ZS1052", 8.0, "#6d4c41", "nominal, as in the section drawing"),
             ("MSS1278", 7.8, "#424242", "Coilcraft MSS1278 height"),
             ("TO-252", 2.4, "#263238", "nominal"), ("SOIC-16W", 2.65, "#263238", "JEDEC MS-013 maximum"),
             ("SOIC", 1.75, "#263238", "JEDEC MS-012 maximum"), ("LQFP", 1.6, "#263238", "nominal"),
             ("SSOP", 1.1, "#263238", "nominal"), ("VSSOP", 1.1, "#263238", "nominal"), ("SOT-23", 1.1, "#263238", "nominal"),
             ("D_SMA", 2.4, "#212121", "nominal"), ("LED_0603", 0.8, "#fdd835", "nominal"),
             ("1812", 2.0, "#8d6e63", "nominal"), ("1206", 1.2, "#8d6e63", "nominal"), ("0805", 1.0, "#8d6e63", "nominal"),
             ("0603", 0.6, "#8d6e63", "nominal")]
    for key, h, col, src in table:
        if key in fp:
            return h, col, src
    return 1.0, "#607d8b", "nominal"

def board_solid(key, zbot):
    b = BOARDS[key]
    t = b["thickness"]
    s = None
    for o in b["outlines"]:
        w = cq.Workplane("XY").polyline(o["outer"]).close().extrude(t)
        for h in o["holes"]:
            w = w.cut(cq.Workplane("XY").polyline(h).close().extrude(t))
        s = w if s is None else s.union(w)
    for x, y, d in b["drills"]:
        s = s.cut(ring(d, 0, -1, t + 2, x, y))
    return s.translate((0, 0, zbot)), t

def board_parts(key, zbot, t, gid):
    for p in BOARDS[key]["parts"]:
        if any(k in p["fp"] for k in SKIP):
            continue
        h, col, src = pkg(p["fp"])
        if p["side"] == "F":
            z0, z1 = zbot + t, zbot + t + h
        else:
            z0, z1 = zbot - h, zbot
        val = p["val"] if p["val"] and p["val"] != p["fp"] else ""
        name = f'{p["ref"]} {val} ({p["fp"].split("_")[0] if not p["fp"].startswith(("C_", "R_", "L_", "D_", "LED_")) else p["fp"].replace("_", " ", 1).split("Metric")[0].strip()})'.replace("  ", " ")
        pts = []
        for q in p.get("poly", []):
            if not pts or math.hypot(q[0] - pts[-1][0], q[1] - pts[-1][1]) > 1e-3:
                pts.append(tuple(q))
        if len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 1e-3:
            pts.pop()
        if len(pts) >= 3:   # the courtyard itself, so rotated parts are not inflated to their bounding box (2026-12-07)
            env = cq.Workplane("XY").polyline(pts).close().extrude(z1 - z0).translate((0, 0, z0))
        else:
            env = box(p["x0"], p["x1"], p["y0"], p["y1"], z0, z1)
        add(name, env, gid,
            f'envelope: courtyard, {h:g} mm high ({src}); {"bottom" if p["side"] == "B" else "top"} side; {p["fp"]}', col, "part")

bbs, bbt = board_solid("base", -BOARDS["base"]["thickness"])
add("Base board RevD, FR-4 1.6", bbs, "bb", "FR-4 1.6 mm, blue mask", "#1565c0", "pcb")
board_parts("base", -bbt, bbt, "bb")
tbs, tbt = board_solid("trigger", F.Z_TOP_PLATE_BOT)
add("Trigger board RevE (top plate), FR-4 1.68", tbs, "tb", "FR-4 1.68 mm (ordered 1.6), six layers on a specified stack, blue mask", "#1565c0", "pcb")
add("Printed backer (on the trigger board)", BK.solid().translate((0, 0, F.Z_BACKER_BOT)), "tb", "PC-FR (flame-retardant polycarbonate, UL 94 V-0), printed solid by PCBWay", "#9e9e9e")
add("Backer sleeves, brass tube 5.0 × 0.45 × 10.0 (×6)",
    union_all([ring(F.BACKER_SLEEVE_OD, F.BACKER_SLEEVE_ID, F.Z_BACKER_BOT, F.BACKER_T, *polar(F.GLASS_CLAMP_R, a)) for a in F.GLASS_CLAMP_ANGLES]),
    "tb", BRASS, "#d4a017", "brass")
board_parts("trigger", F.Z_TOP_PLATE_BOT, tbt, "tb")

# ---------------------------------------------------------------- stepper and magnetic drive
yc = -F.MOT_SHAFT_OFFSET
ear = (cq.Workplane("XY").center(0, yc).rect(F.MOT_EAR_PITCH, 7.0).extrude(0.8)
       .union(ring(7.0, 0, 0, 0.8, F.MOT_EAR_PITCH / 2, yc)).union(ring(7.0, 0, 0, 0.8, -F.MOT_EAR_PITCH / 2, yc))
       .cut(ring(F.MOT_EAR_HOLE_D, 0, -1, 3, F.MOT_EAR_PITCH / 2, yc)).cut(ring(F.MOT_EAR_HOLE_D, 0, -1, 3, -F.MOT_EAR_PITCH / 2, yc))
       .translate((0, 0, F.Z_MOTOR_FACE)))
motor = (ring(F.MOT_BODY_D, 0, F.Z_MOTOR_FACE - F.MOT_BODY_H, F.MOT_BODY_H, 0, yc).union(ear)
         .union(box(-7.5, 7.5, -F.MOT_HOUSING_REACH, yc - 8.0, F.Z_MOTOR_FACE - F.MOT_BODY_H + 1.0, F.Z_MOTOR_FACE - 2.0))
         .union(ring(9.0, 5.0, F.Z_MOTOR_FACE, 1.5)))
add("28BYJ-48 12 V stepper (envelope: body, ears, cable housing, boss)", motor, "motor",
    "envelope from vendor dimensions; shaft offset, cable housing CONFIRM", "#9e9e9e", "motor")
add("Stepper shaft Ø5, flats 3.0 (double-D)", ring(F.MOT_SHAFT_D, 0, F.Z_MOTOR_FACE, F.MOT_SHAFT_ABOVE_FACE).intersect(box(-F.MOT_SHAFT_FLATS / 2, F.MOT_SHAFT_FLATS / 2, -3, 3, F.Z_MOTOR_FACE, F.Z_SHAFT_TIP)), "motor", "steel", "#616161", "steel")
add("Standoffs M3 F-F × 20 (×2)", union_all([hexprism(5.5, 0, F.STANDOFF_L, x, y).cut(ring(3.0, 0, -1, 30, x, y)) for x, y in F.STANDOFF_XY]),
    "motor", "brass", "#c9a227", "brass")
add("Standoff screws M3 under the board (×2)",
    union_all([ring(2.9, 0, -1.6, 5.0, x, y).union(ring(5.5, 0, -4.6, 3.0, x, y)) for x, y in F.STANDOFF_XY]),
    "motor", STEEL, "#78909c", "steel")
add("Standoff screws M3 on the ears (×2)",
    union_all([ring(2.9, 0, F.Z_MOTOR_FACE - 4.2, 5.0, x, y).union(ring(5.5, 0, F.Z_MOTOR_FACE + 0.8, 1.8, x, y)) for x, y in F.STANDOFF_XY]),
    "motor", STEEL, "#78909c", "steel")
add("Outer hub (on the stepper shaft)", C.outer_hub(), "motor", "printed / machined, see carrier package", "#ffcc80")
add("Outer magnet (diametric)", ring(F.MAG_D, 0, F.Z_OUTER_MAG_TOP - F.MAG_T, F.MAG_T), "motor", "NdFeB, diametric", "#d32f2f", "magnet")
add("PTFE washer", ring(F.INNER_HUB_D, 3.4, F.Z_BARRIER_TOP, F.PTFE_WASHER_T), "motor", "PTFE", "#eeeeee")
add("Inner hub", C.inner_hub(), "motor", "printed / machined, see carrier package", "#ffcc80")
add("Inner magnet (diametric)", ring(F.MAG_D, 0, F.Z_INNER_MAG_BOT, F.MAG_T), "motor", "NdFeB, diametric", "#d32f2f", "magnet")

# ---------------------------------------------------------------- housing
add("Motor housing", HS.solid(), "housing", PRINTED, "#b0bec5")
add("Collar heat-set inserts M3 × 5.7 (×6)",
    union_all([ring(4.0, 3.0, F.CYL_H - 5.7, 5.7, *polar(F.GLASS_CLAMP_R, a)) for a in F.GLASS_CLAMP_ANGLES]), "housing", BRASS, "#c9a227", "brass")
add("Flange heat-set inserts M3 × 5.7 (×4)",
    union_all([ring(4.0, 3.0, 0, 5.7, *polar(F.CYL_FIX_R, a)) for a in F.CYL_FIX_ANGLES]), "housing", BRASS, "#c9a227", "brass")

# ---------------------------------------------------------------- gas cell and clamp
add("Barrier plate (brass 1.5)", B.solid().translate((0, 0, F.Z_BARRIER_BOT)), "cell", "brass CZ108, 1.5 mm", "#c9a227", "brass")
add("Lower gasket FKM 26/22", ring(F.GASKET_OD, F.GASKET_ID, F.Z_BARRIER_TOP, F.GASKET_T), "cell", "FKM 1.5 sheet, squeezed to 1.0", "#455a64")
add("Glass tube 25 × 50 (borosilicate)", ring(F.TUBE_OD, F.TUBE_ID_NOM, F.Z_TUBE_BOT, F.TUBE_L), "cell",
    "borosilicate 3.3; bore drawn at 21 (2.0 wall); LabChoice stocks 2.5 wall", "#b3e5fc", "glass", clear=True)
add("Upper gasket FKM 26/22", ring(F.GASKET_OD, F.GASKET_ID, F.Z_TUBE_TOP, F.GASKET_T), "cell", "FKM 1.5 sheet, squeezed to 1.0", "#455a64")
add("Guide sleeve", C.guide_sleeve(), "cell", PRINTED, "#90caf9")
h_sl = C.SLEEVE_TOP - F.Z_BARRIER_TOP
orings = [cq.Workplane("XY").add(cq.Solid.makeTorus(C.ORING_ROOT / 2 + 0.5, 0.5)).translate((0, 0, F.Z_BARRIER_TOP + zg)) for zg in (4.0, h_sl - 4.0)]
add("O-rings 18 × 1.0 FKM (×2)", orings[0].union(orings[1]), "cell", "FKM", "#263238")
add("Clamp spacers, brass tube 5.0 × 0.45 × 52.0 (×6)",
    union_all([ring(F.SPACER_OD, F.SPACER_ID, F.Z_BARRIER_TOP, F.SPACER_L, *polar(F.GLASS_CLAMP_R, a)) for a in F.GLASS_CLAMP_ANGLES]),
    "cell", BRASS, "#d4a017", "brass")
top = F.Z_BACKER_TOP + F.CLAMP_WASHER_T
tip = top - F.CLAMP_BOLT_L
add("Clamp bolts M3 × 71 socket cap (×6)",
    union_all([ring(2.9, 0, tip, F.CLAMP_BOLT_L, *polar(F.GLASS_CLAMP_R, a)).union(ring(5.5, 0, top, 3.0, *polar(F.GLASS_CLAMP_R, a)))
               for a in F.GLASS_CLAMP_ANGLES]), "cell", STEEL, "#546e7a", "steel")
add("DIN 9021 washers M3 (×6)", union_all([ring(F.CLAMP_WASHER_OD, 3.2, F.Z_BACKER_TOP, F.CLAMP_WASHER_T, *polar(F.GLASS_CLAMP_R, a)) for a in F.GLASS_CLAMP_ANGLES]),
    "cell", STEEL, "#90a4ae", "steel")
add("Braid solder on the barrier pad", box(F.BRAID_PAD[0], F.BRAID_PAD[1], F.BRAID_PAD[2], F.BRAID_PAD[3], F.Z_BARRIER_TOP, F.Z_BARRIER_TOP + 0.3),
    "cell", "solder fillet, 0.3 max", "#8d6e63")

# ---------------------------------------------------------------- gap mechanism
add("Carrier", C.carrier(), "gap", "printed / machined, see carrier package", "#ffe082")
add("Differential screw 0.5 / 0.4", C.diff_screw(0), "gap", "see carrier package", "#546e7a", "steel")
add("Fixed nut: M3 × 5.7 brass insert in the sleeve bridge", ring(C.M3_INSERT_D + 0.4, 3.0, C.BRIDGE_BOT + 0.15, C.M3_INSERT_L),
    "gap", BRASS, "#c9a227", "brass")
add("Carrier insert M2 × 4.0 brass", ring(C.INSERT_D + 0.4, 2.0, C.Z_CARRIER_BOT + 0.5, C.INSERT_L), "gap", BRASS, "#c9a227", "brass")
add("Cone (brass)", C.cone(), "gap", BRASS, "#c9a227", "brass")
add("Seat (brass, soldered in the trigger board)", C.seat(), "gap", BRASS, "#c9a227", "brass")
add("W trigger pin Ø1", ring(F.TRIG_PIN_D, 0, C.CONE_APEX - 0.4, 8.0), "gap", "tungsten, in an alumina sleeve", "#212121", "steel")

# ---------------------------------------------------------------- arc terminals
lo = F.LUG_OUT_R
add("M5 OUT lug (BUSBAR) under the barrier tab", ring(10.0, 5.3, F.Z_BARRIER_BOT - 1.0, 1.0, lo, 0), "term", "copper ring terminal (barrel not drawn)", "#b87333", "brass")
add("M5 OUT bolt", ring(5.0, 0, F.Z_BARRIER_BOT - 6.5, 8.0, lo, 0)
    .union(hexprism(8.0, F.Z_BARRIER_BOT - 5.0, 4.0, lo, 0).cut(ring(5.0, 0, F.Z_BARRIER_BOT - 6, 6, lo, 0))), "term", STEEL, "#78909c", "steel")
add("M5 OUT nut", ring(8.5, 0, F.Z_BARRIER_TOP, 5.0, lo, 0), "term", STEEL, "#78909c", "steel")
li = F.LUG_IN_R
add("M5 IN lug (BANK+) on the top plate", ring(10.0, 5.3, F.Z_TOP_PLATE_TOP, 1.0, li, 0), "term", "copper ring terminal (barrel not drawn)", "#b87333", "brass")
add("M5 IN bolt, M5 × 10 hex", ring(5.0, 0, F.Z_TOP_PLATE_BOT, 10.0, li, 0)
    .union(hexprism(8.0, F.Z_TOP_PLATE_BOT - 3.5, 3.5, li, 0)), "term", STEEL, "#78909c", "steel")
add("M5 IN nut", hexprism(8.0, F.Z_TOP_PLATE_TOP + 1.0, 4.0, li, 0).cut(ring(5.0, 0, F.Z_TOP_PLATE_TOP, 6.0, li, 0)), "term", STEEL, "#78909c", "steel")

# ---------------------------------------------------------------- clash check
def vol(shape):
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(shape, g); return g.Mass()

def check():
    items = []
    for i, p in enumerate(PARTS):
        v = p["shape"].val() if len(p["shape"].vals()) == 1 else cq.Compound.makeCompound(p["shape"].vals())
        p["solid"] = v
        bb = v.BoundingBox()
        p["bbf"] = (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)
        p["vol"] = v.Volume()
        items.append(i)
    # pairs that touch by design: fasteners in their holes and inserts, parts that seat on each other share faces only
    hits = []
    for i, j in itertools.combinations(items, 2):
        a, b = PARTS[i]["bbf"], PARTS[j]["bbf"]
        if a[0] > b[3] or b[0] > a[3] or a[1] > b[4] or b[1] > a[4] or a[2] > b[5] or b[2] > a[5]:
            continue
        if PARTS[i]["g"] in ("bb", "tb") and PARTS[j]["g"] == PARTS[i]["g"] and PARTS[i]["k"] == PARTS[j]["k"] == "part":
            continue   # envelopes on one board against each other: courtyards already checked by KiCad
        c = BRepAlgoAPI_Common(PARTS[i]["solid"].wrapped, PARTS[j]["solid"].wrapped)
        if not c.IsDone():
            continue
        v = vol(c.Shape())
        if v > 0.01:
            hits.append((v, PARTS[i]["n"], PARTS[j]["n"]))
    hits.sort(reverse=True)
    return hits

# ---------------------------------------------------------------- exploded view: item numbers, offsets, balloon anchors
import items_build1 as IT
EXP_DIR = (1.0, -1.3, 0.35)        # frame direction to the eye in the viewer's exploded view (front right, low)

def solid_boxes(p):
    out = []
    for v in p["shape"].vals():
        for so in (v.Solids() if hasattr(v, "Solids") and v.Solids() else [v]):
            b = so.BoundingBox(); out.append((b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax, so))
    return out

def explode():
    byname = {p["n"]: p for p in PARTS}
    rec_item = {}
    for it in IT.ITEMS:
        for k, rn in enumerate(it[7]):
            assert rn in byname, rn
            rec_item[rn] = it[0]
            if k == 0:
                byname[rn]["main"] = True
    for p in PARTS:
        if p["n"] in rec_item:
            p["it"] = rec_item[p["n"]]
        elif p["g"] == "bb" and p["k"] == "part":
            p["it"] = 7
        elif p["g"] == "tb" and p["k"] == "part":
            p["it"] = 42
        else:
            raise SystemExit("no item for " + p["n"])
    items_recs = {}
    for p in PARTS:
        items_recs.setdefault(p["it"], []).append(p)
    def layer_boxes(items):
        bx = []
        for i in items:
            for p in items_recs.get(i, []):
                bx += [b[:6] for b in solid_boxes(p)]
        return bx
    def xy(a, b):
        return a[0] < b[3] - 1e-6 and b[0] < a[3] - 1e-6 and a[1] < b[4] - 1e-6 and b[1] < a[4] - 1e-6
    placed = []          # (boxes, offset)
    prev = 0.0
    offs = {}
    for L in IT.UP:
        bx = layer_boxes(L["items"])
        if "fixed" in L:
            off = L["fixed"]
        else:
            off = 0.0 if L.get("free") else prev
            for pb, po, pf in placed:
                if pf and not L.get("free"):
                    continue
                for a in bx:
                    for b in pb:
                        if xy(a, b):
                            off = max(off, b[5] + po + IT.GAP - a[2])
        placed.append((bx, off, bool(L.get("free"))))
        if not L.get("free"):
            prev = off
        for i in L["items"]:
            offs[i] = off
    base_bx = layer_boxes(IT.UP[0]["items"])
    for items in IT.DOWN:
        bx = layer_boxes(items)
        off = 0.0
        for a in bx:
            for b in base_bx:
                if xy(a, b):
                    off = min(off, b[2] - IT.GAP - a[5])
        for i in items:
            offs[i] = off
    d = EXP_DIR; n = math.sqrt(sum(c * c for c in d)); d = [c / n for c in d]
    for p in PARTS:
        p["ex"] = (0.0, 0.0, offs.get(p["it"], 0.0))
        if p.get("main"):
            best = None
            for b in solid_boxes(p):
                c = ((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2)
                sc = sum(c[k] * d[k] for k in range(3))
                if best is None or sc > best[0]:
                    best = (sc, c)
            p["an"] = best[1]
    top = max(p["bbf"][5] + p["ex"][2] for p in PARTS); bot = min(p["bbf"][2] + p["ex"][2] for p in PARTS)
    print("exploded height %.1f mm (z %.1f .. %.1f)" % (top - bot, bot, top))
    for i in sorted(offs):
        print("  item %2d  dz %+7.1f" % (i, offs[i]))

# ---------------------------------------------------------------- tessellate and write
def mesh(shape, lin=0.04, ang=0.25):
    BRepMesh_IncrementalMesh(shape.wrapped, lin, False, ang, True)
    P, T, E = [], [], []
    seen = set()
    exp = TopExp_Explorer(shape.wrapped, TopAbs_FACE)
    while exp.More():
        f = TopoDS.Face_s(exp.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(f, loc)
        if tri is None:
            exp.Next(); continue
        trsf = loc.Transformation()
        base = len(P)
        for k in range(1, tri.NbNodes() + 1):
            q = tri.Node(k).Transformed(trsf)
            P.append((q.Y(), q.Z(), q.X()))          # frame (x, y, z) -> viewer (y, z, x)
        rev = f.Orientation() == TopAbs_REVERSED
        for k in range(1, tri.NbTriangles() + 1):
            a, b, c = tri.Triangle(k).Get()
            T.append((base + a - 1, base + c - 1, base + b - 1) if rev else (base + a - 1, base + b - 1, base + c - 1))
        ex = TopExp_Explorer(f, TopAbs_EDGE)
        while ex.More():
            e = TopoDS.Edge_s(ex.Current())
            h = e.TShape().__hash__() if hasattr(e.TShape(), "__hash__") else id(e.TShape())
            if not BRep_Tool.Degenerated_s(e) and not BRep_Tool.IsClosed_s(e, f) and h not in seen:
                poly = BRep_Tool.PolygonOnTriangulation_s(e, tri, loc)
                if poly is not None:
                    seen.add(h)
                    nodes = poly.Nodes()
                    idx = [base + nodes.Value(m) - 1 for m in range(nodes.Lower(), nodes.Upper() + 1)]
                    E.extend((idx[m], idx[m + 1]) for m in range(len(idx) - 1))
            ex.Next()
        exp.Next()
    return P, T, E

def write(path_bin, path_txt):
    blobs, recs, ntri = [], [], 0
    off = 0
    def put(b):
        nonlocal off
        pad = (-len(b)) % 4
        blobs.append(b + b"\0" * pad)
        o = off; off += len(b) + pad; return o
    for p in PARTS:
        P, T, E = mesh(p["solid"])
        if not T:
            continue
        xs, ys, zs = zip(*P)
        o = [min(xs), min(ys), min(zs)]
        s = [max((max(xs) - o[0]) / 65535, 1e-9), max((max(ys) - o[1]) / 65535, 1e-9), max((max(zs) - o[2]) / 65535, 1e-9)]
        q = bytearray()
        for x, y, z in P:
            q += struct.pack("<3H", round((x - o[0]) / s[0]), round((y - o[1]) / s[1]), round((z - o[2]) / s[2]))
        i32 = len(P) > 65535
        fmt = "<%d%s" % (len(T) * 3, "I" if i32 else "H")
        pv = put(bytes(q)); pi = put(struct.pack(fmt, *[k for t in T for k in t]))
        pe = put(struct.pack("<%d%s" % (len(E) * 2, "I" if i32 else "H"), *[k for e in E for k in e])) if E else put(b"")
        ntri += len(T)
        ex = p.get("ex", (0.0, 0.0, 0.0)); an = p.get("an")
        recs.append({"n": p["n"], "m": p["m"], "c": p["c"], "k": p["k"], "g": p["g"], "t": p["t"], "o": o, "s": s, "nv": len(P), "pv": pv,
                     "nt": len(T), "pi": pi, "i32": i32, "ne": len(E), "pe": pe, "bb": [round(v, 3) for v in p["bbf"]], "vol": round(p["vol"], 2),
                     "it": p.get("it", 0), "ex": [round(ex[1], 3), round(ex[2], 3), round(ex[0], 3)],          # frame -> viewer (y, z, x)
                     "an": [round(an[1], 3), round(an[2], 3), round(an[0], 3)] if an else None, "main": p.get("main", False)})
    meta = {"version": "build 1", "branch": "spec file rev 19", "commit": "2026-12-07", "built": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
            "triangles": ntri}
    items = [{"no": i[0], "name": i[1], "qty": i[2], "mat": i[3], "make": i[4], "src": i[5], "st": i[6], "drawn": bool(i[7])} for i in IT.ITEMS]
    hdr = json.dumps({"meta": meta, "groups": GROUPS, "parts": recs, "items": items}, separators=(",", ":")).encode()
    hdr += b" " * ((-(4 + len(hdr))) % 4)
    data = struct.pack("<I", len(hdr)) + hdr + b"".join(blobs)
    open(path_bin, "wb").write(data)
    gz = gzip.compress(data, 9)
    open(path_txt, "w").write(base64.b64encode(gz).decode())
    return len(recs), ntri, len(data), len(gz)

if __name__ == "__main__":
    t0 = time.time()
    hits = check()
    with open(os.path.join(HERE, "clashes.txt"), "w") as f:
        for v, a, b in hits:
            f.write("%9.2f mm3  %s  <->  %s\n" % (v, a, b))
    print("parts", len(PARTS), "overlapping pairs", len(hits), "(%.0f s)" % (time.time() - t0))
    for v, a, b in hits[:40]:
        print("%9.2f  %s  <->  %s" % (v, a, b))
    explode()
    n, nt, nb, ngz = write(os.path.join(HERE, "model.bin"), os.path.join(HERE, "model.txt"))
    print("written", n, "parts", nt, "triangles", nb, "bytes,", ngz, "gzipped; model.txt", os.path.getsize(os.path.join(HERE, "model.txt")))
