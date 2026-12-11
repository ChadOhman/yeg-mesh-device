# Per-Unit Cost: Target < $100 CAD per Deployed Node

**Requirement R9:** a complete, deployable **Standard solar outdoor node** costs **under $100 CAD** in parts at a build of 25. That covers the board, Tier 1 + 2 sensors, battery, panel, enclosure, antenna and mounting.

This is separate from **development spend** (tools, eval boards, prototypes, test sensors) in [phase0-parts.md](phase0-parts.md). That is paid once, not per node.

Prices are **rough CAD estimates as of Dec 2026** (AliExpress for modules, cells, panels and enclosures; DigiKey/Mouser or JLCPCB parts for chips). Confirm them with a real quote at the end of Phase 0.

---

## 1. Solar outdoor node (rev A, qty 25)

| Item | Choice | ~CAD | Notes / cost lever |
|---|---|---|---|
| PCB | 4-layer, ~60×50 mm, JLCPCB | 1.50 | |
| Assembly | JLCPCB, setup + "extended part" fees spread over 25 boards | 3.00 | Drops to ~1.50 at qty 50 |
| MCU module | **Raytac MDBT50Q-1MV2** (nRF52840, FCC/ISED certified) | 12.00 | Chosen for rev A. An Ebyte E73 or Holyiot 18010 is ~7 (−5) but has no KiCad library part or clear certification. |
| LoRa module | **E22-900M22S** (SX1262 + TCXO) | 9.00 | A chip-down SX1262 in rev B saves ~3–4 |
| Charger + power monitor | **CN3722** (MPPT, charge voltage set by resistors) + PMOS, inductor, diodes + **INA3221** at 0x42 | 4.50 | Any firmware fully charges the pack. Stock MeshCore reads the INA3221. See [schematic-revA.md](schematic-revA.md). |
| 3V3 buck | TPS62840 + inductor | 1.50 | |
| Low-voltage cutout + power path + load switches | TPS3808 + 2× LM66100 + 3× TPS22917 | 2.00 | |
| Real-time clock | **RV-3028-C7** (LCSC C3019759, ~2.20 USD) + backup divider from the pack, no coin cell | 2.80 | Keeps time through brownouts and reboots; stock MeshCore reads it. See [schematic-revA.md](schematic-revA.md). |
| On-board sensors | AHT20 (box RH), LIS2DH12 (tilt). BMP280 footprint **DNP**. | 1.50 | Pressure comes from the BME280 pod. A BMP280 would clash with it at 0x76 ([pinmap §4](pinmap.md)). |
| Connectors & passives | USB-C, SMA jack, buttons, NTC, R/C. **−40 °C field connectors:** Molex Micro-Fit 3.0 for the battery (J2), Phoenix MC 1,5 pluggable headers for the pod (J6) and add-on cable (J7), and the pod's screw plug. ESD: **TVS2700** on the panel input + 3× **TPD4E05U06** on the pod and add-on cables (~0.75 USD together) | 10.50 | **Estimate, not yet priced at qty 25.** JST-PH (−25 °C) was replaced in Dec 2026 for the winter rule, adding about 6. Generic 3.81 mm pluggable blocks would cost about a tenth of Phoenix, but their −40 °C rating is unverified. J8 is bare pads; J9 was dropped in Dec 2026. |
| **Electronics subtotal** | | **≈ 48** (48.30) | |
| Outdoor T/RH/pressure pod | **BME280** on a tiny dual-footprint PCB (takes an SHT45 later) + 4-core cable through a cable gland | 8.00 | Read by stock MeshCore and Meshtastic. **Cable gland instead of M8 connectors** saves ~8. |
| Radiation shield | DIY: stacked white plant saucers on threaded rod, or ASA print | 3.00 | A bought shield is 30–60 |
| Battery | **2S1P LTO 18650** (2 cells) + 2S LTO balancer + nickel strip | 18.00 | ~6 Wh (Standard). Extended: 2S2P, +14. See below. **Since Dec 2026 the default pack is 1S2P Li-ion 18650** (same board, three resistor values): not yet priced, but quality 18650s are cheaper and far easier to find than LTO, so this row should drop. |
| Solar panel | 5 W, **12 V-class** (Vmp ~17 V, Voc ≤ 21.6 V), budget | 13.00 | The CN3722 needs 7.5 V or more, so 6 V panels won't work |
| Enclosure | Polycarbonate IP65/67 junction box ~160×90×60 | 9.00 | Check the gasket temperature rating |
| Vent, glands, desiccant | ePTFE vent + 2 cold-rated glands + silica gel | 4.00 | |
| Antenna | **DIY ¼-wave ground plane** (brass rod + N chassis jack), tuned with the VNA | 5.00 | A fiberglass collinear is 25–100. A DIY antenna performs well on a mast. |
| N bulkhead → SMA pigtail | | 3.00 | |
| Mounting & misc | Stainless hose clamps, silicone wire, conformal coating share | 5.00 | |
| **Total** | | **≈ 116** (116.30) | **About $16 over the R9 limit.** Until Dec 2026 this table stated ≈ 92, then 97, then 100, but the rows always summed about $10 higher. The −40 °C connectors added about 6 more. See [§4](#4-getting-back-under-100) for the way back. |

### Solar variants: same board, different pack (decided; Li-ion default added Dec 2026)
| Variant | Pack | Energy | Cold-derated autonomy* | Pack cost | Unit total | Use at |
|---|---|---|---|---|---|---|
| **Li-ion (default)** | 1S2P Li-ion 18650, about 7 Ah | ~25 Wh nominal; plan on roughly half usable at −30 °C | **~2 weeks** (estimate; cold capacity to be measured) | not yet priced | below Standard once priced | Most sites. Charged at 200 mA (about 0.03 C), the low rate YYC Mesh found safe through two winters near −40 °C ([schematic-revA.md](schematic-revA.md#charger-cn3722-set-by-resistors-not-bq25798)) |
| **Standard (LTO variant)** | 2S1P LTO 18650 | ~6 Wh | **~5–6 days** without sun | ~18 | **≈ $116** (about $16 over R9) | Most sites, and sites that can be reached in winter |
| **Extended (LTO variant)** | 2S2P LTO 18650 | ~12 Wh | **~11–12 days** | ~32 | **≈ $130** | Hard-to-reach or critical backbone sites, and any Standard site whose telemetry shows winter outages |

Rules that keep the two interchangeable:
- **One PCB, one enclosure, one firmware build.** The enclosure (~160×90×60 mm) fits a 2×2 cell block and the board, so a Standard node can be **upgraded in the field** by swapping the pack.
- The pack plugs into the keyed 3-pin Micro-Fit battery connector (J2: pack +, GND, NTC). An LTO pack carries its own 2S balancer (in 2S2P, each parallel pair acts as one cell); a 1S Li-ion pack needs none. Switching chemistry means changing R3, R4 and R17 ([schematic-revA.md](schematic-revA.md)), so it is a build-time choice, not a field swap.
- Pack size is a **config setting** (capacity in mAh), so the state-of-charge estimate and alerts are right for each variant.

\*At ~0.75 Wh/day (≈ 6 mA average). Every mA saved adds about 15% autonomy. The RX duty-cycle stretch goal (§6 of the plan) could push 2S1P toward 8–10 days at no extra cost.

5–6 days rides out most Edmonton cold-cloudy spells. A long January inversion can last longer. The hardware low-voltage cutout means the node **switches off cleanly and comes back by itself** when the sun returns, rather than dying for good. Telemetry shows which sites need the bigger pack.

## 2. Other node types (same PCB, populated differently)

| Node | What's different | ~CAD |
|---|---|---|
| **Solar outdoor, Standard** (above) | 2S1P | **≈ 116** |
| **Solar outdoor, Extended** | 2S2P | **≈ 130** |
| **Powered outdoor** (mains/PoE site) | No panel. Smaller backup (2S1P LTO, kept). Charged from **12 V DC** (PoE splitter or adapter, JP1 closed). USB from the Pi powers it but doesn't charge. | ≈ 103 (Standard minus the panel; plus a 12 V adapter or PoE splitter if the site has none) |
| **Indoor companion / HA gateway** | No enclosure, battery, panel, external sensors or outdoor antenna. A whip antenna and a 3D-printed case. | ≈ 53 (the fully populated board alone is ≈ 48; leaving the charger, power monitor and RTC unfitted saves about 7) |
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

R9 is set at a build of 25, so the Standard node needs about **$16.30** cut. No single lever does it without a trade-off:

| Lever | Saves (CAD) | Trade-off |
|---|---|---|
| Build 50 instead of 25 (assembly fees, PCB and module price breaks) | 5–10 | R9 is defined at 25: needs more up-front money and enough sites |
| 3 W panel instead of 5 W | 3–5 | Thinner winter energy margin. Decide after the Phase 0 winter data |
| Ebyte E73 instead of the Raytac module | ~5 | Not certified for FCC/ISED, and no KiCad part |
| Rev B chip-down SX1262 instead of the E22 | 3–4 | RF layout work and certification |
| Drop the RTC | 2.80 | The node loses its time after every outage until the mesh resyncs it |
| Drop the LIS2DH12 | 1 | No tilt/tamper detection |

No combination without new certification risk reliably reaches $16: a **build of 50 plus a 3 W panel** gives −8 to −15, and adding cheaper verified pluggable connectors (up to −5) would close the rest. The other choice is to **raise R9 to about $115–120** and keep every feature.

### Other notes
- **Skip assembly of DNP options:** keep the ESP32/QSPI/aux-rail footprints unpopulated (already assumed).
