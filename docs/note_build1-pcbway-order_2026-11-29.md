# Spark Gap Module, build 1: PCBWay order package for both RevC boards (2026-11-29)

Filed by Claude (Drive-connected room, Spark Gap thread), 2026-11-30, 14:35 AWST. Status words as in PROTOCOL §4. Nothing here is measured. **File revision 1 (2026-11-30, 15:10):** the base board's J5 is now an 8-way JST PH, matching the trigger board's J1 (Danny 14:48 "Y"); the base board's Gerbers and BOM were written again (§3, §5). File revision 0 is in Archive as `note_build1-pcbway-order_2026-11-29_rev0.md`. **File revision 2 (2026-11-30, 15:30):** quantities set: 2 assembled of each board (Danny 15:27: "Depends on cost I suppose but yeah let's go with 2"), from PCBWay's minimum of 5 bare boards (§2, §5). File revision 1 is in Archive as `note_build1-pcbway-order_2026-11-29_rev1.md`.

**Nothing has been ordered.** The order is on hold until both boards are right (Danny, 2026-11-29 20:24: "I want he best outcome, fine to hold sending until we have it all right."). Both boards are now finished on Claude's side. Lifting the hold is Danny's, once the quote shows the cost; the quantities are set (§2).

This note replaces `note_build1-pcbway-order_2026-11-26.md` (RevB) for ordering. That note stays as the record of the RevB package.

## 1. What is in the package

`SparkGap_build1_PCBWay-order_2026-11-29.zip` has a folder for each board.

| File | What it is | What to do with it |
|---|---|---|
| `<board>_gerbers.zip` | Gerbers (copper, mask, paste, silkscreen, outline), Excellon drills (PTH and NPTH), Gerber job file | Upload as it is on PCBWay's PCB quote |
| `<board>_PCBWay_BOM.xlsx` | PCBWay's BOM layout. Every line has a Datasheet link, SMD/THT, side, and instructions per part. Parts PCBWay must not place are shaded. The trigger board's second sheet lists what Danny fits himself. | Upload on the assembly quote |
| `<board>_PCBWay_centroid.csv` | Parts with pasted surface-mount pads: Designator, Mid X, Mid Y (mm), Layer, Rotation. Same origin as the Gerbers. | Upload on the assembly quote |
| `<board>_assembly_top.pdf`, `_bottom.pdf` | Fab, silkscreen and mask layers, for pin 1 and polarity | Upload with the BOM |

`pcb/pcbway_package.py revC` writes all of it from the finished boards, the BOMs and the CPLs.

## 2. What to enter on PCBWay's forms (Recommended)

**PCB quote**

| Field | Base board RevC | Trigger board RevC (top plate) |
|---|---|---|
| Board type | Single pieces | Single pieces |
| Size | 125 × 80 mm | 100 × 100 mm (round, Ø100) |
| Quantity | 5 (PCBWay's smallest PCB order) | 5 |
| Layers | 2 | **6** (Danny, 2026-11-30 11:52) |
| Material | FR-4 (standard) | FR-4 (standard) |
| Thickness | 1.6 mm | **3.2 mm** |
| Min track / spacing | 6/6 mil (design: 0.20 mm track; 0.15 mm space at the fine-pitch parts) | 6/6 mil (design: 0.20 mm track; outer gaps 8 mil or more, inner 0.15 mm or more) |
| Min hole size | 0.3 mm (design: 0.3 mm vias) | 0.3 mm bracket (design: 0.4 mm vias) |
| Solder mask / silkscreen | Green / white | Green / white |
| Surface finish | HASL lead-free | HASL lead-free |
| Via process | Tenting vias (119 of 119 are covered in the mask Gerbers) | Tenting vias (320 of 320) |
| Copper | 1 oz | **2 oz outer, 1 oz inner** |
| Remarks (paste) | "The CHRONICLES artwork (word, birds and rabbit) on the bottom silkscreen is intended (0.16 mm lines)." | "6 layers, order L1 F_Cu (.gtl), L2 In1_Cu (.g2, solid plane), L3 In2_Cu (.g3), L4 In3_Cu (.g4), L5 In4_Cu (.g5), L6 B_Cu (.gbl). 2 oz outer, 1 oz inner copper. Plated holes of 12.1 mm and 5.3 mm are intended. The bare copper ring round one bolt hole on the bottom face (X4) is intended: no solder mask there. The CHRONICLES artwork on the top silkscreen is intended (0.16 mm lines)." |

**Assembly quote**

| Field | Base board RevC | Trigger board RevC |
|---|---|---|
| Boards to assemble | **2** (Danny 2026-11-30 15:27, depending on cost) | **2** |
| Service | Turnkey | Turnkey (Combo if PCBWay cannot source the ZS1052 AC(H): then Danny supplies T1–T5) |
| Sides | Top only | **Both sides** |
| Unique parts / SMD parts / through-hole parts | 51 / 94 / 9 | 47 / 180 (79 top, 101 bottom) / 6 |
| QFP or fine pitch | 1 × LQFP-32 (U2); 0.635–0.65 mm pitch: U11 (SSOP-16), U14 (VSSOP-8), U5 (SSOP-8); USB-C J9 | No QFP. 0.65 mm pitch: U30 (TSSOP-20), U18 and U19 (SSOP-8), U20 (VSSOP-8) |
| Accept alternatives made in China | No | No |
| Additional options | none | **no conformal coating** (§4) |

J9 on the base board (USB-C, surface contacts and through-hole shell legs) is counted with the SMD parts and is in the centroid. On the trigger board, T1–T5 are through-hole; the bare HV-pad extension each one has is not pasted, so they are not in the centroid.

**Remarks for the assembly quote (paste):**

*Base board RevC:* "Top side only. Through-hole J1–J6, J8, U6 and U15, and J9's shell legs: cut every lead to 2.5 mm or less below the board. J9 (USB-C, vertical): solder the shell legs as well as the contacts. U6 (Murata MGJ6 DC-DC): pin 1 to the square pad. The 8-pin pattern is the same turned 180°, so check pin 1 and that the body sits inside its silkscreen outline. U15 (fibre receiver): seat it flat, as its silkscreen outline. J7: do not place. Substitutes: resistors and capacitors of the same value, package, tolerance, voltage and dielectric only; none for U8, U10, U13, U15, F1 or J9."

*Trigger board RevC:* "Both sides. Keep these holes free of solder: the 12.1 mm seat hole (X1), the 1.2 mm hole X3, and the 1.2 mm hole at the outer end of each T1–T5 HV pad (the customer fits 20 kV diodes there after assembly). X4 is a bare copper ring on the bottom face, not a part: no paste. C1–C5 must be C0G 630 V 1812. The 1206 resistors marked 200 V in the BOM must be 1206, 200 V. U30 is supplied blank (the customer programs it). U32 has no pin 5. No conformal coating. Substitutes: resistors and capacitors of the same value, package, tolerance, voltage and dielectric only; none for ICs, MOSFETs, U32, L1 or T1–T5."

## 3. Checks done

**Fab outputs (Established, from the files, 2026-11-30).**
- Base board: the Gerbers, drills and CPL were written again at 14:54 AWST on 2026-11-30, after J5 became a PH-8. In the BOM only J5's line changed (B8B-PH-K-S, PH datasheet); the centroid did not change (J5 is through-hole).
- Trigger board: the Gerbers, drills and CPL were written at 13:36 AWST, after the last change to the board.
- Each board's Gerbers and centroid share one origin. The outlines read 125 × 80 mm and Ø100 mm. The trigger board's Gerber job file says 6 copper layers and 3.2 mm.
- Every centroid row is on the right face and lands on its own paste pads. The farthest nearest-pad distances are what the packages should give: base board 4.69 mm (U8, U10, SOIC-16 wide), 4.19 mm (U2, LQFP-32); trigger board 4.77 mm (U32, wide SMDIP), 4.25 mm (L1, pads on 8.5 mm centres), 2.88 mm (U30, TSSOP-20).
- BOM and centroid designators match: 94 on the base board, all top; 180 on the trigger board, 79 top and 101 bottom.
- **Script change today (`pcbway_package.py`):** a part counts as surface-mount only if it has a pasted SMD pad. Before this, T1–T5 counted as "SMD+THT" because of their unpasted HV-pad extension, and went into the centroid. The base board's output did not change.

**KiCad DRC (Established).**
- Base board (report 2026-11-30, after the J5 change; the same items as on 2026-11-29): no unconnected pads and no copper errors. It reports 118 library-path notices, 4 starved thermals, and 2 silkscreen-to-edge items where U15 overhangs the edge on purpose.
- Trigger board (report 2026-11-30, `trigger_board_revC_drc.rpt`), with the 2 oz rules in `trigger_board_revC.kicad_dru` (outer: 8 mil space, 7 mil track, 7 mil via ring):
  - no unconnected pads; no clearance, track, ring, hole or dangling-track errors
  - it reports 199 library-path notices, 13 silkscreen-over-copper and 11 silkscreen-overlap items (reference designators against footprint outlines; PCBWay clips silkscreen off pads), and the 2 courtyard overlaps RevB had (gas ports P1 and P2 against the seat, which are holes)
- `hv_check_revC.py` (trigger board, all six copper layers): HV pads 10.03 mm to other copper; 300 V nets 1.00 mm; the X4 ring and the divider chain 1.00 mm; copper to bolt centres 5.51 mm (keep-out 5.5), with the X4 ring on its own bolt.

**Against PCBWay's published capabilities (Supported: https://www.pcbway.com/capabilities.html, retrieved 2026-11-30, unhashed).**

| Item | Board | PCBWay, normal process | Result |
|---|---|---|---|
| Thickness 3.2 mm, 6 layers | trigger | multilayer up to 3.2 mm; 6 layers from 0.9 mm | OK, at the normal maximum |
| Aspect ratio | trigger: 3.2 / 0.4 = 8 | ≤ 8 | OK, at the limit |
| Inner copper to hole | trigger: 0.25 mm (9.8 mil), enforced by DRC | 6 layers: ≥ 8 mil | OK |
| Annular ring, 2 oz outer | trigger: vias 0.18 mm (7 mil); component holes more | 70 µm: via ≥ 7 mil, component hole ≥ 12 mil | OK, vias at the limit |
| Track / space, 2 oz outer | trigger: 0.20 mm / 8 mil at least | 70 µm: ≥ 7/8 mil | OK |
| Track / space, 1 oz inner | trigger In2–In4: 0.20 / 0.15 mm | 35 µm: ≥ 4/5 mil | OK |
| Hole to hole | trigger: vias 0.585 mm, others 0.89 mm | vias ≥ 11 mil (0.28 mm), component holes ≥ 16 mil (0.41 mm) | OK |
| Annular ring, 1 oz | base: vias 0.15 mm | 0.15 mm (6 mil) | OK, at the minimum |
| Holes over 6 mm | trigger: 12.1 mm plated seat hole | extra charge (per the 2026-11-26 retrieval) | Expect a small surcharge |

The 6-layer price is higher than RevB's 4 layers. Danny chose 6 layers knowing that (2026-11-30 11:52). The quote is the final check on all of this.

## 4. Conformal coating: after final assembly, not at PCBWay (Recommended)

Unchanged from the RevB note §4. The seat (X1) and the HV harness (DH1–DH5, RH1, W1) are soldered on after the board comes back, so coat after they are in. The 300 V nets at 1.0 mm need it before the board is powered.

## 5. Still open before ordering

- Danny's go-ahead (the hold of 2026-11-29 20:24), once the quote shows the cost. Quantities: 2 assembled of each (Danny 2026-11-30 15:27: "Depends on cost I suppose but yeah let's go with 2"); the other 3 of each come bare.
- ZS1052 AC(H) availability, shown by PCBWay's parts quote. If PCBWay can't source them, order as Combo and supply T1–T5.
- The lead between the boards: 8-way JST PH at both ends since 2026-11-30 (Danny 14:48); 220 mm housing to housing, 26 AWG, pin n to pin n (Recommended: base board note §5).
- Not needed for the PCB order, but needed before the module runs: the CT and its clip, the plastic fibre with its connector and clip, and the firmware.

## 6. Credits

- KiCad 7 (kicad-cli, pcbnew; GPL-3.0, used as tools) and its libraries (CC-BY-SA 4.0 with the KiCad library exception)
- openpyxl (MIT)
- LibreOffice (MPL-2.0, used to recalculate the BOM totals)
- rsvg-convert (librsvg, LGPL-2.1)
- shapely (BSD-3-Clause, used in the checks)
