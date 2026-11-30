# Spark Gap Module, build 1: PCBWay order packages for both RevB boards (2026-11-26)

Filed by Claude (Drive-connected room, Spark Gap thread), 2026-11-26. Status words as in PROTOCOL §4. Nothing here is measured. Nothing has been ordered: the quantities are Danny's to set. **File revision 4 (2026-11-29):** the base board's maker's mark is now a vignette (birds, the word, the rabbit); its Gerbers were written again (§3). File revision 3 is in Archive as `note_build1-pcbway-order_2026-11-26_rev3.md`. **File revision 3 (2026-11-28):** the base board's maker's mark moved and resized on Danny's word; its Gerbers were written again (§3). File revision 2 is in Archive as `note_build1-pcbway-order_2026-11-26_rev2.md`. **File revision 2 (2026-11-27):** Danny's Chronicles maker's mark is now on the silkscreen of both boards (§2 remarks, §3); the Gerbers of both were written again. File revision 1 is in Archive as `note_build1-pcbway-order_2026-11-26_rev1.md`. **File revision 1 (2026-11-26, 13:50 AWST):** the trigger board is now made for 2 oz outer copper, after Danny's "2" (§2, §3, §5). File revision 0 is in Archive as `note_build1-pcbway-order_2026-11-26_rev0.md`.

## 1. What is in the package

`SparkGap_build1_PCBWay-order_2026-11-26.zip` has a folder for each board.

| File | What it is | What to do with it |
|---|---|---|
| `<board>_gerbers.zip` | Gerbers (copper, mask, paste, silkscreen, outline), Excellon drills (PTH and NPTH), Gerber job file | Upload as it is on PCBWay's PCB quote |
| `<board>_PCBWay_BOM.xlsx` | PCBWay's BOM layout, with a Datasheet column on every line, SMD/THT, side, and instructions per part. Parts PCBWay must not place are shaded. The trigger board's second sheet lists what Danny fits himself. | Upload on the assembly quote |
| `<board>_PCBWay_centroid.csv` | Surface-mount parts only: Designator, Mid X, Mid Y (mm), Layer, Rotation. Same origin as the Gerbers. | Upload on the assembly quote |
| `<board>_assembly_top.pdf`, `_bottom.pdf` | Fab, silkscreen and pad layers, for pin 1 and polarity | Upload with the BOM |

Scripts: `pcb/pcbway_package.py` writes all of it from the routed boards, the BOM and the CPL.

## 2. What to enter on PCBWay's forms (Recommended)

**PCB quote**

| Field | Base board RevB | Trigger board RevB (top plate) |
|---|---|---|
| Board type | Single pieces | Single pieces |
| Size | 125 × 72 mm | 100 × 100 mm (round, Ø100) |
| Quantity | Danny's choice | Danny's choice |
| Layers | 2 | 4 |
| Material | FR-4 (standard) | FR-4 (standard) |
| Thickness | 1.6 mm | **3.2 mm** |
| Min track / spacing | 6/6 mil (design: 0.25 mm track, 0.20 mm space) | 6/6 mil (design: 0.20 mm = 7.9 mil track; every outer-layer gap at least 8 mil, inner at least 0.15 mm) |
| Min hole size | 0.3 mm (design: 0.3 mm vias) | 0.3 mm bracket (design: 0.4 mm vias) |
| Solder mask / silkscreen | Green / white | Green / white |
| Surface finish | HASL lead-free | HASL lead-free |
| Via process | Tenting vias (every via is already covered in the mask Gerbers: 66 of 66) | Tenting vias (283 of 283) |
| Copper | 1 oz | **2 oz outer, 1 oz inner** (Danny, §5) |
| Remarks (paste) | "The CHRONICLES artwork (word, birds and rabbit) on the bottom silkscreen is intended (0.16 mm lines)." | "4 layers, order L1 F_Cu (.gtl), L2 In1_Cu (.g2, solid plane), L3 In2_Cu (.g3), L4 B_Cu (.gbl). 2 oz outer, 1 oz inner copper. Plated holes of 12.1 mm and 5.3 mm are intended. The CHRONICLES artwork on the top silkscreen is intended (0.16 mm lines)." |

**Assembly quote**

| Field | Base board RevB | Trigger board RevB |
|---|---|---|
| Service | Turnkey | Turnkey (Combo if PCBWay cannot source the ZS1052 AC(H): then Danny supplies T1–T5) |
| Sides | Top only | **Both sides** |
| Unique parts / SMD parts / through-hole parts | 31 / 51 / 7 | 39 / 149 (70 top, 79 bottom) / 6 |
| QFP or fine pitch | 1 × LQFP-32 (U2) | none |
| Accept alternatives made in China | No | No |
| Additional options | none | **no conformal coating** (§4) |

**Remarks for the assembly quote (paste):**

*Base board RevB:* "Top side only. Through-hole J1–J6 and U6: cut every lead to 2.5 mm or less below the board. U6 (Murata MGJ6 DC-DC): pin 1 to the square pad. The 8-pin pattern is the same turned 180°, so check pin 1 and that the body sits inside its silkscreen outline, label face toward the board centre. J7: do not place. Substitutes: resistors and capacitors of the same value, package, tolerance, voltage and dielectric only."

*Trigger board RevB:* "Both sides. Keep these holes free of solder: the 12.1 mm seat hole (X1), the 1.2 mm hole X3, and the 1.2 mm hole at the outer end of each T1–T5 HV pad (the customer fits 20 kV diodes there after assembly). C1–C5 must be C0G 630 V 1812. No conformal coating. Substitutes: resistors and capacitors of the same value, package, tolerance, voltage and dielectric only; none for ICs, MOSFETs, L1 or T1–T5."

## 3. Checks done

**Fab outputs (Established, from the files).**
- The Gerbers, drills and CPL were all written after the last change to each board (base 2026-11-25 14:31, trigger 14:28).
- They share one origin. The trigger board's were written again on 2026-11-26 at 13:50, after the 2 oz changes, and both boards' on 2026-11-27 at 21:32, after the maker's mark went on. The mark changed no copper (same tracks, vias and zone fills) and added no DRC items; it is in the Gerbers (376 filled regions on the trigger board's top silkscreen). The base board's mark moved on 2026-11-28 into the copper patch Danny marked, 17.2 mm wide; its Gerbers were written again at 15:37, with the copper and DRC unchanged. On 2026-11-29 it became a vignette in the same patch (four birds from the Chronicles picture, the word, the rabbit); Gerbers written again at 17:23 (904 filled regions on the bottom silkscreen), copper and DRC unchanged. The outlines read 125 × 72 mm and Ø100 mm.
- Every surface-mount centroid lands on its own paste pads. The farthest nearest-pad distances are what each package should give: 4.69 mm for U8 (SOIC-16 wide), 4.25 mm for L1 (pads on 8.5 mm centres), 2.56 mm for the SOIC-16s.
- BOM and centroid designators match: 51 SMD on the base board; 149 on the trigger board, 70 top and 79 bottom.

**KiCad DRC (Established: base board report 2026-11-25, trigger board report 2026-11-26).**
- No unconnected pads and no copper errors on either board.
- What it does report:
  - base board: 73 library items and 1 silkscreen overlap
  - trigger board: 174 library items, 19 silkscreen items, and 2 courtyard overlaps (gas ports P1/P2 against the seat, which are holes)
- **Spacing check against PCBWay's 6 mil, run today.** Every net class was raised to 0.1524 mm and DRC run again: no new violations on either board.
- **Trigger board at 2 oz (file revision 1).** The PCBWay rules for 70 µm outer copper are in `trigger_board_revB.kicad_dru`: 8 mil space and 7 mil track on the outer layers, 7 mil via ring. KiCad DRC with them shows no clearance, ring or track errors and nothing unconnected. `hv_check_revB.py` is unchanged: 10.03 mm at the HV pads, 1.00 mm on 300 V nets.

**Against PCBWay's published capabilities (Supported: retrieved 2026-11-26, unhashed; https://www.pcbway.com/capabilities.html).**

| Item | Board | PCBWay | Result |
|---|---|---|---|
| Thickness 3.2 mm | trigger | standard options run 0.2–3.2 mm and list 3.2 | OK |
| Aspect ratio | trigger: 3.2 / 0.4 = 8 | ≤ 8 normal | OK, at the normal limit |
| Board thickness for a 0.4 mm hole | trigger | 0.4–0.55 mm holes up to 4.8 mm thick | OK |
| Annular ring, 1 oz | base: 0.15 mm on vias, more on pads | 0.15 mm (6 mil) minimum | OK, at the minimum |
| Annular ring, 2 oz outer | trigger: vias 0.18 mm (0.76 on 0.4); component holes 0.35 mm at least | 70 µm: via ≥ 7 mil, component hole ≥ 12 mil normal | OK |
| Track / space, 2 oz outer | trigger: 0.20 mm (7.9 mil) / 8 mil at least | 70 µm: ≥ 7/8 mil normal | OK |
| Track / space, 1 oz inner | trigger In2: 0.20 / 0.15 mm | 35 µm inner: ≥ 4/5 mil normal | OK |
| Solder-mask web, 2 oz | trigger: 0.21 mm (no mask expansion in the files) | ≥ 2 oz: 5 mil normal | OK |
| Hole to hole | vias 0.58 mm, others 0.88 mm (trigger) | vias ≥ 11 mil (0.28), component holes ≥ 16 mil (0.41) | OK |
| Inner copper to hole | 0.25 mm (DRC rule, enforced) | 4 layers: ≥ 7 mil (0.18 mm) normal | OK |
| Holes over 6 mm | trigger: 12.1 mm plated seat hole | "subject to extra charges" | Expect a small surcharge |
| Conformal coating | trigger | offered under Additional Options on the assembly quote (https://www.pcbway.com/quotesmt.aspx) | not used (§4) |

This clears the spec's CONFIRM item "the fabricator can make 3.2 mm four-layer FR-4 with 0.2 mm track, 0.15 mm space and 0.7/0.4 mm vias". The quote itself is the final check.

**MSS1278H land pattern (Supported).** The footprint has 4.0 × 5.5 mm pads on 8.5 mm centres. That matches Coilcraft Document 1511-2 (revised 09/26/19), which gives a recommended land pattern of 5.5, 4.0 and 8.5 mm. This clears that CONFIRM item.

## 4. Conformal coating: after final assembly, not at PCBWay (Recommended)

The seat (X1) and the HV harness (DH1–DH5, RH1, W1) are soldered onto the trigger board after it comes back. A coating applied first would need masking at exactly those joints, and soldering next to a coat is poor practice. So: coat after the seat and harness are in. The 300 V nets at 1.0 mm need it before the board is powered.

## 5. Copper weight on the trigger board (Adopted: 2 oz outer)

| When (AWST) | Words | Decision |
|---|---|---|
| 2026-11-26 13:46 | "2" | Answering "Do you want the trigger board in 1 oz as routed, or 2 oz on the outer layers, with me widening those five gaps first?" **2 oz outer copper; inner stays 1 oz.** |

- **Position change, 2026-11-26.** File revision 0 of this note recommended 1 oz, which was a change from the RevA note's 2 oz. Danny chose 2 oz. The reasoning is kept here as it was filed.
  - RevB carries the bank current on three layers (F, In1 and B): 3 × 35 µm = 105 µm against RevA's 2 × 70 µm = 140 µm (Derived, nominal weights). At 2 oz outer it is 2 × 70 + 35 = 175 µm.
  - Neither weight was derived from the bank's current, which this folder does not have.
- **Correction to what Claude said before the decision.** Claude said that for 2 oz "nothing else changes" beyond five gaps. That was wrong. Claude had not checked PCBWay's annular-ring rules at 70 µm, which are wider: via ring 7 mil, component-hole ring 12 mil. Meeting them took these changes as well (`fix_trigger_revB_2oz.py`):
  - vias 0.70 → 0.76 mm on the 0.4 mm drill (264 vias)
  - the ZS1052 pins 1 and 3 on 1.4 mm pads
  - U20's pads 0.44 mm wide
  - The "five gaps" were two places, each counted once per layer: the TRIG_J / CNT_Q5 via pair and SEL5 against a via. With the larger vias, three vias moved by at most 0.12 mm.

## 6. Still open before ordering
- Quantities (Danny).
- ZS1052 AC(H) availability, shown by PCBWay's parts quote. If PCBWay can't source them, order as Combo and supply T1–T5.

## 7. Credits
- KiCad 7 (kicad-cli, pcbnew; GPL-3.0, used as tools) and its libraries (CC-BY-SA 4.0 with the KiCad library exception)
- openpyxl (MIT)
- LibreOffice (MPL-2.0, used to recalculate the BOM totals)
- rsvg-convert (librsvg, LGPL-2.1)
- matplotlib (PSF-based licence, used for the centroid check plot)
- PCBWay's capability figures are PCBWay's; the land pattern is Coilcraft's

No third-party code is in the design files.
