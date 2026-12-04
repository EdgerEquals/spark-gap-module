"""Trigger board RevD (Claude, 2026-12-04): RevC's copper unchanged, on a specified 1.6 mm six-layer stack.
Danny 2026-12-03 19:17 / 2026-12-04 12:23 / 12:31: 6 layers at 1.6 mm, printed backer on top, parts stay.
Every dielectric is 0.28 mm nominal and must be 0.25 mm or more after lamination: IPC-2221 section 6.3 applies Table 6-1 to layer-to-layer (z-axis)
spacing, and B1 for 301-500 V is 0.25 mm (the rail runs to 311 V; over-voltage stop 320 V).
Usage: python3 make_revD.py trigger_board_revD.kicad_pcb  (edits in place; run once on a copy of RevC)."""
import re, sys
p = sys.argv[1]
s = open(p).read()
assert "(stackup" not in s, "already has a stack-up"
STACK = [  # (name, type, thickness mm)
    ("F.Cu", "copper", 0.070),
    ("dielectric 1", "prepreg", 0.28),
    ("In1.Cu", "copper", 0.035),
    ("dielectric 2", "core", 0.28),
    ("In2.Cu", "copper", 0.035),
    ("dielectric 3", "prepreg", 0.28),
    ("In3.Cu", "copper", 0.035),
    ("dielectric 4", "core", 0.28),
    ("In4.Cu", "copper", 0.035),
    ("dielectric 5", "prepreg", 0.28),
    ("B.Cu", "copper", 0.070),
]
total = round(sum(t for _, _, t in STACK), 3)
lines = ['    (stackup',
         '      (layer "F.SilkS" (type "Top Silk Screen") (color "White"))',
         '      (layer "F.Paste" (type "Top Solder Paste"))',
         '      (layer "F.Mask" (type "Top Solder Mask") (color "Green") (thickness 0.01))']
for name, typ, t in STACK:
    if typ == "copper":
        lines.append(f'      (layer "{name}" (type "copper") (thickness {t}))')
    else:
        lines.append(f'      (layer "{name}" (type "{typ}") (thickness {t}) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))')
lines += ['      (layer "B.Mask" (type "Bottom Solder Mask") (color "Green") (thickness 0.01))',
          '      (layer "B.Paste" (type "Bottom Solder Paste"))',
          '      (layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))',
          '      (copper_finish "HAL lead-free")',
          '      (dielectric_constraints no)',
          '    )']
s = s.replace("  (setup\n", "  (setup\n" + "\n".join(lines) + "\n", 1)
s = re.sub(r"\(general\s*\(thickness 3\.2\)\s*\)", f"(general\n    (thickness {total})\n  )", s, count=1)
n = s.count("SPARK GAP B1 TOP PLATE RevC")
s = s.replace("SPARK GAP B1 TOP PLATE RevC", "SPARK GAP B1 TOP PLATE RevD")
open(p, "w").write(s)
print(f"stack-up written, {total} mm; silkscreen title changed in {n} place(s)")
