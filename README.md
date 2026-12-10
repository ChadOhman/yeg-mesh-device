# yeg-mesh-device

A very low-power LoRa mesh node for Edmonton. It runs [MeshCore](https://github.com/meshcore-dev/MeshCore) as a companion, repeater or room server (the room server still repeats), feeds an observer at powered sites, reports weather, and survives a −40 °C winter unattended on solar. It costs **under $100 CAD in parts**.

The board is a discrete **nRF52840 + SX1262** design, pin-compatible with the ProMicro nRF52840 + E22 ("faketec") target. Stock MeshCore and Meshtastic firmware run on it unchanged, so it can be reflashed to whatever replaces MeshCore.

**Status:** planning. Phase 0 (prototyping on off-the-shelf faketec boards) is next. The rev A schematic is started: [hardware/revA](hardware/revA/), notes in [docs/schematic-revA.md](docs/schematic-revA.md).

## At a glance

| | |
|---|---|
| MCU / radio | Raytac MDBT50Q-1MV2 (nRF52840) + Ebyte E22-900M22S (SX1262 with TCXO), 902–928 MHz |
| Roles | Companion (BLE/USB), repeater, room server + repeat, observer at powered sites |
| Power | ~6 mA average as a repeater. 5 W 12 V-class solar panel, or 12 V DC at powered sites. **LTO (lithium titanate)** cells, which charge down to about −30 °C. |
| Variants | **Standard:** 2 cells, ~5–6 days without sun, ≈ $116 (target < $100: see [unit-cost.md](docs/unit-cost.md#4-getting-back-under-100)). **Extended:** 4 cells, ~11–12 days, ≈ $130. |
| Metrics | Node health, outdoor temperature/humidity/pressure (BME280 pod). Optional wind, rain and snow-depth kits. |
| Data | Home Assistant via `meshcore-ha`, and weather published back onto the mesh |

Costs are rough CAD parts estimates at a build of 25.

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
4. **Rev B and production:** optionally a chip-down radio, plus build and deploy docs.

## Upstream

- [meshcore-dev/MeshCore#4062](https://github.com/meshcore-dev/MeshCore/pull/4062): enable the SHT4X sensor in the ProMicro build, so a future SHT45 outdoor pod works with stock firmware (open)
