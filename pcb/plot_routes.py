"""Quick plan plot of a routed board: F.Cu red, B.Cu blue, pads, unrouted ratsnest (from DRC) in black."""
import sys, re, pcbnew, math
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OX, OY = 100.0, 100.0
b = pcbnew.LoadBoard(sys.argv[1]); out = sys.argv[2]
mm = pcbnew.ToMM
fig, ax = plt.subplots(figsize=(13, 13)); ax.set_aspect("equal"); L_ = float(sys.argv[3]) if len(sys.argv) > 3 else 33; ax.set_xlim(-L_, L_); ax.set_ylim(-L_, L_)
th = [i * 2 * math.pi / 200 for i in range(201)]
ax.plot([(L_ - 1) * math.cos(t) for t in th], [(L_ - 1) * math.sin(t) for t in th], "k", lw=0.8)
for fp in b.GetFootprints():
    for p in fp.Pads():
        bb = p.GetBoundingBox(); x0, x1 = mm(bb.GetLeft()) - OX, mm(bb.GetRight()) - OX
        y0, y1 = OY - mm(bb.GetBottom()), OY - mm(bb.GetTop())
        col = "#d08080" if p.IsOnLayer(pcbnew.F_Cu) and not p.IsOnLayer(pcbnew.B_Cu) else ("#8080d0" if not p.IsOnLayer(pcbnew.F_Cu) else "#80a080")
        ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, color=col, alpha=0.6))
    c = fp.GetPosition(); ax.text(mm(c.x) - OX, OY - mm(c.y), fp.GetReference(), fontsize=6, ha="center")
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition(); ax.plot(mm(p.x) - OX, OY - mm(p.y), "o", ms=4, mfc="none", mec="g"); continue
    s, e = t.GetStart(), t.GetEnd()
    ax.plot([mm(s.x) - OX, mm(e.x) - OX], [OY - mm(s.y), OY - mm(e.y)], {pcbnew.F_Cu: "r", pcbnew.B_Cu: "b"}.get(t.GetLayer(), "g"),
            lw=max(0.5, mm(t.GetWidth()) * 3), alpha=0.7)
try:
    txt = open("drc.rpt").read()
    for blk in re.split(r"\n(?=\[)", txt):
        if blk.startswith("[unconnected"):
            pts = re.findall(r"@\(([\d.]+) mm, ([\d.]+) mm\)", blk)
            if len(pts) == 2:
                (xa, ya), (xb, yb) = [(float(x) - OX, OY - float(y)) for x, y in pts]
                ax.plot([xa, xb], [ya, yb], "k--", lw=0.8)
except FileNotFoundError:
    pass
plt.tight_layout(); plt.savefig(out, dpi=90)
