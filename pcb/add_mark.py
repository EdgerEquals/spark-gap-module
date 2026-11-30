"""Spark Gap Module: put Danny's Chronicles maker's mark on a board's silkscreen. Changes no copper. Claude, 2026-11-27.

Danny, 2026-11-26 16:05 AWST: "Y", answering "Shall I go with the 14 mm mark on top of the trigger board and the full-size one
under the base board?"

The artwork is Danny's own (the Chronicles image, made with Grok), prepared on the PCB motor project (iron-core-board-v1,
logo/make_mark.py, 8 Nov 2026): the CHRONICLES title and its star rule, every line redrawn at 0.16 mm on a 0.04 mm grid,
25 x 5.4 mm (../logo/mark_top.npy). This script follows add_mark.py from the cell-pack charger project (Claude, 26 Nov 2026).
The 14 mm version is the same bitmap reduced with box averaging and its strokes thickened back to 0.16 mm or more
(../logo/mark_14mm.npy); its letters print a little heavier than the full-size mark.

    python3 add_mark.py <board.kicad_pcb> <F|B> <centre x> <centre y> <mark.npy>
B = back silkscreen, mirrored so it reads from that side. The mark is one group, CHRONICLES_MARK, so KiCad can move or
delete it as one item. Running it again replaces the group.
"""
import sys
import numpy as np
import pcbnew

fn, side, cx, cy, npy = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
P = 0.04
a = np.load(npy, allow_pickle=False).astype(bool)

# run-length rectangles: merge equal runs on consecutive rows
rects, open_ = [], {}
for r in range(a.shape[0] + 1):
    runs = set()
    if r < a.shape[0]:
        d = np.diff(np.concatenate([[0], a[r].astype(int), [0]]))
        runs = set(zip(np.where(d == 1)[0].tolist(), np.where(d == -1)[0].tolist()))
    new = {}
    for k, r0 in open_.items():
        if k in runs:
            new[k] = r0
        else:
            rects.append((k[0], r0, k[1], r))
    for k in runs:
        if k not in new:
            new[k] = r
    open_ = new

b = pcbnew.LoadBoard(fn)
mm = lambda v: pcbnew.FromMM(float(v))
layer = pcbnew.B_SilkS if side == "B" else pcbnew.F_SilkS
cu = pcbnew.B_Cu if side == "B" else pcbnew.F_Cu
old = [d for d in b.GetDrawings() if d.GetParentGroup() is not None and d.GetParentGroup().GetName() == "CHRONICLES_MARK"]
if old:
    grp = old[0].GetParentGroup()
    for it in old:
        grp.RemoveItem(it)
        b.Remove(it)
    b.Remove(grp)
H, W = a.shape[0] * P, a.shape[1] * P
x0, y0 = cx - W / 2, cy - H / 2
box = pcbnew.BOX2I(pcbnew.VECTOR2I(mm(x0 - 0.2), mm(y0 - 0.2)), pcbnew.VECTOR2I(mm(W + 0.4), mm(H + 0.4)))
hits = []
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetBoundingBox().Intersects(box) and (p.IsOnLayer(cu) or p.GetDrillSize().x > 0):
            hits.append(f.GetReference() + "." + p.GetNumber())
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T and t.GetBoundingBox().Intersects(box):
        hits.append("via " + t.GetNetname())
g = pcbnew.PCB_GROUP(b)
g.SetName("CHRONICLES_MARK")
b.Add(g)
for c0, r0, c1, r1 in rects:
    xa, xb = (x0 + W - c1 * P, x0 + W - c0 * P) if side == "B" else (x0 + c0 * P, x0 + c1 * P)
    ya, yb = y0 + r0 * P, y0 + r1 * P
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_POLY)
    s.SetLayer(layer)
    s.SetFilled(True)
    s.SetWidth(0)
    s.SetPolyPoints([pcbnew.VECTOR2I(mm(xa), mm(ya)), pcbnew.VECTOR2I(mm(xb), mm(ya)), pcbnew.VECTOR2I(mm(xb), mm(yb)), pcbnew.VECTOR2I(mm(xa), mm(yb))])
    b.Add(s)
    g.AddItem(s)
pcbnew.SaveBoard(fn, b)
print("mark %.2f x %.2f mm on %s silkscreen, x %.2f..%.2f y %.2f..%.2f | rectangles %d | pads or vias under it: %s"
      % (W, H, side, x0, x0 + W, y0, y0 + H, len(rects), hits or "none"))
