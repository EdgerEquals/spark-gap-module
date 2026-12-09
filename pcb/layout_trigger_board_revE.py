"""Spark Gap Module, build 1: TRIGGER BOARD RevE layout, as an engineering change on the routed RevD board.
Claude, 2026-12-09, after Danny 13:13 "Y" (thermistors at the seat and among the transformers).

    python3 eco_apply.py trigger_board_revD.kicad_pcb trigger_board_revE_parts.json /tmp/trigE_eco.kicad_pcb
    python3 layout_trigger_board_revE.py place    -> trigger_board_revE.kicad_pcb (placed), /tmp routing copy
    cp /tmp/trigger_board_revE_route.kicad_pcb /tmp/trigE_maze.kicad_pcb; cp trigger_board_revE.kicad_pro /tmp/trigE_maze.kicad_pro
    python3 fix_trigE_u30_escape.py /tmp/trigE_maze.kicad_pcb
    python3 route_trigE.py /tmp/trigE_maze.kicad_pcb    (maze router; Freerouting took over 900 s on six layers)
    python3 layout_trigger_board_revE.py finish   -> the same U30 change, the new nets' copper copied from the routed
                                                     copy, silkscreen, pours

RevD's stack, copper and parts stay as they are and locked; only the six new parts are placed (spots found by
place_search.py: courtyards 0.15 apart, pads 0.25 from other nets' copper, outside every no-track rule area) and only
their nets are routed. ISO_GND pads join the pours.
"""
import sys, os, json, shutil
import pcbnew

MM, T = pcbnew.FromMM, pcbnew.ToMM
NAME = "trigger_board_revE"
ECO = "/tmp/trigE_eco.kicad_pcb"
PLACE = {   # KiCad mm (board centre 100, 100), rotation, side; from place_search.py, 2026-12-09
    # RT1: underside (the gas face), just outside the gasket: courtyard 14.79 mm from the seat's axis, outside the
    # top plate's r 14.5 keep-out (FKM ring r 11-13). Its ISO_GND pad sits in the B.Cu ISO_GND pour, which runs solid
    # out from the seat's ring. First tried beside the seat on the top face (92.25, 99.50): that spot is boxed in by
    # the ring of gate drivers inside the gasket's no-via zone, so its signal had no way out (maze router, 2026-12-09).
    "RT1": (107.25, 85.25, 270, "B"),
    "RT2": (81.00, 57.75, 270, "F"),   # beside T2, on the ISO_GND pour that T2's pin 1 (ISO_GND) sits in
    "C61": (68.75, 64.60, 270, "F"),   # NTC_SEAT filter at U30
    "C62": (67.00, 65.35, 270, "F"),   # NTC_COIL filter at U30
    "R80": (85.25, 56.50, 90, "F"),    # NTC_SEAT bias, 10k to TB_3V3 (83.50, 57.60 could not be reached)
    "R81": (82.50, 55.10, 180, "F"),   # NTC_COIL bias, 10k to TB_3V3
}
SOLID = (("RT1", "2"), ("RT2", "2"))   # thermistor ISO_GND pads joined solid to the pour (no spokes), for heat
NEW_NETS = ("NTC_SEAT", "NTC_COIL", "TB_3V3")
ROUTED = "/tmp/trigE_maze.kicad_pcb"   # route_trigE.py's output

def fps(b):
    return {f.GetReference(): f for f in b.GetFootprints()}

def place():
    b = pcbnew.LoadBoard(ECO)
    F = fps(b)
    for r, (x, y, rot, side) in PLACE.items():
        if F[r].IsFlipped() != (side == "B"):
            F[r].Flip(F[r].GetPosition(), False)
        F[r].SetOrientationDegrees(rot); F[r].SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        F[r].Reference().SetVisible(False)
    for r, num in SOLID:
        for p in F[r].Pads():
            if p.GetNumber() == num:
                assert p.GetNetname() == "ISO_GND"
                p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    b.BuildConnectivity()
    pcbnew.SaveBoard(NAME + ".kicad_pcb", b)
    for ext in (".kicad_pro", ".kicad_dru"):
        if os.path.exists("trigger_board_revD" + ext):
            shutil.copy("trigger_board_revD" + ext, NAME + ext)
    r = pcbnew.LoadBoard(NAME + ".kicad_pcb")
    for z in list(r.Zones()):
        if not z.GetIsRuleArea():
            r.Delete(z)
    for t in r.GetTracks():
        t.SetLocked(True)
    pcbnew.SaveBoard("/tmp/" + NAME + "_route.kicad_pcb", r)
    print("DSN:", pcbnew.ExportSpecctraDSN(r, NAME + "_route.dsn"))

def finish():
    import subprocess
    subprocess.run([sys.executable, "fix_trigE_u30_escape.py", NAME + ".kicad_pcb"], check=True)   # same change as the routing copy
    b = pcbnew.LoadBoard(NAME + ".kicad_pcb")
    old = [t for t in b.GetTracks() if t.GetNetname() in NEW_NETS]
    def covered(t):
        if t.GetClass() == "PCB_VIA":
            return any(u.GetClass() == "PCB_VIA" and u.GetNetname() == t.GetNetname() and u.GetPosition() == t.GetPosition() for u in old)
        s_, e_ = t.GetStart(), t.GetEnd()
        m_ = pcbnew.VECTOR2I((s_.x + e_.x) // 2, (s_.y + e_.y) // 2)
        same = [u for u in old if u.GetClass() != "PCB_VIA" and u.GetNetname() == t.GetNetname() and u.GetLayer() == t.GetLayer()]
        return all(any(u.HitTest(p, 0) for u in same) for p in (s_, e_, m_))
    scratch = pcbnew.LoadBoard(ROUTED)
    new = 0
    for t in scratch.GetTracks():
        if t.GetNetname() not in NEW_NETS or covered(t):
            continue
        c = t.Duplicate(); c.SetNet(b.FindNet(t.GetNetname())); b.Add(c); new += 1
    print("new tracks/vias:", new)
    for d in b.GetDrawings():
        if d.GetClass() in ("PTEXT", "PCB_TEXT"):
            s = d.GetText()
            if s == "SPARK GAP B1 TOP PLATE RevD":
                d.SetText("SPARK GAP B1 TOP PLATE RevE")
            elif s == "EMMICo 2026-11":
                d.SetText("EMMICo 2026-12")
    u30 = fps(b)["U30"].Reference()            # C61 now sits where U30's label was: the label goes on U30's body
    u30.SetTextAngleDegrees(0); u30.SetPosition(pcbnew.VECTOR2I(MM(73.50), MM(65.50)))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(NAME + ".kicad_pcb", b)
    # then: python3 fix_trigE_gnd_vias.py trigger_board_revE.kicad_pcb

if __name__ == "__main__":
    {"place": place, "finish": finish}[sys.argv[1]]()
