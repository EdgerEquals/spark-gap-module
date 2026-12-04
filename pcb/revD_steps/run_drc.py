import pcbnew, sys, re, collections
b = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else "base_board.kicad_pcb")
ok = pcbnew.WriteDRCReport(b, "drc.rpt", pcbnew.EDA_UNITS_MILLIMETRES, True)
txt = open("drc.rpt").read()
print(re.findall(r"\*\* Found \d+ [^\n]*", txt))
print(collections.Counter(re.findall(r"^\[(\w+)\]", txt, re.M)))
