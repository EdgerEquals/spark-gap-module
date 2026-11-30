# How the trigger board RevB copper was made (2026-11-10)

The routed board file `trigger_board_revB.kicad_pcb` is the source of truth for copper. The scripts reproduce the netlist, the placement, the rules and the pours; routing used an autorouter plus the steps recorded below.

1. `python3 gen_trigger_board_revB.py`: netlist, BOM with a Datasheet column (plus the HV harness), parts JSON, ERC. Part numbers and arch inputs come from `parts_revB.json`; every datasheet URL is in `datasheets.json`.
2. `python3 arch_revB.py`: the Derived numbers (shot energy, coil power, charger corners, +15 V load) into `arch_revB.json`.
3. `python3 make_fp_lib.py`: the SparkGap.pretty footprints, including RevB's `ZS1052_AC_HVDIODE` (pad 2 carries the standing HV diode's hole), `HV_BLEED_PAD` and `L_Coilcraft_MSS1278`.
4. `python3 layout_trigger_board_revB.py place`. This step does:
   - placement: explicit targets for the channel parts, logic, dividers and comparators; the small parts go next to the pad they connect to; a legaliser keeps courtyards, bolt, port, gasket, strip and HV keep-outs
   - four-layer stack, with In1 as an ISO_GND power plane
   - rule areas:
     - gasket no-via zone
     - bolt keep-outs, all layers
     - bank-current strip solid on both outer faces, with a top crossing window and no vias anywhere in it
     - gas-side no-track zone
     - 10 mm HV keep-outs, all layers
   - the locked dump loops
   - ground fan-out vias to In1
   - the DSN, with In1 exported as an ISO_GND plane
5. Routing: `maze_route.py` (written for this project) on F, In2 and B. In1 is the plane and is never routed. The net order is in `route_nets_revB.txt`: the 300 V nets first, then ISO_15V, then the other nets from fewest pins up, with ISO_GND last.
   - Command: `MAZE_MODE=negotiate MAZE_LAYERS=F.Cu,In2.Cu,B.Cu MAZE_HALF=51 MAZE_REDGE=50 MAZE_PLANE=ISO_GND:In1.Cu MAZE_HIST_W=1.0 MAZE_PRES_GROWTH=1.4 MAZE_PRES_MAX=3000 MAZE_ITERS=70 MAZE_PLATEAU=16 python3 maze_route.py trigger_board_revB.kicad_pcb $(sed -n 3p route_nets_revB.txt)`
   - How it works: negotiated congestion, after McMurchie and Ebeling's PathFinder (1995). Every net is routed allowing overlaps with other nets' unlocked copper at a cost. That cost rises each pass, and stays raised (history) where overlaps keep happening. Only nets still in conflict are routed again.
   - Supporting pieces:
     - the A* search is compiled with numba (`maze_astar_nb.py`)
     - fine-pitch pins the 0.1 mm grid cannot see out of get a short straight escape, checked exactly in shapely
     - ISO_GND is not routed as tracks: each ground pad without a via gets the shortest stub to a spot where a via can drop onto the In1 plane, never onto another net's track
   - Result on 2026-11-10: no conflicts after pass 25 of 70; nothing left open.
   - Placed and routed again on 2026-11-25, after the footprint-outline fix gave L1 its courtyard: no conflicts after pass 19; nothing left open. The router writes 1,165 track segments (F 436, In2 280, B 449) and 283 vias.
6. `python3 merge_vias.py trigger_board_revB.kicad_pcb`: merges same-net vias closer than the hole-to-hole rule (none on this board).
7. Rules and placement that made it route (2026-11-10):
   - signal 0.2 mm track and 0.15 mm space; vias 0.7 mm on a 0.4 mm drill, which keeps 8:1 on 3.2 mm
   - the 300 V nets stay at 1.0 mm and the HV pads at 10 mm
   - ICs keep a 0.6 mm margin round their courtyards when the small parts are placed
   - the charger's own control (U17–U20) moved to the top, between Q6, J1 and coil 5
   - the channel-select logic (U16 counter, U15, U5, U13) moved to the bottom of the empty 180° sector; U14 and U3 stay by the charger
   - the ground fan-out vias are left unlocked, so the router can move one that walls in a pin
   - the bolt keep-outs are drawn as 48-gons round the 5.5 mm circle, not inside it
8. `python3 layout_trigger_board_revB.py finish`. This step does:
   - ISO_GND pours on F, In1 and B, and the silkscreen
   - solid connection on the seat, lug, coils, MOSFETs and storage capacitors, and on any ground pad left with one thermal spoke (J1 pin 2 and R43 on 2026-11-25)
   - zone fill
8a. `python3 fix_trigger_revB_2oz.py` (2026-11-26, after Danny's "2": 2 oz outer copper). Vias 0.70 → 0.76 mm on the 0.4 mm drill; ZS1052 pins 1 and 3 on 1.4 mm pads; U20's pads 0.44 mm wide; three vias moved by at most 0.12 mm (CNT_Q5, DUMP_GATE5_DRV, SEL2) to keep 8 mil on the outer layers. The rules are in `trigger_board_revB.kicad_dru`.
9. Checks:
   - `python3 run_drc.py trigger_board_revB.kicad_pcb` (KiCad DRC with the project net classes)
   - `python3 hv_check_revB.py` (independent shapely spacing check, all four layers)
10. `sh export_revB.sh`: Gerbers (four copper layers), drill, pick-and-place about the board centre, renders.

Earlier attempts (kept for the record): on four layers, Freerouting 1.9.0 (`-mp 12` and `-mp 15`, about 17 minutes each) left 63–87 connections open. The negotiated router stalled at 25–40 conflicts while all the logic sat in the 290–340° sector with the charger, channel 5 and J1. It converged once the placement changes listed in step 7 were made. On two layers: four Freerouting runs and two rounds with `maze_route.py` left 60–80 signal connections open on two layers. The ring of signals round the board has to pass between the bolt keep-outs (r 24.5) and the HV keep-outs (r about 31.7), and on the outer faces it cannot cross the bank strip. That led to three changes:
- the dividers and comparators moved under the coil bodies
- all the logic went into one cluster by J1
- the board went to four layers, with In2 crossing under the strip

Net classes live in `trigger_board_revB.kicad_pro` as regex patterns (`netclass_pro.fix_pro(board, CLASS_PATTERNS)`).
