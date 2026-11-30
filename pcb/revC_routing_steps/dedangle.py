"""Take up dangling tracks one at a time, keeping a piece wherever taking it up leaves something unconnected.
Repeats (with the zones filled) until a pass changes nothing. Usage: python3 dedangle.py board.kicad_pcb (2026-11-30)"""
import pcbnew, re, sys
PATH=sys.argv[1]
removed=[]; kept=set(); KEEP=[]
def L(v): return (round(pcbnew.ToMM(v.x)-100,2), round(100-pcbnew.ToMM(v.y),2))
for it in range(60):
    b=pcbnew.LoadBoard(PATH); KEEP.append(b)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.WriteDRCReport(b,"/tmp/dd.rpt",pcbnew.EDA_UNITS_MILLIMETRES,True)
    txt=open("/tmp/dd.rpt").read()
    unc=re.search(r"Found (\d+) unconnected",txt).group(1)
    items=re.findall(r"^\[(track_dangling|via_dangling)\][^\n]*\n[^\n]*\n\s+@\(([-\d.]+) mm, ([-\d.]+) mm\): (Track|Via) \[([^\]]*)\] on ([\w.]+)(?:[^\n]*length ([\d.]+) mm)?",txt,re.M)
    print("iter",it,"unconnected",unc,"dangling",len(items))
    b.BuildConnectivity(); base=b.GetConnectivity().GetUnconnectedCount(True)
    tracks=[t.Cast() for t in b.Tracks()]; changed=False
    for kind,x,y,typ,net,layer,length in items:
        x,y=float(x),float(y); best=None
        for t in tracks:
            if t.GetNetname()!=net: continue
            if typ=="Via":
                if t.GetClass()=="PCB_VIA" and abs(pcbnew.ToMM(t.GetPosition().x)-x)<1e-3 and abs(pcbnew.ToMM(t.GetPosition().y)-y)<1e-3: best=t
                continue
            if t.GetClass()!="PCB_TRACK" or t.GetLayerName()!=layer: continue
            if abs(pcbnew.ToMM(t.GetLength())-float(length))>2e-4: continue
            if any(abs(pcbnew.ToMM(e.x)-x)<1e-3 and abs(pcbnew.ToMM(e.y)-y)<1e-3 for e in (t.GetStart(),t.GetEnd())) or best is None: best=t
        if best is None: print("  no match",typ,net,layer,x,y,length); continue
        key=(net,layer)+L(best.GetStart())+(L(best.GetEnd()) if typ=="Track" else ())
        if key in kept: continue
        b.Remove(best); KEEP.append(best); b.BuildConnectivity()
        if b.GetConnectivity().GetUnconnectedCount(True)>base:
            b.Add(best); b.BuildConnectivity(); kept.add(key); print("  keep (needed)",key)
        else:
            removed.append(key); tracks.remove(best); changed=True
    pcbnew.SaveBoard(PATH,b)
    if not changed: break
print("removed",len(removed))
for r in removed: print(" ",r)
