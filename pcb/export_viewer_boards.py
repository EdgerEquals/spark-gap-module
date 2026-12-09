"""Write cad/viewer_boards.json for the 3D viewer: each board's outline (with cut-outs), large holes, and every part's
courtyard box, side, reference, value and footprint. Frame coordinates (x = x_kicad - 100, y = 100 - y_kicad). Claude 2026-11-26; RevC boards 2026-11-29;
base board RevC and trigger board RevD 2026-12-07 (repo-relative paths); trigger board RevE 2026-12-09.
    python3 export_viewer_boards.py   (KiCad 7 pcbnew)
"""
import json, os, pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
fx = lambda v: round(v / 1e6 - 100.0, 3)
fy = lambda v: round(100.0 - v / 1e6, 3)
out = {}
for key, path in (("base", os.path.join(HERE, "base_board_revD.kicad_pcb")), ("trigger", os.path.join(HERE, "trigger_board_revE.kicad_pcb"))):
    b = pcbnew.LoadBoard(path)
    poly = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(poly)
    outlines = []
    for k in range(poly.OutlineCount()):
        o = poly.Outline(k)
        outer = [(fx(o.CPoint(i).x), fy(o.CPoint(i).y)) for i in range(o.PointCount())]
        holes = []
        for h in range(poly.HoleCount(k)):
            hh = poly.Hole(k, h); holes.append([(fx(hh.CPoint(i).x), fy(hh.CPoint(i).y)) for i in range(hh.PointCount())])
        outlines.append({"outer": outer, "holes": holes})
    drills = []
    parts = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                d = p.GetDrillSize()
                if min(d.x, d.y) >= 2.0e6:
                    c = p.GetPosition(); drills.append((fx(c.x), fy(c.y), round(min(d.x, d.y) / 1e6, 3)))
        side = "B" if fp.IsFlipped() else "F"
        cy = fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd)
        if cy.OutlineCount():
            bb = cy.BBox()
        else:
            bb = fp.GetBoundingBox(False, False)
        poly_pts = []
        if cy.OutlineCount():
            oo = cy.Outline(0); poly_pts = [(fx(oo.CPoint(i).x), fy(oo.CPoint(i).y)) for i in range(oo.PointCount())]
        parts.append({"ref": fp.GetReference(), "val": fp.GetValue(), "fp": fp.GetFPID().GetLibItemName().wx_str(), "side": side, "poly": poly_pts,
                      "x0": fx(bb.GetLeft()), "x1": fx(bb.GetRight()), "y0": fy(bb.GetBottom()), "y1": fy(bb.GetTop()),
                      "rot": round(fp.GetOrientationDegrees(), 1)})
    out[key] = {"thickness": round(b.GetDesignSettings().GetBoardThickness() / 1e6, 3), "outlines": outlines, "drills": drills, "parts": parts}
json.dump(out, open(os.path.join(HERE, "..", "cad", "viewer_boards.json"), "w"))
for k, v in out.items():
    xs = [p[0] for o in v["outlines"] for p in o["outer"]]; ys = [p[1] for o in v["outlines"] for p in o["outer"]]
    print(k, "t", v["thickness"], "outlines", len(v["outlines"]), "holes", sum(len(o["holes"]) for o in v["outlines"]), "drills", len(v["drills"]),
          "parts", len(v["parts"]), "x %.1f..%.1f y %.1f..%.1f" % (min(xs), max(xs), min(ys), max(ys)))
    print(sorted(set((p["fp"], p["side"]) for p in v["parts"])))
