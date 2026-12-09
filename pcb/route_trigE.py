"""Trigger board RevE: route the thermistor nets (Claude, 2026-12-09).
On the routing copy (no pours, RevD copper locked), after U30 pin 15's escape (fix_trigE_u30_escape.py): the maze
router (maze_route.py, six layers, 2 oz outer space) routes NTC_COIL, TB_3V3 and NTC_SEAT, in that order. Every RevD
track stays locked; nothing is ripped up.
RT1 sits on the underside just outside the gasket (layout_trigger_board_revE.py). Its first spot, beside the seat on
the top face, could not be reached: it sat inside the ring of five gate drivers, in the gasket's no-via zone, and the
top-layer area around it reached no further than r 14.6 from the seat's axis, with nowhere for a via.
    python3 route_trigE.py /tmp/trigE_maze.kicad_pcb     (needs /tmp/trigE_maze.kicad_pro beside it)
"""
import sys, os
os.environ.setdefault("MAZE_6L", "1"); os.environ.setdefault("MAZE_LAYERS", "F.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu")
os.environ.setdefault("MAZE_HALF", "51"); os.environ.setdefault("MAZE_REDGE", "50"); os.environ.setdefault("MAZE_OUTER_MIN", "0.2032")
import maze_route as M
path = sys.argv[1]
R = M.Router(path)
res = {}
for net in ("NTC_COIL", "TB_3V3", "NTC_SEAT"):
    ok, ripped = R.route(net)
    res[net] = ok
    print(net, "ok" if ok else "OPEN", "ripped" if ripped else "", sorted(ripped) if ripped else "")
M.save_keep_classes(path, R.b)
sys.exit(0 if all(res.values()) else 1)
