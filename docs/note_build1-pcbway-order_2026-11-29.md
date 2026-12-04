# Spark Gap Module, build 1: PCBWay order: base board RevC and trigger board RevD

Filed by Claude (Drive-connected room, Spark Gap thread). Status words are as in PROTOCOL §4. Nothing here is measured.

**Revisions**

| Revision | Date and time (AWST) | Change |
|---|---|---|
| 0 | 2026-11-30, 14:35 | First filed |
| 1 | 2026-11-30, 15:10 | The base board's J5 became an 8-way JST PH (Danny 14:48 "Y") |
| 2 | 2026-11-30, 15:30 | Quantities set: 2 assembled of each board, from 5 bare boards (Danny 15:27) |
| 3 | 2026-12-04 | The trigger board is RevD: 6 layers, 1.6 mm, specified stack, printed backer (Danny 2026-12-04 12:31). The base board is blue / white (Danny 2026-12-02 22:42). Form values corrected to what PCBWay's form actually asks; remarks fitted to its 600-character boxes. Quote log added (§6). |

Revisions 0–2 are in Archive as `note_build1-pcbway-order_2026-11-29_rev0.md` to `_rev2.md`.

## Status

**Nothing has been ordered or paid.**

- **Base board:** the inquiry is in Danny's PCBWay cart, under review. Danny placed it himself on 2026-12-02, 22:46–23:00 (§6).
- **Trigger board:** the RevC inquiry was lost overnight and not re-saved. Danny paused it on 2026-12-03 at 19:10 over the 3.2 mm price. RevD replaces it, and its inquiry is still to be placed.

## 1. Files

**Upload files.** These are in Google Drive: Spark Gap Module → Current → build1_drawings_2026-11-09 → **PCBWay upload 2026-12-02**.

| Box on PCBWay's form | Base board RevC | Trigger board RevD |
|---|---|---|
| Gerber | `1a_base_board_revC_gerbers.zip` (226,611 bytes) | `2a_trigger_board_revD_gerbers.zip` (450,855): includes the stack sheet `trigger_board_revD_STACKUP.txt` |
| BOM | `1b_base_board_revC_PCBWay_BOM.xlsx` (13,812) | `2b_trigger_board_revD_PCBWay_BOM.xlsx` (15,019) |
| Centroid / pick-and-place | `1c_base_board_revC_PCBWay_centroid.csv` (2,627) | `2c_trigger_board_revD_PCBWay_centroid.csv` (5,463) |
| Assembly other files | `1d_base_board_revC_assembly_top.pdf` (126,737) | `2d_trigger_board_revD_assembly_top.pdf` (81,057), `2e_trigger_board_revD_assembly_bottom.pdf` (81,818) |

- The RevC trigger files 2a–2e are in Archive, unchanged; their names say revC.
- Every byte count above was confirmed on Drive after upload (2026-12-04).

**Where they come from:**

- `pcb/pcbway_package.py revC` (base board) and `pcb/pcbway_package.py revD` (trigger board) write them from the finished boards.
- The full packages are `SparkGap_build1_PCBWay-order_2026-11-29.zip` (base board) and `pkg/SparkGap_build1_PCBWay-order_2026-12-04/trigger_board_revD/`.

**What each file is:**

- **Gerber zip:** Gerbers, Excellon drills and the job file.
- **BOM:** every line has a Datasheet link, SMD/THT, side and per-part instructions. Parts PCBWay must not place are shaded.
- **Centroid:** the pasted SMD parts, on the Gerbers' origin.
- **Assembly PDFs:** for pin 1 and polarity.

## 2. PCBWay's PCB Assembly form, as it asks (Recommended; Danny's choices marked)

**PCBWay's boxes take 600 characters at most** (found 2026-12-02, 23:26). Every paste below is under that.

**Assembly section**

| Field | Base board RevC | Trigger board RevD |
|---|---|---|
| Service | Turnkey | Turnkey. Combo if PCBWay can't source the ZS1052 AC(H); then Danny supplies T1–T5. |
| Board type | Single pieces | Single pieces |
| Assembly side(s) | Top side | Both sides |
| Quantity | 2 (Danny 2026-11-30 15:27) | 2 |
| Contains sensitive components | No | No |
| Accept alternatives made in China | No | No |
| Unique parts / SMD / BGA-QFP / through-hole | 51 / 94 / 1 / 9 | 47 / 180 / 0 / 6 |
| Function test | No: no test procedure or jig | No |
| Firmware loading | No: firmware not written | No: U30 goes on blank |
| Select PCBWay's PCB order | Yes | Yes |
| Extra options: conformal coating, box build, depanel, press-fit, cable harness, flying probe | No | No. The trigger board is coated by Danny after fitting the seat and the HV harness (§4). |
| Package box | Neutral | Neutral |
| X-ray tests | blank | blank |

*Base board assembly remark* (placed 2026-12-02):

"Top side only. Through-hole J1-J6, J8, U6 and U15, and J9's shell legs: cut every lead to 2.5 mm or less below the board. J9 (USB-C, vertical): solder the shell legs as well as the contacts. U6 (Murata MGJ6 DC-DC): pin 1 to the square pad; the 8-pin pattern is the same turned 180 degrees, so check pin 1 and that the body sits inside its silkscreen outline. U15 (fibre receiver): seat it flat, as its silkscreen outline. J7: do not place. Substitutes: resistors and capacitors of the same value, package, tolerance, voltage and dielectric only; none for U8, U10, U13, U15, F1 or J9."

*Trigger board assembly remark* (525 characters; the 603-character version was too long):

"Both sides. Keep free of solder: 12.1 mm seat hole X1, 1.2 mm hole X3, and the 1.2 mm hole at the outer end of each T1-T5 HV pad (customer fits 20 kV diodes later). X4 is a bare copper ring on the bottom, not a part: no paste. C1-C5 must be C0G 630 V 1812. 1206 resistors marked 200 V in the BOM must be 1206, 200 V. U30 supplied blank (customer programs it). U32 has no pin 5. No conformal coating. Substitutes: R and C of same value, package, tolerance, voltage and dielectric only; none for ICs, MOSFETs, U32, L1 or T1-T5."

**PCB Specifications section**

| Field | Base board RevC | Trigger board RevD |
|---|---|---|
| Board type, designs in panel | Single pieces, 1 | Single pieces, 1 |
| Size | 125 × 80 mm | 100 × 100 mm (round, Ø100) |
| Quantity | 5 | 5 |
| Layers | 2 | 6. Choose this first: it resets other fields. |
| Material | FR-4 | FR-4 |
| FR4-TG | TG 150-160 (form default) | S1000H TG150 (the form's default for multilayer) |
| Thickness | 1.6 | 1.6. The specified stack comes to about 1.68 (§3). |
| Min track / spacing | 6/6 mil | 6/6 mil |
| Min hole size | 0.3 mm | 0.3 mm |
| Solder mask / silkscreen | **Blue / white (Danny 2026-12-02 22:42)** | Green / white on the form; Danny's choice, **Open** |
| UV printing, edge connector | None, No | None, No |
| Surface finish | HASL lead-free; the "HASL may become ENIG at no charge" box ticked | HASL lead-free. The box was not offered for 6 layers. |
| Via process | Tenting vias | Tenting vias |
| Finished copper | 1 oz | 2 oz outer; inner copper 1 oz |
| Remove product No. | Danny's choice: No (free) or Yes ($1.50). "Specify a location" needs a marker in the Gerbers, which they don't have. | Same |
| Customised services and advanced options | none | none |

Layer order box, trigger board, if the form shows one:

```
L1 (top): trigger_board_revD-F_Cu.gtl
L2: trigger_board_revD-In1_Cu.g2 (solid ground plane)
L3: trigger_board_revD-In2_Cu.g3
L4: trigger_board_revD-In3_Cu.g4
L5: trigger_board_revD-In4_Cu.g5
L6 (bottom): trigger_board_revD-B_Cu.gbl
```

*Base board PCB remark:* "The CHRONICLES artwork (word, birds and rabbit) on the bottom silkscreen is intended (0.16 mm lines)."

*Trigger board PCB remark* (549 characters):

"6 layers, order L1 F_Cu (.gtl), L2 In1_Cu (.g2, solid plane), L3 In2_Cu (.g3), L4 In3_Cu (.g4), L5 In4_Cu (.g5), L6 B_Cu (.gbl). 2 oz outer, 1 oz inner. Stack as trigger_board_revD_STACKUP.txt in the zip: every dielectric at least 0.25 mm after lamination (300 V nets over the plane), about 1.7 mm finished; please confirm the stack before production. Plated holes of 12.1 mm and 5.3 mm are intended. Bare copper ring X4 on the bottom at one bolt hole is intended: no mask there. CHRONICLES artwork on the top silkscreen is intended (0.16 mm lines)."

## 3. Checks

**Trigger board RevD** (details: `note_build1-top-plate-trigger-board-revD_2026-12-04.md` §4).

- **Copper:** RevC's copper; the Gerber copper layers are identical to RevC's.
- **DRC:** the same 225 non-copper items as RevC. 0 unconnected.
- **`hv_check_revD.py`:**
  - in plan, as RevC
  - through the board, the 300 V nets' worst is 0.28 mm, against 0.25 needed (IPC-2221 §6.3, Table 6-1 B1, 301–500 V)
- **Job file:** 6 layers, 1.68 mm.

**The stack (Supported).** PCBWay's standard 1.6 mm six-layer stack with 2 oz outer copper has 0.11–0.12 mm between L1 and L2 (pcbway.com/multi-layer-laminated-structure.html, read 2026-12-04). That is too thin for the 300 V copper over the ground plane, so RevD specifies its own stack and asks PCBWay to confirm it.

**Base board RevC:** unchanged since revision 2.

- Gerbers, drills and CPL were written on 2026-11-30 at 14:54, after J5 became a PH-8.
- DRC: no unconnected pads and no copper errors.
- Creepage: 3.8 mm across the isolation band.

**Against PCBWay's published capabilities** (https://www.pcbway.com/capabilities.html, retrieved 2026-11-30):

| Item | Board | PCBWay, normal process | Result |
|---|---|---|---|
| 6 layers at about 1.7 mm | trigger RevD | 6 layers from 0.9 mm | OK |
| Aspect ratio | trigger: 1.68 / 0.4 = 4.2 | ≤ 8 | OK (RevC at 3.2 mm was at the limit, 8) |
| Inner copper to hole | trigger: 0.25 mm (9.8 mil) | 6 layers: ≥ 8 mil | OK |
| Annular ring, 2 oz outer | trigger: vias 0.18 mm (7 mil) | via ≥ 7 mil | OK, at the limit |
| Track / space, 2 oz outer | trigger: 0.20 mm / 8 mil at least | ≥ 7/8 mil | OK |
| Track / space, 1 oz inner | trigger In2–In4: 0.20 / 0.15 mm | ≥ 4/5 mil | OK |
| Annular ring, 1 oz | base: vias 0.15 mm | 0.15 mm (6 mil) | OK, at the minimum |
| Holes over 6 mm | trigger: 12.1 mm plated seat hole | extra charge | Expect a small surcharge |
| Specified stack | trigger RevD | custom stack on request | **PCBWay to confirm, with any extra cost (Open)** |

## 4. Conformal coating: after final assembly, not at PCBWay (Recommended)

- The seat (X1) and the HV harness (DH1–DH5, RH1, W1) are soldered on after the board comes back.
- Coat after those are in, and before the printed backer goes on (RevD note §3).
- The 300 V nets are 1.0 mm apart, so the board must be coated before it is powered.

## 5. Still open before paying

1. **New shipping address.** The house at 4/62 Manning Road is sold (Danny 2026-11-30 16:25: "House is sold so will need to update shipping addy before paying but that addy is fine for now"). The new address goes to PCBWay before paying.
2. **Danny's go-ahead,** once the quotes show the parts cost. The form's estimates leave the parts out.
3. **The trigger board RevD inquiry,** still to be placed.
4. **The specified stack:** PCBWay's confirmation, and any cost for it.
5. **ZS1052 AC(H) availability:** PCBWay checks this after the inquiry. If PCBWay can't source them, order as Combo and Danny supplies T1–T5.
6. **The trigger board's colours:** Danny's choice.
7. **The cart's sales rep** reads Grace Yao, not Gloria Pan (sales02@pcbway.com), who asked to be the rep (2026-12-02 22:22 email). To be raised with Gloria when both inquiries are in.
8. **Not needed for the order, but needed before the module runs:**
   - the lead between the boards: JST PH-8 at both ends, 220 mm, 26 AWG
   - the CT and its clip
   - the fibre, its connector and its clip
   - the firmware
   - the printed backer, its sleeves, and M3 × 71 bolts

## 6. Quote log (AWST)

**2026-11-30**

- **18:50:** quote request emailed to service@pcbway.com, with the 2026-11-29 package. Reply from Gloria Pan at 19:48.

**2026-12-01**

- **08:32:** our answer to Gloria.
- **17:20:** Gloria's reply:
  - PCBWay quotes only from an inquiry placed in the cart under a PCBWay account.
  - 2 oz copper costs extra.
  - ZS1052 sourcing is checked after the inquiry.
  - A quotation BOM with long-lead notes comes before approval.

**2026-12-02**

- **22:22:** Danny's account (dannyksmith@gmail.com) given to Gloria.
- **22:46–23:00:** the base board inquiry was placed in the cart.
  - PCB W746001AS3Y10: 5 boards, 3–4 days, $36.55.
  - Assembly T-3Y11W746001A: 2 boards, $88.00; components $0.00 until review.
  - The form's estimate was US$122.06. Shipping of $28.95 was cancelled by an order discount, and the shipping country read United States. Duties and GST are not included. Status: Under Review.

**2026-12-03**

- **17:41:** the first trigger board entry was found lost; re-entered.
- **18:59–19:16:** PCB price checks (RevD note §1):
  - 6 layers, 3.2 mm, 2 oz: $581.07
  - 6 layers, 3.2 mm, 1 oz: $579.36
  - 6 layers, 1.6 mm, 2 oz: $174.23
  - 4 layers, 1.6 mm, 2 oz: $153.36

  Assembly labour on that form was $29 for 2 boards (a promotion, from $405.97). DHL to Australia was $34.15, less a $30 discount.
- **19:10:** Danny paused the trigger board.

**2026-12-04**

- **12:31:** RevD adopted.

## 7. Credits

- KiCad 7 (kicad-cli, pcbnew; GPL-3.0, used as tools) and its libraries (CC-BY-SA 4.0 with the KiCad library exception)
- openpyxl (MIT)
- LibreOffice (MPL-2.0, used to recalculate the BOM totals)
- rsvg-convert (librsvg, LGPL-2.1)
- shapely (BSD-3-Clause, used in the checks)
- CadQuery (Apache-2.0, the backer)
