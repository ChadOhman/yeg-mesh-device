# Per-Unit Cost: Target < $100 CAD per Deployed Node

**Requirement R9:** a complete, deployable **Standard solar outdoor node** costs **under $100 CAD** in parts at a build of 25. That covers the board, Tier 1 + 2 sensors, battery, panel, enclosure, antenna and mounting.

This is separate from **development spend** (tools, eval boards, prototypes, test sensors) in [phase0-parts.md](phase0-parts.md). That is paid once, not per node.

The **board electronics are priced from JLCPCB** (11 Dec 2026): the rev A assembly BOM ([fab/yeg-node-revA-bom.csv](../hardware/revA/fab/yeg-node-revA-bom.csv)) at JLCPCB's 25-board price tier, plus JLCPCB's published assembly fees. USD is converted at the Bank of Canada rate of 10 Dec 2026, **1.4378 CAD/USD**. Everything else is still a **rough CAD estimate** (AliExpress for cells, panels and enclosures). Confirm with a real quote at the end of Phase 0.

---

## 1. Solar outdoor node (rev A, qty 25)

| Item | Choice | ~CAD | Notes / cost lever |
|---|---|---|---|
| PCB | 4-layer, 69 × 58.3 mm, JLC04161H-7628 with impedance control | 1.75 | **Estimate, not yet quoted** (about US$1.20 a board at 25) |
| Assembly | JLCPCB **Economic PCBA**, 25 boards: US$226 a run = US$9.03 a board | 13.00 | Per run: 37 Extended-part feeder fees US$114, X-ray of the 9 leadless parts US$74, 418 SMT joints a board US$17, through-hole J1/J2/J5/J7 by hand US$15, setup and stencil US$10. Standard PCBA is about US$248. |
| MCU module | **Raytac MDBT50Q-1MV2** (C5118826) | 26.70 | US$18.55 at 25. **JLCPCB had none in stock**: the price may change when they source it. This is double the old estimate of 12 and the biggest single cost. See [§4](#4-getting-back-under-100). |
| LoRa module | **E22-900M22S** (C411293) | 8.60 | US$5.98. A chip-down SX1262 in rev B saves ~3–4 |
| Charger + power monitor | **CN3722** + DMP4065S, SRN6045TA 33 µH, 3× SS34, shunts + **INA3221** | 4.90 | US$3.39. The INA3221 is half of it. |
| 3V3 buck | TPS62840 + 2.2 µH | 5.50 | US$3.83; the TPS62840 alone is US$3.79. **Only 27 in stock** (25 needed). |
| Low-voltage cutout + power path + load switches | TPS3808 + 2× LM66100 + 3× TPS22917 | 3.80 | US$2.63. **TPS3808 (C19653): none in stock at JLCPCB.** |
| Real-time clock | **RV-3028-C7** (C3019759) | 3.30 | US$2.31 |
| On-board sensors | AHT20 + LIS2DH12 | 2.05 | US$1.41 |
| Connectors & buttons on the BOM | J1 terminal block, J2 Micro-Fit, J3 USB-C, J5 SMA, J7 Phoenix MC 8-pin, 2× PTS810 buttons | 6.10 | US$4.24. The Phoenix J7 alone is US$1.46. |
| ESD, fuses | USBLC6-2SC6, 3× TPD4E05U06, TVS2700, two PTC fuses | 1.65 | US$1.13 |
| Other passives | 47 resistors and capacitors | 0.65 | US$0.45: under a cent each |
| Hand-fitted connectors (not on the JLCPCB BOM) | J6 Phoenix MC 1,5/4-G (not on LCSC), the screw plugs for J6/J7, the Micro-Fit pack harness and crimps | 8.00 | **Estimate, not yet priced.** −40 °C parts chosen for the winter rule ([schematic-revA.md](schematic-revA.md)). |
| Shipping and import (JLCPCB order) | Courier, GST and brokerage, spread over 25 boards | 2.50 | **Estimate** |
| **Electronics subtotal** | | **≈ 88** (88.50) | Up from the old estimate of 48. The module prices (+14), assembly fees (+10) and connectors are most of the difference. The assembly BOM alone is US$43.92 = 63.15 CAD a board. |
| Outdoor T/RH/pressure pod | **BME280** on a tiny dual-footprint PCB (takes an SHT45 later) + 4-core cable through a cable gland | 8.00 | Read by stock MeshCore and Meshtastic. **Cable gland instead of M8 connectors** saves ~8. |
| Radiation shield | DIY: stacked white plant saucers on threaded rod, or ASA print | 3.00 | A bought shield is 30–60 |
| Battery | **2S1P LTO 18650** (2 cells) + 2S LTO balancer + nickel strip | 18.00 | ~6 Wh (Standard). Extended: 2S2P, +14. See below. **Since Dec 2026 the default pack is 1S2P Li-ion 18650** (same board, three resistor values): not yet priced, but quality 18650s are cheaper and far easier to find than LTO, so this row should drop. |
| Solar panel | 5 W, **12 V-class** (Vmp ~17 V, Voc ≤ 21.6 V), budget | 13.00 | The CN3722 needs 7.5 V or more, so 6 V panels won't work |
| Enclosure | Polycarbonate IP65/67 junction box ~160×90×60 | 9.00 | Check the gasket temperature rating |
| Vent, glands, desiccant | ePTFE vent + 2 cold-rated glands + silica gel | 4.00 | |
| Antenna | **DIY ¼-wave ground plane** (brass rod + N chassis jack), tuned with the VNA | 5.00 | A fiberglass collinear is 25–100. A DIY antenna performs well on a mast. |
| N bulkhead → SMA pigtail | | 3.00 | |
| Mounting & misc | Stainless hose clamps, silicone wire, conformal coating share | 5.00 | |
| **Total** | | **≈ 156** (156.50) | **About $57 over the R9 limit.** The board electronics, now priced from JLCPCB, are 88 not 48. See [§4](#4-getting-back-under-100). |

### Solar variants: same board, different pack (decided; Li-ion default added Dec 2026)
| Variant | Pack | Energy | Cold-derated autonomy* | Pack cost | Unit total | Use at |
|---|---|---|---|---|---|---|
| **Li-ion (default)** | 1S2P Li-ion 18650, about 7 Ah | ~25 Wh nominal; plan on roughly half usable at −30 °C | **~2 weeks** (estimate; cold capacity to be measured) | not yet priced | below Standard once priced | Most sites. Charged at 200 mA (about 0.03 C), the low rate YYC Mesh found safe through two winters near −40 °C ([schematic-revA.md](schematic-revA.md#charger-cn3722-set-by-resistors-not-bq25798)) |
| **Standard (LTO variant)** | 2S1P LTO 18650 | ~6 Wh | **~5–6 days** without sun | ~18 | **≈ $156** (about $57 over R9) | Most sites, and sites that can be reached in winter |
| **Extended (LTO variant)** | 2S2P LTO 18650 | ~12 Wh | **~11–12 days** | ~32 | **≈ $170** | Hard-to-reach or critical backbone sites, and any Standard site whose telemetry shows winter outages |

Rules that keep the two interchangeable:
- **One PCB, one enclosure, one firmware build.** The enclosure (~160×90×60 mm) fits a 2×2 cell block and the board, so a Standard node can be **upgraded in the field** by swapping the pack.
- The pack plugs into the keyed 3-pin Micro-Fit battery connector (J2: pack +, GND, NTC). An LTO pack carries its own 2S balancer (in 2S2P, each parallel pair acts as one cell); a 1S Li-ion pack needs none. Switching chemistry means changing R3, R4 and R17 ([schematic-revA.md](schematic-revA.md)), so it is a build-time choice, not a field swap.
- Pack size is a **config setting** (capacity in mAh), so the state-of-charge estimate and alerts are right for each variant.

\*At ~0.75 Wh/day (≈ 6 mA average). Every mA saved adds about 15% autonomy. The RX duty-cycle stretch goal (§6 of the plan) could push 2S1P toward 8–10 days at no extra cost.

5–6 days rides out most Edmonton cold-cloudy spells. A long January inversion can last longer. The hardware low-voltage cutout means the node **switches off cleanly and comes back by itself** when the sun returns, rather than dying for good. Telemetry shows which sites need the bigger pack.

## 2. Other node types (same PCB, populated differently)

| Node | What's different | ~CAD |
|---|---|---|
| **Solar outdoor, Standard** (above) | 2S1P | **≈ 156** |
| **Solar outdoor, Extended** | 2S2P | **≈ 170** |
| **Powered outdoor** (mains/PoE site) | No panel. Smaller backup (2S1P LTO, kept). Charged from **12 V DC** (PoE splitter or adapter, JP1 closed). USB from the Pi powers it but doesn't charge. | ≈ 143 (Standard minus the panel; plus a 12 V adapter or PoE splitter if the site has none) |
| **Indoor companion / HA gateway** | No enclosure, battery, panel, external sensors or outdoor antenna. A whip antenna and a 3D-printed case. | ≈ 90 (the fully populated board is ≈ 88; leaving the charger, power monitor and RTC unfitted saves about 12, but a second BOM means a second assembly run and its fees) |
| Observer Pi (per powered site, not per node) | Pi 4/5 4 GB + PoE HAT + SD | ≈ 120–150, shared site infrastructure |

## 3. Not included: Tier 3/4 site add-on kits

These are **optional per-site kits**, not part of the device. They plug into the weather-meter port and the 1-wire pad.
| Kit | ~CAD |
|---|---|
| Weather meter kit (wind speed and direction, rain) | 110–140 |
| Ultrasonic snow-depth sensor | 150–200 |
| DS18B20 ground-temperature probe | 5 |
| N-type gas-discharge antenna arrester (exposed sites only, [antenna-protection.md](antenna-protection.md)) | 30–40 |
| Quarter-wave stub antenna arrester, PolyPhaser QWP-NFNFB (hard-to-reach backbone towers, instead of the gas-discharge one) | about 172 |
| PMSA003I air quality (powered sites only) | 60 |

## 4. Getting back under $100

R9 is set at a build of 25, so the Standard node needs about **$57** cut. Pricing the board at JLCPCB moved the gap from 16 to 57. Most of the extra is the Raytac module and per-run assembly fees, so those are where the big levers are now:

| Lever | Saves (CAD) | Trade-off |
|---|---|---|
| A cheaper nRF52840 module (Ebyte E73-2G4M08S1C class) instead of the Raytac | ~18–20 | Not FCC/ISED certified, no KiCad part, new footprint. Also gets round the Raytac being out of stock at JLCPCB |
| Fewer Extended parts: move odd-value resistors and capacitors to Basic values, and share values (37 Extended parts cost US$114 a run in feeder fees) | 2–4 | Re-check each divider and filter with Basic values |
| Build 50 instead of 25: the per-run fees (feeders, setup, stencil, hand-soldering) spread twice as far, and parts and PCB hit better tiers | ~4 from fees, plus unmeasured price breaks | R9 is defined at 25: needs more money up front and enough sites |
| Hand-solder J1, J2, J5 and J7 instead of JLCPCB's manual assembly | ~0.6 | Volunteer time |
| 3 W panel instead of 5 W | 3–5 | Thinner winter energy margin. Decide after the Phase 0 winter data |
| Rev B chip-down SX1262 instead of the E22 | 3–4 | RF layout work and certification |
| Rev B chip-down nRF52840 | ~20 | Antenna design, RF layout and certification |
| Drop the RTC | 3.30 | The node loses its time after every outage until the mesh resyncs it |
| Drop the LIS2DH12 | ~1 | No tilt/tamper detection |
| Li-ion default pack (not yet priced) instead of LTO | probably several | Already decided; price it to take the credit |

No combination without a certification or RF-layout trade reaches $57. A **cheaper certified module** (if one exists on LCSC) plus a **build of 50**, fewer Extended parts and a 3 W panel would get within about $20–25. The other choice is to **raise R9 to about $150–160** for rev A and aim rev B (chip-down radio and MCU) at the old target.

### Other notes
- **Skip assembly of DNP options:** keep the ESP32/QSPI/aux-rail footprints unpopulated (already assumed).
