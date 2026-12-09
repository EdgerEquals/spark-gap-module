"""PCBWay order packages for the Spark Gap Module build 1 boards.
Claude, 2026-11-26; RevC boards added 2026-11-29.
    python3 pcbway_package.py        ->  ../pkg/SparkGap_build1_PCBWay-order_2026-11-26/<board>/   (RevB boards)
    python3 pcbway_package.py revC   ->  ../pkg/SparkGap_build1_PCBWay-order_2026-11-29/<board>/   (RevC boards)

Reads the BOM and CPL that gen_*_revB.py and export_*revB.sh wrote, and the routed boards, and writes for each board:
  <board>_gerbers.zip            Gerbers (all copper, mask, paste, silk, outline), Excellon drills, job file
  <board>_PCBWay_BOM.xlsx        PCBWay BOM layout (designator, qty, manufacturer, MPN, value, package, SMD/THT,
                                 notes) with a Datasheet column; parts PCBWay must not place are flagged
  <board>_PCBWay_centroid.csv    surface-mount parts: Designator, Mid X, Mid Y, Layer, Rotation (mm, the Gerbers' own origin)
  <board>_assembly_top/bottom.pdf  fab + silk + pads, for polarity and pin 1
The order sheet (ORDER_<board>.md) is written by hand from the checks recorded in it.
"""
import csv, os, re, sys, zipfile, subprocess, collections
import pcbnew
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
REV = sys.argv[1] if len(sys.argv) > 1 else "revB"
DATE = os.environ.get("PKG_DATE") or {"revB": "2026-11-26", "revC": "2026-11-29", "revD": "2026-12-04", "revE": "2026-12-09"}[REV]
OUT = os.path.join(HERE, "..", "pkg", "SparkGap_build1_PCBWay-order_" + DATE)

MAKERS = [("Samsung", "Samsung Electro-Mechanics"), ("Vishay", "Vishay"), ("Littelfuse", "Littelfuse"), ("Wurth", "Würth Elektronik"),
          ("Bel", "Bel Fuse"), ("Murata", "Murata"), ("Molex", "Molex"), ("Amphenol", "Amphenol FCI"), ("JST", "JST"),
          ("onsemi", "onsemi"), ("Yageo", "Yageo"), ("Skyworks", "Skyworks (Silicon Labs)"), ("TDK", "TDK"), ("Diodes", "Diodes Incorporated"),
          ("Coilcraft", "Coilcraft"), ("ST", "STMicroelectronics"), ("TI", "Texas Instruments"), ("Nexperia", "Nexperia"),
          ("Excelitas", "Excelitas"), ("Industrial Fiber Optics", "Industrial Fiber Optics"), ("Dean Technology", "Dean Technology"), ("Ohmite", "Ohmite"), ("Alpha Wire", "Alpha Wire")]
BY_MPN = [("MCP1792", "Microchip"), ("STM32", "STMicroelectronics"), ("ULN2003", "Texas Instruments"), ("SN74", "Texas Instruments")]

def split_mpn(s):
    """'Samsung CL31B106KAHNNNE' -> ('Samsung Electro-Mechanics', 'CL31B106KAHNNNE', ''); text in brackets goes to the description."""
    s = s.strip()
    extra = ""
    m = re.search(r"\s*\((.*)\)\s*$", s)
    if m and not s.endswith("AC(H)"):
        extra, s = m.group(1), s[:m.start()].strip()
    for key, name in MAKERS:
        if s.startswith(key + " "):
            return name, s[len(key) + 1:].strip(), extra
    for key, name in BY_MPN:
        if s.startswith(key):
            return name, s, extra
    return "", s, extra

def board_parts(fn):
    """ref -> (SMD/THT, side) from the routed board."""
    b = pcbnew.LoadBoard(fn)
    out = {}
    for fp in b.GetFootprints():
        pads = list(fp.Pads())
        tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in pads)
        smd = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and (p.IsOnLayer(pcbnew.F_Paste) or p.IsOnLayer(pcbnew.B_Paste))
                  for p in pads)     # a pasted SMD pad; T1-T5's bare HV pad extension is not one (2026-11-30)
        out[fp.GetReference()] = ("SMD+THT" if tht and smd else "THT" if tht else "SMD" if smd else "-", "Bottom" if fp.IsFlipped() else "Top")
    return out

# ---------------------------------------------------------------- per-board rules
# What PCBWay must do differently for some parts.  Every other part: PCBWay buys and places it as listed.
NOTE_TRIM = "Through-hole: cut every lead to 2.5 mm or less below the board (it sits in 3.5 mm pockets in a printed base)."
BOARDS = {
    "base_board_revB": dict(
        title="Base board RevB", fab="fab_base_revB",
        dnp={"J7": "DO NOT PLACE and do not buy (spare header, not fitted)."},
        notes={
            "U6": "Through-hole isolated DC-DC. Pin 1 (marked on the module) goes to the SQUARE pad. The 8-pin pattern is the same turned "
                  "180°, so check pin 1: the body must sit inside its silkscreen outline, label face toward the board centre (−X). " + NOTE_TRIM,
            "J1": NOTE_TRIM, "J2": "Keyed IDC header: key slot as on the silkscreen. " + NOTE_TRIM, "J3": NOTE_TRIM, "J4": NOTE_TRIM, "J5": NOTE_TRIM,
            "J6": "Fit it (programming header). " + NOTE_TRIM,
            "D1": "Polarity: cathode band as on the silkscreen.", "D2": "Polarity: cathode band as on the silkscreen.",
            "D3": "LED polarity as on the silkscreen.", "D4": "LED polarity as on the silkscreen.",
            "F1": "No substitute (hold current sets the 12 V limit).",
            "U8": "No substitute (5 kVrms isolator, outputs default LOW).",
        },
        customer=[],
    ),
    "trigger_board_revB": dict(
        title="Trigger board RevB (top plate)", fab="fab_trigger_revB",
        dnp={},
        notes={
            "T1": "Through-hole trigger transformer. Pin 1 at the pad with the arc mark. Keep the 1.2 mm hole at the outer end of the "
                  "HV pad (beside pin 2) OPEN and free of solder: the customer fits a 20 kV diode there after assembly. No substitute.",
            "C1": "Must be C0G (NP0), 630 V, 1812. No substitute in X7R or lower voltage.",
            "Q1": "No substitute.", "L1": "Bottom side. No substitute (470 µH, 400 V rated).",
            "J1": "Through-hole.",
            "D1": "Polarity: cathode band as on the silkscreen. 1000 V part: no lower-voltage substitute.",
            "R12": "1206, 200 V rated: no 0805 or lower-voltage substitute.", "R40": "1206, 200 V rated: no lower-voltage substitute.",
            "U16": "No substitute.", "U20": "No substitute.", "U21": "No substitute.",
        },
        # not bought or placed by PCBWay: the HV harness, and board features that look like parts
        customer=[
            ("X1", "Seat pad, 12.1 mm plated hole", "Customer solders a brass seat here after assembly. Keep the hole free of solder."),
            ("X2", "M5 lug pad, 5.3 mm plated hole", "Bolted terminal, no part. Keep the pad free of solder blobs."),
            ("X3", "HV bleed pad, 1.2 mm plated hole", "Customer fits RH1's low end here. Keep the hole free of solder."),
            ("P1 P2", "Gas ports, 3.0 mm non-plated", "Holes only."),
            ("H1–H6", "Clamp bolt holes, 3.4 mm non-plated", "Holes only."),
        ],
    ),
}

BOARDS["base_board_revC"] = dict(BOARDS["base_board_revB"], title="Base board RevC")
BOARDS["base_board_revC"]["fab"] = "fab_base_revC"
BOARDS["base_board_revC"]["notes"] = dict(BOARDS["base_board_revB"]["notes"], **{
    "J8": NOTE_TRIM,
    "J9": "USB-C receptacle, vertical. Solder the shell legs as well as the contacts. No substitute. " + NOTE_TRIM,
    "U15": "Through-hole fibre receiver (1 mm plastic fibre). Seat it flat on the board, as its silkscreen outline. No substitute. " + NOTE_TRIM,
    "U10": "No substitute (5 kVrms isolator, outputs default LOW).",
    "U13": "No substitute (2.5 kVrms isolator: it is the USB side's isolation).",
})
BOARDS["trigger_board_revC"] = dict(BOARDS["trigger_board_revB"], title="Trigger board RevC (top plate)", fab="fab_trigger_revC")
BOARDS["trigger_board_revC"]["notes"] = dict(BOARDS["trigger_board_revB"]["notes"], **{
    "J1": "Through-hole JST PH, 8-way, 2.0 mm pitch.",
    "R63": "1206, 200 V rated: no 0805 or lower-voltage substitute.",
    "U30": "Top side. Supplied blank: the customer programs it on the board through the test pads TP9-TP13.",
    "U31": "No substitute.",
    "U32": "No substitute (1500 V PhotoMOS). The part has no pin 5 and the footprint no pad 5. Pin 1 as on the silkscreen.",
})
BOARDS["trigger_board_revC"]["customer"] = BOARDS["trigger_board_revB"]["customer"] + [
    ("X4", "Busbar sense ring, exposed copper on the bottom face round bolt hole H2", "Board feature, not a part: leave it bare (no solder, no "
     "part, no coating). The customer's clamp spacer sits on it."),
]
# RevD (Claude 2026-12-04): RevC's copper and parts on a specified 1.6 mm stack (Danny 2026-12-04 12:31).
BOARDS["trigger_board_revD"] = dict(BOARDS["trigger_board_revC"], title="Trigger board RevD (top plate, 1.6 mm)", fab="fab_trigger_revD")
# Base board RevD (Claude 2026-12-08): U15 (HFBR-2526ETZ, obsolete) replaced by D7 IF-D91B + U17 OPA356 (Danny 2026-12-08
# 12:47, 12:51, 13:01). Run with PKG_DATE=2026-12-08 so it lands in its own dated folder.
BOARDS["base_board_revD"] = dict(BOARDS["base_board_revC"], title="Base board RevD", fab="fab_base_revD")
BOARDS["base_board_revD"]["notes"] = {k: v for k, v in BOARDS["base_board_revC"]["notes"].items() if k != "U15"}
BOARDS["base_board_revD"]["notes"].update({
    "D7": "Through-hole fibre-optic photodiode (connector-less housing for 1 mm plastic fibre). Seat it flat with its two "
          "locating pegs in their holes and its nut toward the board edge, as the silkscreen outline. Pin 1 (anode) is the "
          "SQUARE pad. Leave the 2.7 mm hole through its tab clear: the customer fits an M2.5 screw. No flux into the fibre "
          "opening; do not wash it. ESD sensitive. No substitute. " + NOTE_TRIM,
    "U17": "No substitute (OPA356AIDBVR, 200 MHz op amp).",
    "C29": "1.5 pF C0G (NP0) only: no X7R substitute.",
})
BOARDS["base_board_revD"]["customer"] = list(BOARDS["base_board_revC"].get("customer", [])) + [
    ("D7 tab", "2.7 mm non-plated hole through D7's tab", "Customer fits an M2.5 x 10 screw and nut after assembly. Keep clear."),
]
# Trigger board RevE (Claude 2026-12-09): RevD plus two NTC thermistors, RT1 at the seat (bottom face, just outside the
# gasket) and RT2 at transformer T2, each with a 10k bias and a 100 nF filter (Danny 2026-12-09 13:13 "Y").
# Run with PKG_DATE=2026-12-09.
BOARDS["trigger_board_revE"] = dict(BOARDS["trigger_board_revD"], title="Trigger board RevE (top plate, 1.6 mm)", fab="fab_trigger_revE")
BOARDS["trigger_board_revE"]["notes"] = dict(BOARDS["trigger_board_revD"]["notes"], **{
    "RT1": "NTC thermistor, 0603, Murata NCU18XH103F60RB only (no substitute: the firmware uses its curve). RT1 is on the "
           "BOTTOM side, RT2 on the top. Their pad 2 joins the ground pour solid, without thermal spokes, by design.",
})
for k in [k for k in BOARDS if not k.endswith(REV)]:
    del BOARDS[k]

def first(refs):
    return refs.split()[0]

def build(board):
    cfg = BOARDS[board]
    od = os.path.join(OUT, board)
    os.makedirs(od, exist_ok=True)
    info = board_parts(os.path.join(HERE, board + ".kicad_pcb"))

    # ---- BOM rows
    rows, harness = [], []
    in_harness = False
    for r in csv.DictReader(open(os.path.join(HERE, board + "_BOM.csv"))):
        if not r["Qty"]:
            in_harness = True
            continue
        mk, mpn, extra = split_mpn(r["MPN / description"])
        refs = r["Refs"].split()
        if in_harness:
            harness.append((r["Refs"], int(r["Qty"]), mk, mpn, r["Value"], r["Footprint"], extra, r["Datasheet"]))
            continue
        if refs[0] in ("X2", "X4"):     # the lug and the sense ring are pads, not parts
            continue
        kinds = {info[x][0] for x in refs}
        sides = {info[x][1] for x in refs}
        typ = "/".join(sorted(kinds))
        note = ""
        for x in refs:
            if x in cfg["notes"]:
                note = cfg["notes"][x]
                break
        if refs[0] == "T1":
            note = cfg["notes"]["T1"]
        dnp = refs[0] in cfg["dnp"]
        if dnp:
            note = cfg["dnp"][refs[0]]
        if "Bottom" in sides and "Top" in sides:
            side = "Top and bottom (side per part in the centroid file)"
        else:
            side = sides.pop()
        desc = r["Value"] + (f" ({extra})" if extra else "")
        if mpn.startswith("SS14"):
            note = (note + " " if note else "") + "Any Vishay SS14-E3 packaging suffix."
        rows.append(dict(refs=" ".join(refs), qty=int(r["Qty"]), mk=mk, mpn=mpn, desc=desc, pkg=r["Footprint"].split(":")[-1],
                         typ=typ, side=side, place="DO NOT PLACE" if dnp else "PCBWay", note=note, ds=r["Datasheet"]))

    # ---- workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "BOM"
    F = "Arial"
    hdr = ["Item #", "Designator", "Qty", "Manufacturer", "Mfg Part #", "Description / Value", "Package / Footprint", "Type",
           "Side", "Assembled by", "Your Instructions / Notes", "Datasheet"]
    ws.append([f"Spark Gap Module build 1 · {cfg['title']} · PCBWay BOM · {DATE}"])
    ws["A1"].font = Font(name=F, bold=True, size=12)
    ws.append(["Every line is bought and placed by PCBWay unless 'Assembled by' says otherwise. Substitutes: resistors and "
               "capacitors of the same value, package, tolerance, voltage and dielectric only; nothing else without asking."])
    ws["A2"].font = Font(name=F, italic=True, size=9)
    ws.append(hdr)
    H = 3
    thin = Side(style="thin", color="BFBFBF")
    for c in ws[H]:
        c.font = Font(name=F, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="2F5597")
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for i, r in enumerate(rows, 1):
        ws.append([i, r["refs"], r["qty"], r["mk"], r["mpn"], r["desc"], r["pkg"], r["typ"], r["side"], r["place"], r["note"], r["ds"]])
        row = ws.max_row
        if r["ds"].startswith("http"):
            ws.cell(row, 12).hyperlink = r["ds"]
            ws.cell(row, 12).font = Font(name=F, color="0563C1", underline="single", size=9)
        if r["place"] != "PCBWay":
            for c in ws[row]:
                c.fill = PatternFill("solid", fgColor="FCE4D6")
    last = ws.max_row
    ws.append(["", "Total parts placed by PCBWay", f'=SUMIF(J{H + 1}:J{last},"PCBWay",C{H + 1}:C{last})'])
    ws.append(["", "SMD parts placed", f'=SUMIFS(C{H + 1}:C{last},J{H + 1}:J{last},"PCBWay",H{H + 1}:H{last},"SMD")'])
    ws.append(["", "Mixed SMD + through-hole parts placed", f'=SUMIFS(C{H + 1}:C{last},J{H + 1}:J{last},"PCBWay",H{H + 1}:H{last},"SMD+THT")'])
    ws.append(["", "Through-hole parts placed", f'=SUMIFS(C{H + 1}:C{last},J{H + 1}:J{last},"PCBWay",H{H + 1}:H{last},"THT")'])
    ws.append(["", "Unique lines placed", f'=COUNTIF(J{H + 1}:J{last},"PCBWay")'])
    for rr in ws.iter_rows(min_row=H + 1, max_row=ws.max_row):
        for c in rr:
            if c.column != 12 or not str(c.value or "").startswith("http"):
                c.font = Font(name=F, size=9, bold=c.row > last)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if c.row <= last:
                c.border = Border(top=thin, bottom=thin, left=thin, right=thin)
    for col, w in zip("ABCDEFGHIJKL", [6, 26, 5, 18, 22, 26, 26, 7, 14, 13, 52, 40]):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "C4"

    if harness or cfg["customer"]:
        w2 = wb.create_sheet("Not for PCBWay")
        w2.append(["Fitted by the customer after assembly, or board features that are not parts. PCBWay does not buy or place these."])
        w2["A1"].font = Font(name=F, bold=True)
        w2.append(["Designator", "Qty", "Manufacturer", "Mfg Part #", "Value", "How it is fitted", "Notes", "Datasheet"])
        for c in w2[2]:
            c.font = Font(name=F, bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="7F7F7F")
        for refs, q, mk, mpn, val, how, extra, ds in harness:
            w2.append([refs, q, mk, mpn, val, how, extra, ds])
            if ds.startswith("http"):
                w2.cell(w2.max_row, 8).hyperlink = ds
        for refs, what, note in cfg["customer"]:
            w2.append([refs, "", "", "", what, "", note, ""])
        for rr in w2.iter_rows(min_row=3):
            for c in rr:
                c.font = Font(name=F, size=9, color="0563C1" if c.column == 8 and c.hyperlink else "000000", underline="single" if c.column == 8 and c.hyperlink else None)
                c.alignment = Alignment(wrap_text=True, vertical="top")
        for col, w in zip("ABCDEFGH", [16, 5, 16, 22, 24, 34, 50, 40]):
            w2.column_dimensions[col].width = w
    bom_path = os.path.join(od, board + "_PCBWay_BOM.xlsx")
    wb.save(bom_path)

    # ---- centroid: only what PCBWay places, coordinates exactly as exported with the Gerbers
    placed = set()
    for r in rows:
        if r["place"] == "PCBWay" and "SMD" in r["typ"]:     # PCBWay: through-hole designators may be left out; T1-T5's origin is pin 1
            placed |= set(r["refs"].split())
    cpl = list(csv.DictReader(open(os.path.join(HERE, board + "_CPL.csv"))))
    cen = os.path.join(od, board + "_PCBWay_centroid.csv")
    got = set()
    with open(cen, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X(mm)", "Mid Y(mm)", "Layer", "Rotation"])
        for r in cpl:
            if r["Ref"] in placed:
                w.writerow([r["Ref"], "%.3f" % float(r["PosX"]), "%.3f" % float(r["PosY"]), "Top" if r["Side"] == "top" else "Bottom",
                            "%g" % float(r["Rot"])])
                got.add(r["Ref"])
    missing = placed - got
    assert not missing, missing

    # ---- Gerber zip (no drill maps: they are drawings, not layers)
    fd = os.path.join(HERE, cfg["fab"])
    gz = os.path.join(od, board + "_gerbers.zip")
    with zipfile.ZipFile(gz, "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(os.listdir(fd)):
            if "drl_map" not in n:
                z.write(os.path.join(fd, n), n)

    # ---- assembly drawings
    for s, side in (("F", "top"), ("B", "bottom")):
        svg = f"/tmp/asm_{board}_{s}.svg"
        subprocess.run(["kicad-cli", "pcb", "export", "svg", "-o", svg, "-l", f"{s}.Fab,{s}.Silkscreen,{s}.Mask,Edge.Cuts", "--page-size-mode", "2",
                        "--exclude-drawing-sheet"] + (["--mirror"] if s == "B" else []) + [os.path.join(HERE, board + ".kicad_pcb")],
                       check=True, capture_output=True)
        subprocess.run(["rsvg-convert", "-f", "pdf", "-b", "white", svg, "-o", os.path.join(od, f"{board}_assembly_{side}.pdf")], check=True)
    n_smd = sum(r["qty"] for r in rows if r["place"] == "PCBWay" and "SMD" in r["typ"])
    n_tht = sum(r["qty"] for r in rows if r["place"] == "PCBWay" and r["typ"] == "THT")
    sides = collections.Counter(info[x][1] for x in placed if "SMD" in info[x][0])
    print(board, "lines", len(rows), "placed", len(placed), "SMD", n_smd, "THT", n_tht, "SMD by side", dict(sides),
          "unique placed", sum(1 for r in rows if r["place"] == "PCBWay"), "harness", len(harness))

if __name__ == "__main__":
    for b in BOARDS:
        if sys.argv[2:] and b not in sys.argv[2:]:
            continue
        build(b)
