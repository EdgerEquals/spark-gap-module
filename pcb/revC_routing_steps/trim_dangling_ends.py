"""Cut a track that carries a joint part-way along back to that joint, at its dangling end. Tracks are given as
"NET,x1,y1,x2,y2" in layout coordinates. Saves only if nothing becomes unconnected. (2026-11-30)"""
import pcbnew, math, sys
from shapely.geometry import Point, LineString, Polygon
P=sys.argv[1]
b=pcbnew.LoadBoard(P); b.BuildConnectivity()
def L(v): return (round(pcbnew.ToMM(v.x)-100,4), round(100-pcbnew.ToMM(v.y),4))
def K(x,y): return pcbnew.VECTOR2I(pcbnew.FromMM(100+x), pcbnew.FromMM(100-y))
want=[tuple(map(lambda s: s if s.isalpha() or '_' in s else float(s), w.split(','))) for w in sys.argv[2:]]
trs=[t.Cast() for t in b.Tracks()]
base=b.GetConnectivity().GetUnconnectedCount(True)
def contacts_of(t, seg, hw):
    out=[]
    for u in trs:
        if u is t or u.GetNetCode()!=t.GetNetCode(): continue
        if u.GetClass()=="PCB_VIA":
            if not u.IsOnLayer(t.GetLayer()): continue
            c=L(u.GetPosition()); r=pcbnew.ToMM(u.GetWidth())/2
            if seg.distance(Point(c))<hw+r-1e-3: out.append((seg.project(Point(c)),c))
        else:
            if u.GetLayer()!=t.GetLayer(): continue
            uw=pcbnew.ToMM(u.GetWidth())/2
            for c in (L(u.GetStart()),L(u.GetEnd())):
                if seg.distance(Point(c))<hw+uw-1e-3: out.append((seg.project(Point(c)),c))
            # crossing / overlapping body
            us=LineString([L(u.GetStart()),L(u.GetEnd())])
            if us.distance(seg)<hw+uw-1e-3:
                out.append((seg.project(us.interpolate(us.project(seg.interpolate(0)))) ,None))
    for p in b.GetPads():
        if p.GetNetCode()!=t.GetNetCode() or not p.IsOnLayer(t.GetLayer()): continue
        o=p.GetEffectivePolygon().Outline(0)
        g=Polygon([L(o.CPoint(i)) for i in range(o.PointCount())])
        if g.distance(seg)<hw-1e-3:
            out.append((seg.project(Point(L(p.GetPosition()))),None))
    return out
for t in trs:
    if t.GetClass()!="PCB_TRACK": continue
    s,e=L(t.GetStart()),L(t.GetEnd())
    k=(t.GetNetname(),)+tuple(round(v,2) for v in s+e)
    if k not in want: continue
    hw=pcbnew.ToMM(t.GetWidth())/2
    seg=LineString([s,e]); cs=contacts_of(t,seg,hw)
    near_s=[c for c in cs if c[0]<hw+0.4]; near_e=[c for c in cs if c[0]>seg.length-hw-0.4]
    # dangling = the end with no contact near it
    if near_s and not near_e: anchor='s'
    elif near_e and not near_s: anchor='e'
    else: print("unclear",k,len(near_s),len(near_e)); continue
    if anchor=='s':
        f,c=max(cs,key=lambda q:q[0]); newp=c if c else tuple(seg.interpolate(f).coords[0]); t.SetEnd(K(*newp))
    else:
        f,c=min(cs,key=lambda q:q[0]); newp=c if c else tuple(seg.interpolate(f).coords[0]); t.SetStart(K(*newp))
    print(k,"keep",anchor,"other end ->",tuple(round(v,3) for v in newp))
b.BuildConnectivity(); n=b.GetConnectivity().GetUnconnectedCount(True); print("unconnected",base,"->",n)
if n<=base: pcbnew.SaveBoard(P,b)
else: print("NOT SAVED")
