"""Zoomed plot of a routed board region: F.Cu red, B.Cu blue, pads, vias, pad net labels. Claude 2026-11-29."""
import sys, pcbnew
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OX = OY = 100.0
mm = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1]); out = sys.argv[2]
x0, x1, y0, y1 = map(float, sys.argv[3].split(","))
labels = len(sys.argv) > 4
fig, ax = plt.subplots(figsize=(14, 14 * (y1 - y0) / (x1 - x0))); ax.set_aspect("equal"); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
for fp in b.GetFootprints():
    for p in fp.Pads():
        bb = p.GetBoundingBox(); a, c = mm(bb.GetLeft()) - OX, mm(bb.GetRight()) - OX
        d, e = OY - mm(bb.GetBottom()), OY - mm(bb.GetTop())
        if c < x0 or a > x1 or e < y0 or d > y1: continue
        col = "#e09090" if p.IsOnLayer(pcbnew.F_Cu) and not p.IsOnLayer(pcbnew.B_Cu) else ("#9090e0" if not p.IsOnLayer(pcbnew.F_Cu) else "#80b080")
        ax.add_patch(plt.Rectangle((a, d), c - a, e - d, color=col, alpha=0.7))
        if labels:
            ax.text((a + c) / 2, (d + e) / 2, fp.GetReference() + "." + p.GetNumber() + "\n" + p.GetNetname()[:10], fontsize=4, ha="center", va="center")
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        p = t.GetPosition(); ax.add_patch(plt.Circle((mm(p.x) - OX, OY - mm(p.y)), mm(t.GetWidth()) / 2, color="#444", alpha=0.8)); continue
    s, e = t.GetStart(), t.GetEnd()
    ax.plot([mm(s.x) - OX, mm(e.x) - OX], [OY - mm(s.y), OY - mm(e.y)], "-", color="#c00" if t.GetLayer() == pcbnew.F_Cu else "#00c",
            lw=max(0.5, mm(t.GetWidth()) * 72 * 14 / (x1 - x0) / 1.0 * 0.9), alpha=0.6, solid_capstyle="round")
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
        s, e = d.GetStart(), d.GetEnd(); ax.plot([mm(s.x) - OX, mm(e.x) - OX], [OY - mm(s.y), OY - mm(e.y)], "k-", lw=1)
for z in b.Zones():
    if z.GetIsRuleArea():
        o = z.Outline(); pts = [(mm(o.CVertex(i).x) - OX, OY - mm(o.CVertex(i).y)) for i in range(o.TotalVertices())]
        ax.add_patch(plt.Polygon(pts, closed=True, fc="#fc8", alpha=0.25, ec="#c80"))
ax.grid(lw=0.3)
fig.savefig(out, dpi=120, bbox_inches="tight")
