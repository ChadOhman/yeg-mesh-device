# yeg-mesh-device: Low-Power Multi-Role Mesh Node Plan

**Goal:** a very low-power LoRa node that runs MeshCore as a **companion**, **repeater**, or **room server** (and the room server still repeats), can act as an **observer**, **survives Edmonton winters outdoors**, and can be **reflashed to whatever replaces MeshCore**.

**Status:** planning · 2026-12-10

**Decisions so far**
- Chip: nRF52840 + SX1262
- Sites: a mix of solar and mains/PoE. Powered sites run the observer.
- **Discrete board** (no RAK module), pin-compatible with the ProMicro/faketec target
- Must work unattended outdoors at −40 °C

---

## 1. Requirements

| # | Requirement | Notes |
|---|---|---|
| R1 | Average draw in repeater mode ≤ ~6 mA @ 3.7 V equivalent | This is about what an SX1262 costs while it is always receiving. Everything else has to be close to zero. |
| R2 | Companion mode over BLE and USB | Phone app over BLE, and USB serial for a laptop or Pi |
| R3 | Repeater mode | Always listening. The radio can't sleep the way a client's can. |
| R4 | Room server mode that still repeats | See §4 |
| R5 | Observer capability | Needs an uplink (MQTT). See §5. |
| R6 | Reflashable to future firmware (Meshtastic, Reticulum/RNode, ZephCore, whatever comes next) | See §3: the main board-design driver |
| R7 | **Survives Edmonton winters unattended: −40 °C, weeks of low sun, snow and ice, no site visits from Nov to Mar** | See §7: the main power and mechanical driver |
| R8 | 902–928 MHz (Canada/US) | Use the local MeshCore preset |
| R9 | **< $100 CAD in parts per solar outdoor device** (qty 25: board, Tier 1 + 2 sensors, battery, panel, antenna). The sealed box, vent, glands, mounting and pod cable are installation hardware, chosen per site and not counted (decided Dec 2026) | See [docs/unit-cost.md](docs/unit-cost.md). The default Li-ion device is **≈ $117** with every part priced in Dec 2026 (board from the JLCPCB BOM with Standard PCBA assembly, the rest from retail listings; an estimate until the order for the 69 × 58.3 mm board is quoted), about $17 over; see unit-cost.md §4 for the way back. The pack is 1S2P Li-ion, and rev B takes no other chemistry ([§7.2](#72-battery-1s-li-ion-lto-on-rev-a-only)). A rev A board can also take a 2S LTO pack (≈ $142, or ≈ $183 with four cells, plus a balancer). Development tools and Tier 3/4 add-ons are not included. |

---

## 2. Core architecture decision: nRF52840 + SX1262

| Option | Idle (repeater) | BLE companion | Room-server RAM/flash | Ecosystem / reflash targets | Verdict |
|---|---|---|---|---|---|
| **nRF52840 + SX1262** | ~5–7 mA | Native | 256 KB RAM / 1 MB flash | MeshCore, Meshtastic, RNode, ZephCore all support it | **Pick this** |
| ESP32-S3 + SX1262 | ~5 mA with special low-power builds, otherwise 30–80 mA | Yes, but power-hungry | Plenty | Broad | Has WiFi for the observer, but light sleep is fragile |
| STM32WL (RAK3172 / Wio-E5) | Lowest | **No BLE** | 64 KB RAM / 256 KB flash: tight | Limited | Fails R2 and is risky for R4 |
| RP2040 + SX1262 | High (no good sleep) | No | OK | Moderate | No |

The nRF52840 and SX1262 are both rated for −40 to +85 °C, which covers R7 at the silicon level.

---

## 3. Board design: discrete, reflash-proof (R6)

> **Rule: the board's pin map copies a target the firmware projects already support.**
> Then every current and future firmware for that target runs on our board unchanged. No custom variant to maintain.

### Target to copy: ProMicro nRF52840 + E22 (TCXO), the "faketec" target
- Meshtastic: `nrf52_promicro_diy_tcxo`
- MeshCore: the ProMicro/faketec nRF52840 target (**confirm the exact variant name and `variant.h` pins in Phase 0**)
- The ProMicro board itself is a nice!nano clone. Zephyr and RIOT also support it, which helps if a future platform is built on either.

### Pin-map rules
1. Radio pins (SCK, MOSI, MISO, NSS, BUSY, DIO1, NRST, RXEN), battery ADC, LED and user button go on **exactly** the GPIOs the target uses. Copy them from both projects' `variant.h` into `docs/pinmap.md`. If the two projects disagree, stop and work it out before layout.
2. Our extras go on GPIOs the target leaves unused: QSPI flash, load-switch enables, ESP32 enable, battery NTC, charger status.
3. Every load switch has a **pull-down, so it defaults to off**. Stock firmware knows nothing about our extras, so it leaves them unpowered, which is also the lowest-power state.
4. Whatever is wired to the RF switch control (RXEN, TXEN, DIO2) must match what the target expects. A mismatch shows up as "receives fine, transmits into nothing" or the other way round.
5. Battery ADC divider ratio: the pack is 1S Li-ion, which is what both stock firmwares were written for. **Decided:** ratio 3 (200 kΩ / 100 kΩ on rev A), which also keeps a 2S LTO pack on a rev A board inside the ADC's range. The two firmwares' conversion constants don't agree with each other, so at least one reports the wrong voltage until it is calibrated: measure the multipliers on the first board. See [docs/pinmap.md §3](docs/pinmap.md).

### How "discrete" to go: staged
| Stage | MCU | LoRa | RF effort | Certification | When |
|---|---|---|---|---|---|
| **Rev A** | Certified nRF52840 **module** (e.g. Raytac MDBT50Q-P1MV2, Ebyte E73, Holyiot 18010) | **G-NiceRF LORA1262-915TCXO** (chosen 11 Dec 2026: JLCPCB stocks it; it has no E22) or an E22-900M22S / HT-RA62 module (SX1262 + **TCXO** + RF switch) | Low: a 50 Ω trace to an SMA jack | Modules carry some approvals. Check each one, especially the Ebyte parts. | First boards |
| Rev B | Same module | **SX1262 placed directly on our PCB** (chip-down): TCXO, RF switch, matching network, optional SAW filter or LNA | High: needs a VNA and a spectrum analyzer | No modular approval for the radio | Once volume justifies the BOM saving, or we want a custom RF front-end |
| Rev B, module option (considered since 29 Dec 2026) | Same module | **Seeed Wio-SX1262-N** in place of the LORA1262 (SX1262 + TCXO + RF switch, 11.6 × 11 mm, 12 pads) | Low: a new footprint, RF_SW wired to P0.17, the same 50 Ω trace to the SMA jack | Seeed lists FCC, CE and TELEC. No ISED listing found | If JLCPCB stocks it, or we consign parts or assemble elsewhere |
| Rev C (optional) | Chip-down nRF52840 (aQFN73, 4-layer, fine pitch) | Chip-down | Highest: 2.4 GHz antenna design too | Full system certification | Only at real volume |

When picking the MCU module, check that it is **rated to −40 °C**, and that it **exposes the DCC pin or has the DC/DC inductors built in**. Without that the nRF52840's DC/DC regulator can't be used, which costs a few hundred µA.

**Rev B module option: Seeed Wio-SX1262-N (checked 29 Dec 2026).** It was passed over for rev A only because JLCPCB had none: C55348741 showed 0 in stock, consign only, at an estimated US$15.00, against 2,756 of the LORA1262 at US$7.35. Seeed sells it direct at US$4.39.
- **Firmware fit:** stock Meshtastic (`seeed_xiao_nrf52840_kit`) and MeshCore (`xiao_nrf52`) run this module with RXEN on a GPIO, TXEN unconnected, DIO2 as the RF switch and a 1.8 V TCXO. That is the faketec pattern, so RF_SW goes to P0.17 and the LORA1262's open TCXO-voltage question ([pinmap.md](docs/pinmap.md)) goes away.
- **Order the -N variant** (Seeed SKU 113991436): its antenna is on pad 9. The plain Wio-SX1262 (SKU 114993390) has an IPEX connector and pad 9 is not connected. Which variant JLCPCB's C55348741 is has not been determined.
- **Pins** ([Seeed datasheet V1.1](https://files.seeedstudio.com/products/SenseCAP/Wio_SX1262/Wio-SX1262_Module_Datasheet.pdf)): 1 RF_SW, 2 MISO, 3 MOSI, 4 SCK, 5 NRST, 6 NSS, 7 GND, 8 VCC, 9 ANT, 10 GND, 11 BUSY, 12 DIO1. DIO2 and DIO3 are not on pads: DIO2 drives the RF switch inside the module (high = transmit) and DIO3 powers the TCXO.
- **Ratings** (same datasheet): 1.8 to 3.6 V, −40 to +85 °C, 22 dBm, TCXO supply 1.7 to 3.3 V.
- **Not verified:** the pad pitch and land pattern (drawings in the datasheet, not read); Seeed's own recommended TCXO voltage (1.8 V comes from the firmware source, not from Seeed's documents); RF_SW polarity (the [-N datasheet V1.0](https://files.seeedstudio.com/products/SenseCAP/Wio_SX1262/Wio-SX1262-N_Module_Datasheet.pdf) says high = receive, V1.1 says switching depends only on DIO2; stock firmware drives RXEN high in receive, which satisfies both).

**Certification note:** if boards will be sold or handed out, budget for ISED/FCC testing. A chip-down rev B and later lose modular approval for the radio. For your own deployments, check what ISED's licence-exempt rules require. This is not legal advice.

### Reflash features on the PCB
- **Adafruit nRF52 UF2 bootloader, the nice!nano/ProMicro build.** It gives drag-and-drop UF2, serial DFU, and **BLE OTA DFU**. In winter, OTA is the *only* way to update a node, because nobody is opening a mast-top box at −30 °C. Bare modules arrive blank, so the bootloader is flashed over SWD in production with a pogo-pin jig.
- **USB-C wired to the nRF52840's native USB.** No USB-UART bridge chip: that saves parts and quiescent current.
- **Reset button.** Double-tap enters the bootloader.
- **SWD pads** (Tag-Connect TC2030-NL footprint) to recover a bricked bootloader with a J-Link or Pico debugprobe.
- **Never enable APPROTECT.** It would lock out SWD.
- **Optional QSPI NOR flash footprint** (2–16 MB, DNP by default), on pins the target leaves unused.
- **Expansion:** I²C (Qwiic), one UART header, 2–3 spare GPIO.

Before release, do a **reflash drill** on every board revision: MeshCore → Meshtastic → RNode → MeshCore, then a BLE OTA update. Repeat the BLE OTA leg **at −30 °C**.

---

## 4. Roles in firmware

| Role | Stock MeshCore today | Plan |
|---|---|---|
| Companion | `companion_radio` BLE and USB builds | Works as-is |
| Repeater | `simple_repeater` | Works as-is. Main deployment mode. |
| Room server + repeat | `simple_room_server` plus `set repeat on` (needs a reboot) | Supported, but **MeshCore officially discourages it**. A room server with repeat on lacks some of the repeater firmware's features, including some remote administration. |
| Observer | Repeater/room server built with packet logging, plus a host forwarding to MQTT | See §5 |

**Room-server-that-repeats strategy:**
1. **Short term:** stock room server with `set repeat on`. Measure what is missing compared with the repeater.
2. **If the gaps matter:** keep a small fork or build variant that combines the room server with the full repeater feature set. MeshCore is MIT-licensed. Try to get it merged upstream so we don't carry a fork forever.
3. Evaluate **ZephCore** (the Zephyr port of MeshCore) for power and features.

---

## 5. Observer (R5)

An observer publishes received packets to MQTT (LetsMesh, MeshMapper, CoreScope, etc.). That needs an uplink, and **the nRF52840 has no WiFi**.

| Site type | Roles | Observer |
|---|---|---|
| **Solar** (remote) | Repeater, or room server + repeat | **No.** Every mA goes to the radio. |
| **Powered** (mains or PoE) | Repeater or room server + repeat, **plus observer by default** | A Pi on the PoE/Ethernet drop runs `meshcoretomqtt` and connects to the node over USB. The same USB cable powers the node. |

- **PoE layout:** an 802.3af/at drop goes to a Pi with a PoE HAT (Pi 4/5) or a PoE splitter (Pi Zero 2 W + USB Ethernet). Ethernet is the uplink, so the site doesn't depend on WiFi. **The Pi has to be indoors or in a heated space.** Pis and SD cards are not rated for −40 °C. Put the Pi inside and run USB (≤ 5 m, or an active cable) or UART to the outdoor node.
- **Spare footprint:** an ESP32-C3/C6 with a load switch, DNP by default. It's for a later self-contained WiFi observer. The ESP32-C3 is commonly rated to −40 °C, but confirm that for the exact module.

---

## 6. Power system (R1)

### Board-level rules
- Enable the nRF52840 **DC/DC regulator**.
- **No always-on LEDs.** Status LED on a GPIO, default off.
- **3V3 buck with Iq < 1 µA** (e.g. TPS62840, input 1.8–6.5 V, which covers a 1S Li-ion pack, USB, and a 2S LTO pack on rev A).
- **Battery voltage divider: ratio 3 (200 kΩ / 100 kΩ on rev A), always connected** (~14 µA). It is not MOSFET-switched, because stock firmware wouldn't switch it on. See [docs/pinmap.md §3](docs/pinmap.md).
- **No GPS.** Set the location once in config. Rev A has no RTC (removed Dec 2026 for cost): the mesh sets the time after a cutout.
- **Load switches on every optional rail.**
- Use **SX1262 RX boosted gain** only where power allows (powered sites).
- Stretch goal (firmware): SX1262 **RX duty-cycle with preamble detection**.

### Power inputs: one PCB, two ways to populate it
| Variant | Input | Storage |
|---|---|---|
| **Solar** | Solar panel → MPPT charger | 1S2P Li-ion pack, about two weeks (§7) |
| **Powered** | **12 V DC** into the input terminal (from a PoE splitter or wall adapter, JP1 closed). On rev A, USB-C from the Pi powers the node but does not charge; rev B charges from USB (below). | 1S Li-ion pack to ride through outages |

- **Charger: CN3722** (decided for rev A, kept on rev B). Its charge voltage (4.13 V for 1S Li-ion), charge current (200 mA) and MPPT point are set by resistors, so stock firmware fully charges the pack. Input is 7.5–24 V: a **12 V-class panel** or 12 V DC. On rev A, shunts on J10–J12 change the settings to a 2S LTO pack's (5.33 V). The BQ25798 was dropped because its charge current and MPPT are registers that firmware has to write. See [docs/schematic-revA.md](docs/schematic-revA.md).
- Battery and USB VBUS are combined by an ideal-diode OR (2× LM66100) into the system rail. The battery is always an external pack on the keyed Micro-Fit connector J2; the board has no cell holders (it had two from 11 to 12 Dec 2026).
- **No PoE circuitry on the node.** Do PoE outside the board: a splitter, or the Pi's PoE HAT.
- Leave room for an **inline SAW or cavity bandpass filter** at noisy urban powered sites.

### Rev B power: two chargers, 1S Li-ion only (decided 30 Dec 2026)

Rev B keeps rev A's CN3722 for 12 V-class panels and adds a second charger, so a node also charges from USB and from small low-voltage panels, such as the roughly 5 V panels recycled from solar garden lights. Rev B takes a 1S Li-ion pack only: it has no chemistry headers and does not support LTO (see [§7.2](#72-battery-1s-li-ion-lto-on-rev-a-only)). The board is not sized to fit an existing housing: the case is designed around the board, and nothing else from rev A is dropped to make the board smaller. **Nothing in this section has been drawn or bench-tested.**

| Source | Charger | Result |
|---|---|---|
| 12 V-class panel or 12 V DC on J1 | CN3722, as rev A | Charges the pack |
| USB-C | **BQ25185** (new) | Charges the pack, and powers the node as in rev A |
| Low-voltage panel (about 5 V) on a new connector | **BQ25185** (new) | Charges the pack |

- **The part:** TI BQ25185, a 1-cell linear charger in a 2.2 × 2.0 mm WSON-10, set entirely by resistors, so stock firmware still charges the pack ([datasheet SLUSF65B](https://www.ti.com/lit/ds/symlink/bq25185.pdf), Aug 2026). JLCPCB C19725033: US$1.40 at 10+, 11,826 in stock, Extended (30 Dec 2026).
  - Input 3.6 to 18 V in the electrical table, overvoltage cutoff at 18 to 19 V, 25 V absolute maximum, so a 5 V panel feeds it directly.
  - When the source sags it holds its input 330 mV above the battery voltage, which suits a weak panel.
  - It draws 4 µA typical (5 µA maximum) from the battery with no input, specified from 0 to 85 °C.
- **What comes off the board with LTO:** the chemistry headers J10–J12, the LTO current switch Q2, and R42–R45. The CN3722 is fixed at 4.13 V and 200 mA, and the cutout at 3.19 V off, 3.49 V on.
  - The BQ25185's highest charge voltage is 4.4 V and its battery pin is rated for 4.6 V in use (5.5 V absolute maximum), so on a board that also took a 2S LTO pack (5.33 V) it would have needed an isolation switch. One was designed on 30 Dec 2026 (two AO3401A and two resistors, switched from J11) and is not needed.
- **Why not one buck-boost charger for everything (BQ25798):** it was compared, costed and scoped on 30 Dec 2026, while LTO was still supported, and turned down.
  - With no I²C host its 1-cell setting charges to 4.2 V at 1 A. The charge current and MPPT are registers, and it does not charge below 0 °C unless a host overrides its thermistor input. Rev A's cold-charging plan needs the 200 mA rate to hold with no firmware.
  - MeshCore and Meshtastic have no driver for it. The code is small (a few hundred lines in each, with no core changes), but it needs our own board variant in both, which breaks the rule in §3.
  - On hardware it would have cost about US$0.63 a board more than rev A, against about US$2.26 to 2.75 for two chargers with LTO kept (estimates at 25 boards, JLCPCB prices of 30 Dec 2026).
- **Cost of the chosen design:** about US$1.4 to 1.9 a board more than rev A (about 2.0 to 2.7 CAD). That is the two-charger estimate less the isolation switch it allowed for (US$0.20) and less the LTO parts, their feeder fees and their hand-soldered headers (about US$0.65). An estimate, not a quote.

**Settings** (from the datasheet):
- **Charge voltage 4.1 V, input limit 500 mA:** 130 kΩ from ILIM/VSET to ground (datasheet Table 6-1). The CN3722 stays at 4.13 V.
- **Charge current 200 mA:** RISET = 300 / ICHG = 1.5 kΩ. That is the CN3722's rate, about 0.03 C into the 1S2P pack.
- **No temperature cutoff:** 10 kΩ from TS/MR to ground, which the datasheet gives for an unused TS function. Rev A makes the same choice on the CN3722 (R9). With the pack's thermistor connected instead, charging would stop near 0 °C.
- **Inputs:** USB VBUS and the low-voltage panel each reach the charger's input through their own diode, so neither feeds the other.
- **The rest is rev A's:** the LM66100 pair, the low-voltage cutout and the INA3221. The cost estimate assumes the BQ25185 only charges the pack and its SYS output is not used.

**Open items**
1. **The 6-hour safety timer.** It is fixed, and it clears when the input drops or the enable pin toggles. A panel clears it every night. On USB at 200 mA it stops after about 1.2 Ah, which never fills a flat 7 Ah pack. Either route the enable pin to a spare GPIO that stock firmware leaves alone (pulled to the enabled state), or raise the charge current.
2. **Both chargers at once.** A 12 V panel and USB together give about 400 mA, about 0.06 C into the 1S2P pack. The cold-charging plan rests on staying under 0.05 C.
3. **Headroom from a 5 V panel.** The charger needs its input 330 mV above the battery, and the input diode drops more. Near 4.1 V the panel has to deliver about 4.8 V at the connector. A second ideal diode (another LM66100) in place of the Schottky is the alternative.
4. **The panel connector.** It must be rated to −40 °C, and JST-PH is only rated to −25 °C (§8.4). The cost estimate assumed a JST-PH. The cable also needs surge protection, as J1 has.
5. **Measure real panels.** No source gives the open-circuit voltage or short-circuit current of the solar-light panels. Measure one panel and three in parallel, in bright cold sun.
6. **Cold charging of Li-ion** is now the only winter plan. It rests on a low charge rate, supported by a field report, not by a cell datasheet (§7.2).
7. **The datasheet disagrees with itself on input voltage:** its Recommended Operating Conditions table gives 2.7 to 5.5 V, the electrical table 3.6 to 18 V. Settle it with TI or on the bench before a panel over 5.5 V is allowed.
8. **Should the BQ25185's power path replace the LM66100 pair?** With one chemistry its SYS output could feed the node directly. Not worked through.
9. **Bench checks on the first board:** starting up on a current-limited panel at dawn, back-feed between USB and the panel, the 6-hour timer over a long summer day, and battery drain at −40 °C.

---

## 7. Edmonton winter survival (R7)

### 7.1 What a YEG winter does to a node
| Stress | Effect | Design response |
|---|---|---|
| −40 °C cold snaps, lasting days | The Li-ion cell is rated to charge only above 0 °C and to discharge down to −20 °C. Capacitance and ESR drift. Plastics and cable jackets go brittle. Crystals drift. | Charging at a low rate, about 0.03 C (§7.2), a foam-wrapped pack, a TCXO radio, every board part rated −40 °C, cold-rated mechanical parts |
| Low sun: ~7.5 h of daylight, sun ~13° above the horizon at noon on the solstice | Very little solar energy for weeks | Panel close to vertical, large battery, low-voltage cutout with hysteresis |
| Snow and hoarfrost | Covers the panel and loads the antenna with ice | Steep or vertical panel, fiberglass antenna |
| Chinooks and freeze–thaw swings (−30 → +5 °C) | Condensation inside the enclosure, thermal-cycling stress on solder joints | Gore vent, desiccant, conformal coating, thermal-cycle testing |
| No site access | No physical fixes for months | BLE OTA, watchdog, clean recovery from brown-out, telemetry |

### 7.2 Battery: 1S Li-ion (LTO on rev A only)
- **The pack:** two Li-ion 18650 cells in parallel (1S2P, LG MJ1, about 7 Ah, about 25 Wh nominal), built as a pack that plugs into J2. It has been the default since Dec 2026 and it is the only chemistry rev B supports (decided 30 Dec 2026, see [§6](#rev-b-power-two-chargers-1s-li-ion-only-decided-30-dec-2026)). The device is ≈ $117 with it ([unit-cost.md](docs/unit-cost.md)).
- **Sizing:** about 200 mAh/day at 3.7 V-equivalent ≈ **0.75 Wh/day**. The pack is about two weeks of autonomy if roughly half of its 25 Wh is usable at −30 °C. That is an estimate: the pack's cold capacity has to be measured.
- **What the cell's datasheet allows:** the MJ1 is rated to charge from 0 to +45 °C and to discharge from −20 to +60 °C. Below −20 °C the node runs the pack outside its rated range.
- **Charging below 0 °C rests on a low charge rate, not on the datasheet.** The CN3722 is set to 200 mA, about 0.03 C, with no temperature cutoff, and rev B's BQ25185 is planned the same way.
  - The basis is a [field report from the Calgary mesh group](https://yycmesh.pages.dev/blog/cold-weather-charging.html): dozens of Li-ion nodes over two winters near −40 °C, charged mostly below 0.05 C, with no failures reported. It is self-published and does not record cell temperature during charging.
  - [Battery University BU-410](https://batteryuniversity.com/article/bu-410-charging-at-high-and-low-temperatures) gives an allowable rate of 0.02 C at −30 °C, citing unnamed research.
  - No cell maker's datasheet endorses it. See [schematic-revA.md](docs/schematic-revA.md#charger-cn3722-set-by-resistors-not-bq25798).
- **The cutout makes a flat pack safe:** the hardware low-voltage cutout (off at 3.19 V, back on at 3.49 V) switches the node off cleanly, and it recovers by itself when the sun returns. Pack capacity is a config setting, so state-of-charge estimates stay correct if the pack changes.
- Wrap the pack in closed-cell foam inside the enclosure. That slows temperature swings, so the pack gets the afternoon's warmth.
- **Why rev B drops LTO** (decided 30 Dec 2026):
  - A board that takes both chemistries can charge a Li-ion pack to 5.33 V if a shunt is left on the wrong header. With one chemistry there are no headers.
  - No manufacturer datasheet was found for an 18650 LTO cell rated to charge below 0 °C. The cell priced in [unit-cost.md](docs/unit-cost.md) lists charging at 0 to 40 °C, and no 2S balancer with a confirmed price was found.
  - A device with the Li-ion pack holds about 25 Wh and costs ≈ $117. With a 2S1P LTO pack it holds about 6 Wh and costs ≈ $142 plus a balancer. A pack that rides through a cold snap matters more than one that can charge during it, when there is little sun to charge from.
  - Rev B's second charger cannot sit on a 2S LTO pack (§6).
- **Provisional until there is winter data.** No node has been through a winter yet. If low-rate charging of Li-ion fails in the field, LTO comes back.
- **LTO on rev A:** the rev A board still takes a 2S LTO pack, set by a shunt on each of J10–J12 (5.33 V, about 0.94 A, cutout off at 4.14 V and back on at 4.52 V). The pack carries its own balancer. A 2S1P pack is about 6 Wh and 5 to 6 days (device ≈ $142 plus a balancer), and 2S2P about 12 Wh and 11 to 12 days (device ≈ $183 plus a balancer). LTO was this plan's first choice because the chemistry accepts charge below 0 °C and still delivers useful capacity at −40 °C, and two cells in series feed the 3V3 buck without a boost converter. See [schematic-revA.md](docs/schematic-revA.md) and [unit-cost.md](docs/unit-cost.md).

### 7.3 Solar
- Edmonton is at 53.5° N, so the noon sun on the winter solstice is only about 13° up. A **south-facing panel at 70–90° from horizontal** is close to optimal in winter, sheds snow, and picks up sunlight reflected off the snow. Here this is a feature, not a compromise.
- Size **5 W** (the top of the earlier 3–5 W range) to recover a drained pack in a few clear days.
- Use a panel with a sealed junction box and a cold-rated cable (§7.5).

### 7.4 Electronics
- **Every part rated −40 °C or lower** (industrial grade). That includes the modules, charger, buck, load switches, ESD diodes, USB-C connector, SMA jack and the battery connector. Add a "temp min" column to the BOM and fail any part above −40 °C.
- **TCXO is mandatory.** A plain crystal drifts enough at −40 °C to break narrow-bandwidth LoRa. The E22-900M22S and rev A's G-NiceRF LORA1262 both have one, and the `_tcxo` target sets the DIO3 TCXO voltage (1.8 V; NiceRF's default is 2.8 V, so check it on the first board). Measure the frequency error at −40 °C with the tinySA.
- **Capacitors: X7R or C0G only.** No Y5V or Z5U (they lose most of their capacitance in the cold). **No aluminum electrolytics** (their ESR climbs sharply in the cold). Use ceramic or polymer for bulk capacitance.
- **Low-voltage cutout with hysteresis** in hardware. Rev A's cuts off at 3.19 V and turns back on at 3.49 V (1S Li-ion; 4.14 V and 4.52 V with the LTO shunt on J12). Without it, at dawn the node boots, the inrush pulls the pack down, it browns out, and it repeats ("motorboating") and never recovers.
- **Firmware recovery:** enable the nRF52840 power-fail comparator, keep the watchdog on, and **test cold boot from a flat pack at −40 °C**. The board must come back by itself when the sun returns.
- **Telemetry over the mesh:** pack voltage, board temperature (the nRF52840's internal sensor plus the pack NTC) and charge state. Use it to spot failing nodes before they die.
- **Conformal coating** (acrylic or silicone) on the assembled board. Mask the connectors, buttons, SMA jack and the SWD pads.

### 7.5 Mechanical
- **Enclosure:** polycarbonate or fiberglass, IP67, UV-stable. **Avoid ABS and PLA** (brittle in the cold). PETG is risky. ASA is okay if 3D-printed.
- **Gore-type pressure vent** plus a **desiccant pack**. Without a vent, daily temperature swings pump moist air in and it frosts on the board.
- **Cables:** silicone- or cold-rated jackets. Standard PVC cracks when flexed below about −20 °C. Use cold-rated cable glands, and leave a drip loop.
- **Antenna:** a fiberglass collinear on an N-type bulkhead. Ice loading detunes it a little, so pick one with margin and check its VSWR. Weatherproof the coax connections (self-amalgamating tape).
- **Access:** USB-C behind a sealed cap, or internal only. Day-to-day admin goes over BLE or remotely over the mesh. Seal the reset button behind a membrane, or leave it internal.

### 7.6 Cold testing
- **A chest freezer (−20 to −25 °C) is not enough.** Rent time on an environmental chamber, or use a dry-ice cooler with a thermostat-controlled fan (watch for overshoot: dry ice is −78 °C).
- Test matrix at **−40 °C**: cold boot, cold boot from a flat pack, TX at full power, RX sensitivity, frequency error, BLE OTA, charging at −30 °C at the 200 mA rate (the charger has no temperature cutoff, §7.2), the pack's usable capacity at −30 °C, and the low-voltage cutout and its recovery.
- **Thermal cycling:** 20+ cycles of −40 ↔ +40 °C, then inspect the solder joints and run the reflash drill again.
- **A winter field soak:** at least 2 nodes outdoors for **all of January and February**, with telemetry, before you build in volume.

---

## 8. Metrics and sensors

### 8.1 Rules
1. **Stock first.** Pick sensors that stock MeshCore already reads: I²C sensors auto-detected on the target's I²C pins and enabled with `ENV_INCLUDE_*` build flags. **Checked against the source on 2026-12-10:** the stock ProMicro build enables AHTX0, BME280, BMP280, INA3221 (at 0x42), INA219 and INA226 (at 0x44). It does *not* enable SHT4X or LPS22HB. See [docs/pinmap.md §4](docs/pinmap.md). Basic weather then works with no fork. Meshtastic reads all of these and more, so the hardware survives a platform change.
2. **Sample, don't stream.** Sensors sleep at µA levels and are read every 5–15 min. Anything above about 100 µA while asleep goes behind a load switch.
3. **No I²C address clashes.** SHT4x and INA226 both sit at 0x44, and MeshCore had a bug from exactly that clash. Use the **INA3221** (0x40), keep only one SHT4x on the bus, and use an AHT20 (0x38) for the second humidity point.
4. **Outside air is measured outside the box,** in a radiation shield. A sensor inside a sun-heated enclosure only measures the enclosure.
5. **Watch the idle current of "free" parts.** The INA3221 draws about 350 µA when converting continuously, which is about 6% of the whole budget. It must run in single-shot or power-down mode. Stock firmware leaves it converting today; [MeshCore#4017](https://github.com/meshcore-dev/MeshCore/pull/4017) (open) would fix that. Measure it in Phase 0.

### 8.2 What we measure

**Tier 1: node health. Every node, nearly free.**
| Metric | Source | Idle cost | Stock MeshCore? |
|---|---|---|---|
| Panel V/I, battery V/I (net charge/discharge), load current | INA3221 (3 channels: input, battery, load) at 0x42 | ~0.5 µA power-down, ~350 µA converting | Yes (flag) |
| Pack temperature | NTC on the nRF ADC (pack NTC optional on the charger) | ~0 (switched divider) | Custom |
| MCU die temperature | nRF52840 TEMP peripheral | 0 | Partly (varies by build) |
| **Enclosure humidity + temperature** (condensation/leak alarm) | AHT20 on board | ~0.25 µA | Yes (AHTX0) |
| Noise floor, RSSI/SNR, packets RX/TX/forwarded/dupes, airtime, uptime | SX1262 + firmware stats | 0 | Yes (repeater stats) |
| Reset reason, brown-out count, watchdog count, firmware version | nRF RESETREAS + retained RAM | 0 | Custom |
| Tilt, vibration, tamper (mast lean, ice loading, box opened) | LIS2DH12 accelerometer, wake-on-motion (dropped from rev A, Dec 2026) | ~2 µA | Custom |

**Tier 2: basic weather. Every outdoor node, stock firmware.**
| Metric | Sensor | Where | Idle cost | Stock? |
|---|---|---|---|---|
| Air temperature + RH + pressure | **BME280** (0x76, rated −40 °C) now. **SHT45** later, via a dual-footprint pod PCB. | External pod in a radiation shield, 1–2 m cable, I²C ≤ 100 kHz | ~1 µA | BME280 yes. SHT45 **no** in the stock ProMicro build (flag missing, and its 0x44 address clashes with the INA226 probe). See [pinmap §4](docs/pinmap.md). |
| Barometric pressure (on board) | Not needed while the pod is a BME280. BMP280 only with an SHT45 pod (same 0x76 address as the BME280). | The Gore vent keeps the box at ambient pressure | ~1 µA | Yes |
| Solar irradiance (proxy) | Panel current from Tier 1 | — | 0 | Yes |
| Dew point, frost point, wind chill (with Tier 3) | Calculated on the server | — | 0 | n/a |

**Tier 3: extended weather. Selected sites, custom firmware.**
| Metric | Sensor | Notes |
|---|---|---|
| Wind speed | Cup anemometer (reed switch) → GPIO interrupt pulse counter | Pull-up ≥ 470 kΩ, because a reed that stays closed burns current through a small pull-up. **Winter caveat:** rime ice stalls the cups. Flag readings taken during icing (temperature near frost point, RH high). |
| Wind direction | Resistor-network vane → nRF ADC | Power the divider from a GPIO only while reading |
| Precipitation | Tipping-bucket gauge (reed) → pulse counter | **Summer only.** Snow doesn't tip the bucket, and heated gauges cost watts. |
| **Snow depth** | Temperature-compensated ultrasonic snow sensor (MaxBotix MB7374 class) on a boom, behind a load switch, sampled hourly | ~3 mA only while measuring. Arguably the most useful winter metric in YEG. |
| Ground/soil temperature | DS18B20 1-wire probe (−55 °C) | Meshtastic has supported it. MeshCore needs custom code. |
| Lightning distance | AS3935 (I²C) | Optional, for summer storms |

The SparkFun/Argent Data weather meter kit provides the anemometer, vane and rain gauge, all as reed switches and resistors, so it costs essentially nothing until it moves.

**Tier 4: powered sites only.**
| Metric | Sensor | Why only powered sites |
|---|---|---|
| PM2.5/PM10 (wildfire smoke) | PMSA003I (I²C, Meshtastic-supported) | ~60 mA with the fan running. Most are rated only to about −10 °C, so mount it sheltered or run it seasonally. |
| 915 MHz band noise / interference log | RTL-SDR or tinySA on the Pi | The Pi does the work |
| Pi health (CPU temp, disk, uptime) | Pi | — |

**Sensor power budget:** Tier 1 + 2 asleep should total **< 50 µA**, under 1% of the node budget. Measure every sensor with the PPK2 before you trust its datasheet. Breakout boards often have power LEDs and regulators that cost milliamps.

### 8.3 Getting the data out. **Decided: Home Assistant + back onto the mesh**

```
 solar nodes ──(mesh: telemetry requests every 15–30 min)──┐
                                                           ▼
 powered site:  [repeater/observer node] ──USB──┐   [gateway companion node] ──USB──┐
                                                ▼                                    ▼
                                    Pi: meshcoretomqtt                Pi: Home Assistant (meshcore-ha)
                                       (packet capture)                 + weather bot
                                                                              │
                         mesh ◄── hourly #yeg-wx summary, room-server posts, on-demand replies
```

**Why a second node at the gateway site:** one radio runs one firmware. The site's **repeater/observer** node keeps repeating and capturing packets. A separate **companion** node (indoors next to the Pi, so it needs no winter-proofing) gives Home Assistant and the bot an identity that can request telemetry and send messages. **Check in Phase 0** whether `meshcore-ha` can work through the repeater node's USB connection directly. If it can, the second node is optional.

**Into Home Assistant**
- **`meshcore-ha` integration** (HACS) on the gateway companion node over USB. It exposes remote nodes' telemetry as HA sensors. Confirm which CayenneLPP channels it maps, especially our custom ones (§8.2).
- One HA device per mesh node. Its sensors are the Tier 1–3 metrics, plus derived template sensors (dew point, frost point, wind chill, pressure trend, snow accumulation per 24 h).
- **HA automations** for node-health alerts to your phone: pack voltage low, enclosure humidity rising (leak), tilt changed (mast), node silent for more than 2 polls, brown-out count rising.
- HA's recorder covers short-term history. Add InfluxDB later only if you want long-term weather history.

**Back onto the mesh.** Three ways, from cheapest to most airtime:
1. **On demand, pull only, no background airtime.** Give guests telemetry permission on the nodes, so anyone's companion app can request a node's weather directly. Add a **bot command** (`wx`, `wx <node>`) on a channel, answered by the gateway with the latest readings.
2. **Room server weather log.** The gateway posts an hourly summary to a room server (a "weather" room). Room servers store messages, so users see the history when they log in, and nothing floods the mesh.
3. **Hashtag channel broadcast:** a short hourly summary on a dedicated channel (e.g. `#yeg-wx`), plus **rare event alerts** (heavy snowfall rate, a sharp temperature drop, high wind, a smoke/PM spike).
   - Keep each message to one line (≲ 100 characters).
   - **Agree the channel name, schedule and size with the YEG mesh community first.** Channel messages flood the whole mesh, so they spend everyone's airtime.

**Bot:** start from an existing MeshCore bot framework (e.g. `meshcore-bot`, which already has a packet-capture/MQTT side) or a small Python script with the MeshCore library. Pull the readings from Home Assistant's API, so HA is the single source of truth.

**Custom metrics** (Tier 1 custom items, Tier 3) go into our firmware as extra CayenneLPP channels, so the app, `meshcore-ha` and the bot all see them. Offer them upstream to MeshCore's sensor manager rather than keeping a private fork.

### 8.4 Hardware additions (rev A)
- **On board, on the target's I²C pins:** AHT20, BMP280 **DNP** (fit it only with an SHT45 pod: it shares 0x76 with the BME280 pod). The LIS2DH12 accelerometer was dropped from rev A in Dec 2026.
- **Power metrics come from an INA3221 at 0x42**, which stock MeshCore reads. It sits on a switched rail; its idle draw is a known cost until firmware sleeps it.
- **Sensor pod:** 4-core cable (3V3, GND, SDA, SCL) **through a cable gland to a −40 °C pluggable screw terminal** (3.81 mm MC 1,5 style: Kangnex WJ15EDGRC/WJ15EDGK since Dec 2026, pin-compatible with Phoenix; JST-PH is only rated −25 °C), not M8 connectors. That saves ~$8 per node. Add I²C TVS diodes and series resistors. Add a **solder jumper** for pod power, either always-on or load-switched:
  - *Always-on:* stock firmware sees the sensor.
  - *Switched:* a wet or damaged cable can't hold the bus down and hang boot (the failure mode in the MeshCore PR). Needs our firmware.
  - Firmware also does I²C bus recovery (clock out stuck SDA).
- **Weather meter port** (for the optional Tier 3 add-on kit, not part of the $100 node): screw terminal through a gland, with wind-pulse, rain-pulse and vane-ADC lines, TVS-protected, on spare GPIOs (spare analog-capable pin for the vane).
- **1-wire pad** (DS18B20) with a 4.7 kΩ pull-up, switched.
- **Switched 5 V/12 V auxiliary rail**, DNP on solar boards, for the ultrasonic snow sensor and PM sensor at powered sites.

---

## 9. Phased plan

### Phase 0: prototype on the target we're copying (2–4 weeks, start now to catch this winter)
- Full parts list: [docs/phase0-parts.md](docs/phase0-parts.md)
- Buy: **ProMicro nRF52840 + E22-900M22S on a fakeTec PCB** (this is the target we copy), a 900 MHz antenna, **Nordic PPK2** (power profiler), an SWD probe (J-Link EDU Mini or Pico debugprobe), a **NanoVNA/LiteVNA**, a **tinySA Ultra**, and Li-ion 18650 cells (LG MJ1, for a 1S2P pack) plus two CN3722 charger modules (the rev A charger).
- Pull the ProMicro `variant.h` from both MeshCore and Meshtastic and write **`docs/pinmap.md`**. That file is the contract the schematic must follow. Settle the battery ADC scaling question (§3, rule 5).
- Flash the repeater, companion and room server builds. Measure current in each role.
- Test room server + `set repeat on` and list which repeater features are missing.
- Observer: the fakeTec board over USB to a Pi running `meshcoretomqtt`.
- Reflash drill.
- **Put one fakeTec node outdoors this winter**, on a 1S2P Li-ion pack charged at 200 mA, in a cheap polycarbonate box with a vent. Early real-world cold data beats lab guesses.
- **Sensors:** confirm the MeshCore `ENV_INCLUDE_*` list and the ProMicro target's I²C pins. Build the node with Tier 1 + 2 breakouts and measure each sensor's sleep current. Check whether the INA3221 is left converting continuously. Fit the outdoor node with the SHT45 pod in a radiation shield.
- Gateway: Pi with Home Assistant + `meshcore-ha` on a companion node. Poll the outdoor node over the mesh. Check whether `meshcore-ha` can share the repeater node's USB (§8.3).
- Bot: a `wx` command, plus an hourly post to a weather room server. Hold off on hashtag-channel broadcasts until the community agrees.
- **Exit criteria:** pin map locked, mA per role measured, known room-server gaps, observer working, first cold data, weather in HA and answerable over the mesh.

### Phase 1: firmware decisions (in parallel)
- Stock vs forked room server + repeat.
- Custom metrics module (§8): reset reason and brown-out counts, pack NTC, INA3221, accelerometer, wind/rain pulse counters, vane, snow depth, DS18B20, all as CayenneLPP channels. Plan to upstream it.
- Evaluate ZephCore power numbers.
- Optional: prototype RX duty-cycle.

### Phase 2: custom PCB rev A (4–6 weeks)
- KiCad, 4-layer: **nRF52840 module + E22-900M22S**, wired per `docs/pinmap.md`.
- RF: a 50 Ω coplanar waveguide (CPWG) trace with a via fence to the SMA jack, and a pi-match footprint fitted with 0 Ω links. Follow the nRF module's antenna keep-out.
- Power: 12 V solar or DC → CN3722 (1S Li-ion at 4.13 V and 200 mA, resistor-set; shunts on J10–J12 select 2S LTO) → battery; battery + USB-C → ideal-diode OR → TPS62842 3V3. Hardware low-voltage cutout with hysteresis (TPS3808). An LTO pack carries its own balancer. **Schematic started:** [docs/schematic-revA.md](docs/schematic-revA.md).
- USB-C (native), reset button, SWD Tag-Connect, Qwiic, UART header, DNP QSPI flash, DNP ESP32-C3 + load switch.
- Sensors per §8.4: on-board AHT20, LPS22HB, INA3221 (LIS2DH12 dropped from rev A, Dec 2026). M8 sensor-pod port with a power-mode jumper. Weather-meter port. 1-wire pad. DNP auxiliary 5/12 V rail.
- **BOM gate:** every part rated ≥ −40 °C. X7R/C0G only. No electrolytics. **Complete solar node ≤ $100 CAD at qty 25** ([unit-cost.md](docs/unit-cost.md)): get a real JLCPCB quote before ordering.
- Antenna: build and VNA-tune a DIY ¼-wave ground plane (N chassis jack + brass rod) as the standard antenna. Compare its range with a bought fiberglass collinear.
- SWD pogo-pin jig plus a script that flashes the bootloader.
- Assemble at JLCPCB or PCBWay (5–10 boards). Conformal-coat them.
- **Exit criteria:** current ≤ Phase 0 numbers, all roles boot, stock fakeTec firmware runs unchanged, reflash drill passes.

### Phase 3: enclosure and cold qualification
- Polycarbonate or fiberglass IP67 enclosure, Gore vent, desiccant, cold-rated glands and cable, foam-wrapped pack, panel at 70–90°, N-type bulkhead.
- Run the full §7.6 test matrix and thermal cycling.
- **Winter field soak** (January–February) with telemetry.

### Phase 4: rev B and production
- Fix rev A issues. Decide rev B's radio: a chip-down SX1262, based on volume and RF goals, or the Seeed Wio-SX1262-N module if it can be sourced (see the staged table under "How discrete to go"). The chip-down route needs a budget for a VNA and spectrum-analyzer workflow and certification.
- Rev B's power section is decided (30 Dec 2026): keep the CN3722, add a BQ25185 for USB charging and low-voltage panels, and support a 1S Li-ion pack only. See [§6](#rev-b-power-two-chargers-1s-li-ion-only-decided-30-dec-2026) for the settings and the open items.
- Write the build, flash and deploy docs, including a winter install checklist.

---

## 10. Open questions
1. ~~Power source per site~~ **Decided:** a mix of solar and mains/PoE. Powered sites run the observer.
2. ~~Module vs discrete~~ **Decided:** discrete. Rev A uses certified modules on our PCB. Rev B's radio is chip-down or the Seeed Wio-SX1262-N module (option added 29 Dec 2026).
3. **Room server + repeat:** is stock `set repeat on` good enough, or do we commit to a fork?
4. **Volume:** how many nodes? (Decides whether rev B and certification are worth it.)
5. **Pi placement at powered sites:** is there always a heated indoor spot within USB or UART cable reach of the outdoor node?
6. **Winter access:** can any site be visited in winter, or must every site be fully hands-off from November to March?
7. **Which sites get Tier 3 weather** (wind, snow depth)? Those need a boom or mast space and custom firmware.
8. ~~Where does the data go~~ **Decided:** Home Assistant (`meshcore-ha`) + back onto the mesh (on-demand bot, weather room server, and agreed `#yeg-wx` broadcasts).
9. **Mesh etiquette:** who in the YEG MeshCore community signs off on a broadcast channel name and schedule?
10. ~~Battery vs the $100 limit~~ **Decided, then changed (30 Dec 2026):** one pack, 1S2P Li-ion (≈ $117 with every part priced in Dec 2026; the box and pod cable are not counted), about $17 over the limit (R9). The earlier answer, a Standard 2S1P and an Extended 2S2P LTO pack (≈ $142 and ≈ $183 plus a balancer), now applies to rev A boards only.
11. **Which planned sites need more than two weeks of autonomy?** List the sites that are hard to reach in winter, or are critical backbone links. With one chemistry the options are a larger 1S Li-ion pack on J2 (not sized or priced) or a rev A board with an LTO pack.

## References
- MeshCore FAQ: room server repeat mode — https://docs.meshcore.io/faq/
- MeshCore CLI reference (`set repeat`) — https://github.com/meshcore-dev/MeshCore/wiki/Repeater-&-Room-Server-CLI-Reference
- meshcoretomqtt (observer → MQTT) — https://github.com/Cisien/meshcoretomqtt
- meshcore-packet-capture — https://agessaman.github.io/meshcore-bot/packet-capture/
- DutchMeshCore MQTT observer firmware (ESP32) — https://dutch-meshcore.github.io/DutchMeshCore.nl-MQTT/
- fakeTec PCB (ProMicro + E22, TCXO / non-TCXO variants) — https://github.com/gargomoma/fakeTec_pcb
- Pro Micro nRF52840 pin mapping (RIOT) — https://doc.riot-os.org/boards/pro-micro-nrf52840
- Pro Micro nRF52840 (Zephyr) — https://docs.zephyrproject.org/latest/boards/others/promicro_nrf52840/doc/index.html
- EastMesh power & solar notes — https://wiki.eastmesh.au/power/overview/
- ZephCore — https://github.com/liquidraver/ZephCore
- MeshCore sensor integration (secondary summary, verify against source) — https://deepwiki.com/ripplebiz/MeshCore/8-sensor-integration
- MeshCore Home Assistant integration — https://meshcore-dev.github.io/meshcore-ha/docs/ha/sensors
- meshcore-bot — https://agessaman.github.io/meshcore-bot/
- Meshtastic telemetry sensors — https://meshtastic.org/docs/configuration/module/telemetry/
