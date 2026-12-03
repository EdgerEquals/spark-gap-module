# Decisions and position changes to file in the spec decision log / positions record (Spark Gap build 1)

| When (AWST) | Danny's words | Decision recorded |
|---|---|---|
| 2026-11-30 11:52 | "6 layers (Recommended)" (answer to: "Trigger board RevC (the Ø100 top plate): the gap-sensing parts don't route on 4 layers. On 6 layers it's nearly done. Same 3.2 mm thickness and 2 oz outer copper; two extra inner layers, so PCBWay's price goes up for this board. Go to 6 layers?") | Trigger board RevC becomes 6 layers: F, In1 (solid ISO_GND plane), In2, In3, In4, B; 3.2 mm; 2 oz outer, 1 oz inner. |

Positions record (Claude):
- 2026-11-30 ~11:45 AWST. Before: trigger board RevC would route on 4 layers like RevB ("It's routing now", 2026-11-29). Now: it does not fit on 4 layers. What moved me: about ten routing runs on 4 layers (incremental and full re-route) never got below 4 open nets, most stalled at 15-30 clashes; on 6 layers the same placement reaches 4-7 clashes.
- 2026-11-30. The router had not been enforcing PCBWay's 8 mil outer-layer space for 2 oz copper (it routed at 0.15 mm everywhere; RevB was cleaned up after routing). maze_route.py now has MAZE_OUTER_MIN; the DRC with trigger_board_revC.kicad_dru is the check.
| 2026-11-30 12:05 | "Y" (answering "Shall I file everything done so far to Drive now, with the trigger board marked 'routing in progress'?") | Filed: spec file revision 15 and the RevC notes and packages. |
| 2026-11-30 12:26 | "Repo", then "Make it public for now" (answering how to back up the source: split zips or a new GitHub repo) | A public GitHub repo for the Spark Gap. Not created yet: this session cannot create repositories (GitHub refused: "Resource not accessible by integration"; the session may make private repos only). |
| 2026-11-30 12:27 | "And split it and put in google drive" | Source snapshot filed in three parts: `SparkGap_build1_source_2026-11-30_part1of3.zip` to `part3of3.zip`. Spec §9's row still names the single `SparkGap_build1_source_2026-11-30.zip`: correct it at the next spec revision. |
| 2026-11-30 12:58 | "It's done. Grok did it" | Danny (through Grok) created the public repo `EdgerEquals/spark-gap-module`. Claude pushed the project to it: commit 79621c2 on `main`, 409 files. Not in the repo: tools/ (the Freerouting jar), Danny's uploads, and the package zips. No licence was chosen, so all rights are reserved. |

**Folded into spec file revision 16 (2026-11-30, 14:50), with the 13:18 "Y".**
- 2026-11-30 14:44 / 14:48 (J5 PH-8): filed directly in spec file revision 17.
- 2026-11-30 15:07 / 15:27 (lead length, quantities): filed directly in spec file revision 18.

## To fold into the next spec revision (after file revision 18)
- 2026-11-30 16:18 "Y" (answering "Shall I draft it in your Gmail for you to read before anything is sent?"): quote request drafted to service@pcbway.com with `SparkGap_build1_PCBWay-order_2026-11-29.zip` (1,022,137 bytes) attached; 5 PCBs of each, 2 assembled of each, the price for 1 assembled asked for comparison.
- 2026-11-30 16:25 "House is sold so will need to update shipping addy before paying but that addy is fine for now": the quote goes to Manning Road; the new address goes to PCBWay before paying (order note §5, Open).
- 2026-11-30 18:49 "Y" (answering "Shall I send the quote request to PCBWay now?"): sent 18:50 AWST from Danny's Gmail (message 1a22c13c96f3bc13). Not an order; nothing paid.
- 2026-11-30 19:48 AWST: PCBWay replied (Gloria Pan, sales02@pcbway.com), 58 minutes after the request: "Can we ignore the md file in folder, just follow the Gerber, BOM and pick&place file?" No quote yet.
- 2026-12-01 08:22 "Ty. Send" (answering "Shall I send that as a reply in her thread?"): replied yes, ignore the .md file; follow the Gerbers, BOMs and pick-and-place files with the specs and remarks in the email body and the BOMs' instructions column; the three questions stand (message 1a22f042a2c6ee12).
- 2026-12-01 17:20 AWST: PCBWay replied (Gloria Pan), 8 h 48 min after our 08:32 answer: they follow the email and the three design files per board; ZS1052 checked with their supplier once the inquiry is placed, else marked for us to supply; "2OZ copper thickness would cause extra cost"; a quotation BOM with long-lead notes comes before inquiry approval. For a quote, the inquiry must be placed in the cart on PCBWay's site under a PCBWay account (her link www.pcbway.com/4D makes her the sales rep). No price yet.
- 2026-12-02 22:22 "Send": told Gloria the existing PCBWay account is dannyksmith@gmail.com and asked her to be the sales rep on it; Danny places the inquiry in the cart (message 1a23722c5ce796bc).
- 2026-12-02 22:42 "I picked blue board white silkscreen" (base board, in the PCBWay cart inquiry; answering "Tell me which colours you choose"): base board solder mask blue, silkscreen white. Supersedes green / white in order note file revision 2 for the base board. Trigger board colour: Open.
- 2026-12-02 22:46–23:00 AWST: Danny placed the base board inquiry in the PCBWay cart himself (iPhone, account dannyksmith@gmail.com); Claude guided field by field. PCB W746001AS3Y10: 2 layers, 125 × 80 mm, 1.6 mm, FR-4 TG150-160, 6/6 mil, 0.3 mm hole, blue / white, HASL lead-free (ENIG-swap tick), tented vias, 1 oz, qty 5, 3–4 days, $36.55. Assembly T-3Y11W746001A: Turnkey, top side, qty 2, no function test, no firmware loading, no conformal coating (Danny asked 22:50; Claude answered No), assembly $88.00, components $0.00 until review. Form estimate US$122.06 (shipping $28.95 cancelled by an order discount; member 2% −$2.49; duties and GST excluded; shipping country was set to United States and was to be changed to Australia). Files: 1a Gerbers, 1b BOM, 1c centroid, 1d assembly top PDF (126,737 bytes). Status: Under Review. Cart shows the service rep as Grace Yao, not Gloria Pan. Nothing paid.
- 2026-12-02 23:00 → 2026-12-03 17:41: the first trigger board cart entry was lost overnight (Danny 17:41 "I lost that second quote last night"); re-entered from the top 17:41–19:00.
- 2026-12-03 18:59–19:16 AWST, trigger board PCB price checks on PCBWay's form (5 bare boards, 100 × 100 mm, FR-4, 6/6 mil, 0.3 mm hole, HASL lead-free, tented; Danny read them off; 19:08 "That was only for you for a price reference"):

  | Layers | Thickness | Outer copper | PCB price (5) | Build |
  |---|---|---|---|---|
  | 6 | 3.2 mm | 2 oz | $581.07 | 11–12 days |
  | 6 | 3.2 mm | 1 oz | $579.36 | 10–11 days |
  | 6 | 1.6 mm | 2 oz | $174.23 | not read |
  | 4 | 1.6 mm | 2 oz | $153.36 | 4–5 days |

  Assembly labour $29 for 2 (promotion, from $405.97); DHL to Australia $34.15 less a $30 order discount; parts, duties and GST not included. Thickness is about $407 of the 3.2 mm price; 2 oz copper about $2; 6 layers against 4 about $21. Not saved to the cart.
- 2026-12-03 19:10 "So let's pause for a moment. Do we need 6 layers? And 3.2mm? We can redesign, that's cheap and this is being built for production. What options do we have ?" → Claude listed four options: (1) keep 6L 3.2 mm; (2) split: circuit on a 1.6 mm board, a separate plain lid takes the clamp, gasket and seat; (3) option 2 plus move the gap sensing to the base board and go 4 layers; (4) one board at 2.0 or 2.4 mm.
- 2026-12-03 19:13 "I'm thinking no 2 and 3. I think it was a mistake to put the sensing at the top no?" → Claude answered No: the divider, arc comparator and touch-off measure across the gap and must float at the seat; the trigger board already does, with its isolation paid for by the trigger coils. The mistake was making the sensing board also the 3.2 mm lid. Claude agrees with option 2 and disagrees with option 3 (Recommended: sensing stays at the top). Open: Danny's decision.
- 2026-12-03 19:17 "Y" (answering "Shall I go ahead with that: a 6-layer 1.6 mm trigger board plus a separate lid?"): **Adopted.** Trigger board RevD: 6 layers at 1.6 mm, gap sensing stays on it. A separate plain lid takes the clamp bolts, the gasket and the seat. The base board does not change; its cart inquiry stays. The trigger board inquiry is not saved until the redesign is done.
