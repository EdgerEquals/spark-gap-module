"""Plan-view occupancy map of a board: courtyards, keep-outs, grid. Claude 2026-11-29."""
import sys, math, pcbnew
sys.path.insert(0, "/home/claude/sg"); import frame as F
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
OX = OY = 100.0
def main(pcb, out, xlim=(-38, 92), ylim=(-38, 38), skip_parked=True, side=None):
    b = pcbnew.LoadBoard(pcb)
    fig, ax = plt.subplots(figsize=(18, 11))
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            s, e = d.GetStart(), d.GetEnd()
            ax.plot([pcbnew.ToMM(s.x)-OX, pcbnew.ToMM(e.x)-OX], [OY-pcbnew.ToMM(s.y), OY-pcbnew.ToMM(e.y)], "k-", lw=1)
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_TRACE_T and (side is None or t.GetLayer() == (pcbnew.F_Cu if side == "F" else pcbnew.B_Cu)):
            s, e = t.GetStart(), t.GetEnd()
            ax.plot([pcbnew.ToMM(s.x)-OX, pcbnew.ToMM(e.x)-OX], [OY-pcbnew.ToMM(s.y), OY-pcbnew.ToMM(e.y)],
                    "-", color="#d88" if t.GetLayer()==pcbnew.F_Cu else "#88d", lw=0.6, alpha=0.6)
    for fp in b.GetFootprints():
        p = fp.GetPosition(); y = OY - pcbnew.ToMM(p.y)
        if skip_parked and y < -40 and abs(pcbnew.ToMM(p.x)-OX) < 200 and y < -60: continue
        if side == "F" and fp.GetLayer() != pcbnew.F_Cu: continue
        if side == "B" and fp.GetLayer() != pcbnew.B_Cu: continue
        c = fp.GetCourtyard(pcbnew.F_CrtYd if fp.GetLayer()==pcbnew.F_Cu else pcbnew.B_CrtYd)
        bb = c.BBox() if c.OutlineCount() else fp.GetBoundingBox(False, False)
        x0 = pcbnew.ToMM(bb.GetLeft())-OX; x1 = pcbnew.ToMM(bb.GetRight())-OX
        y0 = OY-pcbnew.ToMM(bb.GetBottom()); y1 = OY-pcbnew.ToMM(bb.GetTop())
        col = "#4a4" if fp.GetLayer()==pcbnew.F_Cu else "#a4a"
        ax.add_patch(Rectangle((x0, y0), x1-x0, y1-y0, fill=False, ec=col, lw=0.8))
        ax.text((x0+x1)/2, (y0+y1)/2, fp.GetReference(), ha="center", va="center", fontsize=5.5)
    for z in b.Zones():
        if z.GetIsRuleArea():
            o = z.Outline(); pts = [(pcbnew.ToMM(o.CVertex(i).x)-OX, OY-pcbnew.ToMM(o.CVertex(i).y)) for i in range(o.TotalVertices())]
            ax.add_patch(Polygon(pts, closed=True, fc="#fc8", alpha=0.35, ec="#c80"))
    ax.add_patch(Circle((0, -F.MOT_SHAFT_OFFSET), F.MOT_BODY_D/2, fill=False, ec="r", ls="--"))
    ax.add_patch(Circle((0, 0), 26.6, fill=False, ec="#999", ls=":")); ax.add_patch(Circle((0, 0), 36.6, fill=False, ec="#999", ls=":"))
    for (x, y) in getattr(F, "COVER_POSTS", ()):
        ax.add_patch(Circle((x, y), 1.5, fc="#00f", alpha=0.4))
    ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.set_aspect("equal")
    ax.set_xticks(range(int(xlim[0]), int(xlim[1])+1, 2), minor=True); ax.set_yticks(range(int(ylim[0]), int(ylim[1])+1, 2), minor=True)
    ax.set_xticks(range(int(xlim[0])//10*10, int(xlim[1])+1, 10)); ax.set_yticks(range(int(ylim[0])//10*10, int(ylim[1])+1, 10))
    ax.grid(which="minor", lw=0.2, alpha=0.5); ax.grid(which="major", lw=0.6)
    fig.savefig(out, dpi=110, bbox_inches="tight")
if __name__ == "__main__":
    a = sys.argv
    kw = {"side": a[5]} if len(a) > 5 else {}
    main(a[1], a[2], *( [tuple(map(float, a[3].split(","))), tuple(map(float, a[4].split(",")))] if len(a) > 4 else []), **kw)
