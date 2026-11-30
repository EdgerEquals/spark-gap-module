"""Base board RevC: minimum copper spacing across each isolation barrier, per layer.
  1. seat-potential side (ISO_*, TRIG_ISO .. DATA_ISO) against everything else (U6, U8, U10 across the band);
  2. USB island (USB_GND side of U13) against the board's GND side.
Pads count as their real outlines; tracks and vias as drawn; pour fills as filled. Claude, 2026-11-29."""
import sys, pcbnew
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
ISO = {"ISO_GND", "ISO_15V", "ISO_3V3", "ISO_NEG5", "TRIG_ISO", "CHG_EN_ISO", "CHG_PWM_ISO", "CHG_DONE_ISO", "CMD_ISO", "DATA_ISO"}
USB = {"USB_GND", "VBUS", "CC1", "CC2", "USB_DP_C", "USB_DM_C", "USB_DP", "USB_DM", "USB_3V3", "FT_TXD", "FT_RXD"}
fn = sys.argv[1] if len(sys.argv) > 1 else "base_board_revC.kicad_pcb"
b = pcbnew.LoadBoard(fn)
mm = pcbnew.ToMM
def dom(n):
    return "iso" if n in ISO else ("usb" if n in USB else "gnd")
out = []
for layer, lname in ((pcbnew.F_Cu, "F.Cu"), (pcbnew.B_Cu, "B.Cu")):
    g = {"iso": [], "usb": [], "gnd": []}
    for t in b.GetTracks():
        if not t.IsOnLayer(layer) or not t.GetNetname():
            continue
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition(); geom = Point(mm(p.x), mm(p.y)).buffer(mm(t.GetWidth()) / 2)
        else:
            geom = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)
        g[dom(t.GetNetname())].append(geom)
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if not p.IsOnLayer(layer) or not p.GetNetname():
                continue
            o = p.GetEffectivePolygon().Outline(0)
            g[dom(p.GetNetname())].append(Polygon([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]).buffer(0))
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(layer):
            continue
        fill = z.GetFilledPolysList(layer)
        for i in range(fill.OutlineCount()):
            o = fill.Outline(i)
            pts = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
            if len(pts) > 2:
                g[dom(z.GetNetname())].append(Polygon(pts).buffer(0))
    U = {k: unary_union(v) for k, v in g.items()}
    for a, c, what in (("iso", "gnd", "seat side to GND side"), ("iso", "usb", "seat side to USB island"),
                       ("usb", "gnd", "USB island to GND side")):
        d = U[a].distance(U[c])
        out.append((lname, what, round(d, 3)))
for r in out:
    print("%-5s %-26s %.3f mm" % r)
