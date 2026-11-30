# How the trigger board's copper was made (RevA, 2026-11-09)

The routed board file `trigger_board.kicad_pcb` is the source of truth for copper. The scripts reproduce the netlist, the placement, the rules and the pours. Routing combined an autorouter, a router written for this board, and a few recorded hand steps, in this order:

1. `python3 gen_trigger_board.py`: netlist, BOM (with a datasheet column), parts JSON, ERC (0 errors, 0 warnings).
2. `python3 make_fp_lib.py`: the SparkGap.pretty footprints (seat, M5 lug, port, bolt, and the ZS1052 with a 2.6 mm HV pad).
3. `python3 layout_trigger_board.py place`: placement, outline, rule areas (gasket no-via zone, bolt keep-outs, bank-current strip with its top-layer crossing window, gas-side no-track zone), net classes, the pre-routed dump loop (locked), and the DSN for the autorouter.
4. Freerouting 1.9.0, 30 passes: `xvfb-run -a java -jar freerouting.jar -de trigger_board.dsn -do trigger_board.ses -mp 30`.
   - The DSN gives the router the HV pad's 10 mm clearance as a keep-out.
   - It leaves ISO_GND to the pours.
5. `python3 layout_trigger_board.py import`, then `python3 rip_violations.py trigger_board.kicad_pcb`.
6. `MAZE_RES=0.05 python3 maze_route.py trigger_board.kicad_pcb <all signal nets>`. This router (`maze_route.py`, written for this project) is a two-layer A* on a 0.05 mm grid with negotiated rip-up. It finished what Freerouting left open.
7. Hand steps, all on the routed board:
   - `python3 move_parts.py U5:-5.74:27.0:12:F C17:-9.05:26.28:19:F TP1:-3.05:24.81:0:F` moved the inverter pair next to U3, away from the bolt-H2 choke point.
   - `python3 move_parts.py R15:-14.46:-19.9:144:B C10:-12.93:-17.8:144:B R18:-10.01:-22.47:156:B C11:-8.95:-20.1:156:B` moved the divider low ends (121 k, 220 pF) to the dividers. VDIV and VDIV2 then each run as a single track to the comparator.
   - Added a locked 0.2 mm track under U2 from pin 1 to pin 7 (the wired-AND NEED_OK). It runs along the package's centre line and keeps 0.33 mm from every other pad.
8. `python3 layout_trigger_board.py finish` adds the ISO_GND pours (both faces), the silkscreen, and solid connection on the seat, lug, coil and FET pads. Then `MAZE_W=0.25 MAZE_W_NET=ISO_GND python3 maze_route.py trigger_board.kicad_pcb ISO_GND ...` joins the ground pads that the pour could not reach. Steps 5 and 8 were repeated until KiCad DRC showed 0 unconnected.
9. Checks:
   - `python3 run_drc.py trigger_board.kicad_pcb` (KiCad DRC with the project net classes)
   - `python3 hv_check.py` (independent shapely spacing check)

Net classes live in `trigger_board.kicad_pro` as patterns (`netclass_pro.py` writes them). KiCad 7 drops per-net assignments made from Python when the board is saved.
