"""Grid router (A*) for this project's boards, to route a board or finish what an autorouter leaves open.

    python3 maze_route.py board.kicad_pcb NET [NET ...]

0.1 mm grid on the layers in MAZE_LAYERS (default F.Cu,B.Cu; RevB uses F.Cu,In2.Cu,B.Cu with In1 as the plane).
For each net: rasterise every other net's copper, holes, keep-out areas and the board edge, grown by the larger of the
two net-class clearances plus half the track width; then join the net's copper islands one at a time. Vias cost
30 grid steps and obey the rule areas that forbid them. Pads, locked tracks and zones are never moved.

Modes:
  default             route each net; a net that cannot be joined is routed again ignoring other nets' unlocked
                      tracks, which are ripped up and routed again (a few rounds)
  MAZE_MODE=negotiate negotiated congestion after McMurchie and Ebeling, "PathFinder" (FPGA '95): overlaps are
                      allowed at a cost that grows each pass and stays raised where they recur; only nets still in
                      conflict are routed again
  MAZE_PLANE=NET:Lay  that net is joined by dropping a via onto its plane on layer Lay from each island
Fine-pitch pins the grid cannot see out of get a short straight escape, checked exactly in shapely. The A* is compiled
with numba (maze_astar_nb.py) unless MAZE_NUMBA=0. Net-class patterns in the .kicad_pro are kept on save.
Written for this project (Claude, 2026-11-09; multi-layer, negotiation, plane drops 2026-11-10).
"""
import sys, heapq
import numpy as np
import pcbnew
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, Point, LineString
from netclass_pro import classes, fix_pro

import os
RES = float(os.environ.get("MAZE_RES", "0.1"))
OX, OY = 100.0, 100.0
HALF = float(os.environ.get("MAZE_HALF", "33.0"))        # half the grid span (RevB: 51)
N = int(round(2 * HALF / RES))
mm = pcbnew.ToMM
_LN = {"F.Cu": pcbnew.F_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu, "B.Cu": pcbnew.B_Cu}
if os.environ.get("MAZE_6L"):          # six-layer boards (2026-11-30): In3 and In4 as well
    _LN = {"F.Cu": pcbnew.F_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu, "In3.Cu": pcbnew.In3_Cu,
           "In4.Cu": pcbnew.In4_Cu, "B.Cu": pcbnew.B_Cu}
LAYERS = tuple(_LN[n] for n in os.environ.get("MAZE_LAYERS", "F.Cu,B.Cu").split(","))   # layers tracks may use
OUTER_MIN = float(os.environ.get("MAZE_OUTER_MIN", "0"))   # 2 oz outer copper (2026-11-30): least space on F and B
OUTER = (pcbnew.F_Cu, pcbnew.B_Cu)
LOAD_LAYERS = tuple(_LN.values())        # copper read from every layer (an In1 plane joins its net's vias)
NL = len(LAYERS)
VIA_COST = int(3.0 / RES)
R_EDGE = float(os.environ.get("MAZE_REDGE", "32.0"))     # board radius (RevB: 50)
PARTIAL_RIP = {"ISO_GND"}     # big nets: rip only the clashing pieces
MARGIN = float(os.environ.get("MAZE_MARGIN", "0.08"))   # grid allowance on every clearance: >= half a cell diagonal,
                              # or a diagonal step can graze an obstacle the grid saw as clear

def to_px(x, y):
    return ((x - OX + HALF) / RES, (y - OY + HALF) / RES)

class Item:
    __slots__ = ("net", "layer", "geom", "obj", "kind")
    def __init__(self, net, layer, geom, obj=None, kind="pad"):
        self.net, self.layer, self.geom, self.obj, self.kind = net, layer, geom, obj, kind

class Router:
    def __init__(self, path):
        self.path = path
        self.b = pcbnew.LoadBoard(path)
        self.edge_clear = mm(self.b.GetDesignSettings().m_CopperEdgeClearance)
        if os.environ.get("MAZE_FILL", "1") == "1":
            pcbnew.ZONE_FILLER(self.b).Fill(self.b.Zones())
        self.cl, self.of = classes(path)
        self.items = self.copper()
        self.areas = self.rule_areas()
        self.edge_poly = None
        if os.environ.get("MAZE_EDGE_POLY") == "1":      # any board outline (2026-11-29, base board RevC's tab)
            ps = pcbnew.SHAPE_POLY_SET(); self.b.GetBoardPolygonOutlines(ps)
            o = ps.Outline(0)
            self.edge_poly = Polygon([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]).buffer(0)
        self.graveyard = []
        self.hist = [np.zeros((N, N), dtype=np.float32) for _ in range(NL)]
        yy, xx = np.mgrid[0:N, 0:N]
        self.r = np.hypot((xx + 0.5) * RES - HALF, (yy + 0.5) * RES - HALF)

    def cls(self, net):
        c = self.cl[self.of(net)]
        if os.environ.get("MAZE_W") and net == os.environ.get("MAZE_W_NET"):
            c = (c[0], float(os.environ["MAZE_W"]), c[2], c[3])
        return c

    def copper(self):
        items = []
        for fp in self.b.GetFootprints():
            for p in fp.Pads():
                o = p.GetEffectivePolygon().Outline(0)
                g = Polygon([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]).buffer(0)
                on = [L for L in LOAD_LAYERS if p.IsOnLayer(L)]
                for L in on:
                    items.append(Item(p.GetNetname(), L, g))
                if len(on) > 1:
                    items.append(Item(p.GetNetname(), None, g))          # bridges the layers
                if p.GetDrillSize().x > 0:
                    c = p.GetPosition()
                    items.append(Item("__HOLE__", None, Point(mm(c.x), mm(c.y)).buffer(mm(p.GetDrillSize().x) / 2)))
        for z in self.b.Zones():
            if z.GetIsRuleArea() or not z.GetNetname():
                continue
            for L in LOAD_LAYERS:
                if not z.IsOnLayer(L):
                    continue
                fill = z.GetFilledPolysList(L)
                for i in range(fill.OutlineCount()):
                    o = fill.Outline(i)
                    pts = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
                    holes = []
                    for h in range(fill.HoleCount(i)):
                        hc = fill.Hole(i, h)
                        holes.append([(mm(hc.CPoint(k).x), mm(hc.CPoint(k).y)) for k in range(hc.PointCount())])
                    if len(pts) > 2:
                        zp = Polygon(pts, holes).buffer(0)
                        if zp.area > float(os.environ.get("MAZE_ZONE_MIN", "50")):   # main pour only
                            items.append(Item("Z:" + z.GetNetname(), L, zp, kind="zone"))
        for t in self.b.GetTracks():
            items += self.track_items(t)
        return items

    def track_items(self, t):
        if t.GetClass() == "PCB_VIA":
            c = t.GetPosition()
            g = Point(mm(c.x), mm(c.y)).buffer(mm(t.GetWidth()) / 2)
            return [Item(t.GetNetname(), L, g, t, "via") for L in LOAD_LAYERS] + [Item(t.GetNetname(), None, g, t, "via")]
        s, e = t.GetStart(), t.GetEnd()
        g = LineString([(mm(s.x), mm(s.y)), (mm(e.x), mm(e.y))]).buffer(mm(t.GetWidth()) / 2)
        return [Item(t.GetNetname(), t.GetLayer(), g, t, "track")]

    def rule_areas(self):
        out = []
        for z in self.b.Zones():
            if not z.GetIsRuleArea():
                continue
            o = z.Outline().Outline(0)
            g = Polygon([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]).buffer(0)
            for L in LOAD_LAYERS:
                if z.IsOnLayer(L):
                    out.append((L, g, z.GetDoNotAllowTracks(), z.GetDoNotAllowVias()))
        return out

    def other_clr(self, n):
        return 0.25 if n == "__HOLE__" else self.cls(n)[0]

    def _px(self, geom, d):
        """Buffered geometry as pixel rings, cached per (geometry, distance): the costly part of every mask."""
        key = (id(geom), round(d, 4))
        e = self._bc.get(key)
        if e is None:
            g = geom.buffer(d, 8) if d > 0 else geom
            polys = []
            for poly in getattr(g, "geoms", [g]):
                if poly.is_empty:
                    continue
                f = lambda ring: ((np.asarray(ring.coords)[:, :2] - (OX - HALF, OY - HALF)) / RES).ravel().tolist()
                polys.append((f(poly.exterior), [f(r) for r in poly.interiors]))
            e = (geom, polys)
            self._bc[key] = e
        return e[1]

    def masks(self, net, ignore_tracks=False):
        """(hard, soft, via_hard, via_soft): soft = only other nets' unlocked tracks (used when forcing)."""
        clr, w, vd, vdr = self.cls(net)
        if not hasattr(self, "_bc"):
            self._bc = {}
        def movable(it):
            return it.kind in ("track", "via") and it.obj is not None and not it.obj.IsLocked()
        def skip(it):
            return it.net == net or it.net.startswith("Z:")
        hard, soft = {}, {}
        for L in LAYERS:
            hg, sg = [], []
            for it in self.items:
                if skip(it) or not (it.layer is None or it.layer == L):
                    continue
                c = max(clr, self.other_clr(it.net), OUTER_MIN if L in OUTER else 0.0)
                p = self._px(it.geom, c + w / 2 + MARGIN)
                (sg if movable(it) else hg).extend(p)
            for lay, g, nt, nv in self.areas:
                if lay == L and nt:
                    hg.extend(self._px(g, w / 2 + MARGIN))
            hard[L] = raster_px(hg) | self.outside(self.edge_clear + w / 2 + MARGIN)
            soft[L] = raster_px(sg)
        vh, vs = [], []
        for it in self.items:
            if skip(it):
                continue
            c = max(clr, self.other_clr(it.net), OUTER_MIN if (it.layer is None or it.layer in OUTER) else 0.0)
            p = self._px(it.geom, c + vd / 2 + MARGIN)
            (vs if movable(it) else vh).extend(p)
        for lay, g, nt, nv in self.areas:
            if nv:
                vh.extend(self._px(g, vd / 2 + MARGIN))
        for it in self.items:          # own vias and pads: no second hole on a via, no via in a pad
            if it.net == net and it.layer is None and it.kind == "via":
                vh.extend(self._px(it.geom, vd / 2 + 0.3))
            elif it.net == net and it.kind == "pad" and it.layer is not None:
                vh.extend(self._px(it.geom, vd / 2 + 0.05))
        via_hard = raster_px(vh) | self.outside(self.edge_clear + vd / 2)
        via_soft = raster_px(vs)
        if not ignore_tracks:
            hard = {L: hard[L] | soft[L] for L in LAYERS}; via_hard = via_hard | via_soft
            soft = {L: np.zeros_like(soft[L]) for L in LAYERS}; via_soft = np.zeros_like(via_soft)
        return hard, soft, via_hard, via_soft

    def outside(self, d):
        """Cells closer than d to the board edge or beyond it."""
        if self.edge_poly is None:
            return self.r > R_EDGE - d
        if not hasattr(self, "_out"):
            self._out = {}
        k = round(d, 4)
        if k not in self._out:
            g = self.edge_poly.buffer(-d)
            f = lambda ring: ((np.asarray(ring.coords)[:, :2] - (OX - HALF, OY - HALF)) / RES).ravel().tolist()
            rings = [(f(p.exterior), [f(r) for r in p.interiors]) for p in getattr(g, "geoms", [g]) if not p.is_empty]
            self._out[k] = ~raster_px(rings)
        return self._out[k]

    def islands(self, net):
        own = [it for it in self.items if it.net in (net, "Z:" + net) and it.net != ""]
        isl = []
        for it in own:
            joined = [k for k, I in enumerate(isl) if any(
                (a.layer is None or it.layer is None or a.layer == it.layer) and a.geom.intersects(it.geom) for a in I)]
            if not joined:
                isl.append([it])
            else:
                base = isl[joined[0]]; base.append(it)
                for k in sorted(joined[1:], reverse=True):
                    base += isl.pop(k)
        return isl

    def rip_net(self, net):
        """Remove the net's unlocked tracks and vias (locked escapes, fan-outs and pre-routes stay)."""
        for it in list(self.items):
            if it.net == net and it.kind in ("track", "via") and it.obj is not None and not it.obj.IsLocked():
                self.remove(it.obj)

    def conflicts(self):
        """Nets whose unlocked copper breaks a clearance to another net's copper: {net: set(other nets)}."""
        from shapely.strtree import STRtree
        pool = [it for it in self.items if not it.net.startswith("Z:")]
        tree = STRtree([it.geom for it in pool])
        out = {}
        for i, a in enumerate(pool):
            if a.kind not in ("track", "via") or a.obj is None or a.obj.IsLocked():
                continue
            ca = self.cls(a.net)[0]
            for j in tree.query(a.geom.buffer(1.05)):
                b = pool[j]
                if b.net == a.net or not (a.layer is None or b.layer is None or a.layer == b.layer):
                    continue
                om = OUTER_MIN if (a.layer in OUTER or b.layer in OUTER) and a.layer is not None and b.layer is not None else 0.0
                if a.geom.distance(b.geom) < max(ca, self.other_clr(b.net), om) - 0.01:
                    out.setdefault(a.net, set()).add(b.net)
                    if b.kind in ("track", "via") and b.obj is not None and not b.obj.IsLocked():
                        out.setdefault(b.net, set()).add(a.net)
        return out

    def route_plane(self, net, ignore_tracks=False):
        """A net that owns an inner plane (MAZE_PLANE=NET:Layer): each island not yet on the plane gets the
        shortest stub to any spot where a via can drop onto solid plane copper, and that via."""
        pn, pl = os.environ["MAZE_PLANE"].split(":")
        clr, w, vd, vdr = self.cls(net)
        zone = [it for it in self.items if it.net == "Z:" + net and it.layer == _LN[pl]]
        if not zone:
            return False, set()
        drop_geo = [z.geom.buffer(-(vd / 2 + 0.3)) for z in zone]
        drop = raster([g for g in drop_geo if not g.is_empty])
        ok_all = True
        for guard in range(200):
            isl = [I for I in self.islands(net) if not any(it.net == "Z:" + net for it in I)]
            if not isl:
                return ok_all, set()
            src = min(isl, key=len)
            blocked, soft, via_block, via_soft = self.masks(net, ignore_tracks)
            src_m = {L: raster([it.geom for it in src if it.layer in (L, None)]) for L in LAYERS}
            tgt_m = {L: drop & ~via_block & ~via_soft & ~blocked[L] & ~soft[L] & ~src_m[L] for L in LAYERS}   # never drop onto another net's track
            path = astar(src_m, tgt_m, blocked, via_block, soft, via_soft, self.hist)
            if path is None:
                ok_all = False
                # give up on this island: mark it by a dummy so the loop moves on
                self._plane_skip = getattr(self, "_plane_skip", set()) | {id(src[0].geom)}
                if all(id(I[0].geom) in self._plane_skip for I in isl):
                    return False, set()
                continue
            okmask = [blocked[L] | soft[L] for L in LAYERS]
            ends = [src_m[L] | tgt_m[L] for L in LAYERS]
            segs, vias = path_to_items(path, okmask, ends) if len(path) > 1 else ([], [])
            l, x, y = path[-1]
            end = (float((x + 0.5) * RES - HALF + OX), float((y + 0.5) * RES - HALF + OY))
            vias = list(vias) + [end]
            ni = self.b.FindNet(net); new_items = []
            for (L, a, b_) in segs:
                t = pcbnew.PCB_TRACK(self.b); t.SetLayer(L); t.SetWidth(pcbnew.FromMM(w)); t.SetNet(ni)
                t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
                t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(b_[0]), pcbnew.FromMM(b_[1]))); self.b.Add(t)
                new_items.append(Item(net, L, LineString([a, b_]).buffer(w / 2), t, "track"))
            for c in vias:
                v = pcbnew.PCB_VIA(self.b); v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(c[0]), pcbnew.FromMM(c[1])))
                v.SetWidth(pcbnew.FromMM(vd)); v.SetDrill(pcbnew.FromMM(vdr)); v.SetNet(ni); self.b.Add(v)
                g = Point(c).buffer(vd / 2)
                new_items += [Item(net, L, g, v, "via") for L in LOAD_LAYERS] + [Item(net, None, g, v, "via")]
            self.items += new_items
        return ok_all, set()

    def route(self, net, ignore_tracks=False, rip=True):
        """Join all islands of net. Returns (ok, ripped_nets). rip=False (negotiation): overlaps with other
        nets' unlocked tracks are allowed at a cost and reported, not ripped."""
        if os.environ.get("MAZE_PLANE", "").split(":")[0] == net and (not ignore_tracks or not rip):
            self._plane_skip = set()
            return self.route_plane(net, ignore_tracks)
        clr, w, vd, vdr = self.cls(net)
        ripped = set()
        stuck = []                 # ids of source islands that found no path this call
        for guard in range(80):
            isl = self.islands(net)
            if len(isl) <= 1:
                return True, ripped
            isl.sort(key=len)          # smallest island first (a lone pad), joined to everything else
            cand = [I for I in isl if id(I[0].geom) not in stuck]
            if not cand:
                return False, ripped
            src = cand[0]
            blocked, soft, via_block, via_soft = self.masks(net, ignore_tracks)
            tgt = [it for I in isl if I is not src for it in I]
            src_m = {L: raster([it.geom for it in src if it.layer in (L, None)]) for L in LAYERS}
            tgt_m = {L: raster([it.geom for it in tgt if it.layer in (L, None)]) for L in LAYERS}
            path = astar(src_m, tgt_m, blocked, via_block, soft, via_soft, self.hist)
            if path is not None and ignore_tracks:
                for (l, x, y) in path:
                    if soft[LAYERS[l]][y, x]:
                        self.hist[l][y, x] += 1
            if path is None:
                stuck.append(id(src[0].geom)); continue
            okmask = [blocked[L] | soft[L] for L in LAYERS]
            ends = [src_m[L] | tgt_m[L] for L in LAYERS]
            segs, vias = path_to_items(path, okmask, ends)
            new = []
            ni = self.b.FindNet(net)
            for (L, a, b) in segs:
                t = pcbnew.PCB_TRACK(self.b); t.SetLayer(L); t.SetWidth(pcbnew.FromMM(w)); t.SetNet(ni)
                t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
                t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(b[0]), pcbnew.FromMM(b[1]))); self.b.Add(t); new.append(t)
            for c in vias:
                v = pcbnew.PCB_VIA(self.b); v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(c[0]), pcbnew.FromMM(c[1])))
                v.SetWidth(pcbnew.FromMM(vd)); v.SetDrill(pcbnew.FromMM(vdr)); v.SetNet(ni); self.b.Add(v); new.append(v)
            new_items = []
            k = 0
            for (L, a, b) in segs:
                new_items.append(Item(net, L, LineString([a, b]).buffer(w / 2), new[k], "track")); k += 1
            for c in vias:
                g = Point(c).buffer(vd / 2)
                new_items += [Item(net, L, g, new[k], "via") for L in LOAD_LAYERS] + [Item(net, None, g, new[k], "via")]
                k += 1
            if ignore_tracks and not rip:
                self.items += new_items
                continue
            if ignore_tracks:      # rip up the other nets' unlocked tracks that now clash
                for it in list(self.items):
                    if it.kind in ("track", "via") and it.net != net and it.obj is not None and not it.obj.IsLocked():
                        need = max(clr, self.other_clr(it.net))
                        if any((n.layer is None or it.layer is None or n.layer == it.layer)
                               and n.geom.distance(it.geom) < need for n in new_items):
                            ripped.add(it.net)
                            if it.net in PARTIAL_RIP:
                                self.remove(it.obj)
                for rn in ripped - PARTIAL_RIP:   # rip the whole net (no stubs left behind), it is routed again
                    for it in list(self.items):
                        if it.net == rn and it.kind in ("track", "via") and it.obj is not None \
                                and not it.obj.IsLocked():
                            self.remove(it.obj)
            self.items += new_items
        return False, ripped

    def remove(self, obj):
        if any(it.obj is obj for it in self.items):
            self.items = [it for it in self.items if it.obj is not obj]
            self.b.Remove(obj)
            self.graveyard.append(obj)      # keep a reference: SWIG would free it under the board otherwise

def pad_escapes(R, nets, ext=0.5):
    """Fine-pitch pads whose clearance halo leaves no free grid cell round them (the 0.1 mm grid cannot see a
    0.06 mm gap) get a short straight escape track out of the pad end, checked exactly in shapely against every
    other net's copper and the no-track areas. The router then starts from the escape's far end."""
    from shapely.affinity import rotate
    added = 0
    for net in nets:
        clr, w, vd, vdr = R.cls(net)
        hard = None
        for fp in R.b.GetFootprints():
            for p in fp.Pads():
                if p.GetNetname() != net or p.GetDrillSize().x > 0:
                    continue
                L = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
                if L not in LAYERS:
                    continue
                o = p.GetEffectivePolygon().Outline(0)
                g = Polygon([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]).buffer(0)
                if hard is None:
                    hard = R.masks(net)[0]
                m = raster([g])
                d = m.copy()
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        d |= np.roll(np.roll(m, dx, 1), dy, 0)
                if ((d & ~m) & ~hard[L]).any():
                    continue                       # the grid already sees a way out
                rr = g.minimum_rotated_rectangle
                xs = list(rr.exterior.coords)[:4]
                e1 = (xs[1][0] - xs[0][0], xs[1][1] - xs[0][1]); e2 = (xs[2][0] - xs[1][0], xs[2][1] - xs[1][1])
                ax_ = e1 if np.hypot(*e1) >= np.hypot(*e2) else e2
                half = np.hypot(*ax_) / 2; u = (ax_[0] / (2 * half), ax_[1] / (2 * half))
                pc = g.centroid; fc = fp.GetPosition(); fcx, fcy = mm(fc.x), mm(fc.y)
                outward = 1.0 if (pc.x - fcx) * u[0] + (pc.y - fcy) * u[1] >= 0 else -1.0
                done = False
                for sgn in (outward, -outward):
                    for e in (ext, ext + 0.3, ext + 0.6):
                        end = (float(pc.x + sgn * u[0] * (half + e)), float(pc.y + sgn * u[1] * (half + e)))
                        stub = LineString([(pc.x, pc.y), end]).buffer(w / 2)
                        bad = False
                        for it in R.items:
                            if it.net in (net, "Z:" + net) or it.net.startswith("Z:") or not (it.layer is None or it.layer == L):
                                continue
                            if stub.distance(it.geom) < max(clr, R.other_clr(it.net), OUTER_MIN if L in OUTER else 0.0) + 0.01:
                                bad = True; break
                        if not bad:
                            for lay, ga, nt, nv in R.areas:
                                if lay == L and nt and stub.intersects(ga):
                                    bad = True; break
                        if not bad:
                            t = pcbnew.PCB_TRACK(R.b); t.SetLayer(L); t.SetWidth(pcbnew.FromMM(w)); t.SetNet(R.b.FindNet(net))
                            t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(pc.x), pcbnew.FromMM(pc.y)))
                            t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(end[0]), pcbnew.FromMM(end[1]))); R.b.Add(t); t.SetLocked(True)
                            R.items.append(Item(net, L, stub, t, "track")); added += 1; done = True
                            break
                    if done:
                        break
                if not done:
                    print("  no escape for", net, fp.GetReference(), p.GetNumber())
    print("pad escapes added:", added)

def raster_px(polys):
    """Rasterise pre-converted pixel rings [(exterior, [holes])]."""
    img = Image.new("1", (N, N), 0); d = ImageDraw.Draw(img)
    holed = []
    for ext, holes in polys:
        if len(ext) >= 6:
            d.polygon(ext, fill=1)
            if holes:
                holed.append((ext, holes))
    a = np.array(img, dtype=bool)
    if holed:
        hi = Image.new("1", (N, N), 0); hd = ImageDraw.Draw(hi)
        for ext, holes in holed:
            for h in holes:
                if len(h) >= 6:
                    hd.polygon(h, fill=1)
        a &= ~np.array(hi, dtype=bool)
        others = [p for p in polys if not p[1]]
        if others:
            a |= raster_px(others)
    return a

def raster(geoms):
    img = Image.new("1", (N, N), 0); d = ImageDraw.Draw(img)
    holed = []
    for g in geoms:
        for poly in getattr(g, "geoms", [g]):
            if not poly.is_empty:
                d.polygon([to_px(x, y) for x, y in poly.exterior.coords], fill=1)
                if len(poly.interiors):
                    holed.append(poly)
    if holed:
        a = np.array(img, dtype=bool)
        for poly in holed:            # clear the holes, then redraw anything else that lay inside them
            hi = Image.new("1", (N, N), 0); hd = ImageDraw.Draw(hi)
            for ring in poly.interiors:
                hd.polygon([to_px(x, y) for x, y in ring.coords], fill=1)
            a &= ~np.array(hi, dtype=bool)
        others = [g for g in geoms if not any(len(p.interiors) for p in getattr(g, "geoms", [g]))]
        if others:
            a |= raster(others)
        return a
    return np.array(img, dtype=bool)

SOFT_COST = 40.0

def astar(src, tgt, blocked, via_block, soft=None, via_soft=None, hist=None):
    if os.environ.get("MAZE_NUMBA", "1") == "1":
        return astar_fast(src, tgt, blocked, via_block, soft, via_soft, hist)
    return astar_py(src, tgt, blocked, via_block, soft, via_soft, hist)

def astar_fast(src, tgt, blocked, via_block, soft=None, via_soft=None, hist=None):
    from maze_astar_nb import astar_nb
    free = np.stack([~blocked[L] for L in LAYERS])
    S = np.stack([src[L] for L in LAYERS]); T = np.stack([tgt[L] for L in LAYERS])
    SO = np.stack([soft[L] for L in LAYERS]) if soft is not None else np.zeros_like(free)
    HI = np.stack(hist).astype(np.float32) if hist is not None else np.zeros(free.shape, np.float32)
    vs = via_soft if via_soft is not None else np.zeros((N, N), bool)
    anyT = T.any(axis=0)
    ty, tx = np.nonzero(anyT)
    if len(tx) == 0:
        return None
    out = astar_nb(free, S, T, SO, HI, via_block, vs, float(SOFT_COST), float(VIA_COST),
                   int(tx.min()), int(tx.max()), int(ty.min()), int(ty.max()), 12_000_000, 60_000_000,
                   float(os.environ.get("MAZE_HIST_W", "0")))
    if len(out) == 0:
        return None
    NN = N * N
    return [(int(k // NN), int(k % N), int((k % NN) // N)) for k in out]

def astar_py(src, tgt, blocked, via_block, soft=None, via_soft=None, hist=None):
    free = [~blocked[L] for L in LAYERS]
    if soft is None:
        soft = {L: np.zeros((N, N), bool) for L in LAYERS}
    SO = [soft[L] for L in LAYERS]
    HI = hist if hist is not None else [np.zeros((N, N)) for _ in range(NL)]
    S = [src[L] for L in LAYERS]
    T = [tgt[L] for L in LAYERS]
    anyT = np.zeros((N, N), bool)
    for t_ in T:
        anyT |= t_
    ty, tx = np.nonzero(anyT)
    if len(tx) == 0:
        return None
    x0, x1, y0, y1 = tx.min(), tx.max(), ty.min(), ty.max()
    def h(x, y):
        dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1)
        return max(dx, dy) + 0.414 * min(dx, dy)
    g, heap, prev, seen = {}, [], {}, set()
    for l in range(NL):
        sy, sx = np.nonzero(S[l])
        for x, y in zip(sx, sy):
            k = (l, int(x), int(y)); g[k] = 0.0; heapq.heappush(heap, (h(x, y), 0.0, k, None))
    steps = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
             (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
    n_exp = 0
    while heap:
        f, gc, k, pk = heapq.heappop(heap)
        if k in seen:
            continue
        seen.add(k); prev[k] = pk
        l, x, y = k
        if T[l][y, x]:
            path = []
            while k is not None:
                path.append(k); k = prev[k]
            return path[::-1]
        n_exp += 1
        if n_exp > 12_000_000:
            return None
        for dx, dy, c in steps:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < N and 0 <= ny < N):
                continue
            if not (free[l][ny, nx] or T[l][ny, nx] or (S[l][y, x] and S[l][ny, nx])):
                continue
            nk = (l, nx, ny); ng = gc + c
            if SO[l][ny, nx]:
                ng += c * SOFT_COST * (1.0 + HI[l][ny, nx])
            if ng < g.get(nk, 1e18):
                g[nk] = ng; heapq.heappush(heap, (ng + h(nx, ny), ng, nk, k))
        if not via_block[y, x] and not S[l][y, x]:
            for ol in range(NL):
                if ol == l or not (free[ol][y, x] or T[ol][y, x]):
                    continue
                nk = (ol, x, y); ng = gc + VIA_COST + (SOFT_COST * 10 if via_soft is not None and via_soft[y, x] else 0)
                if ng < g.get(nk, 1e18):
                    g[nk] = ng; heapq.heappush(heap, (ng + h(x, y), ng, nk, k))
    return None

def path_to_items(path, blockmask=None, ends=None):
    def mmxy(x, y):
        return (float((x + 0.5) * RES - HALF + OX), float((y + 0.5) * RES - HALF + OY))
    segs, vias = [], []
    run = [path[0]]
    for k in path[1:]:
        if k[0] != run[-1][0]:
            if len(run) > 1:
                segs += smooth(run, blockmask, ends)
            vias.append(mmxy(k[1], k[2])); run = [k]
        else:
            run.append(k)
    if len(run) > 1:
        segs += smooth(run, blockmask, ends)
    return [(LAYERS[l], mmxy(*a), mmxy(*b)) for l, a, b in segs], vias

def clear_line(a, b, blk, end):
    """True if every cell on the straight line a->b (sampled at quarter cells) is free or an end cell."""
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 4) + 1
    for i in range(n + 1):
        x = int(round(a[0] + (b[0] - a[0]) * i / n)); y = int(round(a[1] + (b[1] - a[1]) * i / n))
        if blk[y, x] and not end[y, x]:
            return False
    return True

def smooth(run, blockmask, ends):
    """String-pull a single-layer grid run into any-angle segments that stay in free cells."""
    if blockmask is None:
        return simplify(run)
    l = run[0][0]; pts = [(k[1], k[2]) for k in run]
    blk, end = blockmask[l], ends[l]
    out, i = [], 0
    while i < len(pts) - 1:
        j = len(pts) - 1
        while j > i + 1 and not clear_line(pts[i], pts[j], blk, end):
            j -= 1
        out.append((l, pts[i], pts[j])); i = j
    return out

def simplify(run):
    pts = [(k[1], k[2]) for k in run]
    out, start, d0 = [], pts[0], None
    for a, b in zip(pts, pts[1:]):
        d = (b[0] - a[0], b[1] - a[1])
        if d0 is None:
            d0 = d
        elif d != d0:
            out.append((run[0][0], start, a)); start, d0 = a, d
    out.append((run[0][0], start, pts[-1]))
    return out

def save_keep_classes(path, board):
    """SaveBoard rewrites the .kicad_pro; put the project's own net-class patterns back afterwards (they are the
    rules: the old default fix_pro(path) put RevA's list in their place)."""
    import json
    pro = os.path.splitext(path)[0] + ".kicad_pro"
    pats = json.load(open(pro))["net_settings"].get("netclass_patterns")
    pcbnew.SaveBoard(path, board)
    d = json.load(open(pro))
    d.setdefault("net_settings", {})["netclass_patterns"] = pats
    d["net_settings"]["netclass_assignments"] = None
    json.dump(d, open(pro, "w"), indent=2)

def run(path, nets, rounds=int(os.environ.get("MAZE_ROUNDS", "15"))):
    R = Router(path)
    if os.environ.get("MAZE_ESCAPE", "1") == "1":
        pad_escapes(R, nets)
    queue = list(nets)
    for rnd in range(rounds):
        failed = []
        for net in queue:
            ok, _ = R.route(net)
            if not ok:
                failed.append(net)
        print(f"round {rnd}: failed {failed}")
        if not failed or os.environ.get("MAZE_NOFORCE"):
            break
        queue = []
        for net in failed:
            ok, ripped = R.route(net, ignore_tracks=True)
            print(f"  forced {net}: {'ok' if ok else 'still open'}; ripped {sorted(ripped)}")
            queue += [n for n in ripped if n not in queue]
            if not ok:
                queue.append(net)
    if os.environ.get("MAZE_FILL", "1") == "1":
        pcbnew.ZONE_FILLER(R.b).Fill(R.b.Zones())      # refill: new vias need their plane clearances
    save_keep_classes(path, R.b)
    left = [n for n in nets if len(R.islands(n)) > 1]
    print("still open:", left)
    return left

def negotiate(path, nets, iters=int(os.environ.get("MAZE_ITERS", "25"))):
    """Negotiated congestion (after McMurchie and Ebeling's PathFinder): every net is routed allowing overlaps
    with other nets' unlocked tracks at a cost that grows each iteration, and grows for good where overlaps
    keep happening (history). Only the nets still in conflict are routed again. Leftover conflicts at the end
    are resolved by ripping the smaller net and routing it with overlaps forbidden."""
    global SOFT_COST
    R = Router(path)
    if os.environ.get("MAZE_ESCAPE", "1") == "1":
        pad_escapes(R, nets)
    todo = list(nets)
    fails = set()
    best = [10 ** 9, 0]
    for it in range(iters):
        SOFT_COST = min(float(os.environ.get("MAZE_PRES0", "2.0")) * (float(os.environ.get("MAZE_PRES_GROWTH", "1.5")) ** it), float(os.environ.get("MAZE_PRES_MAX", "1e9")))
        fails = set()
        for net in todo:
            R.rip_net(net)
            ok, _ = R.route(net, ignore_tracks=True, rip=False)
            if not ok:
                fails.add(net)
        conf = R.conflicts()
        for net in conf:            # history: every cell the conflicting nets' movable copper sits on costs more
            for li, L in enumerate(LAYERS):
                gs = [itm.geom.buffer(0.2) for itm in R.items if itm.net == net and itm.kind == "track"
                      and itm.obj is not None and not itm.obj.IsLocked() and itm.layer == L]
                if gs:
                    R.hist[li][raster(gs)] += 0.5
        print(f"iter {it}: pres {SOFT_COST:.1f}  conflicts {len(conf)} {sorted(conf)}  unroutable {sorted(fails)}",
              flush=True)
        if not conf and not fails:
            break
        score = len(conf) + len(fails)
        if score < best[0]:
            best[0], best[1] = score, it
        elif it - best[1] >= int(os.environ.get("MAZE_PLATEAU", "8")):
            print("plateau: stopping", flush=True)
            break
        order = {n: k for k, n in enumerate(nets)}
        todo = sorted(set(conf) | fails, key=lambda n: order.get(n, 999))
    # record where the leftover conflicts are (for placement fixes), then clean up
    try:
        import json
        from shapely.strtree import STRtree
        rec = []
        pool = [i for i in R.items if not i.net.startswith("Z:")]
        tree = STRtree([i.geom for i in pool])
        for a in pool:
            if a.kind != "track" or a.obj is None or a.obj.IsLocked():
                continue
            for j in tree.query(a.geom.buffer(1.05)):
                b = pool[j]
                if b.net != a.net and (a.layer is None or b.layer is None or a.layer == b.layer) and \
                        a.geom.distance(b.geom) < max(R.cls(a.net)[0], R.other_clr(b.net)) - 0.01:
                    c = a.geom.intersection(b.geom.buffer(1.0)).centroid
                    rec.append([a.net, b.net, b.kind, round(c.x - OX, 2), round(OY - c.y, 2), pcbnew.BOARD.GetStandardLayerName(a.layer) if a.layer is not None else "all",
                                round(a.geom.distance(b.geom), 3), max(R.cls(a.net)[0], R.other_clr(b.net)),
                                bool(b.obj is not None and b.obj.IsLocked())])
        json.dump(rec, open(path + ".conflicts.json", "w"))
    except Exception as e:
        print("conflict record failed:", e)
    if os.environ.get("MAZE_NOCLEAN"):
        save_keep_classes(path, R.b)
        return []
    # clean-up: leftover conflicts -> rip the smaller net and route it hard
    conf = R.conflicts()
    for net in sorted(conf, key=lambda n: sum(1 for i in R.items if i.net == n)):
        if net not in R.conflicts():
            continue
        R.rip_net(net)
        ok, _ = R.route(net)
        print("  clean-up", net, "ok" if ok else "left open", flush=True)
    if os.environ.get("MAZE_FILL", "1") == "1":
        pcbnew.ZONE_FILLER(R.b).Fill(R.b.Zones())
    save_keep_classes(path, R.b)
    left = [n for n in nets if len(R.islands(n)) > 1]
    print("still open:", left, " conflicts:", sorted(R.conflicts()))
    return left

if __name__ == "__main__":
    import gc
    gc.disable()
    (negotiate if os.environ.get("MAZE_MODE") == "negotiate" else run)(sys.argv[1], sys.argv[2:])
    sys.stdout.flush()
    os._exit(0)
