# Spark Gap Module, build 1: base board RevB layout (2026-11-25)

Filed by Claude (Drive-connected room, Spark Gap thread), 2026-11-25. Status words as in PROTOCOL §4. Nothing here is measured yet. **File revision 4 (2026-11-29):** the maker's mark becomes a vignette in the same patch: birds, the word and the rabbit (§1, §4). File revision 3 is in Archive as `note_build1-base-board-revB_2026-11-25_rev3.md`. **File revision 3 (2026-11-28):** the maker's mark moved into the copper patch Danny marked and resized to fill it (§1, §4). File revision 2 is in Archive as `note_build1-base-board-revB_2026-11-25_rev2.md`. **File revision 2 (2026-11-27):** Danny's Chronicles maker's mark on the underside silkscreen (§1, §4). File revision 1 is in Archive as `note_build1-base-board-revB_2026-11-25_rev1.md`. **File revision 1 (2026-11-26):** the base-enclosure line in §6 now points to the drawn printed base. File revision 0 is in Archive as `note_build1-base-board-revB_2026-11-25_rev0.md`.

## 1. Danny's decision

| When (AWST) | Words | Decision |
|---|---|---|
| 2026-11-25 14:15 | "Lengthen. Ty" | Answering: "Should I lengthen the tab by about 13 mm (outline out to x = 89) so the MGJ6 stands alone in a strip at the end, with everything else where RevA has it?" **The connector tab is 13 mm longer, and the MGJ6 SIP stands alone in that strip.** |
| 2026-11-26 16:05 | "Y" | Answering "Shall I go with the 14 mm mark on top of the trigger board and the full-size one under the base board?" **Danny's Chronicles maker's mark goes on both boards: 14 mm on the trigger board's top, full size (25 × 5.4 mm) on the base board's underside.** Silkscreen only. |
| 2026-11-28 15:33 | "Can you please move the logo to where I've drawn the blue line? Just fill out that whole area with a little bit of space around the perimeter of the logo so it's balanced in that space." (marked on the underside picture) | **The base board's mark moves into the clear copper patch Danny marked and fills it:** 17.2 × 3.68 mm, 1.0 mm in from each side, centred top to bottom. |
| 2026-11-29 17:19, 17:22 | "That sounds good, thanks" (to the mock-up offer: birds above the word, tortoise and rabbit below); then "Looks good. Drop the tortoise and move the rabbit to the far right" | **The base board's mark becomes a small vignette filling the patch: four birds from the Chronicles picture above the CHRONICLES word, the rabbit at the bottom right.** |

The data sheet came from Danny on 2026-11-23: Murata KDC_MGJ6C-SCDC.I01, MGJ6 SIP/DIP series.

## 2. What changed from RevA

| | RevA | RevB |
|---|---|---|
| Isolated supply U6 | MGJ2D121505SC, about 1.2 W | **MGJ6D121505SC**, +15 V 300 mA = 4.5 W; 5.7 kVDC test, 3 kVDC continuous barrier |
| Input fuse F1 | 0.75 A hold | 1.10 A hold (Bel 0ZCJ0110AF2C) |
| Board | 112 × 72 mm (tab to x = 76) | **125 × 72 mm** (tab to x = 89) |
| U6 Dis/Sync (pin 1) | — | tied to +Vin. Left floating it also runs, but the data sheet (page 8) says to tie an unused Dis/Sync to +Vin for noise immunity. Recommended. |
| Unused pins | one shared net, wired together (fault, §5) | no net, not wired |
| Supply and ground routing | default rules | Power class: 0.6 mm track, 0.25 mm clearance |
| C13, FB1 | near the old MGJ2 | at the MGJ6 input pins |
| C14, C15 | near the old MGJ2 | at the MGJ6 output pins |

Everything else is where RevA has it.

## 3. MGJ6 SIP pins (Supported: data sheet page 16)
- **Layout:** 8 pins, 0.63 mm square, in two 2 × 2 groups on the 2.54 mm grid, 35.56 mm between the outer columns. Recommended holes are 1.20 mm.
  - Input group: 1 Dis/Sync, 2 +Vin, 7 −Vin, 8 −Vin.
  - Output group: 3 15Vout, 4 5VB RTN (not connected), 5 5VA RTN/5VB (−5 V, unused, 1 µF to ISO_GND), 6 15V RTN/5VA (ISO_GND).
- **Body:** 38.89 × 10.9 mm, standing 28.12 mm above the board.
  - The back row of pins is 6.6 mm from the back face; the front row is 1.76 mm from the label face.
  - Pin 1 is 1.66 mm from its end of the body.
- **Orientation, read two ways:** from the third-angle front and bottom views, and from the recommended-layout sketch, which is the same pattern turned 180°.
- **Footprint:** `SparkGap:Murata_MGJ6_SIP8`, 1.9 mm pads.

## 4. Layout and checks
- **Placement:** the MGJ6 stands in the new strip at x 76.9–87.8, label face toward the board.
  - Input pins: 1 and 2 at (81.20, −18.02 / −15.48), 8 and 7 at (78.66, …).
  - Output pins: 3 and 4 at (81.20, 15.00 / 17.54), 6 and 5 at (78.66, …).
  - The isolation band (y 9.6–13.4) now runs to the board edge.
  - No copper on either layer under the module between its pin groups, as in Murata's recommended layout.
- **Routing:** Freerouting 1.9.0, with the supply and ground nets in the Power class. The router left U5 pin 3 (TRIG_EN) boxed in by a ground track under the pin ends. `fix_base_revB_u5.py` removes that track (pin 1 reaches the F.Cu ground pour instead) and drops pin 3 to a via on its B.Cu track.
- **KiCad DRC:** nothing unconnected and no copper errors. Also reported: one silkscreen overlap (the "DRIVE BOARD J7" label on a track), and 73 "library" items, which only mean the footprint libraries are not installed in this checker.
- **Isolation:** 3.8 mm minimum copper spacing across the band on both layers, the same as RevA (`creepage_revB.py`, conservative).
- **Copper:** 686 track segments, 66 vias.
- **Maker's mark (2026-11-27; moved 2026-11-28; vignette 2026-11-29):** on the B.Silkscreen, mirrored so it reads from below, filling the clear ISO_GND copper patch Danny marked, x 136.30–155.50, y 70.65–86.60 (KiCad; 19.2 × 16 mm, between the board edge, the isolation band and the TRIG_ISO / CHG_EN_ISO tracks), 1.0 mm clear on every side. From the top: four birds from the Chronicles picture (the big pair from the top of the sky, 2.3 × 2.0 and 2.1 × 2.0 mm, and two small ones about 1.2 mm), the CHRONICLES word and star rule (17.2 × 3.68 mm, `logo/mark_17mm.npy`), and the rabbit at the bottom right (3.4 × 5.4 mm). The birds and the rabbit are cut from `mark_front.npy` (the picture prepared on the PCB motor project) at the size they were drawn, so their lines stay at 0.16 mm; the word is the full mark reduced with its strokes thickened back to 0.16 mm or more. The whole group is `logo/vignette_base_underside.npy`, placed by `pcb/add_mark.py`. No pad or via under it. The copper and the DRC report are unchanged (the same 74 items). Earlier: 25 × 5.4 mm at x 125.5–150.5, y 84.3–89.7 (27 Nov); the word alone, 17.2 mm, in this patch (28 Nov). The full picture was tried for this patch on 29 Nov and does not print: squeezed to 11.7 × 13.9 mm its lines run together. Danny's own Chronicles artwork (made with Grok), prepared on the PCB motor project (iron-core-board-v1, `logo/make_mark.py`, 8 Nov 2026; every line 0.16 mm, PCBWay's silkscreen minimum being 0.15 mm), from the source zip Danny attached on 2026-11-27. `pcb/add_mark.py` places it as one group, CHRONICLES_MARK; no copper changed.

## 5. Two faults found on the way (both fixed in RevB)
1. **RevA base board: unused pins wired together.**
   - RevA's layout gave all 15 unused pins one shared net, and the router joined them with 65 tracks. The pins are J2 pins 1, 2 and 8, MCU pins 1, 3, 17, 20, 22, 23, 26 and 32, ULN2003A pins 10–12, and U4 pin 1.
   - Nothing on the isolated side is involved.
   - Anything the drive board puts on J7 pins 1, 2 or 8 would reach the MCU, and the MCU pins are tied to each other.
   - **RevA should not be built** (Recommended).
2. **Custom footprints saved with zero-size outlines.**
   - Every shape drawn in `make_fp_lib.py` was written at zero size, because KiCad 7 saves a footprint's shapes from their footprint-local coordinates and only the board coordinates were set. So L1 on the trigger board RevB (the 12.3 mm inductor) had no courtyard, and C8, C10, C12 and U1 had been placed under its body.
   - The writer is fixed. The trigger board was placed and routed again on 2026-11-25; nothing is under L1 now. Details are in the trigger board note.
   - The other affected footprints are SEAT, LUG_M5, PORT, BOLT and HV_BLEED_PAD. They lost only silkscreen and courtyards; their pads were right.

## 6. CONFIRM
- The printed base (drawn 2026-11-26, spec §9) holds the board flush in a recess and leaves it open above, so the MGJ6 (28.1 mm above the board over the tab's end strip, x 76.9–87.8, y −19.7 to 19.2) and the connectors stand clear.
- The 12 V input range is unchanged from file revision 2: about 9.5–15 V at the connector.

## 7. Files
- `build1_drawings_2026-11-09/SparkGap_build1_base-board-revB_2026-11-25.zip`, which contains:
  - the board (`base_board_revB.kicad_pcb`), netlist, BOM with a datasheet link on every line, CPL, Gerbers and drill files, DRC and isolation reports, renders
  - the scripts: `gen_base_board_revB.py`, `layout_base_board_revB.py`, `fix_base_revB_u5.py`, `export_base_revB.sh`, `creepage_revB.py`, `make_fp_lib.py`
  - the `SparkGap.pretty` library
- The BOM spreadsheet and renders are also filed on their own in the drawings folder.

## 8. Credits
- KiCad 7 and its libraries (CC-BY-SA 4.0 with the KiCad library exception)
- SKiDL (MIT)
- Freerouting 1.9.0 (GPL-3.0, used as a tool)
- shapely (BSD)
- The MGJ6 pinout and recommended layout are Murata's (data sheet KDC_MGJ6C-SCDC.I01)

No third-party code is in the design files.
