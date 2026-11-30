"""Fill zones on a copy, run DRC, list open connections by net and any copper errors (Claude, 2026-11-10)."""
import pcbnew, sys, re, collections, shutil
src = sys.argv[1]; tmp = "/tmp/_drc_copy.kicad_pcb"
shutil.copy(src, tmp); shutil.copy(src.replace(".kicad_pcb", ".kicad_pro"), tmp.replace(".kicad_pcb", ".kicad_pro"))
b = pcbnew.LoadBoard(tmp)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.WriteDRCReport(b, "/tmp/_drc.rpt", pcbnew.EDA_UNITS_MILLIMETRES, True)
txt = open("/tmp/_drc.rpt").read()
blocks = re.split(r"\n(?=\[)", txt)
op = collections.Counter(); bad = []
for blk in blocks:
    m = re.match(r"\[(\w+)\]", blk)
    if not m: continue
    k = m.group(1)
    if k == "unconnected_items":
        nets = re.findall(r"\[([^\]]+)\]", blk.split("\n", 1)[1] if "\n" in blk else "")
        op[nets[0] if nets else "?"] += 1
    elif k not in ("lib_footprint_issues", "silk_over_copper", "silk_overlap", "silk_edge_clearance", "via_dangling", "track_dangling"):
        bad.append(blk.strip()[:330])
print("open:", sum(op.values()), dict(op))
print("copper errors:", len(bad), collections.Counter(re.match(r"\[(\w+)\]", x).group(1) for x in bad))
for x in bad[:int(sys.argv[2]) if len(sys.argv) > 2 else 12]:
    print(x); print("--")
