"""Trigger board RevB for 2 oz outer copper. Claude, 2026-11-26.

Danny, 2026-11-26 13:46 AWST: "2", answering "Do you want the trigger board in 1 oz as routed, or 2 oz on the outer
layers, with me widening those five gaps first?"

PCBWay's normal tier at 70 um outer copper (https://www.pcbway.com/capabilities.html, retrieved 2026-11-26): track 7 mil,
space 8 mil, via annular ring 7 mil, component-hole annular ring 12 mil. The rules are in trigger_board_revB.kicad_dru.
This script:
  1. vias 0.70 -> 0.76 mm on the same 0.4 mm drill (ring 0.18 mm = 7.1 mil)
  2. ZS1052 coil pins 1 and 3: pads 1.2 -> 1.4 mm on the 0.7 mm drill (ring 0.35 mm = 13.8 mil); same change in
     SparkGap.pretty/ZS1052_AC_HVDIODE and make_fp_lib.py
  3. U20 (TLV3202, VSSOP-8, 0.65 mm pitch): pads 0.45 -> 0.44 mm wide, so the gap is 0.21 mm (8.3 mil)
  4. moves any via that DRC finds closer than 8 mil to other copper on an outer layer, straight away from it, by the
     shortfall plus 0.02 mm, dragging the ends of its own tracks with it
  5. refills the zones and saves
    python3 fix_trigger_revB_2oz.py   (then run_drc.py, hv_check_revB.py, export_revB.sh)
"""
import math, re, sys
import pcbnew

BOARD = "trigger_board_revB.kicad_pcb"
VIA_D, PIN_D, U20_W, CLR, MARGIN = 0.76, 1.4, 0.44, 0.2032, 0.02
MM, mm = pcbnew.FromMM, pcbnew.ToMM

b = pcbnew.LoadBoard(BOARD)
vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
n = 0
for v in vias:
    if mm(v.GetWidth()) < VIA_D - 1e-6:
        v.SetWidth(MM(VIA_D)); n += 1
print("vias enlarged:", n, "of", len(vias))
for fp in b.GetFootprints():
    if fp.GetFPID().GetLibItemName().wx_str() == "ZS1052_AC_HVDIODE":
        for p in fp.Pads():
            if p.GetNumber() in ("1", "3") and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                p.SetSize(pcbnew.VECTOR2I(MM(PIN_D), MM(PIN_D)))
    if fp.GetReference() == "U20":
        for p in fp.Pads():
            s = p.GetSize()
            if s.x < s.y: p.SetSize(pcbnew.VECTOR2I(MM(U20_W), s.y))
            else: p.SetSize(pcbnew.VECTOR2I(s.x, MM(U20_W)))

def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    qx, qy = ax + u * dx, ay + u * dy
    return math.hypot(px - qx, py - qy), qx, qy

def move_via(v, dx, dy):
    old = v.GetPosition()
    newp = pcbnew.VECTOR2I(old.x + MM(dx), old.y + MM(dy))
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK" or t.GetNetCode() != v.GetNetCode():
            continue
        if (t.GetStart() - old).EuclideanNorm() < MM(0.001): t.SetStart(newp)
        if (t.GetEnd() - old).EuclideanNorm() < MM(0.001): t.SetEnd(newp)
    v.SetPosition(newp)

def find_via(x, y, net):
    best = None
    for v in b.GetTracks():
        if v.GetClass() == "PCB_VIA" and v.GetNetname() == net:
            d = math.hypot(mm(v.GetPosition().x) - x, mm(v.GetPosition().y) - y)
            if best is None or d < best[0]: best = (d, v)
    return best[1] if best and best[0] < 0.01 else None

moved = []
for it in range(8):
    filler = pcbnew.ZONE_FILLER(b); filler.Fill(b.Zones())
    pcbnew.WriteDRCReport(b, "/tmp/_2oz_drc.rpt", pcbnew.EDA_UNITS_MILLIMETRES, True)
    rep = open("/tmp/_2oz_drc.rpt").read()
    todo, seen = [], set()
    for bl in re.split(r"\n(?=\[)", rep):
        if not bl.startswith("[clearance]") or "8 mil spacing" not in bl:
            continue
        act = float(re.search(r"actual ([\d.]+) mm", bl).group(1))
        items = re.findall(r"@\(([\d.-]+) mm, ([\d.-]+) mm\): (Via|Track|Pad) (?:\d+ )?\[([^\]]+)\](?: of (\w+))? on ([A-Za-z0-9.]+)", bl)
        key = tuple(sorted((i[0], i[1], i[2]) for i in items))
        if key in seen: continue
        seen.add(key)
        todo.append((act, items))
    print("pass", it, "8 mil violations:", len(todo))
    if not todo: break
    for act, items in todo:
        vi = [i for i in items if i[2] == "Via"]
        if not vi:
            print("   not a via, left for review:", items); continue
        x, y, _, net, _, _ = vi[-1]
        v = find_via(float(x), float(y), net)
        other = [i for i in items if i is not vi[-1]][0]
        vx, vy = mm(v.GetPosition().x), mm(v.GetPosition().y)
        if other[2] == "Via":
            ox, oy = float(other[0]), float(other[1])
        else:            # nearest point of the other item's track on the reported layer
            best = None
            for t in b.GetTracks():
                if t.GetClass() == "PCB_TRACK" and t.GetNetname() == other[3] and b.GetLayerName(t.GetLayer()) == other[5]:
                    d, qx, qy = seg_dist(vx, vy, mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y))
                    if best is None or d < best[0]: best = (d, qx, qy)
            ox, oy = best[1], best[2]
        dx, dy = vx - ox, vy - oy
        L = math.hypot(dx, dy) or 1
        step = CLR - act + MARGIN
        move_via(v, dx / L * step, dy / L * step)
        moved.append((net, round(vx, 3), round(vy, 3), round(dx / L * step, 3), round(dy / L * step, 3)))
        print("   moved via %s at (%.3f, %.3f) by (%.3f, %.3f) mm, away from %s %s (was %.4f mm)" % (net, vx, vy, dx / L * step, dy / L * step, other[2], other[3], act))
filler = pcbnew.ZONE_FILLER(b); filler.Fill(b.Zones())
pcbnew.SaveBoard(BOARD, b)
print("saved; vias moved:", moved)
