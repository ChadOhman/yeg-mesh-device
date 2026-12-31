# Rev A schematic: design notes

The KiCad 9 project is in [hardware/revA/](../hardware/revA/). Open `yeg-node.kicad_pro`. A PDF of every sheet is in [yeg-node-revA.pdf](../hardware/revA/yeg-node-revA.pdf).

**Status: first pass, not yet reviewed.** Every part is placed and wired: each IC or connector sits with its support parts on real wires, and nets that leave a block use power symbols or global labels. Every part has a footprint. Connectivity is generated from `tools/netlist.py`, and the wired version was checked against the earlier label-only netlist (114 nets, identical pin sets).

## How the schematic is built

- [tools/netlist.py](../hardware/revA/tools/netlist.py) is the source of truth: parts, values, and the net on every pin.
- [tools/gen_schematic.py](../hardware/revA/tools/gen_schematic.py) turns it into the `.kicad_sch` files and the custom symbol library `lib/yeg.kicad_sym`. Run `python tools/gen_schematic.py` from `hardware/revA`.
- [tools/gen_footprints.py](../hardware/revA/tools/gen_footprints.py) writes the custom footprints in `lib/yeg.pretty` (see [Footprints](#footprints)).
- Once someone starts editing the schematic by hand in KiCad, stop regenerating it, or their edits will be overwritten.
- [tools/gen_pcb.py](../hardware/revA/tools/gen_pcb.py) created the board once (see [PCB](#pcb-layout-started)). Run it with KiCad's own Python.

**Checks run on this version (KiCad 9.0.4 `kicad-cli`):**
- **Netlist:** 114 nets, none with only one connection. Spot-checked the LoRa, I²C, reset and charger-status nets against [pinmap.md](pinmap.md).
- **ERC:** 1 error, and it is intentional. The two LM66100 outputs are tied together, as in TI's ideal-diode OR circuit, and KiCad flags any two power outputs joined. ERC cannot judge how the same two parts' CE pins are wired: it passed while both were wrongly on GND, which was corrected on 30 Dec 2026 (see [Power path](#power-path-and-low-voltage-cutout)).
- **Warnings that are not design problems:** about 100 "library not in configuration" warnings, because this machine's KiCad has no global symbol library table yet. KiCad offers to create one the first time it opens.

## Sheets

| Sheet | Contents |
|---|---|
| Power | Input, CN3722 charger, battery connector, ideal-diode power path, INA3221, low-voltage cutout, 3V3 buck |
| MCU | Raytac MDBT50Q-P1MV2, USB-C, SWD (Tag-Connect), buttons, LED, enclosure NTC |
| Radio | G-NiceRF LORA1262-915TCXO, side-mount SMA jack |
| Sensors and IO | Load switches, I²C pull-ups, AHT20, pod and add-on connectors, ESP32 and serial pads (not assembled) |

## Decisions made for rev A

### MCU module: Raytac MDBT50Q-P1MV2
- It has FCC/ISED certification, and KiCad has an official symbol and footprint for it. All 48 GPIOs are broken out, so every pin in [pinmap.md](pinmap.md) is reachable.
- It's the PCB-antenna version. It replaced the chip-antenna MDBT50Q-1MV2 in Dec 2026: the same footprint, pinout and FCC/IC grant (FCC ID SH6MDBT50Q), at US$7.75 instead of US$18.55 at JLCPCB ([unit-cost.md](unit-cost.md)). The PCB antenna has less Bluetooth range; LoRa is unaffected. Raytac's one spec and footprint guide cover both versions, so the antenna keep-out at the board's top edge is unchanged.
- **Supply:** VDD and VDDH are both on 3V3, which is the module's normal-voltage mode. Its internal DC/DC regulator is used, and DCCH is not connected.

### Charger: CN3722, set by resistors, not BQ25798
- **Why it changed:** the BQ25798 can only be set to LTO voltages over I²C. It also returns to its defaults about 40 s after firmware stops talking to it, and stock MeshCore and Meshtastic never talk to it. With stock firmware the pack would only charge to 4.2 V.
- **What the CN3722 does instead:** its charge voltage is set by resistors, so any firmware gets a full charge. It has MPPT, works at −40 °C, and costs well under $1.
- **Power telemetry:** stock MeshCore reads an INA3221 at 0x42, so one is fitted ([§ Power monitor](#power-monitor)).

**Battery: 1S Li-ion by default, 2S LTO as a build variant (Dec 2026).** LTO cells are hard to find and expensive. YYC Mesh ([cold-weather charging](https://yycmesh.com/blog/cold-weather-charging)) has run plain 18650 and LiPo packs on solar nRF52 nodes through two winters near −40 °C with no failures; a cell tested after two winters was still within its rated internal resistance. They put it down mainly to **low charge current (under 0.1 C, usually under 0.05 C)**, charging only in the warmest part of the day, and passive solar gain in the enclosure. So the default build charges a 1S Li-ion pack (1S2P 18650, about 7 Ah) at 200 mA, about 0.03 C. The LTO pack stays as a variant for sites that can't be visited for months. **Since 12 Dec 2026 every board does both:** three 2-pin headers set the chemistry. With no shunts (the small caps that join two pins) it is the Li-ion build; with a shunt on each of J10, J11 and J12 it is the LTO build. Each shunt puts one extra resistor in parallel with a fixed one (J11 through a MOSFET), so the Li-ion values are untouched:

| Header | Sets | No shunt: 1S Li-ion (default) | Shunt fitted: 2S LTO | Extra resistor |
|---|---|---|---|---|
| J10 "LTO V" | Charge voltage | R5 470 kΩ alone: 4.13 V | R42 across R5: 5.33 V | R42 665 kΩ 0402 (C56583) |
| J11 "LTO I" | Charge current | R3 1 Ω alone: 200 mA | Q2 on, R43 across R3: about 0.94 A | R43 0.2 Ω 1206, 0.5 W (C160920), switched by Q2 AO3401A (C15127) |
| J12 "LTO OFF" | Low-voltage cutout | R18 68 kΩ alone: 3.19 V / 3.49 V | R44 across R18: 4.14 V / 4.52 V | R44 200 kΩ 0402 (C25764) |

- **Headers:** hanxia HX PZ2.54-1x2P ZZ (C32713268), 2.54 mm, −40 to +105 °C, 3 A, fitted by JLCPCB. Shunts are bought loose (BOOMELE C100114, about a cent each); a Li-ion node needs none.
- **Why three separate headers, not one 2×3 block:** on a block, a shunt fitted the wrong way joins pins from two different settings. Some of those mistakes short VBAT to GND or raise the Li-ion charge voltage. The three headers sit apart, so a shunt can only ever join its own pair.
- **Failing safe:** a missing or loose shunt gives the Li-ion setting for that line. On an LTO pack that means a lower charge voltage, a lower current or an earlier cutout, all harmless. **The one dangerous mistake is a shunt on J10 with a Li-ion pack on J2:** it would be charged to 5.33 V. The silkscreen on the back says "LI-ION PACK: NO SHUNTS ON J10-J12"; the front has no room for it beside the headers, where the labels read only LTO OFF, LTO V and LTO I.
- **Charge current goes through a MOSFET, not the shunt:** the LTO branch carries about 0.75 A, and there was no room for a header beside R3 with full-width tracks. So Q2 (AO3401A P-MOSFET, source on CHG_CSP, Rds(on) about 60 mΩ) and R43 sit right next to R3, and J11 only pulls Q2's gate to GND. R45 (1 MΩ, gate to source) holds Q2 off with J11 open. Q2's body diode points toward CHG_CSP, which is never more than 200 mV above VBAT, so it never conducts. With a shunt on J11, R45 draws about 5 µA from the pack.
- **Where they are:** J10 and J12 sit together above J7, near the cutout; J11 sits beside the old SW2 spot, close to Q2. SW2 (reset) moved to the open area at about (144.5, 136) to make room for Q2 and R43 beside R3. R42 sits at R5 and R44 at R18, so the long tracks to the headers hang off the far side of a 665 kΩ or 200 kΩ resistor, not off the sensitive feedback and sense nodes themselves.

| Setting | 1S Li-ion (default) | 2S LTO (variant) | Calculation |
|---|---|---|---|
| Charge voltage | **4.13 V** | **5.33 V** (2.67 V per cell) | 2.416 V × (1 + R4/R5) + 50 nA × R4, with R4 = 330 kΩ and R5 = 470 kΩ (LTO: R5 ∥ R42 = 275 kΩ). Li-ion stops just under 4.2 V: gentler on a cell charged in the cold, and margin for the CN3722's ±1 %. |
| Overvoltage trip | 4.46 V | 5.76 V (2.88 V per cell) | 1.08 × VREG |
| Charge current | **200 mA** (about 0.03 C into 7 Ah) | **about 0.94 A** | 200 mV / R3 (LTO: R3 ∥ (R43 + Q2's Rds(on) + tracks, about 0.27 Ω)). 200 mA is about 0.8 W into the pack, several times the node's daily use, so a short winter day still refills it. |
| Trickle charge | 30 mA below 2.75 V | about 140 mA below 3.56 V | 15 % of ICH, below 66.7 % of VREG |
| Termination / recharge | 19 mA / 3.96 V | about 90 mA / 5.11 V | 9.5 % of ICH / 95.8 % of VREG |
| MPPT, JP1 open (solar) | **16.6 V** at 25 °C | 1.04 V × (1 + 1.02M/68k), R6 + R7 = 2 × 510 kΩ. The −0.4 %/°C tempco tracks a panel's Vmp in the cold. |
| MPPT, JP1 closed (12 V DC) | 8.8 V | 1.04 V × (1 + 510k/68k). This must stay below the DC supply voltage, or the charger won't start. |

**Consequences for the plan:**
- **Input is 7.5–24 V only.** The CN3722's UVLO is about 6 V, so a 6 V panel won't work. Use a **12 V-class panel (Vmp about 17 V)**. At powered sites, use **12 V DC** from the PoE splitter or an adapter, with JP1 closed.
- **USB-C powers the node and never charges the battery.** It reaches the node through the second ideal diode, and handles programming and the Pi observer link. Until 30 Dec 2026 the two ideal diodes were wired so that they joined USB to the pack; the netlist, schematic, board and fab files are corrected, and nothing is bench-tested. On an LTO build the node can drop out while USB is connected and the pack is within about 0.25 V of the USB voltage: see [Power path](#power-path-and-low-voltage-cutout).
- **Choose a panel whose cold Voc stays below 26 V: a rated Voc of about 21 V or less.** The limit is the 26 V rating of the INA3221's inputs. Voc at −40 °C is the rated Voc (at 25 °C) × (1 + 65 × the panel's Voc temperature coefficient), so read that coefficient off the panel's data sheet:

  | Rated Voc | at 0.28 %/°C | at 0.30 %/°C | at 0.35 %/°C | at 0.40 %/°C |
  |---|---|---|---|---|
  | 20.0 V | 23.6 V | 23.9 V | 24.6 V | 25.2 V |
  | 21.0 V | 24.8 V | 25.1 V | 25.8 V | 26.5 V |
  | 21.6 V | 25.5 V | 25.8 V | 26.5 V | 27.2 V |
  | 22.5 V | 26.6 V | 26.9 V | 27.6 V | 28.4 V |

  A panel rated 21 V stays under 26 V for a coefficient up to about 0.36 %/°C; at 0.40 %/°C the rated Voc has to be about 20.6 V or less. Until 30 Dec 2026 this note allowed 21.6 V, on a rise of "about 20 %". That holds only for 0.31 %/°C or less, and with no margin. One data sheet read for this check, Solarland's SLP010S-12U (rated Voc 20.04 V), gives −(80 ± 10) mV/°C, about 0.40 %/°C: that panel reaches about 25.2 V, or 25.9 V at the top of its tolerance, and fits.
- **Battery drain from the charger at night** is about 5–15 µA into the BAT pin plus 12 µA through the feedback divider. That is under 1 mAh/day, against about 144 mAh/day for the node.
  - **D5 makes that true.** Before Dec 2026, D1 sat only at the panel input. At night Q1's body diode then fed the pack back through R3 and L1 to VCHG, at about VBAT − 0.6 V. That powered the CN3722's VCC (up to 1.55 mA if it stays awake, which the datasheet doesn't settle), plus the MPPT divider and R41.
  - D5 (SS34) now sits in series between Q1's drain and the L1/D2 node, as in the CN3722 datasheet's Figure 1. It blocks that path. It costs about 0.45 V at 1 A, roughly 5 % of charge power, which the winter energy margin covers easily.
  - D1 stays at the input: it keeps a reversed panel from pulling VCC below −0.3 V.
  - **R41 (20 kΩ, VCHG to GND)** follows the datasheet's application circuit. It bleeds D1/D5 reverse leakage off VCC so the chip sees no input at night. It wastes about 0.85 mA at 17 V in daylight only.

**Charger temperature input (TEMP):**
- **Fitted by default:** a fixed 10 kΩ (R9), so the charger never stops for temperature.
- **Why not a plain NTC:** with one, the charger would stop charging below about 0 °C, which is useless in Edmonton.
- **Why not a tuned NTC network:** the TEMP pull-up current varies ±25 %. A network tuned for −30 °C would put the hot cutoff anywhere from about 36 to 61 °C, and a sunny summer enclosure could stop charging.
- **Why this is acceptable:** with Li-ion, the charge rate is about 0.03 C, inside the range YYC Mesh found safe through two winters; a thermistor cutoff would block charging for months at a time. LTO, the variant, tolerates cold charging outright.
- **Option:** a pack NTC can still be used by fitting R10 (0 Ω) and R11 (27 kΩ in parallel) and removing R9.
- **Phase 0 action:** measure real enclosure temperatures and decide.

### Power path and low-voltage cutout
- **Power path:** two LM66100 ideal diodes, U2 from the battery and U3 from USB VBUS, OR the two sources into `VSYS`, which feeds the cutout and the buck. Each part's CE pin goes to the other source: U2's to VBUS, U3's to VBAT. That is TI's two-supply circuit (data sheet SLVSEZ8A, section 9.2.1, figure 15), which "ties the CE of each device to the opposite power source". R46 (10 kΩ) pulls VBUS to GND.
- **How it switches (from the data sheet's limits, not measured):** a part turns on when its CE is 80 to 250 mV below its own input (150 mV typical), and off when CE is 0 to 80 mV above it (35 mV typical). So U3 carries the node while USB is more than 0.25 V above the pack, and U2 while the pack is more than 0.25 V above USB. By those limits one part is off before the other turns on, so the two sources are never joined through two switches. A part that is off leaks at most 2.7 µA from its output to its input (−40 to 85 °C).
- **Why R46:** TI's pin table says not to leave CE floating. With USB unplugged, U3's leakage and C18 (4.7 µF) would hold VBUS, and so U2's CE, near the pack voltage, and a sag in the pack could turn U2 off. 10 kΩ keeps VBUS within about 30 mV of GND against that leakage and draws 0.5 mA from USB when it is plugged in. With no pack fitted, R14 + R15 (300 kΩ to GND) hold VBAT, and so U3's CE, below about 1 V.
- **Between the two, the node runs through a body diode.** When the sources are within that 0.25 V of each other, both parts can be off. The node is then fed from the higher source through a body diode: 0.5 V typical and 1.1 V maximum at 10 mA, more at transmit current. TI names this as the circuit's shortcoming in section 9.2.2. What it means here, calculated and not measured:
  - **Li-ion pack:** the pack charges to 4.13 V, so USB has to sag below about 4.4 V at the board to come within 0.25 V of it. With a USB source in its normal range, U3 is on and the pack is isolated.
  - **Plugging and unplugging USB:** the handover passes through the diode. Plugging in takes microseconds. Unplugging takes up to about 3 ms: R46 has to pull VBUS 0.25 V below the pack before U2 turns on (R46 × C18 = 47 ms). For that time `VSYS` is the pack voltage less a diode drop, so with a Li-ion pack below about 3.7 V the 3.19 V cutout may trip and the node restarts.
  - **LTO pack:** a 2S LTO pack runs between its 4.14 V cutout and its 5.33 V charge voltage, a range with USB's 5 V in it. On an LTO build with USB connected, being within 0.25 V is therefore a normal state, not a moment in a handover. `VSYS` is then about 0.5 V below the higher source, about 4.5 V from 5.0 V, against a cutout of 4.14 V falling and 4.52 V rising. A low USB voltage, transmit current or cold can take it below 4.14 V: the node drops out, and may cycle. No current flows between the sources and nothing is overstressed. **On an LTO build, unplug the pack while working over USB** (with no pack, U3 is fully on), or unplug USB.
- **Not used:** TI's figure 17 circuit (section 9.2.2) answers that shortcoming with "the status output from the priority supply and a pull up resistor", so that both parts switch over together. It is not used here because its wiring could not be confirmed: the figure could not be read from the data sheet's text, and the text does not say whether ST still pulls low when that part's own input is at 0 V (USB unplugged), which the circuit would depend on. A power multiplexer with a priority input is the candidate for rev B. TI's series resistor into each CE pin, for reverse-polarity protection, is also left out: the charger and the INA3221 sit on VBAT unprotected, so it would protect nothing by itself.
- **Before 30 Dec 2026** both CE pins were on GND. Section 8.3.1 gives that wiring for "a stand-alone, always on application": each part was on whenever its input was present and conducted in both directions. USB and the pack were joined through U3 and U2 (79 mΩ typical each at 5 V), the 0.1 Ω shunt R13 and the two fuses, so USB pushed a Li-ion pack toward 5 V, past its 4.13 V charge voltage. No board was built that way. Fab files from before that date must not be used.
- **On the board:** `tools/fix_power_path_ce.py` made the change on the routed board. R46 is at (132.8, 126.9), beside VBUS's track on the back. Pin 2 of U2 and of U3, and R46, each get a new GND via; the two GND vias that sat beside the CE pads are gone. U3's CE reaches the VBAT via that was already there through a 0.5 mm via and 2.1 mm of track on the back. U2's CE reaches VBUS's track by a 9.8 mm route through three vias. No other part, track or via moved, and DRC lists the same eight items as before.
- **Cutout:** a TPS3808G01 (the 2 × 2 mm WSON-6 DRV package since Dec 2026; the SOT-23 version was out of stock) watches `VSYS`. Its open-drain RESET drives the buck's EN directly, so below the threshold the whole node is off.
- **Resistors:** R17 510 kΩ, R18 68 kΩ (LTO: R44 200 kΩ in parallel through J12), hysteresis R19 4.7 MΩ (0603: the no-fee JLCPCB part comes only in that size), pull-up R20 1 MΩ. Before Dec 11 2026 these were 1.5 MΩ / 200 kΩ / 13.7 MΩ (3.16 V / 3.49 V); they were changed to JLCPCB Basic and Promotional values to drop feeder fees.

| | Calculated |
|---|---|
| Turns off when VSYS falls below | **3.19 V** (1S Li-ion, J12 open); 4.14 V for LTO (shunt on J12) |
| Turns back on when VSYS rises above | **3.49 V**; 4.52 V for LTO |
| Divider current | about 6 µA |
| Current while cut out | about 5 µA through the pull-up, plus the TPS3808's 2.4 µA |

The cutout also protects unprotected Li-ion cells from over-discharge: 3.19 V is well above a cell's 2.5–3.0 V limit, with margin for cold sag under transmit. The LTO variant's pack has its own 2S balancer board for cell balancing.

### Battery: an external pack on J2 (on-board 18650 holders tried 11 to 12 Dec 2026)
- **Now (12 Dec 2026):** the battery is always an external pack plugged into **J2**, the keyed 3-pin Molex Micro-Fit 3.0 connector (pack +, GND, NTC), which JLCPCB fits on every board. The default pack is 1S2P Li-ion 18650 (two LG MJ1); the 2S LTO variants are unchanged. Chemistry is still set by the shunts on J10-J12 (no shunts = Li-ion). A built pack with a Micro-Fit lead is needed for every node again, Li-ion ones included: the cells are welded with nickel strip, or sit in an off-board holder, and the lead is a Micro-Fit 43645-0300 housing with crimps.
- **What was tried:** on 11 Dec 2026 two HanElectricity BH-18650-3 holders (BT1, BT2, LCSC C49118397, −40 to +80 °C, through-hole) went on a battery column on the right of the board, both in parallel on VBAT_PACK (1S2P) ahead of F1, with a 0.4 mm feed track about 133 mm long to J2 pin 1. The column, then a shelf that squared off the outline (12 Dec 2026), made the board 112.8 × 86.2 mm. The holders saved the nickel strip and the pack lead, and let cells swap in seconds in the field.
- **Reversed 12 Dec 2026:** the owner decided to remove the holders. Gone from the design: BT1 and BT2, the mounting holes H6 and H7 that held the foot of the column, the feed track, the shelf with its row of GND stitching vias, and everything drawn on the shelf and column. The board is the circuit area only, 69 × 58.3 mm with 2 mm corners: 40.2 cm² against 97.2 cm², about 41% of the old area. No part or route in the circuit area moved, and H2-H5 and the bond hole H1 stay where they were.
- **The cells-and-pack hazard is gone:** the holders were in parallel with J2, so cells and a pack could not be fitted together, and the cells had to be inserted at the same charge. With no holders on the board neither rule applies. The remaining chemistry hazard is the J10 shunt with a Li-ion pack on J2 (see *Failing safe* above).
- **Temperature:** the charger's temperature input uses the fixed R9 by default, and firmware reads TH1 on the board. TH1 no longer sits a few centimetres from the cells, as it did with the holders, so it reads the board, not the pack. A pack's own NTC comes in on J2 pin 3 (BAT_NTC).
- **Cost:** the holders (US$0.56) and a bigger PCB (about US$1.70 more, estimated) against the nickel strip and battery lead they saved had come to about 0.70 CAD more a device. Taking them out is roughly cost-neutral, about 0.26 CAD more a device: 1.01 less for the smaller PCB (US$37.50 for 25 quoted for 69 × 58.3 mm, against US$55.00 for the larger board; the ENIG and black-mask surcharges are not re-quoted, so this is an upper bound), 0.81 less for the holders, 2.08 more for the nickel strip and lead. The change is for board size, not cost ([unit-cost.md](unit-cost.md)).

### 3V3 buck: TPS62842DGR
- The TPS62840 family's HVSSOP-8 (DGR) version, chosen in Dec 2026 for cost and stock (US$0.51 against US$3.79 for the TPS62840DLC at JLCPCB). Same 60 nA quiescent current, 750 mA and 1.8–6.5 V input. It has a MODE pin but no STOP pin.
- VSET is 52.3 kΩ, which gives 3.3 V on the TPS62842DGR (TPS62840 datasheet, table 1, TPS62842DGR column; its range is 1.8–3.6 V).
- The inductor is 2.2 µH and the output capacitor 22 µF, from the datasheet's recommended combinations.
- MODE is tied low (power-save). Pin 7 is NC. The exposed pad and pin 8 are GND, with two 0.3 mm vias in the pad to the ground plane.
- Its quiescent current is 60 nA. The input range of 1.8–6.5 V covers a 1S Li-ion pack, the 2S LTO variant and USB. Below about 3.4 V on VSYS it runs at 100 % duty, so 3V3 follows the pack down to the 3.19 V cutout (3.1 V or so on the rail); the nRF52840 and E22 both run there.

### Power monitor
The INA3221 is at **0x42** (A0 to SDA), as [pinmap.md §4](pinmap.md) requires. Its shunts are 0.1 Ω each.

| Channel | Measures | Shunt |
|---|---|---|
| 1 | Input (panel or DC) current and voltage | R1 |
| 2 | Battery current, both directions | R13 |
| 3 | System load (VSYS) | R16 |

- **Known cost:** the INA3221 draws about 350 µA while running, and stock firmware never puts it to sleep. It sits on the switched `3V3_SW` rail.
- **Upstream fix:** [meshcore-dev/MeshCore#4017](https://github.com/meshcore-dev/MeshCore/pull/4017) (open) sleeps power monitors between reads, which would fix this.
- **Phase 0 action:** measure the real cost.

### Switched rails: three TPS22917s

| Rail | Enable | Default | Feeds |
|---|---|---|---|
| `3V3_SW` | P0.13 | Off until firmware drives it high. Both stock firmwares do. | INA3221, AHT20, I²C pull-ups, enclosure NTC |
| `POD_3V3` | P1.03 | **On** (1 MΩ pull-up), so stock firmware sees the BME280 pod | Outdoor sensor pod |
| `AUX_3V3` | P1.08 | Off | Tier 3 add-on kits, which need custom firmware anyway |

The wind and rain pull-ups go to the always-on 3V3, so pulses are counted even while the aux rail is off.

### ESP32 and serial / expansion: bare pads
- **J8 (ESP32) is a vertical 2.54 mm pin header fitted by JLCPCB** (hanxia HX PZ2.54-1x5P ZZ, C32713271, −40 to +105 °C) since 12 Dec 2026; it was bare pads. Dupont leads go to the ESP32 at sites that use one.
- At a site that needs one, solder in a pin header, plug in Dupont leads, or solder wires straight to the pads.
- **J9 (serial/expansion) was dropped in Dec 2026** to free routing space around the nRF52840 once the inner layers became planes only. Its pins (P0.04, P0.06, P0.08, P0.28) are now unused. USB serial covers the observer link, and SWD (J4) covers debugging.
- They sit inside the enclosure, so they need no ESD protection beyond what the MCU already has.

### No real-time clock or accelerometer (removed 11 Dec 2026)
The RV-3028-C7 RTC (with its pack-fed backup divider) and the LIS2DH12 accelerometer were removed from the schematic and board to cut cost. The mesh sets the time after a cutout, and tilt/tamper detection is dropped. P0.16, the accelerometer interrupt, is now unused. The old design is in the git history (before 11 Dec 2026) if a later revision wants them back.

### Field connector protection
- **Panel input (J1): U19, TI TVS2700** flat-clamp TVS (WSON-6 2×2 mm, LCSC C523797), right at the terminal. It has a 27 V standoff, breaks down at 29.3–33.9 V, and clamps at 34.1 V max with 40 A 8/20 µs. It is rated IEC 61000-4-2 level 4 and −40 to +125 °C (TI SLVSED6A).
  - The standoff covers the panel rule already in place (cold Voc below 26 V). The CN3722 (30 V abs max) sits behind D1 and 20 µF, which soak up the few volts of overshoot during a surge.
  - It is unidirectional, so a reversed panel is clamped near −0.5 V. Its DC forward rating is 500 mA, and a 5 W panel's short-circuit current is about 0.3 A. D1 already blocks reverse current into the charger.
  - TI asks for input slew below 2.5 V/µs, or the device clamps briefly. The panel charging the input capacitors through D1 rises at well under 0.1 V/µs.
- **INA3221 channel 1 (R39, R40, C30).** Its IN+1/IN−1 pins were wired straight to the panel cable, and they are rated only −0.3 to 26 V per pin. Following TI's guidance (SBOS576 §7.4.3), each input now has a 10 Ω series resistor, and a 100 nF differential capacitor sits across them. TI states that 10 Ω per input protects against dV/dt overstress up to the 26 V rating. The 10 µA input bias current gives a 0.1 mV error, which is negligible. A full-energy surge still drives the input above 26 V for microseconds through 10 Ω; that residual risk is accepted.
- **Pod cable (J6): U16, SRV05-4** (SOT-23-6, LCSC C7420376) on POD_3V3, SDA and SCL. It is the same part as U8 on USB: 5 V working voltage, 6 V breakdown, 80 W 8/20 µs, IEC 61000-4-2 and -4-5, about 1 pF per line, −55 to +125 °C (LCSC listing). 1 pF barely loads the I²C bus on a cable run.
  - **Its VDD pin (5) is left open on purpose.** Tied to a rail, its steering diodes would feed the always-on I²C and WIND/RAIN pull-ups into the switched POD_3V3 and AUX_3V3 rails, powering a pod that is meant to be off and dragging the bus. Left open, each line clamps through a steering diode and the part's internal 6 V zener to GND.
  - **Why SRV05-4 and not TPD4E05U06 (changed 11 Dec 2026):** the TI part (USON-10) is leadless, so JLCPCB X-rays it, at about 0.70 CAD per chip per board, and it carries a US$3.07 setup fee; the SRV05-4 is leaded, already on the board and fee-free. The swap saves about 2.30 CAD a device and doubles the surge rating (80 W against 40 W), for 1 pF instead of 0.5 pF.
  - Each chip's GND pin has its own via to the In1 ground plane right beside it (the area is too busy for the top pour to reach it).
- **Add-on cable (J7): U17 and U18**, two more SRV05-4s with VDD open, cover all six live lines (AUX_3V3, WIND, RAIN, VANE_PWR, VANE_ADC, ONEWIRE). U8, U16, U17 and U18 are now one part number.
- **Not protected on purpose:**
  - USB already has U8: an SRV05-4 (C7420376) since Dec 11 2026, pin-compatible with the USBLC6-2SC6 it replaced (C7519, which had 25 in stock). D+ and D− each use two of its four channels, joined on the board.
  - The battery connector (J2) and the J8 pads stay inside the enclosure.
  - The SMA antenna port has no ESD part, because a clamp diode would load the +22 dBm RF signal. It is protected outside the board instead; see [antenna-protection.md](antenna-protection.md). The board's part of that plan is in the schematic: **L3** (100 nH shunt inductor, RF_ANT to GND beside J5) drains static from the radiator, and **H1** (plated M3 hole on GND near the field connectors) is wired to the bulkhead's ground lug.
- **Layout:** place each clamp at its connector, with the shortest path to the ground plane, before the trace reaches anything else.

### Radio
- **U9 is the G-NiceRF LORA1262-915TCXO (LCSC C5356643) since 11 Dec 2026**, in place of the Ebyte E22-900M22S. The E22 is not on JLCPCB or LCSC at all (the C411293 number used before does not exist), so it could only be bought elsewhere and hand-soldered. The NiceRF module is an SX1262 with a TCXO, rated −40 to +85 °C, 1.8–3.7 V, 22 dBm, 16 × 16 mm (NiceRF product page); 2,783 in stock at US$7.34.
- The radio's RF switch is inside the module (no TXEN/RXEN pins), which suits the firmwares' "DIO2 as RF switch" setting. P0.17, the E22's RXEN in the faketec target, is unused. See [pinmap.md](pinmap.md) for the TCXO voltage question.
- NSS has a 100 kΩ pull-up, so the radio stays deselected while the MCU boots.
- The antenna port is a side-mount SMA jack on the top edge (J5, BAT Wireless BWSMA-KE-P001, LCSC C496550, −45 to +85 °C, since 29 Dec 2026), with an SMA-male pigtail to an N bulkhead on the enclosure. It replaced the vertical through-hole BWSMA-KE-Z001 (C496549). The jack sticks out 9.5 mm past the board edge and hangs about 1.2 mm below the board, so leave room for both in the enclosure. An SMA screws on and survives hundreds of matings; a u.FL is rated for about 30 and can pop off under vibration.

## Pin numbers taken from sources other than a manufacturer datasheet

| Part | Source | Status |
|---|---|---|
| LORA1262-915TCXO (since 11 Dec 2026) | JLCPCB/LCSC's EasyEDA symbol for C5356643 and NiceRF's LoRa1262 pin table (product page) agree: 1 GND, 2 MISO, 3 MOSI, 4 SCK, 5 NSS, 6 NRESET, 7 NC, 8 GND, 9 ANT, 10 GND, 11 DIO3, 12 NC, 13 VCC, 14 NC, 15 DIO1, 16 BUSY | NiceRF's datasheet PDF could not be read; check it against these when it can. |
| E22-900M22S (replaced 11 Dec 2026) | Four independent public KiCad symbols agree (e.g. tanmatsu-hardware, magetastic); checked against Ebyte's pin table on the [product page](https://www.cdebyte.com/products/E22-900M22S/2) | All signal pins match, and they match the pin table in Ebyte's E22-M series user manual (section 3.2, checked Dec 2026). Pin 12 was the only conflict: the product page lists it as NRST ("module reset pin, low reset"), but the manual and the symbols say GND. It stays unconnected, which is safe either way: pin 15 drives reset, and nine other pads are ground. |
| TPS62842 DGR, CN3722, AHT20 | Manufacturer datasheets (AHT20: table 5) | — |

## Footprints

Every symbol pin has a matching pad (checked by script for all three parts below). The project's `fp-lib-table` registers `lib/yeg.pretty` as `yeg`.

| Part | Footprint | Source of the dimensions |
|---|---|---|
| TPS62842DGR | KiCad stock `Package_SO:MSOP-8-1EP_3x3mm_P0.65mm_EP1.5x1.8mm` | 3 × 3 mm HVSSOP-8, 0.65 mm pitch. The 1.5 × 1.8 mm exposed pad matches JLCPCB's land pattern for C2873354. Two 0.6/0.3 mm board vias in the exposed pad tie it to ground; until 12 Dec 2026 the `_ThermalVias` variant put four 0.2 mm holes there instead. Pinout from the TPS62840 datasheet pin table (DGR column): 1 VOS, 2 SW, 3 MODE, 4 VSET, 5 EN, 6 VIN, 7 NC, 8 GND, 9 pad |
| TPS3808G01DRV | KiCad stock `Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm` | 2 × 2 mm WSON-6. Pinout from the TPS3808 datasheet pin table (WSON column): 1 VDD, 2 SENSE, 3 CT, 4 MR, 5 GND, 6 RESET, 7 pad. On the board the exposed pad is 0.94 mm wide, not the library's 1.0 mm (12 Dec 2026), which puts it 0.23 mm from the pins; U19 (TVS2700) uses the same footprint with the same change |
| AHT20 | `yeg:Aosong_AHT20_DFN-6_3x3mm_P1.0mm` | Aosong datasheet V1.0, fig. 8: 0.8 × 0.5 mm pads, 1.0 mm pitch, rows 2.0 mm apart. **No centre pad** (fig. 1 bottom view), so the similar 3 × 3 mm Si7020 footprint would be wrong. Pin 1 top-left, counter-clockwise (table 5). |
| LORA1262-915TCXO | `yeg:NiceRF_LORA1262` | 16 × 16 mm body, 16 castellated pads at 2.00 mm pitch, 8 on each of two opposite edges, rows 16.0 mm apart (centres on the body edge). Lands 2.0 × 1.2 mm, 1 mm outside the body, taken from JLCPCB/LCSC's EasyEDA footprint for C5356643. Pin 1 top-left, 1–8 down the left edge and 9–16 up the right, top view. Placed at 90° (since 29 Dec 2026; −90° before) so ANT (pin 9) is at the top right, straight behind the SMA jack. **Still to do:** check against NiceRF's dimension drawing and lay a real module on a 1:1 print. |
| BWSMA-KE-P001 (J5) | `yeg:SMA_BWSMA-KE-P001_EdgeMount` | From BAT Wireless's drawing: four 0.9 mm square legs, 4 mm long, at ±2.55 mm; a 1.7 mm slot for the board; a 0.95 mm centre pin level with the top legs. Lands 4.1 mm long, starting 0.3 mm in from the board edge: signal 1.5 mm wide on top, ground 1.4 mm wide on both sides. **The datasheet gives no recommended land pattern, so these lands are derived from the drawing.** Lay a real jack on a 1:1 print before ordering. |
| E22-900M22S (replaced 11 Dec 2026) | `yeg:Ebyte_E22-900M22S` | 14 × 20 mm body, 22 castellated pads at 1.27 mm pitch on the long edges, pads 1–3 and 20–22 grouped at one end. Pad positions checked against Ebyte's dimension drawing on the product page's Pin Definition tab, and again (Dec 2026) against the E22-M series user manual, section 3.2: pads 1/22 centred 1.00 mm from one end and 11/12 2.00 mm from the other, 1.27 mm pitch, 5.57 mm between pads 3–4 and 19–20, all matching. The module's pads are 0.8 mm wide × 0.9 mm deep (bottom); our lands are 2.0 × 0.9 mm centred on the body edge, so they cover the module pad and leave 1 mm outside for the fillet. Pin 1 is at the bottom-right in the manual's top view, with numbering running counter-clockwise; this matches the footprint and its silkscreen pin-1 mark. The module is 3.0 mm tall. |

The AHT20 datasheet also sets its supply filter: 330–390 Ω and 10 µF. R32 and C24 now use 330 Ω and 10 µF.

## Sourcing for JLCPCB assembly

Every assembled part carries an **LCSC** field, set in `netlist.py` (`LCSC_BY_VALUE` for resistors and capacitors, `LCSC_BY_REF` for the rest). The generator stops if a fitted part has none. Numbers were looked up in December 2026 in the JLC parts index and on LCSC/JLCPCB listings, and every choice is rated −40 °C or lower.

- **J6 (pod) is the Kangnex WJ15EDGRC-3.81-04P (LCSC C7245)** since 11 Dec 2026, assembled by JLCPCB. It replaced the hand-soldered Phoenix MC 1,5/4-G-3,81 (not on LCSC) and is pin-compatible; its footprint (yeg:Kangnex_WJ15EDGRC-3.81-04P) is the Phoenix one with the drill opened from 1.2 to 1.3 mm for Kangnex's 1.26 mm hole. Its screw plug, WJ15EDGK-3.81-04P (C7244), is bought loose. J4 (Tag-Connect), JP1 and H1 are board features with no part.
- **Low stock when checked:** L1 SRN6045TA-330M (C2044311, about 44). Check it in the BOM upload; the alternative is a Bourns SRN6045-330M. (U6 was the TPS62840DLCR with 27 in stock until Dec 2026; see below.) Not an option for U6: the TPS62840 in its BGA package (C2071139), which needs a new footprint.
- **Changed for the cold:** SW1/SW2 are now C&K PTS810SJG250SMTRLFS (C221895, −40 to +85 °C). The TL3342 they replace is rated only −20 °C.
- **Radio:** U9 is the G-NiceRF LORA1262-915TCXO (C5356643), in stock at JLCPCB. **TH1 and L3 were swapped (11 Dec 2026)** for parts in JLCPCB's assembly library: TH1 is now KUU KNTC0402/10KF3950 (C41366926; 10 kΩ, B 3950, ±1 %, −40 to +125 °C) and L3 the Chilisin CS0603-R10J-S (C142168; 100 nH wire-wound, self-resonance 1.4 GHz). The BOM generator now writes one line per LCSC number, because JLCPCB rejects the same part on two lines.
- **Module:** U7 is the Raytac MDBT50Q-P1MV2 (C5119772), a JLCPCB pre-order part (none in stock in Dec 2026, about 9 days to source). Check that the listing is the PCB-antenna P1MV2, not the 1MV2 (chip antenna) or U1MV2 (u.FL).
- **Swapped for stock and cost (Dec 2026):** U5 is now the TPS3808G01DRVR (C477447, 2,729 in stock); the SOT-23 TPS3808G01DBVR (C19653) had none. U6 is now the TPS62842DGRR (C2873354, 3,608 in stock, US$0.51); the TPS62840DLCR (C2071859) had 27 at US$3.79.
- **J3 (USB-C) is the HCTL HC-TYPE-C-16P-01A (C2894897)** since 12 Dec 2026: 26,900 in stock, US$0.11, −55 to +85 °C. The GCT USB4105-GF-A (C3020560) it replaced had none in JLCPCB's assembly stock (pre-order about US$1.28). It fits the board's USB4105 footprint unchanged: KiCad's footprint for the HCTL part has the same locating holes, shell slots and pad positions, with a 1.2 mm rear shell slot where the board has 1.4 mm and signal pads 0.14 mm longer at the edge end, and the same body outline, so the opening still sits 0.47 mm past the top edge. On the board its 16 signal pads are 0.03 mm narrower than the library's (0.27 and 0.57 mm, since 12 Dec 2026), which leaves 0.23 mm between them for solder mask.
- **Extended parts cost a JLCPCB loading fee** of about $3 USD each per order, which adds up for a short run.

## PCB (layout started)

`tools/gen_pcb.py` creates `yeg-node.kicad_pcb` from the exported netlist, **once**. It refuses to overwrite an existing board, because layout is hand work from here on. After that, use KiCad's *Update PCB from Schematic*.

- **Board:** 69 × 58.3 mm (40.2 cm²) with 2 mm corners since 12 Dec 2026: the circuit area only. From 11 Dec 2026 it carried a 43.8 × 86.2 mm battery column on the right with the two cell holders, and on 12 Dec 2026 a 69 × 27.9 mm shelf below the field connectors that squared the L off into a 112.8 × 86.2 mm rectangle (97.2 cm²); the column, the shelf and the battery feed went on 12 Dec 2026 (see *Battery* above). J6 and J7 did not move: their plugs overhang the bottom board edge again, as they did before the shelf existed, so the earlier note to check on a real board that the plugs clear the board surface no longer applies. 4 layers: signal / GND plane / power plane / signal. The inner layers carry no tracks: In1 is unbroken ground and In2 is an unbroken 3V3 plane over the board. Shrunk in Dec 2026 from 82 × 60 mm to fit the enclosure, then widened 3 mm for the plane-only re-route; see *Shrink* and *Routing* below.
- **Mounting:** four non-plated M3 holes, H2–H5, measured from the top-left corner: (3.5, 3.5), (3.5, 54.8) and (65.5, 54.8) in three corners, and (65.3, 29.4) on the right edge below the radio. The radio and its SMA jack fill the top-right corner. Each has a 5.7 mm keep-out with no copper on the outer layers, for a pan-head screw or a nylon standoff. H1, the plated ground-bond hole, sits at (57.5, 29.4), below the radio and about 30 mm from the SMA jack (it was beside the jack until 29 Dec 2026). H6 and H7, at (72.6, 82.6) and (109.2, 82.6), held the foot of the battery column and were removed with it on 12 Dec 2026.
- **Rules:** 0.15 mm clearance, 0.2 mm default track and 0.6/0.3 mm vias. These are inside JLCPCB's standard 4-layer process.
- **Placement:** connectors on the edges, each with its opening facing off the board: panel and the pack connector J2 on the left, USB-C and the SMA jack on top, the add-on and pod cables on the bottom. J3 (USB-C) sits at 180° with its shell front on the top edge, and J2 (battery Micro-Fit) at 90° with its mating face on the left edge. Both were first placed facing inward, which `gen_pcb.py` now gets right. KiCad has no 3D model for the Micro-Fit; J2 now uses the EasyEDA model of the 43650-0300 (12 Dec 2026), whose mating face renders on the left edge. Still check J2 against the real part. The nRF52840 module's antenna end is on the top edge; its footprint carries the keep-out. The radio is top right, and the SMA jack and static-drain inductor sit right at its ANT pad. Every other part is packed by schematic sheet near its group. That packing only gets parts onto the board: it is not a real placement.
- **Checks:** DRC finds no unconnected nets, no copper or silkscreen errors and no differences from the schematic. It still lists eight items, none of them in the routing: four errors for the USB-C footprint's alignment holes, which sit 0.20 mm from its own GND pads against the 0.25 mm hole-clearance rule (KiCad library footprint, same net), and four warnings that a footprint differs from its library copy. Those are J2 (it carries this project's 3D model; its pads match the library's) and J3, U5 and U19, whose pads were narrowed on 12 Dec 2026 (see *Solder mask and vias in pads* below).

**Switching loops (placed Dec 2026):** both switching converters are now placed as tight groups in the board's top-left and bottom-left. No other part sits inside either loop's outline. Distances are pad centre to pad centre:

| Loop | Path | Distance |
|---|---|---|
| Charger hot loop (C1/C2 → Q1 → D5 → D2 → back to C1/C2) | C2+ → Q1 source / C1+ → Q1 source | 2.3 / 3.7 mm |
| | Q1 drain → D5 anode | 2.9 mm |
| | D5 cathode → L1 / → D2 cathode (switch node) | 3.7 / 6.0 mm |
| | D2 anode → C1/C2 ground | 5.8 / 6.6 mm (also via the In1 GND plane) |
| Charger output | L1 → R3 (sense) → C7/C8 | 2.7 mm to R3; C7/C8 at R3's battery end |
| Charger gate drive | U1 DRV → Q1 gate | 9.0 mm (keep the trace short and direct, with a ground return under it) |
| Buck (TPS62842) | C14 → U6 VIN / U6 SW → L2 / L2 → C15 | 2.0 / 1.9 / 2.4 mm. C14's ground returns to U6 pin 8 through the top pour, next to the pins. Re-placed and re-routed in Dec 2026 for the larger HVSSOP package |

The three SMA diodes (7 × 3.5 mm) set the charger loop's size. Rev B could use smaller 3 A Schottkys in SMAF or SOD-123F packages to shrink it noticeably. When routing, pour the switch node (CHG_SW) only as large as it needs to be, and keep it away from the antenna feed and the I²C lines.

**Decoupling (placed Dec 2026):** every supply capacitor sits at the pin it serves, with its supply pad toward the pin. Distances are from the capacitor's supply pad to the pin:

| IC | Capacitors | Distance |
|---|---|---|
| nRF52840 module (U7) | C17 100 nF at VDD, C16 10 µF at VDDH, C18 4.7 µF at VBUS, C10 at the battery ADC pin | 1.9 / 3.0 / 3.6 / 2.3 mm |
| Radio module (U9) | C20 100 nF, C19 22 µF at VCC | 2.0 / 3.4 mm |
| CN3722 (U1) | C3 (VG), C4 (COM1), C6 (COM3), R2 + C5 (COM2), C9 (FB) | 1.2–2.6 mm |
| INA3221 (U4) | C12 at VS, C30 across the channel-1 inputs | 1.5 / 1.9 mm |
| TPS3808 (U5) | C13 | 1.3 mm |
| AHT20 (U13) | C24 10 µF | 3.0 mm |
| Load switches (U10–U12) | C21, C22, C23 at each output | 1.7–2.2 mm |
| Add-on cable filters | C26 (wind), C27 (rain) at the J7 protection array | 2.0 / 1.8 mm |

To make room, the script moved nearby resistors, the ideal diodes U2/U3, shunt R16, the buttons and the unfitted headers. It re-placed them next to the parts they connect to. C11, the VSYS bulk capacitor, sits 7 mm from R16; it is a bulk capacitor, and C13/C14 decouple that rail at its chips. SW1 is now on the top edge beside the USB-C.

**Antenna feed (redone 29 Dec 2026):** the radio's ANT pad faces the top edge and the side-mount SMA jack sits straight in line with it, so RF_ANT is one straight F.Cu track, 2.4 mm from land to land, with no corners. L3 (the 100 nH DC-to-ground shunt) sits on the line. Before, it ran 10.8 mm to a vertical jack with two 45° corners.

- **Line:** grounded coplanar waveguide, 0.29 mm track with 0.25 mm gaps to a top-layer ground pour, In1 ground 0.21 mm below (JLC04161H-7628, εr ≈ 4.4–4.6). That solves to 50.6 Ω. Net class RF_50R holds the width and gap. Order the boards with JLCPCB's impedance control on, and the JLC04161H-7628 stack-up, so the 0.21 mm dielectric is guaranteed.
- **Launch:** J5's signal pad is 1.5 mm wide, five times the track. Over In1 it would be about 16 Ω, so In1 and In2 are opened under it and its reference is the ground pour on B.Cu, unbroken there. That brings it to about 35 Ω with the pin soldered on. The little capacitance that leaves cancels most of L3's inductance, so a pad closer to 50 Ω would match worse.
- **Ground:** 22 vias line both sides of the pad, the ground lands and the feed. No other net comes within 4 mm of the feed on either outer layer, down to the radio's pads.
- **What it gains:** the corners were not a problem. At 915 MHz the wavelength on the board is about 180 mm, and a 45° corner in a 0.29 mm track is far too small to matter. `tools/check_rf_feed.py` puts the old feed at 25–34 dB return loss (it depends on the old jack's pad capacitance, which was not known) and the new one at about 42 dB. Both are good, and the difference in range is negligible. The gains are a shorter feed with less to go wrong, and a jack that suits a straight pigtail. With In1 left solid under the pad, the new feed would have been worse than the old one, at 16 dB.
- **Not verified:** these are 2D cross-section results with ideal parts. They leave out the radio's own pad and the inside of the jack. Measure the feed with the VNA on the first board.

**Routing (redone Dec 2026 with planes only on the inner layers):** every connection is routed on the top and bottom layers: 2.98 m of track and 423 vias, 230 of them ground (the power-path fix of 30 Dec 2026 added 15 mm of track and a net six vias; the radio corner was re-routed on 29 Dec 2026 for the side-mount SMA jack; the battery feed with its four vias and the 14 GND vias on the column and shelf went on 12 Dec 2026; the corner around U16–U18 was re-routed for the SRV05-4 swap, and the radio corner for the NiceRF module on 11 Dec 2026). In1 is the ground plane under every signal, and In2 is a solid 3V3 plane; since 29 Dec 2026 both have one opening, under J5's signal pad (see *Antenna feed*). So so each signal has a reference plane next to it and the supply gets plane capacitance to ground. Both outer layers are poured with ground (GND_TOP, GND_BOT) in the space between tracks, tied to In1 by stitching vias on a 2.5 mm grid; the antenna feed keeps its own higher-priority pour. Every supply capacitor and regulator ground pad has a GND via within about 1 mm (the review in Dec 2026 added 17 where the nearest was 2–4.5 mm away). A keep-out stops top-layer tracks and vias under the radio, following Ebyte's advice for the earlier E22 to keep ground under the module; its signals cross under it on the bottom layer, with In1 ground between. DRC finds no unconnected nets, no copper errors and no differences from the schematic.
- **Track widths by net class:** 0.4 mm for the charger path (panel input through the switch, diodes, inductor, shunt and fuse to the battery; about 1 A); 0.3 mm for VSYS, 3V3, the buck switch node, VBUS and the switched rails; 0.2 mm for signals; 0.29 mm with 0.25 mm gaps for the antenna feed. Clearance is 0.15 mm, and tracks may neck to 0.1 mm at fine-pitch pads (JLCPCB's 4-layer process builds 0.09 mm).
- **USB-C:** the fuse, ESD array and CC resistors sit beside the connector. Its pins face into the board, so every pin escapes inward on the top layer; D+ and D− each join their two pins and pass through the ESD array (flow-through, no stubs) before running to the module, 52 and 38 mm long with 2–3 vias each. They are not routed as a matched pair; at USB full speed (12 Mbit/s) that doesn't matter. The connector's GND pins are tied to its shell pads on the top layer.
- **Pour rule:** `yeg-node.kicad_dru` lets a GND pad join the outer pours with a single thermal spoke where two don't fit, since every GND pad also has its own track or via to In1.
- **How it was routed:** Freerouting 2.6 (autorouter) did the bulk from a Specctra export, with the inner layers given to it as planes. Small fixes (the ground vias, the J3 ground ties, scraps of pour with no ground) were added by script. Re-routing after any placement change means repeating the autoroute and these fixes, including the two below.
- **Solder mask and vias in pads (12 Dec 2026, from PCBWay's review of the order):**
  - *Mask bridges.* PCBWay needs 0.22 mm between pads to keep a solder-mask bridge with black, white or matte mask, and 0.19 mm with the other colours. J3's signal pads and the exposed pads of U5 and U19 were 0.20 mm from their neighbours. They are now 0.23 mm apart: J3's pads are 0.27 and 0.57 mm wide (were 0.30 and 0.60) and the two exposed pads 0.94 mm (were 1.00). Pad centres did not move. No other pads within a footprint are closer than 0.25 mm.
  - *Vias in pads.* The autorouter had left 66 vias on SMD pads: 59 with the hole inside the pad and 7 with only the ring on it. Of the holes, 22 were in 0402 pads, and 8 of the vias were on the nRF52840 module. Unfilled, a hole in a pad draws solder away from the joint. All 66 now sit beside their pads on a short top-layer stub, and every via hole is at least 0.15 mm outside every pad opening, so the mask tents it. To fit, 11 vias became 0.5/0.3 mm (19 in all now). Fifty-seven needed only the stub; six needed one neighbouring track moved aside; the last three, under the module at pads 9, 39 and 52, were laid out by hand, which also moved the LORA_MISO and SWCLK vias. This added about 85 mm of track. `tools/move_vias_off_pads.py` did the pad change and the first 63 vias, and `tools/move_vias_off_pads_u7.py` holds the hand edits for the last three; DRC checked the result. Both are one-offs kept for the next re-route: the first works on any freshly routed board, the second fits only this one (see the notes at the top of each).
  - *Three vias stay in pads on purpose:* two in U6's exposed pad and one in U5's, all ground. They are meant to be open, and need no resin fill.
- **J9 dropped:** the spare serial/expansion pads J9 and their four module pins (P0.04, P0.06, P0.08, P0.28) were removed to free routing space; those pins are unused.

**Silkscreen (tidied Dec 2026):** reference labels are 0.9 mm text (0.8 mm where space is tight), each placed beside its part clear of pads, outlines, other labels and the board edge. DRC finds no silkscreen problems. After the shrink, 36 labels had no room in the dense groups and are hidden on the silkscreen; they still appear on the F.Fab assembly layer: C4–C9, C12, C13, C16, C18, C20, C22, C27, C29, F1, R2, R4, R6–R9, R12, R14, R17, R18, R20, R22, R25, R27, R30, R31, R35, R36, R39, U5 and U17. **Chemistry headers (12 Dec 2026):** the labels of the new parts (J10–J12, Q2, R42–R45) are hidden too, and so are those of C15, C26, R13, R24, U3 and U6, which the new parts crowded out. In their place the silkscreen reads "LTO OFF", "LTO V" and "LTO I" beside the three headers, and the warning about shunts with a Li-ion pack is on the back.
SW2 (reset) moved to the open area at about (144.5, 136) to make room for Q2 and R43 beside R3, and the J5 label moved up 0.7 mm to clear it. The LTO current branch (CHG_CSP → Q2 → R43 → VBAT) is 0.4 mm throughout except one 1.8 mm piece at 0.3 mm; its return to VBAT drops to B.Cu through two vias. The gate line and the re-routed LED, I²C clock, ESP_UART_A, NRESET and other signal lines in that corner are partly 0.15 mm. J2's outline is trimmed 0.3 mm short of the board edge, so DRC notes that J2 differs from its library footprint.

**Styling (12 Dec 2026):** `tools/style_board.py` draws the cosmetic silkscreen and the back art. (Until the shelf was removed the same day it also squared off the outline.) Everything it adds is in one group, `yeg-style`, which a re-run replaces, so edit the art in the script and not in KiCad. It moves no part and no track, and DRC reports the same items as before it.

- **Designators:** every resistor, capacitor, inductor, fuse, thermistor and mounting hole is now hidden on the silkscreen (they stay on F.Fab). ICs, diodes, transistors and connectors keep theirs.
- **Function labels**, in knockout boxes: SOLAR (with 7.5-24V and + / − at J1), J2 PACK, USER, RESET, STATUS, GND BOND, ANT (with 915MHz) and ESP32. These replace the SW1, SW2, D3 and H1 designators.
- **Front:** function labels only. The art that sat on the shelf (pin legends, wordmark, REV A tag and node-name box) went with the shelf on 12 Dec 2026.
- **Back** (no parts, only through-hole pads and vias), all silkscreen. Since 24 Dec 2026 it carries the art the board had before the holders came off, drawn again for this size: a solid Edmonton skyline (Legislature, downtown, Hotel Macdonald, Muttart pyramids) with the High Level Bridge and four rows of river waves, standing on a ground line above the field connectors, under a halftone aurora with a few stars. In the sky are the "yeg-node" wordmark on one line (x-height 3.6 mm, about 34 mm wide) with its three lines of text (LORA MESH NODE, REV A and EDMONTON, ALBERTA, the coordinates), a QR code to the repository (29 × 29 modules of 0.40 mm with a two-module quiet zone), a 22 × 6 mm box marked NODE NAME to write in, and the warning "LI-ION PACK: NO SHUNTS ON J10-J12" along the top edge. The J8, J10 and J12 pads sit in the river, and its waves break around them.
- **Pin legends, on the back:** each pin of J7 and J6 has its name 3 mm below its pad (3V3, WIND, RAIN, VPWR, VADC, 1WIRE, GND, GND and 3V3, SDA, SCL, GND from pin 1), with "J7 WEATHER" and "J6 POD" under them. The names were checked against each pad's net. They used to be on the front shelf; from the front the cable side now has no legend, so wire the plugs from the pin tables here or with the board turned over.
- **Printing over the vias:** the back has 354 vias, and from 12 to 24 Dec 2026 every piece of art kept clear of them, which left the skyline a field of dots and the name box 12 × 4 mm. The vias are tented, so the skyline, bridge, river, aurora, wordmark, text lines and name box now print over them; nothing prints on a pad or a hole. The pin legends, the warning and the QR code still keep clear of every via, so they stay sharp. The wordmark, text lines, QR code, name box and warning are placed by a search, each at the free spot nearest its anchor. **Check on the first boards:** ink over a tented 0.3 mm via hole can leave a pinhole or a small dimple. It is cosmetic, and DRC does not flag it.
- **The wordmark is silkscreen now, not bare copper.** Until 12 Dec 2026 both wordmarks were openings in the solder mask over the ground pours, which ENIG turned gold. On this board no stretch of the back pour is free of tracks and vias for a wordmark of any useful size (down to 18 mm wide was tried), and the front has no free area at all.
- The wordmark is drawn from circles and strokes in the script, so the board needs no font file. Labels use KiCad's own font.
- **Not checked:** the QR code matches the encoder's output module for module, but nobody has scanned it yet. JLCPCB's order number will land somewhere on the silkscreen unless a location is specified.

**Shrink (Dec 2026):** 82 × 60 → 66 × 58.3 mm, with every part, connector and hole kept. Parts moved in rigid groups (the power and charger block, the regulator, the processor, the radio with its SMA jack and feed, the sensor row), so the switching loops, decoupling distances, antenna feed and USB-C escape are unchanged. Copper inside each group moved with it; only connections between groups were re-routed. Other changes: the radio group moved 5 mm closer to the processor; the spare header J9 now lies across the top edge above the radio; the status LED D3 and R34 moved below the SMA jack; J1, D1, R1 and the battery connector moved down 2.9 mm to make room for the top-left hole; both field-cable connectors still exit the bottom edge. Going smaller means dropping the unfitted headers, smaller field connectors, or parts on both sides: options for rev B.

**Spread (Dec 2026):** to route without inner-layer tracks, the radio group (U9, C19, C20, L3, J5, R26, H1) and the right-hand holes H4/H5 moved 3 mm right and the board grew from 66 to 69 mm wide. This opened a routing channel between the processor module and the radio; the antenna feed moved with its group and is unchanged.

**Side-mount SMA (29 Dec 2026):** `tools/side_mount_sma.py` turned the radio by 180°, moved the jack to the top edge, and re-routed the 12 nets in the way: the seven radio signals, NRESET, I²C data, RAIN, VANE_PWR and EN_POD. The board size, the holes and every part outside the radio corner are unchanged. The seven radio signals are now 9–66 mm long end to end with up to four vias each (NSS is the longest); at the SX1262's SPI clock (16 MHz at most) that is not a concern.

**Still to do, by hand:**
- Check J2's mating face against a real Micro-Fit 43650 before the first pack is plugged in (every node now uses J2).
- The cell holders' 3D model, drawn by `tools/gen_holder_model.py` on 12 Dec 2026, was for the holders removed the same day; the board no longer uses it.
- Routing reviewed by eye in Dec 2026: charger hot loop, buck, USB pair, antenna feed and both planes (no slots). See the fixes above.

## Fabrication files (JLCPCB)

`tools/gen_fab.py` (run with KiCad's Python) writes the order package to `hardware/revA/fab/`:

- **`yeg-node-revA-gerbers.zip`:** Gerbers for the 4 copper layers, both masks, paste, silkscreen and outline, plus Excellon drills (PTH and NPTH separate, mm, absolute origin). Settings follow JLCPCB's KiCad guide: Protel extensions, no X2, no netlist, silk trimmed by the mask.
- **`yeg-node-revA-bom.csv`:** Comment, Designator, Footprint and LCSC Part #, grouped by part: 63 lines, 110 parts. It is built from the schematic, where `netlist.py` sets the LCSC numbers.
- **`yeg-node-revA-cpl.csv`:** placements for the same 110 parts, all on the top side. Positions are the centre of each part's body outline (F.Fab), not KiCad's footprint origin, which is pin 1 on the connectors. Rotations are KiCad's.
- **`not-assembled.txt`:** the 9 parts left off. These are the mounting and bond holes H1–H5, J4 (Tag-Connect footprint), JP1 (solder jumper), and the DNP parts R10 and R11.

**When ordering:**
- 4 layers, 1.6 mm, stack-up JLC04161H-7628, impedance control on (for the 50 Ω antenna feed).
- **Black solder mask, white silkscreen, ENIG finish** (since 12 Dec 2026). It was chosen so the bare-copper wordmarks would come out gold. The wordmark is silkscreen since the holders came out, so ENIG now only makes the pads gold and the board lead-free: decide whether it is still worth 1.74 CAD a board before ordering.
- Minimum via hole 0.3 mm, JLCPCB's standard option (0.3mm/(0.4/0.45mm) on the form). The vias are 0.6/0.3 mm, and 19 in tight spots are 0.5/0.3 mm. Until 12 Dec 2026, 8 vias and U6's footprint used 0.2 mm holes; on a 5-board quote that size added US$17.89, and a US$17.26 4-wire Kelvin test appeared with it.
- **No via fill and no mask change are needed** (since 12 Dec 2026). The only vias in pads are the three ground vias in the exposed pads of U5 and U6, which are meant to be open: if the fab offers resin fill for vias in pads, decline it. Pads are at least 0.23 mm apart, enough for PCBWay to keep the mask bridges with black mask (their limit is 0.22 mm).
- **Check every part's rotation in JLCPCB's assembly preview.** JLCPCB's part models don't always share KiCad's zero orientation. Look hardest at the polarized and multi-pin parts: D1/D2/D5, D3, Q1, U1–U19, J3 and the modules U7/U9. U9 was turned 180° on 29 Dec 2026: its ANT pad must face J5 at the top edge. J5's position in the CPL lies outside the board, because it is the centre of the jack's body.
- **J5 (SMA jack) overhangs the top edge, where JLCPCB adds an edge rail.** Ask JLCPCB how they will fit it before ordering: a rail along that edge would be in the way of the jack, so it may have to go on after the rails come off. If they won't, leave J5 off the order and solder it by hand: five joints, two of them on the back. The ground lands join the pour directly, without thermal spokes, so use a hot iron with a large tip. JLCPCB lists the part as wave-soldered, Standard PCBA only, assembly difficulty High (29 Dec 2026).
- J1, J2, J6, J7, J8, J10–J12 are through-hole. Choose THT assembly for them. **J2, J7 and J8 are fitted on every board since 12 Dec 2026** (C503478, C480545, C32713271); J7 and J8 were DNP before. **J10–J12 (chemistry headers, C32713268) were added 12 Dec 2026.** J3 (USB-C) is an SMT part whose shell pegs JLCPCB solders with the reflow.
- **Choose Standard PCBA** (since 13 Dec 2026). JLCPCB's order page says one BOM part cannot be placed with Economic PCBA; its dialog does not name the part. Standard PCBA needs each side of the board longer than 70 mm, so JLCPCB adds edge rails and processes the board at 79 × 70.3 mm. Select the option to have JLCPCB remove the rails: the finished board is 69 × 58.3 mm. Costs are in [unit-cost.md](unit-cost.md).
- Check stock first for U5, U6, U7 and L1 (see *Sourcing*).

## Open items before layout

1. **Radio footprint (NiceRF LORA1262, since 11 Dec 2026):** pads and pin numbers come from JLCPCB's EasyEDA data and match NiceRF's pin table. Still to do: check NiceRF's dimension drawing, lay a real module on a 1:1 paper print, and on the first board confirm the radio works with stock firmware's 1.8 V TCXO setting (NiceRF's default is 2.8 V; see [pinmap.md](pinmap.md)).
2. **Charger PMOS:** chosen: **Q1 = Diodes DMP4065S-7** (SOT-23, LCSC C182476; check stock before ordering). From its datasheet (DS37646 rev 3): −40 V Vds, ±20 V Vgs, Rds(on) 100 mΩ max at Vgs −4.5 V (80 mΩ at −10 V), Qg 6.1 nC, Crss 40 pF, rated −55 to +150 °C; pins G/S/D match the symbol. The CN3722 drives the gate 5–8 V (typ. 6.5 V) below VCC, so a logic-level part is needed, and the datasheet's suggested parts (AO3407A, AO4459) are only −30 V, too close to a cold panel's open-circuit voltage. Loss is roughly 0.1–0.2 W in the worst case, fine for SOT-23. The DMP4065SQ is an AEC-Q101 drop-in; the Vishay Si2319CDS (−40 V, 108 mΩ max at −4.5 V) is the second source.
   **Inductor:** **L1 = Bourns SRN6045TA-330M** (33 µH, same 6 × 6 mm footprint as before). Ripple (ΔI = V_BAT·(1 − V_BAT/V_IN)/(f·L), 300 kHz). With the 1S Li-ion default (4.13 V, 200 mA) it is 0.27 A at 12 V in, 0.31 A at 16.6 V and 0.34 A at 24 V, so the inductor current stays just continuous at 200 mA and goes discontinuous near termination; check charge-current accuracy on the bench. For the LTO setting (5.33 V, about 0.94 A) it is 0.30 A at 12 V in, 0.37 A at the 16.6 V MPPT point and 0.42 A at 24 V, in line with the datasheet's 0.4 × I_CH guideline and its 30–40 µH table entry for 1 A. The 22 µH part it replaces gave 0.45–0.63 A. Bourns' table: DCR 145 mΩ, Irms 1.8 A (40 °C rise), Isat 2.5 A (30 % drop); peak current is about 1.2 A. AEC-Q200, −55 to +125 °C. The extra DCR costs about 50 mW at full charge current.
3. **Feedback capacitor:** confirm the CN3722 feedback capacitor (C9, 6.8 pF) placement from datasheet fig. 1.
4. **ESD and filtering:** done in the schematic (see Field connector protection). The antenna side is planned in [antenna-protection.md](antenna-protection.md). Its board parts (L3, H1) are in the schematic. Still to do: set L3's final value with the VNA.
5. *(Removed: the RTC switchover check. Rev A has no RTC since 11 Dec 2026.)*
6. **Layout groups:** the schematic groups parts by function, not by board position. Before PCB layout, decide which parts sit near the antenna and which near the switching nodes (CN3722 / L1 / Q1 loop, TPS62840 / L2).
7. **Bench test in Phase 0:** a CN3722 module on a real 1S2P 18650 pack at −30 °C (4.13 V charge voltage, 200 mA charge current and its accuracy at low current, MPPT behaviour, night-time drain with D5 fitted: expect under 30 µA from the pack). Repeat the charge-voltage, charge-current and cutout checks with shunts on J10–J12 and a 2S LTO pack, and check a board with no shunts still gives 4.13 V.
8. **Field connectors are −40 °C parts:** J2 (fitted on every board; every node's pack plugs into it) is Molex Micro-Fit 3.0 43650-0300 (−40 to +105 °C, latching; pack harness 43645-0300 + crimps). J6 is a Kangnex WJ15EDGRC-3.81-04P with a WJ15EDGK-3.81-04P plug (−40 to +105 °C per LCSC). J7 is a Phoenix MC 1,5/8-G-3,81 (1803332, LCSC C480545; −40 to +100 °C per Arrow's listing), mated with an MC 1,5/8-ST-3,81 screw plug; the Kangnex 8-pin pair (C14235, C14234) is a cheaper pin-compatible option. JST-PH, used before Dec 2026, is rated only −25 °C. **Still to do:** confirm the ratings on Phoenix's own data sheets (their site refuses automated fetches), and check USB-C and the buttons for −40 °C.
9. **Power path, to check on the first board (CE wiring corrected 30 Dec 2026, never bench-tested):** with a Li-ion pack fitted, plug USB in and confirm that pack current (INA3221 channel 2) goes to zero and no current flows into the pack. Unplug USB with the pack near 3.5 V and see whether the node restarts. On an LTO build, hold the pack within 0.25 V of the USB voltage, key the transmitter and watch `VSYS` against the 4.14 V cutout. See [Power path](#power-path-and-low-voltage-cutout).
