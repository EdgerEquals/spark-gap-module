"""Apply a new SKiDL parts list (…_parts.json) to an existing routed board: an engineering change order.
Claude, 2026-11-29 (RevC of both build-1 boards).

    python3 eco_apply.py OLD.kicad_pcb NEW_parts.json OUT.kicad_pcb

* Parts that exist (same reference) keep their place; a changed footprint is swapped in at the same position and
  rotation, pin 1 kept where it was; pads take the new netlist's nets.
* Tracks and vias touching a pad whose net changed are deleted (they belonged to the old net).
* New parts are loaded from the KiCad libraries (or SparkGap.pretty) and parked in a row below the board, to be placed.
* Nets are created as needed. The .kicad_pro and .kicad_dru are copied beside OUT.
"""
import sys, os, json, shutil, pcbnew

LIBS = "/usr/share/kicad/footprints"
LOCAL = {"SparkGap": os.path.join(os.path.dirname(os.path.abspath(__file__)), "SparkGap.pretty")}

def load_fp(fpid):
    lib, name = fpid.split(":")
    path = LOCAL.get(lib, os.path.join(LIBS, lib + ".pretty"))
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise SystemExit("footprint not found: " + fpid)
    return fp

def main(old, parts_json, out):
    b = pcbnew.LoadBoard(old)
    parts = json.load(open(parts_json))
    nets = {}
    def net(name):
        if not name or name.startswith("__NOCONNECT"):
            return None
        if name in nets:
            return nets[name]
        n = b.FindNet(name)
        if n is None:
            n = pcbnew.NETINFO_ITEM(b, name); n.thisown = 0; b.Add(n)   # the board owns it (else Python frees it)
        nets[name] = n
        return n
    have = {fp.GetReference(): fp for fp in b.GetFootprints()}
    want = {p["ref"]: p for p in parts}
    changed_pads, swapped, added, removed = [], [], [], []
    # parts gone from the netlist (keep mechanical holes and test points the layout added itself)
    for ref, fp in have.items():
        if ref not in want and not ref.startswith(("H", "TP", "P", "X", "MK")) and fp.GetValue() != "CHRONICLES":
            removed.append(ref)
    park_x, park_y = None, None
    bb = b.GetBoardEdgesBoundingBox()
    park_x, park_y = bb.GetLeft(), bb.GetBottom() + pcbnew.FromMM(15)
    for ref, p in want.items():
        fp = have.get(ref)
        fpid = p["footprint"]
        if fp is None:
            fp = load_fp(fpid); fp.SetReference(ref); fp.SetValue(p["value"])
            fp.SetPosition(pcbnew.VECTOR2I(park_x, park_y)); park_x += pcbnew.FromMM(12)
            if park_x > bb.GetRight():
                park_x = bb.GetLeft(); park_y += pcbnew.FromMM(14)
            b.Add(fp); added.append(ref)
        elif str(fp.GetFPID().GetUniStringLibId()) != fpid and str(fp.GetFPID().GetUniStringLibId()) == fpid.split(":")[1]:
            # same footprint, the board's copy only lacks the library name (an earlier ECO): name it, change nothing else
            lib, name = fpid.split(":"); fp.SetFPID(pcbnew.LIB_ID(lib, name))
        elif str(fp.GetFPID().GetUniStringLibId()) != fpid:
            new = load_fp(fpid); new.SetReference(ref); new.SetValue(p["value"])
            # keep pad 1 where it was
            old1 = [q for q in fp.Pads() if q.GetNumber() == "1"][0].GetPosition()
            new.SetOrientation(fp.GetOrientation()); new.SetLayer(fp.GetLayer())
            if fp.GetLayer() == pcbnew.B_Cu and new.GetLayer() != pcbnew.B_Cu:
                new.Flip(new.GetPosition(), False)
            new.SetPosition(fp.GetPosition())
            n1 = [q for q in new.Pads() if q.GetNumber() == "1"][0].GetPosition()
            new.Move(pcbnew.VECTOR2I(old1.x - n1.x, old1.y - n1.y))
            for f in (new.Reference(), new.Value()):
                f.SetVisible(fp.Reference().IsVisible() if f is new.Reference() else False)
            b.Remove(fp); b.Add(new); fp = new; swapped.append(ref)
        fp.SetValue(p["value"])
        for pad in fp.Pads():
            name = p["pins"].get(pad.GetNumber())
            n = net(name)
            old_name = pad.GetNetname()
            if n is None:
                pad.SetNetCode(0)
            else:
                pad.SetNet(n)
            if old_name and old_name != (name or "") and not (name or "").startswith("__NOCONNECT"):
                changed_pads.append((ref, pad.GetNumber(), old_name, name))
            elif old_name and (name is None or name.startswith("__NOCONNECT")):
                changed_pads.append((ref, pad.GetNumber(), old_name, None))
    # tracks on a changed pad that still carry the old net: collect them first, then delete in C++ (BOARD.Delete),
    # so no Python wrapper is left owning a freed item
    fps_now = {f.GetReference(): f for f in b.GetFootprints()}
    kill = {}
    tracks = list(b.GetTracks())
    for ref, num, old_name, new_name in changed_pads:
        pad = [q for q in fps_now[ref].Pads() if q.GetNumber() == num][0]
        for t in tracks:
            if t.GetNetname() != old_name:
                continue
            if t.GetClass() == "PCB_VIA":
                hit = pad.HitTest(t.GetPosition())
            else:
                hit = pad.HitTest(t.GetStart()) or pad.HitTest(t.GetEnd())
            if hit:
                kill[t.m_Uuid.AsString()] = t
    for t in kill.values():
        b.Delete(t)
    dead = len(kill)
    for ref in removed:
        b.Delete(have[ref])
    b.BuildConnectivity()
    pcbnew.SaveBoard(out, b)
    base_old, base_new = os.path.splitext(old)[0], os.path.splitext(out)[0]
    for ext in (".kicad_pro", ".kicad_dru"):
        if os.path.exists(base_old + ext):
            shutil.copy(base_old + ext, base_new + ext)
    print("swapped", swapped); print("added", len(added), added); print("removed", removed)
    print("pads whose net changed", len(changed_pads)); [print("  ", c) for c in changed_pads]
    print("tracks/vias deleted at those pads", dead)

if __name__ == "__main__":
    main(*sys.argv[1:4])
