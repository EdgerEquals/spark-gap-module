# Spark Gap Module, build 1: top-plate trigger board RevD (1.6 mm) and the printed backer

**Status: drawn and checked. Not ordered.**

- **Adopted:** a six-layer 1.6 mm board with a printed backer on its top face, and pockets in the backer over the parts, so no part moves (Danny, 2026-12-03 19:17; 2026-12-04 12:23 and 12:31; §1).
- **Recommended:** the specified layer stack, and the backer's design (Claude's).
- **Established from the files:** the DRC, the HV checks and the fab outputs (§4).
- **Derived:** the backer's stiffness numbers. They use an estimated gasket force.
- Nothing has been made or measured.

Filed by Claude (Drive-connected room, Spark Gap thread), 2026-12-04, file revision 0.

RevD is RevC's board, with the same copper, parts and placement, on a thinner, specified stack.

- RevC's note, `note_build1-top-plate-trigger-board-revC_2026-11-29.md`, stays as the record of the circuit, the routing and the gap sensing.
- RevD replaces RevC for ordering.

## 1. Decisions and positions (AWST)

**2026-12-03**

- **18:59–19:16, price checks on PCBWay's form.** Danny read these off the form for 5 bare boards; at 19:08 he said "That was only for you for a price reference".

  | Layers | Thickness | Outer copper | PCB price (5 boards) | Build time |
  |---|---|---|---|---|
  | 6 | 3.2 mm | 2 oz | $581.07 | 11–12 days |
  | 6 | 3.2 mm | 1 oz | $579.36 | 10–11 days |
  | 6 | 1.6 mm | 2 oz | $174.23 | not read |
  | 4 | 1.6 mm | 2 oz | $153.36 | 4–5 days |

  - The 3.2 mm thickness was about $407 of the $581.
  - The 2 oz copper was about $2.
  - Six layers against four was about $21.
- **19:10**, Danny: "So let's pause for a moment. Do we need 6 layers? And 3.2mm? We can redesign, that's cheap and this is being built for production. What options do we have ?"
- **19:13**, Danny: "I'm thinking no 2 and 3. I think it was a mistake to put the sensing at the top no?"
  - Claude answered No. The divider, the arc comparator and the touch-off measure across the gap, so they must float at the seat. The trigger board already floats there, and its isolation is paid for by the trigger coils.
  - The mistake was making the sensing board the 3.2 mm lid as well. Claude disagreed with moving the sensing to the base board (option 3).
- **19:17**, "Y" to "a 6-layer 1.6 mm trigger board plus a separate lid". The separate lid was superseded at 12:23 on 2026-12-04.

**2026-12-04**

- **09:04**, Danny: "Do we need 3.2? That's where all the cost is coming from? We may, just checking".
  - Claude answered: yes for whatever clamps the gasket (`cad/lid_plate_check.py`).
  - The FKM ring takes about 450–750 N. That figure is an estimate (3–5 MPa at 33 % squeeze), not a data-sheet value.
  - Held at the bolt circle, a plate lifts at the gasket by:
    - 3.2 mm FR-4: about 60–90 µm
    - 2.4 mm: about 140–220 µm
    - 1.6 mm: about 460–740 µm

    The gasket's squeeze is 500 µm, so a 1.6 mm plate alone would lose the seal.
- **12:19**, Danny: "Can't we relieve the board from stress by gluing it with silicone adhesive to a printed piece? That piece can be as thick as we want".
  - Claude answered yes, with two changes:
    - The backer goes on top of the board, and the board stays the gas wall.
    - No silicone, and no glue at all: the gasket presses the board into the backer.
  - **Position change (Claude):** Claude had proposed a separate FR-4 lid on 2026-12-03. Claude now prefers Danny's backer, because the board stays the gas wall and the checked HV layout stays.
- **12:23**, "Y": the backer on a 1.6 mm board, with the centre parts moved out of its way.
- **Position change (Claude), before any part was moved.** The backer can be pocketed over the parts instead.
  - Parts would otherwise have to move: a clear ring-and-spokes backer hits 13 parts, all decoupling for the gate drivers.
  - Pockets keep RevC's checked copper as it is.
- **12:31**, "Y": pockets in the backer; the parts stay where they are.

## 2. The board (`pcb/trigger_board_revD.kicad_pcb`, made by `pcb/revD_steps/make_revD.py`)

**Unchanged from RevC:**

- the copper: the Gerber copper, outline and top silkscreen files are identical to RevC's
- the 211 footprints and 1804 tracks and vias
- the rules file (2 oz outer)

**Changed:**

- **Layer stack, specified (Recommended):**

  | Layer | Material | Thickness |
  |---|---|---|
  | L1, F (.gtl) | copper, 2 oz | 0.07 |
  | | prepreg | 0.28 |
  | L2, In1 (.g2), solid ISO_GND plane | copper, 1 oz | 0.035 |
  | | core | 0.28 |
  | L3, In2 (.g3) | copper, 1 oz | 0.035 |
  | | prepreg | 0.28 |
  | L4, In3 (.g4) | copper, 1 oz | 0.035 |
  | | core | 0.28 |
  | L5, In4 (.g5) | copper, 1 oz | 0.035 |
  | | prepreg | 0.28 |
  | L6, B (.gbl) | copper, 2 oz | 0.07 |

  - The board is 1.68 mm. It is ordered as 1.6 mm (±10 %).
  - Every dielectric must be **0.25 mm or more after lamination**.
  - Why (Supported):
    - IPC-2221 §6.3 applies Table 6-1 to layer-to-layer (z-axis) spacing. For internal conductors (B1) at 301–500 V that is 0.25 mm.
    - The 300 V rail runs to 311 V at the set point, and the over-voltage stop is at 320 V.
    - On this board, most of the top face's 300 V copper lies over the In1 plane, and HV_BUS on In2 lies under it.
    - PCBWay's standard 1.6 mm six-layer stack with 2 oz outer copper has only 0.11–0.12 mm between L1 and L2 (one PP 2116; pcbway.com/multi-layer-laminated-structure.html, read 2026-12-04). That fails.
  - The stack sheet `trigger_board_revD_STACKUP.txt` is in the Gerber zip, and the PCB remark points to it.
  - **RevC's 3.2 mm order did not specify a stack either, and nobody had checked it.** RevC is not being ordered.
- **Bottom silkscreen title:** "SPARK GAP B1 TOP PLATE RevD".
- **Seat:** the same part, now 5.68 mm long: 3.0 below the board, 1.68 through it, 1.0 above it (`cad/drawing.py`). It was 7.2 mm for the 3.2 mm plate.

## 3. The printed backer (`cad/backer.py`; sheet `cad/backer_sheet.pdf`; `cad/out/backer.step`, `.stl`)

**Shape:**

- A 10 mm disc of radius 17, plus bosses of radius 5 round the six M3 clamp bolts (r 19). It sits on the board's top face, z 89.18–99.18.
- A counterbore Ø14.5 × 1.2 underneath, over the seat and its solder fillet. A Ø8 bore through it for the trigger pin's lead and its potting.
- The two gas-port tubes pass up through it: Ø3.4 holes, counterbored Ø5.6 × 1.0 underneath for their epoxy.
- 18 pockets over the top-side parts under it.
  - Each pocket is the courtyard plus 0.3 mm, and the part's height plus 0.5 mm deep, from package maxima.
  - The deepest is 2.0 mm (SOT-23-5), which leaves 8.0 mm of backer above it.
  - The dump MOSFETs (DPAK) lie outside it.
- A 2.5 mm probe hole over TP4.

**Hardware:**

- Each boss carries a brass sleeve, 5.0 × 0.45 × 10.0, cut from the clamp-spacer tube.
- The bolt load runs washer → sleeve → board → spacer, all metal.
- A DIN 9021 washer (3.2 × 9 × 0.8) bears on both the sleeve and the boss, which holds the backer down.
- The clamp bolts become M3 × 71 socket caps, cut from M3 × 75. They were M3 × 62.
  - Tip 0.98 mm above the collar hole's floor.
  - 5.0 mm of thread in the 5.7 mm insert.

**Checks (`python3 backer.py`):**

- **Contact:** 68 % over the gasket band (r 11–13). The largest single pocket over the band (C47) is 4.7 % of it, so the board spans only about 2–4 mm there.
- **Clearances:**
  - 2.0 mm to the M5 lug's courtyard
  - 1.3 mm from a boss to an M5 ring terminal (r 6.5 round the lug hole)
  - 2.8 mm of wall between the port holes and the pin bore
- **Lift at the gasket, board and backer stacked but not bonded, 450 / 750 N:**

  | Case | Lift (µm) |
  |---|---|
  | PC, short term (E 1.5 GPa) | 18 / 30 |
  | PC, creep allowance (E 0.75 GPa) | 34 / 56 |
  | PA-CF (E 4 GPa) | 7 / 12 |
  | The old 3.2 mm FR-4 plate, for comparison | 48 / 80 |

**Material and print:**

- PC or PA-CF, 100 % infill. Not PLA or PETG, because the seat warms in use.
- Print it top face down, so the pockets print open without supports.
- The underside must be flat within 0.1 mm.

**Assembly order:**

1. Seat and HV harness on the board.
2. Conformal coat the board.
3. Fit the backer. No glue and no silicone.
4. Fit the sleeves, washers and bolts, and tighten in a star pattern. The board lands on the spacers as before.

## 4. Checks (Established, from the files)

- **KiCad DRC** with `trigger_board_revD.kicad_dru` (`trigger_board_revD_drc.rpt`), the same as RevC:
  - 0 unconnected; no clearance, track, ring, hole or dangling items
  - 225 non-copper items: 199 library paths, 13 silkscreen over copper, 11 silkscreen overlaps, and 2 courtyard overlaps (the ports against the seat, which are holes)
- **`hv_check_revD.py`** (`trigger_board_revD_hv_check.txt`), which adds a through-board check to RevC's:

  | Check | Result |
  |---|---|
  | HV pads to other copper | 10.03 mm |
  | 300 V nets | 1.00 mm |
  | X4 ring and divider chain | 1.00 mm |
  | Bolt keep-outs | 5.51 mm |
  | 300 V nets through the board, worst | 0.28 mm (B to TB_3V3 on In4); needed 0.25 |
  | HV pads, through the board | 10.03 mm |

- **Fab outputs** (`pcb/export_trigger_revD.sh`, `pcb/pcbway_package.py revD`):
  - The job file says 6 layers and 1.68 mm.
  - BOM and centroid are unchanged: 47 unique parts; 180 SMD (79 top, 101 bottom); 6 THT.

## 5. Open

- **Stack:** PCBWay to confirm it, and any extra cost. The online form doesn't show a stack charge.
- **Backer material:** PC or PA-CF. Danny's choice.
- **Seat temperature in use:** to measure. It decides whether PC is enough.
- **The trigger pin's seal in the seat bore** (found while drawing the backer; not new to RevD).
  - The spec says the pin joint is "potted in RTV" on top of the seat.
  - Nothing says how the alumina sleeve is sealed in the Ø2.2 bore, so the RTV may sit at the gas boundary. That conflicts with the no-silicone rule of 2026-11-26.
  - Recommended: epoxy the sleeve into the bore, as the port tubes are, before potting.
- **The gasket force:** an estimate. The squeeze is set by the spacers, so it only scales the lift numbers above.
