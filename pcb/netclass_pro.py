"""KiCad 7 keeps net-class assignments in the .kicad_pro (netclass_patterns), not in the board. pcbnew's per-net
SetNetClass is lost on save, so write the patterns into the project after every save."""
import json, os, re

CLASSES = {"Power": ["ISO_GND", "ISO_15V"],
           "HV300": ["HV_CAP", "BOOST_SW", "COIL_PRI", "DIVA_D1", "DIVB_D1"],
           "HV": ["HV_SEC"]}

def fix_pro(board_path, classes=None):
    """classes: {class: [regex, ...]}; default is RevA's fixed list."""
    pro = os.path.splitext(board_path)[0] + ".kicad_pro"
    d = json.load(open(pro))
    ns = d.setdefault("net_settings", {})
    ns["netclass_patterns"] = [{"netclass": c, "pattern": "^" + n + "$"} for c, nets in (classes or CLASSES).items() for n in nets]
    ns["netclass_assignments"] = None
    json.dump(d, open(pro, "w"), indent=2)

def classes(board_path):
    """{class: (clearance, width, via_d, via_drill)} and net -> class from the project file."""
    pro = os.path.splitext(board_path)[0] + ".kicad_pro"
    d = json.load(open(pro))["net_settings"]
    cl = {c["name"]: (c["clearance"], c["track_width"], c["via_diameter"], c["via_drill"]) for c in d["classes"]}
    pats = [(p["pattern"], p["netclass"]) for p in (d.get("netclass_patterns") or [])]
    def of(net):
        for pat, c in pats:
            if re.fullmatch(pat.strip("^$"), net or ""):
                return c
        return "Default"
    return cl, of
