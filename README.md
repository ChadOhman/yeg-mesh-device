# yeg-mesh-device

![Rev A board seen from the front at an angle: black solder mask and gold pads](docs/img/yeg-node-revA-angle.jpg)

A very low-power LoRa mesh node for Edmonton. It runs [MeshCore](https://github.com/meshcore-dev/MeshCore) as a companion, repeater or room server (the room server still repeats), feeds an observer at powered sites, reports weather, and survives a −40 °C winter unattended on solar. The target is **under $100 CAD in parts**; the current estimate is about $117 ([unit-cost.md](docs/unit-cost.md)).

The board is a discrete **nRF52840 + SX1262** design, pin-compatible with the ProMicro nRF52840 + E22 ("faketec") target. Stock MeshCore and Meshtastic firmware are meant to run on it unchanged, so it can be reflashed to whatever replaces MeshCore. The one open question is the radio module's TCXO voltage: the G-NiceRF LORA1262 may need a 2.8 V setting where the faketec target sets 1.8 V, which is a one-flag build change ([pinmap.md](docs/pinmap.md)).

**Status:** planning. Phase 0 (prototyping on off-the-shelf faketec boards) is next.

- **Rev A schematic:** drawn and wired in KiCad 9 ([hardware/revA](hardware/revA/), PDF: [yeg-node-revA.pdf](hardware/revA/yeg-node-revA.pdf)). It has 119 parts, each with a footprint, and the electrical rules check passes apart from one intentional warning. It has not been reviewed yet. Notes and open items are in [docs/schematic-revA.md](docs/schematic-revA.md).
- **PCB layout:** placed and routed. On the 4-layer board every net is connected and the layout matches the schematic. DRC lists eight known items, none in the routing: four hole-clearance errors inside the USB-C connector's library footprint, and four warnings that a footprint differs from its library copy ([details](docs/schematic-revA.md#pcb-layout-started)). The board is 69 × 58.3 mm with 2 mm corners (until 12 Dec 2026 it was 112.8 × 86.2 mm, with two on-board 18650 holders; the battery is now always an external pack on connector J2). It is dressed by [style_board.py](hardware/revA/tools/style_board.py): function labels on the front, and on the back a "yeg-node" wordmark, a QR code to this repository, the pin legends of the two field connectors, and an Edmonton skyline with the High Level Bridge under a halftone aurora, all in silkscreen. The routing was reviewed by eye in December 2026. The Gerber, BOM and placement files for JLCPCB are in [hardware/revA/fab](hardware/revA/fab/), written by [gen_fab.py](hardware/revA/tools/gen_fab.py); the [ordering notes](docs/schematic-revA.md#fabrication-files-jlcpcb) list what to check first. Every assembled part has an LCSC number for JLCPCB assembly ([sourcing notes](docs/schematic-revA.md#sourcing-for-jlcpcb-assembly)).

## The board

| Front | Back |
|---|---|
| ![Rev A front: the circuit board with its connectors on the edges](docs/img/yeg-node-revA-front.jpg) | ![Rev A back: the wordmark and a QR code over the Edmonton skyline, the High Level Bridge and a halftone aurora, with pin legends along the bottom](docs/img/yeg-node-revA-back.jpg) |

These are KiCad renders, not photographs: no board has been made yet. They show black solder mask with an ENIG (gold) finish. That is the finish the cost estimate prices since 12 Dec 2026; green mask with leaded HASL would save about $1.74 a board, and the pads would then be tinned silver ([unit-cost.md](docs/unit-cost.md)). [render_board.py](hardware/revA/tools/render_board.py) redraws all three pictures from the board file.

## At a glance

| | |
|---|---|
| MCU / radio | Raytac MDBT50Q-P1MV2 (nRF52840) + G-NiceRF LORA1262-915TCXO (SX1262 with TCXO and internal RF switch), 902–928 MHz |
| Roles | Companion (BLE/USB), repeater, room server + repeat, observer at powered sites |
| Power | ~6 mA average as a repeater. 5 W 12 V-class solar panel, or 12 V DC at powered sites. **LTO (lithium titanate)** cells, which charge down to about −30 °C. The battery is an external pack on connector J2. |
| Variants | **Default:** 1S2P Li-ion, ~2 weeks without sun (estimate), ≈ $117 for the device with every part priced, box and pod cable not counted (target < $100: see [unit-cost.md](docs/unit-cost.md#4-getting-back-under-100)). **LTO variants** for sites that must charge well below 0 °C: 2 cells ≈ $142, 4 cells ≈ $183, plus a balancer not yet priced. One board does both: three shunts select the chemistry. |
| Winter | Every part rated −40 °C, field connectors included. A [PVGIS](https://re.jrc.ec.europa.eu/pvg_tools/en/) simulation over 19 years of Edmonton weather found no day with a flat battery at the planned load. A real winter soak is still to come. |
| Protection | ESD clamps on every cable that leaves the box. Antenna static drain and bonding on every node, arresters at exposed sites ([antenna-protection.md](docs/antenna-protection.md)). |
| Metrics | Node health, outdoor temperature/humidity/pressure (BME280 pod). Optional wind, rain and snow-depth kits. |
| Data | Home Assistant via `meshcore-ha`, and weather published back onto the mesh |

Costs are rough CAD parts estimates at a build of 25. Assembly is priced as JLCPCB Standard PCBA from its published fee table (since 13 Dec 2026: one BOM part cannot be placed on the cheaper Economic service). The base PCB price for the 69 × 58.3 mm board is quoted; its ENIG and black-mask surcharges and the assembly run are not, so the totals are estimates until the order is quoted.

## Documents

| File | What's in it |
|---|---|
| [PLAN.md](PLAN.md) | The full plan: requirements, architecture, roles, observer, power, winter survival, metrics, phases and open questions |
| [docs/pinmap.md](docs/pinmap.md) | nRF52840 pin map derived from the MeshCore and Meshtastic ProMicro variant files. This is the schematic contract. |
| [docs/unit-cost.md](docs/unit-cost.md) | Per-node parts cost for each variant |
| [docs/schematic-revA.md](docs/schematic-revA.md) | Rev A schematic: design decisions, component calculations, open items. The KiCad project is in [hardware/revA](hardware/revA/). |
| [docs/antenna-protection.md](docs/antenna-protection.md) | Antenna static and lightning protection: bonding, arresters, mast grounding, which sites get what |
| [docs/phase0-parts.md](docs/phase0-parts.md) | Phase 0 development parts list and budget, including a lean option |

## Phases

0. **Prototype** on faketec boards. Measure power, set up the Home Assistant gateway, put one node outdoors this winter.
1. **Firmware decisions** (in parallel): the room-server + repeat variant, custom metrics, ZephCore.
2. **Board rev A:** our own PCB with modules, all parts rated −40 °C, under-$100 BOM gate.
3. **Cold qualification:** environmental-chamber test matrix and a January–February winter soak.
4. **Rev B and production:** optionally a chip-down radio or the Seeed Wio-SX1262-N module, plus build and deploy docs.

## Upstream

- [meshcore-dev/MeshCore#4062](https://github.com/meshcore-dev/MeshCore/pull/4062): enable the SHT4X sensor in the ProMicro build, so a future SHT45 outdoor pod works with stock firmware (open)
