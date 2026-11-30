"""Minimal Specctra SES importer for KiCad 7 pcbnew (wires and vias only)."""
import re, pcbnew

def tokenize(s):
    return re.findall(r'\(|\)|"[^"]*"|[^\s()]+', s)

def parse(tokens):
    stack = [[]]
    for t in tokens:
        if t == "(":
            stack.append([])
        elif t == ")":
            x = stack.pop(); stack[-1].append(x)
        else:
            stack[-1].append(t.strip('"'))
    return stack[0][0]

def find(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key:
            yield c

def import_ses(board, path):
    tree = parse(tokenize(open(path).read()))
    routes = next(find(tree, "routes"))
    res = next(find(routes, "resolution"))
    scale = {"um": 1000, "mm": 1_000_000}[res[1]] / float(res[2])   # nm per unit
    to_nm = lambda v: int(round(float(v) * scale))
    net_out = next(find(routes, "network_out"))
    layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu}
    vias_def = {}
    lib = list(find(routes, "library_out"))
    nt = nv = 0
    for net in find(net_out, "net"):
        name = net[1]
        code = board.GetNetcodeFromNetname(name)
        ni = board.FindNet(name)
        for w in find(net, "wire"):
            for path in find(w, "path"):
                layer, width = path[1], to_nm(path[2])
                xy = [to_nm(v) for v in path[3:]]
                pts = [(xy[i], -xy[i + 1]) for i in range(0, len(xy), 2)]
                for a, b in zip(pts[:-1], pts[1:]):
                    t = pcbnew.PCB_TRACK(board)
                    t.SetStart(pcbnew.VECTOR2I(*a)); t.SetEnd(pcbnew.VECTOR2I(*b))
                    t.SetWidth(width); t.SetLayer(layers[layer]); t.SetNet(ni); board.Add(t); nt += 1
        for v in find(net, "via"):
            pad = v[1]
            m = re.search(r"_(\d+):(\d+)_um", pad)
            dia, drill = int(m.group(1)) * 1000, int(m.group(2)) * 1000
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(pcbnew.VECTOR2I(to_nm(v[2]), -to_nm(v[3])))
            via.SetWidth(dia); via.SetDrill(drill); via.SetNet(ni)
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); board.Add(via); nv += 1
    return nt, nv
