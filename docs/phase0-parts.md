# Phase 0 Parts List

**Purpose:** prototype on the exact target we're copying (ProMicro nRF52840 + E22 "faketec"), measure power per role, prove the observer path, and **get one node outdoors on LTO cells this winter**. Also: collect weather and node-health metrics. See [PLAN.md §8 (metrics) and §9 (phases)](../PLAN.md).

**Builds:** 4 node kits.
- **Node A (bench):** power measurements, reflash drill, firmware work
- **Node B (outdoor):** winter soak on solar. Starts as **Standard (2S1P LTO)**, the variant that has to prove itself. If it browns out during a long dull spell, swap in the Extended (2S2P) pack and log the difference.
- **Node C (observer):** repeater + packet capture, USB to the Pi at a powered site
- **Node D (gateway companion):** indoors next to the Pi, running companion firmware for Home Assistant (`meshcore-ha`) and the weather bot. It also serves as the spare.

Prices are **rough CAD estimates as of Dec 2026**. Check them before ordering. "Have?" items can be skipped if you already own them.

> **This is one-time development spend, not the price of a node.** It covers test instruments, eval boards, four prototype kits, and Tier 3/4 sensors to evaluate. A **deployed solar node costs ≈ $117 in parts (device; the box and pod cable are installation hardware)** (target < $100; see [unit-cost.md §4](unit-cost.md#4-getting-back-under-100)). See [unit-cost.md](unit-cost.md).

### Lean Phase 0 (≈ $350–500)
If you want to spend less now, this is the minimum that still answers the Phase 0 questions:
| Keep | Skip or defer | Saves |
|---|---|---|
| 4 node kits (§1), PPK2, Pi Debug Probe | tinySA Ultra (defer to rev A RF work) | ~$150–190 |
| LTO cells (2S1P, as deployed), balancer, panel, budget enclosure, **2× CN3722 charger modules** (the biggest risk to retire, so don't skip them) | Buck *eval* board → a cheap low-Iq buck module | ~$15–20 |
| NanoVNA (≈ $100, needed to tune the DIY antenna) | Bought fiberglass collinear (3.5) → DIY ground plane | ~$55–145 |
| Tier 1 + 2 sensor breakouts | All Tier 3 and Tier 4 (6.9–6.14) | ~$350–520 |
| Existing Pi if you have one | Radiation shield purchase → DIY saucer stack | ~$25–55 |
| | Thermocouple meter, M8 connectors (use a gland) | ~$70 |

---

## 1. Node electronics (× 4; the 5 fakeTec PCBs from one order cover it)

| # | Part | Qty | ~Each | Notes |
|---|---|---|---|---|
| 1.1 | **fakeTec PCB** (gerbers from [gargomoma/fakeTec_pcb](https://github.com/gargomoma/fakeTec_pcb)), from JLCPCB | 5 (minimum order) | ~$2 (+ shipping) | Pick a revision with the **E22 footprint**. Check the repo's README for the latest recommended revision. |
| 1.2 | **ProMicro nRF52840** (nice!nano v2 clone / "SuperMini nRF52840") | 5 | $6–10 | Get the version that ships with the **nice!nano UF2 bootloader**. One spare, since clone quality varies. |
| 1.3 | **Ebyte E22-900M22S** (SX1262 **with TCXO**) | 5 | $10–15 | ⚠️ **Not the E22-900MM22S** (no TCXO): it drifts in the cold and needs the other firmware target. An HT-RA62 also works. |
| 1.4 | u.FL (IPEX1) → SMA pigtail, 10–15 cm | 4 | $3 | For the bench modules' u.FL ports; the rev A board has an SMA jack itself |
| 1.5 | 915 MHz bench whip antenna (SMA) | 4 | $8 | Bench and indoor use |
| 1.6 | Headers, Li-ion cell for bench node | — | $10 | Node A can run from the PPK2 instead |

**Optional reference:** RAK19007 + RAK4631 (~$55). A known-good baseline to compare power and range against. Skip it if budget is tight.

## 2. Outdoor node power (Node B, plus spares)

| # | Part | Qty | ~Each | Notes |
|---|---|---|---|---|
| 2.1 | **LTO cells, 18650 size** (2.3–2.4 V nominal, ~1.3–1.5 Ah) | 6 (enough for a Standard pack, an Extended pack, or 2 spares) | $8–12 | 2S1P ≈ 6 Wh (Standard). 2S2P ≈ 12–13 Wh (Extended). Buy from a reputable seller: fake or relabelled LTO is common. **Capacity-test** the cells and match them before building the pack. |
| 2.2 | 2S 18650 holders (or spot-weld nickel strip) | 2 | $3 | Holders are fine for Phase 0. Rev A has no on-board holders (they were on the board from 11 to 12 Dec 2026): its battery is a pack plugged into J2, so a bench pack needs a Micro-Fit lead. |
| 2.3 | **2S LTO balancer** (2.4 V LTO version, *not* Li-ion) | 2 | $5 | Must be specified for LTO voltages |
| 2.4 | **CN3722 MPPT charger modules** (AliExpress) | 2 | $15–25 | Rev A charger. Re-set the feedback divider for 5.36 V (243k/200k) and the current sense for 1 A. Check charge voltage, MPPT behaviour and night-time battery drain at −30 °C. |
| 2.5 | **10 kΩ NTC thermistor** (B≈3435), leaded, epoxy-bead | 3 | $2 | Tape it **to a cell**, not to the board |
| 2.6 | **3.3 V buck, quiescent current < 5 µA** (e.g. a TPS62840 eval board, or any module whose datasheet shows µA-level Iq) | 2 | $10–30 | Feeds the ProMicro's 3V3 pin from the 2S pack (4.0–5.6 V). ⚠️ **Check the ProMicro clone accepts a 3V3 back-feed** and that the 2S pack never touches its BAT/VDDH pins. |
| 2.7 | **Voltage detector with hysteresis** (e.g. TI TPS3700 / TPS3780 family) + resistors, on perfboard | 2 | $5 | Drives the buck's EN pin: off at ~4.2 V, on at ~4.8 V. This is the Phase 0 version of the anti-motorboating cutout. |
| 2.8 | **5 W solar panel**, **12 V-class** (Vmp ~17 V, Voc ≤ about 21 V: see the panel rule in [schematic-revA.md](schematic-revA.md#charger-cn3722-set-by-resistors-not-bq25798)), sealed junction box | 1 | $25–45 | Mount at 70–90°, facing south |
| 2.9 | Silicone-jacketed 2-core wire (18–20 AWG), 3–5 m | 1 | $15 | For the panel. PVC cracks in the cold. |

## 3. Outdoor enclosure and RF (Node B)

| # | Part | Qty | ~Each | Notes |
|---|---|---|---|---|
| 3.1 | **Polycarbonate IP67 enclosure**, about 200×120×75 mm | 1 | $30–50 | Not ABS. Check that the gasket is rated −40 °C. |
| 3.2 | **Pressure-equalizing vent**, M12 (ePTFE membrane, Gore-type) | 2 | $5–10 | Stops condensation pumping |
| 3.3 | Indicating silica-gel desiccant packs | 1 pack | $10 | Swap them at the spring visit |
| 3.4 | **Cable glands rated −40 °C**, sized for the panel cable | 3 | $3 | Check the datasheet: many nylon glands are rated only to −20 °C |
| 3.5 | **915 MHz fiberglass collinear antenna**, N-female, about 3–6 dBi | 1 | $60–150 | Mast-mounted. Check VSWR with the VNA. |
| 3.6 | **N-female bulkhead → SMA-male pigtail** | 2 | $8 | Through the enclosure wall, to the board's SMA jack |
| 3.7 | Short low-loss coax jumper (LMR-240 class), N-male both ends, if the antenna is mounted away from the box | 1 | $25 | Keep it short. Loss matters more than length. |
| 3.8 | Self-amalgamating tape + UV-rated electrical tape | 1 each | $15 | Weatherproof every outdoor RF joint |
| 3.9 | Closed-cell foam sheet | 1 | $10 | Wrap the battery pack |
| 3.10 | **Silicone conformal coating** (aerosol) + masking tape | 1 | $25 | Mask the SMA jack, buttons, USB and SWD pads |
| 3.11 | Mast clamps / U-bolts, stainless hardware | 1 set | $20 | |

## 4. Measurement and programming tools

| # | Part | Qty | ~Each | Notes |
|---|---|---|---|---|
| 4.1 | **Nordic Power Profiler Kit II (PPK2)** | 1 | $120 | Measures µA–mA per role. The most important tool in Phase 0. |
| 4.2 | **Raspberry Pi Debug Probe** (CMSIS-DAP / SWD) | 1 | $18 | Reflashes and recovers the bootloader. A J-Link EDU Mini is the alternative, but it's licensed for non-commercial use only. |
| 4.3 | SWD pogo clip or fine wire + Kapton tape | 1 | $10 | ProMicro clones have SWD pads on the back |
| 4.4 | **NanoVNA-H4 or LiteVNA 64** | 1 | $100–160 | Antenna/VSWR checks now. Rev A matching later. |
| 4.5 | **tinySA Ultra** | 1 | $150–190 | TX frequency error (especially cold), harmonics, local noise survey |
| 4.6 | SMA/N adapters kit + 30 dB SMA attenuator (≥ 2 W) | 1 | $30 | **Always use the attenuator** between the node TX and the tinySA |
| 4.7 | USB-I²C adapter (e.g. MCP2221A or CP2112 board), or use a Pi | 1 | $15 | Reads the INA3221 on the bench |
| 4.8 | Thermocouple thermometer / multimeter with a K-type probe rated to −40 °C | 1 | $40 | Reference temperature during cold tests. Have? |
| 4.9 | Bench supply, multimeter, soldering station, hot air | — | — | Have? |

## 5. Observer (Node C, at a powered site)

| # | Part | Qty | ~Each | Notes |
|---|---|---|---|---|
| 5.1 | **Raspberry Pi 4 or 5 (4 GB+)** | 1 | $75–110 | Runs Home Assistant, `meshcoretomqtt` and the bot. A Zero 2 W is too small for HA. Indoors or heated. Have? |
| 5.2 | Pi 4 PoE+ HAT **or** 802.3af PoE splitter (5 V USB-C/micro) + USB Ethernet adapter for the Zero | 1 | $30–40 | Matches §5 of the plan |
| 5.3 | High-endurance microSD, 32 GB | 1 | $15 | Endurance-rated: logging wears out cheap cards |
| 5.4 | USB-A → USB-C data cable (or an active cable if the node is up to ~5 m away) | 2 | $10–30 | One each for Node C (observer) and Node D (gateway companion) |

## 6. Sensors and metrics (PLAN.md §8)

⚠️ **Breakout boards:** cut or desolder the power-LED jumper and check for an on-board regulator. Either can waste 0.1–1 mA, more than the sensor itself. Measure every board with the PPK2.

**Tier 1 + 2: on Node A (bench) and Node B (outdoor)**

| # | Part | Qty | ~Each | Notes |
|---|---|---|---|---|
| 6.1 | **BME280 breakout** (STEMMA QT/Qwiic, address **0x76**) | 2 | $15 | Outdoor air temperature, RH and pressure, rated −40 °C. **Read by stock MeshCore and Meshtastic**, unlike the SHT45 ([pinmap §4](pinmap.md)). Check the board's default address: some ship at 0x77. |
| 6.1b | *Optional:* SHT45 breakout with PTFE filter | 1 | $20 | Bench comparison only, to judge whether the SHT45's better RH accuracy is worth the upstream PR. Needs a custom build (`ENV_INCLUDE_SHT4X=1`), and never on the same bus as an INA226 (both at 0x44). |
| 6.2 | **Radiation shield**, multi-plate (6–9 plates), pole-mount | 1 | $30–60 | Or 3D-print one in **ASA** (not PLA/PETG). It's what makes the air temperature reading valid. |
| 6.3 | Sensor pod cable: 4-core shielded, **PUR or silicone jacket**, 2 m, through a cold-rated cable gland | 1 | $15 | I²C at ≤ 100 kHz over 1–2 m. Add series resistors / TVS diodes on the pod side. A gland replaces M8 connectors, as in the deployed node. |
| 6.4 | **AHT20 breakout** | 2 | $7 | Inside the enclosure: condensation and leak alarm (0x38) |
| 6.5 | ~~Pressure breakout~~ | — | — | Not needed: the BME280 pod measures pressure. A BMP280 would clash with it at 0x76. |
| 6.6 | **INA3221 breakout** (3-channel) | 1 | $15 | Same part as rev A's power monitor. **Strap it to 0x42**, which is where stock MeshCore looks. Check whether firmware puts it in power-down mode (~350 µA if it doesn't). |
| 6.7 | **LIS2DH12 / LIS3DH breakout** | 2 | $7 | Tilt, ice-loading vibration, tamper |
| 6.8 | STEMMA QT/Qwiic cables, assorted lengths | 1 pack | $10 | |

**Tier 3: extended weather (one test site, needs custom firmware)**

| # | Part | Qty | ~Each | Notes |
|---|---|---|---|---|
| 6.9 | **Weather meter kit** (SparkFun/Argent Data: anemometer, vane, rain gauge) | 1 | ~$110–140 | All reed switches and resistors, so ~0 µA at rest. Expect icing in winter. Rain only from spring. |
| 6.10 | **Ultrasonic snow-depth sensor**, temperature-compensated (MaxBotix MB7374 class) | 1 | ~$150–200 | Optional but valuable here. Behind a load switch, read hourly. Needs a boom over a clear patch of ground. |
| 6.11 | DS18B20 waterproof probe, 1–3 m lead | 2 | $5 | Ground/soil temperature. 4.7 kΩ pull-up. |
| 6.12 | Load-switch breakout (e.g. TPS22918 / any with µA quiescent current) | 2 | $5 | For the snow sensor and the external pod |

**Tier 4: powered/observer site (Node C)**

| # | Part | Qty | ~Each | Notes |
|---|---|---|---|---|
| 6.13 | PMSA003I air-quality sensor (I²C) | 1 | $60 | Wildfire smoke. ~60 mA, so powered sites only. Rated only to about −10 °C, so sheltered mount or seasonal use. |
| 6.14 | RTL-SDR v4 dongle + 915 MHz antenna | 1 | $55 | Optional. A band noise/interference log from the Pi. |

**Data stack:** Home Assistant (HAOS or a container) on the Pi with the `meshcore-ha` integration (HACS), plus the weather bot (Python, MeshCore library) reading from the HA API. Free software, no parts. A Pi 4 with 4 GB or more is recommended if HA runs on the same Pi as `meshcoretomqtt`.

## 7. Optional: cold-test setup (can wait for Phase 3)

| # | Part | Qty | ~Each | Notes |
|---|---|---|---|---|
| 7.1 | Hard-sided cooler + dry ice (from a local supplier) | — | $40–60 per session | Dry ice is −78 °C. Use a thermostat-controlled fan and the thermocouple to hold about −40 °C. **Ventilate: CO₂ hazard indoors.** |
| 7.2 | Environmental chamber rental | — | Quote | A better option for the formal §7.6 test matrix |

---

## Rough totals (CAD)

| Group | Estimate |
|---|---|
| 1. Node electronics (× 4) | ~$120–170 |
| 2. Outdoor power | ~$160–260 |
| 3. Enclosure & RF | ~$270–420 |
| 4. Tools | ~$500–650 (one-time; less if you have some) |
| 5. Observer + HA gateway | ~$140–200 (less if you have a Pi) |
| 6. Sensors: Tier 1 + 2 | ~$150–180 |
| 6. Sensors: Tier 3 (weather kit, snow, ground) | ~$290–400 (snow sensor is about half; optional) |
| 6. Sensors: Tier 4 (PM, SDR) | ~$60–115 (optional) |
| **Total Phase 0** | **≈ $1,700–2,400** with all sensors; **≈ $1,350–1,900** with Tier 1 + 2 only. Roughly 30–40% is tools you keep. |

## Order sequence (to get a node outdoors this winter)

1. **Today:** fakeTec PCBs (JLCPCB), ProMicros, E22-900M22S, LTO cells. These have the longest shipping times.
2. **Today (domestic, e.g. DigiKey/Mouser Canada):** CN3722 modules (or AliExpress, with the cells), PPK2, Pi Debug Probe, NTCs, voltage detector parts, the buck module, sensor breakouts (6.1, 6.4–6.8).
3. **This week:** enclosure, vents, glands, antenna, coax, solar panel, foam, conformal coating.
4. **When the parts arrive:** build Node A first and measure it (PPK2). Then build the Node B power chain on the bench. Run it from the panel near a window for a few days, then go outdoors.

## Things to check before ordering

- [ ] fakeTec revision: E22 footprint, and the matching firmware target is `_tcxo`
- [ ] E22 part number really is **900M22S** (TCXO), not MM22S
- [ ] The ProMicro clone takes a 3V3 back-feed without damage (check its schematic/regulator)
- [ ] CN3722 holds 5.36 V on a 2S LTO pack, tracks the panel's MPP, and charges at −30 °C; measure its night-time battery drain
- [ ] LTO cell datasheet: charge temperature range and max charge voltage
- [ ] Cable gland and enclosure gasket temperature ratings ≥ −40 °C
- [x] MeshCore sensor flags and I²C pins checked against the source (2026-12-10): the stock ProMicro build reads AHT20, BME280, BMP280, INA3221 (0x42), INA219 and INA226 (0x44), but not SHT4X or LPS22HB. I²C is SDA P1.04, SCL P0.11. See [pinmap.md](pinmap.md).
- [ ] BME280 breakout's I²C address is 0x76 (or set it there)
- [ ] Every sensor breakout: power LED removable? Regulator quiescent current? Temperature rating ≥ −40 °C (BME280, AHT20, LIS2DH12 are; PM sensors are not)
