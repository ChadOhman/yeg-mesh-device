# Per-Unit Cost: Target < $100 CAD per Deployed Node

**Requirement R9:** the **device** for a solar outdoor node costs **under $100 CAD** in parts at a build of 25: the board, Tier 1 + 2 sensors (the on-board sensor and the outdoor pod with its radiation shield), the battery pack, the solar panel and the antenna. **Installation hardware is not counted** (decided 11 Dec 2026): the sealed box, vent, glands, mounting and the pod cable are chosen per site, and are listed separately below.

This is separate from **development spend** (tools, eval boards, prototypes, test sensors) in [phase0-parts.md](phase0-parts.md). That is paid once, not per node.

The **board electronics are priced from JLCPCB** (11 Dec 2026): the rev A assembly BOM ([fab/yeg-node-revA-bom.csv](../hardware/revA/fab/yeg-node-revA-bom.csv)) at JLCPCB's 25-board price tier, plus JLCPCB's published assembly fees. USD is converted at the Bank of Canada rate of 10 Dec 2026, **1.4378 CAD/USD**. **Everything else was priced from retail listings on 11 Dec 2026** (Digi-Key.ca, AliExpress, IMR Batteries and Canadian retailers; sources in each row). Prices are per unit at about 25, without shipping, duties or GST on imported items, so the real landed cost is higher. AliExpress prices come from search pages and change often. Confirm with real orders at the end of Phase 0.

---

## 1. Solar outdoor node (rev A, qty 25)

| Item | Choice | ~CAD | Notes / cost lever |
|---|---|---|---|
| PCB | 4-layer, 112.8 × 86.2 mm (69 × 58.3 mm circuit area plus the battery column added 11 Dec 2026; a full rectangle since 12 Dec 2026, when the L was squared off), JLC04161H-7628 with impedance control, 1.6 mm, **black solder mask, ENIG** (1 µ"), tented vias | 4.90 | **Quoted 12 Dec 2026** on JLCPCB's online calculator, for the full rectangle with the JLC04161H-7628 impedance stackup: US$85.20 for 25 (US$25 engineering fee + US$30 board + US$22.20 ENIG + US$8.00 black mask) = US$3.41 a board. **Black mask and ENIG since 12 Dec 2026,** so the two bare-copper wordmarks come out gold ([schematic-revA.md](schematic-revA.md)); ENIG is also lead-free. Green mask with leaded HASL is US$55.00 (3.16 a board; quoted 11 Dec 2026 for the L-shape and again 12 Dec 2026 for the rectangle, the same price), so the look costs 1.74 a board. Lead-free HASL on green was US$61.20 (3.52). The impedance stackup adds nothing. These quotes use JLCPCB's standard 0.3 mm minimum hole, which the board meets since 12 Dec 2026; before that it had twelve 0.2 mm holes, which on a 5-board prototype quote added US$17.89 for the hole size and a US$17.26 4-wire Kelvin test. At 50 boards: US$120.90 (US$25 + US$60 board + US$27.90 ENIG + US$8.00 black) = 3.48 a board; green with leaded HASL is US$85.00 (2.44). The old 69 × 58.3 mm board was US$37.50 for 25, so the battery column costs about 0.95 a board. |
| Assembly | JLCPCB **Economic PCBA**, 25 boards: about US$213 a run = US$8.51 a board | 12.23 | Per run: feeder fees for 30 Extended parts US$92 (Basic and "Promotional Extended" parts have no fee), X-ray of 4 leadless parts US$49 (100 pieces, in the 51–200 tier at US$0.49 each), 399 SMT joints a board US$16, through-hole J1/J2/J5/J6/J7/J8/J10–J12 and the two cell holders by hand about US$44 (J2, J7 and J8 added 12 Dec 2026, 16 joints a board, and the chemistry headers J10–J12 the same day, 6 joints, estimated at the same rate per joint), setup and stencil US$10. |
| MCU module | **Raytac MDBT50Q-P1MV2** (C5119772) | 11.15 | US$7.75 at 25. Changed from the chip-antenna MDBT50Q-1MV2 (US$18.55) in Dec 2026. Same footprint, pinout and FCC/IC grant (FCC ID SH6MDBT50Q); a PCB-trace antenna, which only affects Bluetooth range. **Pre-order at JLCPCB** (none in stock, about 9 days to source). |
| LoRa module | **G-NiceRF LORA1262-915TCXO** (C5356643), SX1262 with TCXO, −40 to +85 °C | 10.55 | US$7.34 at 10+, 2,783 in stock (11 Dec 2026). Replaced the Ebyte E22-900M22S, which JLCPCB and LCSC don't stock: its earlier price (US$5.98, "C411293") came from a part number that doesn't exist. A chip-down SX1262 in rev B saves ~5 |
| Charger + power monitor | **CN3722** + DMP4065S, SRN6045TA 33 µH, 3× SS34, shunts + **INA3221**, AO3401A LTO current switch | 4.99 | US$3.47. The INA3221 is half of it. The AO3401A (C15127, US$0.08, no setup fee) switches the LTO charge current since 12 Dec 2026. |
| 3V3 buck | **TPS62842DGR** (C2873354) + 2.2 µH | 0.80 | US$0.55. Changed from the TPS62840DLC (US$3.79, 27 in stock) in Dec 2026: same 60 nA family, leaded HVSSOP-8, 3,608 in stock. |
| Low-voltage cutout + power path + load switches | TPS3808G01 (WSON-6) + 2× LM66100 + 3× TPS22917 | 2.80 | US$1.95. The TPS3808 moved to its WSON package (C477447) in Dec 2026: the SOT-23 one had none in stock. |
| Real-time clock | **Removed** 11 Dec 2026 (RV-3028-C7 and its backup divider) | 0.00 | Saved US$2.31. The mesh sets the time after a cutout. |
| On-board sensors | AHT20 (the LIS2DH12 accelerometer was **removed** 11 Dec 2026) | 0.97 | US$0.68; the LIS2DH12 saved US$0.73. |
| Connectors & buttons on the BOM | J1 terminal block, J2 pack connector, J3 USB-C, J5 SMA, J6 pod header, J7 weather header, J8 ESP32 header, J10–J12 chemistry headers, 2× PTS810 buttons | 4.95 | US$3.44 (was US$4.41). **J3 (USB-C) is the HCTL HC-TYPE-C-16P-01A (C2894897, US$0.11) since 12 Dec 2026,** in place of the GCT USB4105-GF-A, which JLCPCB had only as a pre-order at about US$1.28. The old J3 price was not recorded; the row's other parts at JLCPCB's prices of 12 Dec 2026 for 25 boards (J1 US$0.40, J5 US$0.31, two PTS810 at US$0.30, plus the J2, J6, J7, J8 and J10–J12 prices below) come to US$3.34, which puts it at about US$1.07. The swap saves 1.39 CAD a board. **J10–J12 (hanxia HX PZ2.54-1x2P ZZ, C32713268, US$0.016 each) since 12 Dec 2026** set the board for Li-ion (no shunts) or LTO (a shunt on each); see [schematic-revA.md](schematic-revA.md). Shunts for LTO nodes are bought loose (C100114, about a cent). **J2 (Micro-Fit pack connector, C503478, US$0.40, Extended) is fitted by JLCPCB again since 12 Dec 2026,** so any node can take an external pack without hand soldering; it was left off on 11 Dec 2026. Cells and a pack must never be used together. **J6 is a Kangnex WJ15EDGRC-3.81-04P (C7245, US$0.08, −40 to +105 °C) since 11 Dec 2026**, assembled by JLCPCB; it replaced the hand-fitted Phoenix MC 1,5/4-G-3,81 and its plug (7.00), which it is pin-compatible with. **J7 (weather add-on, Phoenix MC 8-pin, C480545, US$1.46) and J8 (ESP32, hanxia HX PZ2.54-1x5P ZZ pin header, C32713271, US$0.04, −40 to +105 °C) are fitted by JLCPCB on every board since 12 Dec 2026**; on 11 Dec 2026 J7 had been left for the weather kit and J8 was bare pads. |
| ESD, fuses | 4× SRV05-4 (USB, pod and add-on cables), TVS2700, two PTC fuses | 1.45 | US$1.01. The SRV05-4 (C7420376, US$0.075, no setup fee) replaced the USBLC6-2SC6 on USB, then the three TPD4E05U06 on the field cables (11 Dec 2026), which also took three leadless parts out of the X-ray count. |
| Other passives | 51 resistors and capacitors | 0.67 | US$0.47: under a cent each |
| Battery holders | 2× HanElectricity BH-18650-3 (C49118397), −40 to +80 °C, through-hole, BT1 and BT2 | 0.81 | US$0.28 each at 50. Added 11 Dec 2026 in place of the welded pack. |
| Pod screw plug (loose, not assembled) | Kangnex WJ15EDGK-3.81-04P (C7244), −40 to +105 °C, mates with J6 | 0.45 | US$0.31, bought with the JLCPCB order. The battery lead is in the battery row. |
| Shipping and import (JLCPCB order) | Courier, GST and brokerage, spread over 25 boards | 2.50 | **Estimate** |
| **Electronics subtotal** | | **≈ 59** (59.25) | The assembly BOM alone is US$27.22 = 39.14 CAD a board. |
| Outdoor T/RH/pressure pod | **BME280** breakout (GY-BME280) | 5.22 | AliExpress. Read by stock MeshCore and Meshtastic. The cable from J6 to the pod is installation hardware (below). |
| Radiation shield | **3D-printed** stacked-plate shield (ASA or PETG) on threaded rod | 6.00 | **Estimate:** about 150–200 g of filament at about 30/kg plus rod and nuts. Printed in-house. |
| Battery | **1S2P Li-ion 18650** (2 cells, decided 11 Dec 2026): 2× LG MJ1 3.5 Ah, loose in the board's holders (no welded pack since 11 Dec 2026) | 12.92 | Cells 6.47 each (IMR Batteries, US$4.50 at 24+; shipping, duties and the dangerous-goods surcharge extra), no nickel strip (0.86) or Micro-Fit lead (1.22) any more. MJ1 datasheet: discharge −20 to +60 °C, charge 0 to +45 °C; the plan relies on the low 0.03 C charge rate and enclosure warmth (see [schematic-revA.md](schematic-revA.md)). LTO variants below. |
| Solar panel | **5 W** (decided), **12 V-class** (Vmp ~17–18 V, Voc ≤ 21.6 V), monocrystalline | 27.00 | AliExpress 18 V 5 W mono panels C$22–31 (specs often missing; check Voc); a framed ACOPower HY005-12M (Vmp 18 V, Voc 21.4 V) is about 33. The CN3722 needs 7.5 V or more, so 6 V panels won't work |
| Antenna | 915 MHz antenna with an **SMA** plug, on the board's J5 | 5.00 | **Estimate, not yet chosen.** Replaces the DIY N-type ground plane and the N-to-SMA pigtail (9.00 together). |
| **Total (device)** | | **≈ 115** (115.39) | **About $15 over the R9 limit.** Repriced 11 Dec 2026; J2 fitted again 12 Dec 2026 (0.95 more), then J7 and J8 (3.41 more), then the chemistry headers J10–J12, their resistors and the AO3401A current switch (1.19 more, almost all feeder fees and hand soldering), then black mask with ENIG (1.74 more), then an in-stock USB-C connector for J3 (1.39 less), from JLCPCB and retail listings; shipping, duties and GST on the imported items are not included. See [§4](#4-getting-back-under-100). |

**Installation hardware, not counted in R9** (per site; prices from 11 Dec 2026, for planning):

| Item | Choice | ~CAD | Notes |
|---|---|---|---|
| Enclosure | Any sealed IP65/67 box ~158–160×90×60 | 13.50 | Flame-retardant ABS IP65 box on AliExpress. Plain ABS boxes are 3–6 but get brittle at −40 °C. A Hammond 1555J2GY polycarbonate box (IP68) is 32.45 at Digi-Key.ca. A printed box is also possible. |
| Vent, glands, desiccant | ePTFE vent + 2 cold-rated glands + silica gel | 6.50 | Amphenol LTW VENT-PS1NGY-O8002 4.49, 2× Jacob PG7 glands (−40 °C) 1.79, both Digi-Key.ca; desiccant about 0.20 (not confirmed) |
| Mounting & misc | 2 stainless hose clamps, silicone wire, conformal coating share | 5.50 | Clamps about 2.40 each in 10-packs (Zoro US); Grainger.ca about 5 each |
| Pod cable | About 2 m of 4-core cable from J6, out through a gland, to the pod | ~3–11 | 11.29 for shielded Encore C0762A at Digi-Key.ca's cut price. Outdoor or direct-burial Cat5e with a −40 °C jacket, using one twisted pair per data line with a ground, is likely cheaper (not priced). Avoid indoor PVC alarm cable: its jacket stiffens and cracks in the cold. |

### Solar variants: same board, different pack (decided; Li-ion default added Dec 2026)
| Variant | Pack | Energy | Cold-derated autonomy* | Pack cost | Unit total | Use at |
|---|---|---|---|---|---|---|
| **Li-ion (default)** | 1S2P Li-ion 18650 (LG MJ1), about 7 Ah | ~25 Wh nominal; plan on roughly half usable at −30 °C | **~2 weeks** (estimate; cold capacity to be measured) | 12.92 | **≈ $115** | Most sites. Charged at 200 mA (about 0.03 C), the low rate YYC Mesh found safe through two winters near −40 °C ([schematic-revA.md](schematic-revA.md#charger-cn3722-set-by-resistors-not-bq25798)) |
| **LTO variant, 2 cells** | 2S1P LTO 18650 | ~6 Wh | **~5–6 days** without sun | ~43 + balancer | **≈ $143** + balancer | Sites where the pack must charge well below 0 °C. LTO cells are about 20 each (BatterySpace, US$14.14 at 20+); no 2S LTO balancer with a confirmed price was found. That page lists charging at 0–40 °C for its cell: confirm the cold-charge rating before buying |
| **LTO variant, 4 cells** | 2S2P LTO 18650 | ~12 Wh | **~11–12 days** | ~84 + balancer | **≈ $184** + balancer | Hard-to-reach or critical backbone sites, and any site whose telemetry shows winter outages |

Rules that keep the two interchangeable:
- **One PCB, one enclosure, one firmware build.** The enclosure (~160×90×60 mm) holds the board with its cells (112.8 × 86.2 mm since Dec 2026: check the box's inside width) or the board and a 2×2 LTO block on J2, so a node can be **converted in the field**.
- **Li-ion cells go in the on-board holders BT1 and BT2** (since 11 Dec 2026). An external pack plugs into the keyed 3-pin Micro-Fit connector J2 (pack +, GND, NTC), which JLCPCB fits on every board (since 12 Dec 2026); the holders and J2 are in parallel, so **never fit cells and a pack together**. An LTO pack carries its own 2S balancer (in 2S2P, each parallel pair acts as one cell); a 1S Li-ion pack needs none. Switching chemistry means fitting or removing three shunts on J10–J12 (since 12 Dec 2026; before that it meant changing R3, R4 and R17), so it can be done in the field: no shunts for Li-ion cells, a shunt on each header for an LTO pack ([schematic-revA.md](schematic-revA.md)). **Never leave a shunt on J10 with Li-ion cells fitted:** they would charge to 5.33 V.
- Pack size is a **config setting** (capacity in mAh), so the state-of-charge estimate and alerts are right for each variant.

\*At ~0.75 Wh/day (≈ 6 mA average). Every mA saved adds about 15% autonomy. The RX duty-cycle stretch goal (§6 of the plan) could push 2S1P toward 8–10 days at no extra cost.

5–6 days rides out most Edmonton cold-cloudy spells. A long January inversion can last longer. The hardware low-voltage cutout means the node **switches off cleanly and comes back by itself** when the sun returns, rather than dying for good. Telemetry shows which sites need the bigger pack.

## 2. Other node types (same PCB, populated differently)

| Node | What's different | ~CAD |
|---|---|---|
| **Solar outdoor, Li-ion default** (above) | 1S2P Li-ion | **≈ 115** (device) |
| **Solar outdoor, LTO variants** | 2S1P / 2S2P LTO | **≈ 143 / 184** + balancer |
| **Powered outdoor** (mains/PoE site) | No panel. Li-ion backup pack. Charged from **12 V DC** (PoE splitter or adapter, JP1 closed). USB from the Pi powers it but doesn't charge. | ≈ 88 (the device minus the panel; plus a 12 V adapter or PoE splitter if the site has none) |
| **Indoor companion / HA gateway** | No enclosure, battery, panel, external sensors or outdoor antenna. A whip antenna and a 3D-printed case. | ≈ 61 (the board is ≈ 59; leaving the charger and power monitor unfitted saves about 9, but a second BOM means a second assembly run and its fees) |
| Observer Pi (per powered site, not per node) | Pi 4/5 4 GB + PoE HAT + SD | ≈ 120–150, shared site infrastructure |

## 3. Not included: Tier 3/4 site add-on kits

These are **optional per-site kits**, not part of the device. They plug into the weather-meter port and the 1-wire pad.
| Kit | ~CAD |
|---|---|
| Weather meter kit (wind speed and direction, rain), plus the J7 screw plug (the J7 header is on every board since 12 Dec 2026) | 115–145 |
| Ultrasonic snow-depth sensor | 150–200 |
| DS18B20 ground-temperature probe | 5 |
| N-type gas-discharge antenna arrester (exposed sites only, [antenna-protection.md](antenna-protection.md)) | 30–40 |
| Quarter-wave stub antenna arrester, PolyPhaser QWP-NFNFB (hard-to-reach backbone towers, instead of the gas-discharge one) | about 172 |
| PMSA003I air quality (powered sites only) | 60 |

## 4. Getting back under $100

R9 is set at a build of 25. With every part priced (11 Dec 2026) and the box left out, the device is about **$115**, so about **$15** has to go. Done in Dec 2026: the MDBT50Q-P1MV2 module (saved 15.55), the TPS62842 buck (4.70), the WSON TPS3808 (1.00), nine parts moved to no-fee JLCPCB parts with J7 made a weather-kit part (5.50), the RTC and accelerometer removed (about 3.70 after the X-ray fee change), and the generic Kangnex pod header and plug in place of the Phoenix pair (about 6, after JLCPCB's fees for fitting it). On-board 18650 holders replaced the welded pack and its lead (about 0.70 more, almost all from the bigger PCB), and the three field-cable TPD4E05U06 became SRV05-4s (2.34, mostly X-ray). The PCB was quoted at 3.16 instead of the 4.19 estimate. **Added back 11 Dec 2026:** the radio became the G-NiceRF LORA1262 (1.95 more than the E22's earlier, wrong price), because JLCPCB cannot supply the E22; and J2, J7 and J8 are fitted on every board (0.95 + 3.41, 12 Dec 2026), and the chemistry headers J10–J12 let one board serve Li-ion and LTO (1.19, 12 Dec 2026); and the board moved to black mask with ENIG so its wordmarks come out gold (1.74, 12 Dec 2026). Taken off again: J3 became an in-stock HCTL USB-C connector (1.39, 12 Dec 2026). **Decided 11 Dec 2026, so no longer levers:** keep the 5 W panel and the 2-cell Li-ion pack; print the radiation shield; the box and the pod cable are installation hardware.

| Lever | Saves (CAD) | Trade-off |
|---|---|---|
| Buy the 5 W panels from a factory (framed, 3.2 mm tempered glass, TPT backsheet) | ~9 at 50, ~3 at 25 | **Estimate, not quoted** (11 Dec 2026): about US$6.50–8.20 ex-works plus air freight lands at about 16–19 a panel at 50 and 22–26 at 25, where most factories' 50-piece minimum and freight eat the saving. Needs a delivered-to-Edmonton quote. Avoid epoxy-laminate panels |
| Build 50 instead of 25: the per-run fees spread twice as far, and parts and PCB hit better tiers | ~3 from fees (feeder and setup fees spread over 50; X-ray is per piece, so it no longer drops) and 1.42 on the PCB (quoted), plus unmeasured part price breaks | R9 is defined at 25: needs more money up front and enough sites |
| Order green mask with leaded HASL instead of black with ENIG | 1.74 | Quoted. The wordmarks come out tinned silver instead of gold, and the board loses its look; nothing electrical changes |
| Leave off the INA3221 power monitor | ~3.1 (2.4 for the part, 0.70 for its X-ray) | No panel or load current over the mesh, only battery voltage |
| A flexible 5 W 18 V panel instead of a framed one | ~12 | About 15 on AliExpress, but flexible panels age faster outdoors and need a backing plate. Not checked |
| More Extended parts to Basic: 30 are left, US$3.07 a run each (about 0.18 CAD a board). Remaining candidates need a footprint change: the PTS810 buttons, the 0402 NTC. R21 (52.3k) is fixed by the buck's VSET table; Q1 needs 40 V for a cold panel's open-circuit voltage | ~0.5 | Re-layout |
| Rev B chip-down SX1262 instead of the E22 | 3–4 | RF layout work and certification. The cheaper Ra-01SH module (US$3.94) has no TCXO, which the −40 °C design needs |
| Rev B chip-down nRF52840 | ~2–3 | Not worth it now: the bare chip is US$5–6 against US$7.75 for the certified module |

**X-ray is charged per piece in tiers** (201–500 pieces at US$0.33 each, 51–200 at US$0.49). Removing the RTC and accelerometer dropped the leadless count from 9 to 7 parts a board, and swapping the three TPD4E05U06 for leaded SRV05-4s dropped it to 4 (the two modules, the AHT20 and the INA3221: 100 pieces, US$49 a run). Each leadless part left costs about 0.70 CAD a board. A build of 50 (200 pieces) stays in the same tier.

**Where that leaves it:** at a build of 25, factory panels (about 3) and leaving off the INA3221 (3.1) get to roughly **$109**, and a smaller printed shield (about 2) to about **$107**. Going back to green mask with leaded HASL takes another 1.74 off. Leaving J2, J7 and J8 off again saves about 4.4, and the chemistry headers about 1.2 (back to a build-time resistor swap). A build of 50 with factory panels (about 3 + 1.4 + 9, plus the fees for J2, J7, J8 and J10–J12 spread twice as far) gets to roughly **$102** with every feature kept. A flexible panel (about 12, at the cost of panel life) also gets under $100 at 25. Shipping and import costs are still not included.

## 5. Rev A prototype order (quoted 12 Dec 2026, not yet ordered)

A first build of 5 boards, all 5 assembled by JLCPCB. This is development spend (see [phase0-parts.md](phase0-parts.md)), not the per-unit price above: a run of 5 pays the same per-order fees as a run of 25.

| Step | JLCPCB quote (USD) |
|---|---|
| As designed: black mask, leaded HASL, every BOM part fitted | 322.45 |
| J2, J7, J8 and J10–J12 left off | 264.06 + 39.75 for the U7 pre-order |
| **Green mask** | **204.51 + 15.00 for the U7 pre-order = 219.51** |

**US$219.51 ≈ 316 CAD, about 63 CAD a board.** PCB options: 4 layers, 112.8 × 86.2 mm, 1.6 mm, stack-up JLC04161H-7628, leaded HASL, standard 0.3 mm minimum via hole, production file and part placement confirmed before production, edge rails removed by JLCPCB. Standard PCBA (Economic was not offered for this order). J3 is the HCTL C2894897. The INA3221 (U4) stays: it is the only source of panel, battery and load current on a remote node. Prices are the quote page's totals as reported on 12 Dec 2026; the step from the second to the third line was more than the US$8 the black mask cost, and the U7 pre-order line fell from 39.75 to 15.00 with no change to the assembled quantity, and neither drop has been broken down here. Check both on the final quote.

The left-off parts can be hand-soldered later from LCSC: J2 (C503478) for an LTO pack, J7 (C480545) and J8 (C32713271) for add-ons, and J10–J12 (C32713268) for LTO only. Without J10–J12 the board is set for Li-ion cells.

### Other notes
- **Skip assembly of DNP options:** keep the ESP32/QSPI/aux-rail footprints unpopulated (already assumed).
