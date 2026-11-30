import sys, re
import os
from skidl import set_default_tool, KICAD7
set_default_tool(KICAD7)
import skidl as _s; _s.lib_search_paths[KICAD7].append("/usr/share/kicad/symbols")
from skidl import *
import skidl
for lib, name in [a.split(':') for a in sys.argv[1:]]:
    p = Part(lib, name, dest=TEMPLATE)
    fp = p.footprint
    print(f"== {lib}:{name}  fp={fp}")
    print("  ", ", ".join(f"{pin.num}:{pin.name}" for pin in sorted(p.pins, key=lambda x: (len(x.num), x.num))))
