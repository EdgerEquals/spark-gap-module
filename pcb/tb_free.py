"""Free-space map of the trigger board, per side (for placing RevC parts). Claude 2026-11-29."""
import sys, pcbnew
sys.argv_saved = list(sys.argv); sys.argv = [sys.argv[0], "noop"]
import layout_trigger_board_revB as LT
sys.argv = sys.argv_saved
from shapely.ops import unary_union
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from shapely.geometry import Polygon
b = pcbnew.LoadBoard(sys.argv[1])
XL = tuple(map(float, sys.argv[4].split(","))) if len(sys.argv) > 4 else (-51, 51)
YL = tuple(map(float, sys.argv[5].split(","))) if len(sys.argv) > 5 else (-51, 51)
NEW = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else set()
fig, axs = plt.subplots(1, 2, figsize=(22, 11))
for ax, side in zip(axs, ("F", "B")):
    lay = pcbnew.F_Cu if side == "F" else pcbnew.B_Cu
    occ = []
    for fp in b.GetFootprints():
        if fp.GetReference() in NEW: continue
        if fp.GetLayer() == lay or LT.is_tht(fp):
            pg = LT.crt_poly(fp); occ.append(pg.buffer(0.15))
            c = pg.centroid
            if XL[0] < c.x < XL[1] and YL[0] < c.y < YL[1]:
                axs[0 if side == "F" else 1].text(c.x, c.y, fp.GetReference(), fontsize=6, ha="center")
    free = LT.BOARD.difference(unary_union(occ + [LT.NOGO_BOTH, LT.HV_KEEP, LT.NOGO_TOP if side == "F" else LT.NOGO_BOT]))
    free = free.buffer(-0.8).buffer(0.8)
    for g in getattr(free, "geoms", [free]):
        if g.area < 4: continue
        x, y = g.exterior.xy; ax.fill(x, y, color="#9d9", alpha=0.7)
        for h in g.interiors:
            x, y = h.xy; ax.fill(x, y, color="white")
        c = g.representative_point(); ax.text(c.x, c.y, "%d" % g.area, fontsize=7)
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == lay:
            s, e = t.GetStart(), t.GetEnd()
            ax.plot([pcbnew.ToMM(s.x) - 100, pcbnew.ToMM(e.x) - 100], [100 - pcbnew.ToMM(s.y), 100 - pcbnew.ToMM(e.y)], "-", color="#44a" if side == "B" else "#a44", lw=0.5)
    ax.set_aspect("equal"); ax.set_xlim(*XL); ax.set_ylim(*YL); ax.grid(lw=0.3); ax.set_title(side)
    ax.set_xticks(range(-50, 51, 10)); ax.set_xticks(range(-50, 51, 2), minor=True); ax.set_yticks(range(-50, 51, 2), minor=True); ax.grid(which="minor", lw=0.15); ax.set_xlim(*XL); ax.set_ylim(*YL)
fig.savefig(sys.argv[2], dpi=90, bbox_inches="tight")
