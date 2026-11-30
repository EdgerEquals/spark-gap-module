# Spark Gap Module, build 1

A small triggered spark gap for the LENR electrolyser's drive board (EMMICo, Western Australia).

- **The gap:** a brass cone into a brass 90° countersink seat, inside a 25 × 50 mm glass tube.
- **Setting the gap:** a 28BYJ-48 stepper, through a magnetic coupling and a two-stage differential screw.
- **Firing:** five Excelitas ZS1052 coils on a Ø100 mm, 3.2 mm FR-4 top plate fire the gap through a tungsten trigger pin.
- **Base board:** carries the isolated supply, the trigger path, and RevC's gap sensing and USB-C.

Status, 2026-11-30:
- Revision 1 is the spec of record.
- Both RevC boards are finished and checked, and their PCBWay order package is built. Nothing has been ordered: the order is on hold until Danny lifts it.
- Nothing has been built or measured.

The project's documents of record live in Danny's Google Drive (`Current/`). The copies in `docs/` are snapshots taken on 2026-11-30 (afternoon), so the Drive wins where they differ.

## What is here

| Folder | Contents |
|---|---|
| `docs/` | Snapshots of the build-1 documents: the spec (Revision 1, file revision 17); the base board, trigger board and PCBWay-order notes; the gap-feedback proposal; the decisions list (now folded into the spec) |
| `pcb/` | Both boards, in all their revisions. Each has a KiCad 7 board and project, a SKiDL netlist script (`gen_*.py`), a layout script (`layout_*.py`), BOM (with a datasheet link on every line), CPL, DRC reports, fab outputs (`fab_*`) and checks. Also: the project's footprints (`SparkGap.pretty/`), and the grid router written for this project (`maze_route.py`, `maze_astar_nb.py`). |
| `cad/` | CadQuery models and drawing sheets for every mechanical part: carrier, hubs, differential screw, cone and seat, barrier plate, motor housing, printed base, tab cover, gaskets, and the stack section. Exports are in `cad/out/` (STEP, STL, DXF). |
| `viewer/` | The 3D exploded-assembly viewer: its build script, part list and model. |
| `logo/` | Danny's Chronicles maker's mark, as prepared for the silkscreen. |
| `frame.py` | The stack's dimensions, shared by the CAD and the board scripts. |

Board revisions:

| Board | Revision | State |
|---|---|---|
| Base board | RevC (`base_board_revC.*`) | Drawn, routed and checked |
| Base board | RevB | Superseded for ordering |
| Base board | RevA | Do not build |
| Trigger board | RevC (`trigger_board_revC.*`; intermediate boards in `trigger_revC_work/`) | Routed on six layers and checked: see `pcb/ROUTING_trigger_board_revC.md` |
| Trigger board | RevB | Routed and checked on four layers; superseded for ordering |

## Running the scripts

- **Requirements:**
  - KiCad 7's Python `pcbnew`
  - SKiDL, CadQuery 2.8, shapely, NumPy, numba, matplotlib, openpyxl
  - Freerouting 1.9.0 (a jar, not included) for the base boards
- **Paths:** many scripts expect the project at `/home/claude/sg` (the folder they were written in). Put the repository there, or change the `sys.path.insert(0, "/home/claude/sg")` lines.

## Credits

**Tools and libraries:**
- KiCad 7, GPL-3.0, used as a tool.
- KiCad's symbol and footprint libraries, CC-BY-SA 4.0 with the KiCad library exception. `SMDIP-5_W9.53mm_AQV258` is KiCad's `SMDIP-6_W9.53mm` with pad 5 removed.
- SKiDL, MIT.
- Freerouting 1.9.0, GPL-3.0. Used as a tool; none of its code is here.
- CadQuery 2.8, Apache-2.0.
- matplotlib, Matplotlib licence (PSF-based).
- shapely, BSD.
- NumPy, BSD.
- numba, BSD-2-Clause.
- Pillow, MIT-CMU.
- openpyxl, MIT.

**Reference data:** embassy-rs `stm32-data`, MIT / Apache-2.0, used for the STM32G071KB and STM32G031F8P6 pin functions. No code was copied.

**Method:** the router's negotiation follows McMurchie and Ebeling, "PathFinder", FPGA '95.

**Artwork:** Danny's Chronicles artwork, made with Grok.

Everything else was written for this project by Claude (Anthropic), working with Danny.

## Licence

None chosen yet, so all rights are reserved by the owner. Danny will set a licence when he decides how the design is to be shared.
