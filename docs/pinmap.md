# Pin Map: nRF52840 + E22 (ProMicro "faketec" compatible)

**This file is the contract the schematic follows.** Our board puts every pin that stock firmware uses on the same nRF52840 GPIO as the ProMicro DIY target. Stock MeshCore and Meshtastic builds then run unchanged. Our extras go on pins that neither firmware touches.

**Sources:** pulled 2026-12-10.
- MeshCore `main` @ `0ec90837`: `variants/promicro/` (`variant.h`, `variant.cpp`, `PromicroBoard.h/.cpp`, `target.cpp`, `platformio.ini`)
- Meshtastic `develop` @ `0eb9123d`: `variants/nrf52840/diy/nrf52_promicro_diy_tcxo/` (`variant.h`, `variant.cpp`, `platformio.ini`, `readme.md`)
- Firmware targets: MeshCore `ProMicro_repeater`, `ProMicro_room_server`, `ProMicro_companion_radio_ble`/`_usb`, `ProMicro_sensor`. Meshtastic `nrf52_promicro_diy_tcxo` (**not** the `-easypromicro` variant, which uses a completely different pinout).

> **How to read MeshCore's numbers:** MeshCore's variant uses *Arduino pin numbers* that `variant.cpp` maps to nRF52840 GPIOs (e.g. Arduino 13 → P1.13). Meshtastic maps Arduino numbers 1:1 to GPIOs (`32 + n` = P1.n). Everything below is converted to **nRF52840 port.pin**.

---

## 1. Pins both firmwares use (must match exactly)

| Function | nRF52840 | MeshCore define (Arduino #) | Meshtastic define | Match |
|---|---|---|---|---|
| LoRa SPI SCK | **P1.11** | `P_LORA_SCLK` (12) | `PIN_SPI_SCK` / `LORA_SCK` | ✅ |
| LoRa SPI MOSI | **P1.15** | `P_LORA_MOSI` (14) | `PIN_SPI_MOSI` | ✅ |
| LoRa SPI MISO | **P0.02** | `P_LORA_MISO` (15) | `PIN_SPI_MISO` | ✅ |
| LoRa NSS / CS | **P1.13** | `P_LORA_NSS` (13) | `LORA_CS` / `SX126X_CS` | ✅ |
| LoRa DIO1 (IRQ) | **P0.10** | `P_LORA_DIO_1` (11) | `SX126X_DIO1` | ✅ |
| LoRa BUSY | **P0.29** | `P_LORA_BUSY` (16) | `SX126X_BUSY` | ✅ |
| LoRa NRESET | **P0.09** | `P_LORA_RESET` (10) | `SX126X_RESET` | ✅ |
| RF switch RXEN | **P0.17**, left unconnected since the radio became the NiceRF LORA1262 (11 Dec 2026): its RF switch is internal, so the firmware driving P0.17 does nothing | `SX126X_RXEN` (2) | `SX126X_RXEN` | ✅ harmless |
| RF switch TXEN | Inside the LORA1262 ("controlled by the chip", NiceRF); no MCU pin | `SX126X_TXEN -1`, `SX126X_DIO2_AS_RF_SWITCH true` | `SX126X_TXEN RADIOLIB_NC`, `SX126X_DIO2_AS_RF_SWITCH` | ✅ expected: confirm TX on the first board |
| TCXO voltage (via DIO3) | — (inside the module) | `SX126X_DIO3_TCXO_VOLTAGE 1.8` | `SX126X_DIO3_TCXO_VOLTAGE 1.8` (+ `TCXO_OPTIONAL`) | ⚠️ **NiceRF gives 2.8 V as the LORA1262's default TCXO voltage (1.8 V optional).** Unconfirmed: if 1.8 V does not start the TCXO, both firmwares need this one build flag changed to 2.8 |
| Peripheral 3V3 enable | **P0.13** | `SX126X_POWER_EN` / `PIN_EXT_VCC` (21), driven HIGH in `begin()` | `PIN_3V3_EN`, driven HIGH in `initVariant()` | ✅ |
| Battery sense (ADC) | **P0.31** (AIN7) | `BATTERY_PIN` / `PIN_VBAT_READ` (17) | `BATTERY_PIN` | ✅ pin. ⚠️ Scaling differs, §3. |
| I²C SDA | **P1.04** | `PIN_BOARD_SDA=8` (build flag, applied via `Wire.setPins`) | `PIN_WIRE_SDA` | ✅ |
| I²C SCL | **P0.11** | `PIN_BOARD_SCL=7` (build flag) | `PIN_WIRE_SCL` | ✅ |
| User button | **P1.00** (active low, internal pull-up) | `PIN_BUTTON1` / `PIN_USER_BTN` (6) | `BUTTON_PIN` | ✅ |
| LED | **P0.15** (active high) | `PIN_LED` (22), `LED_STATE_ON 1` | `PIN_LED1`, `LED_STATE_ON 1` | ✅ |
| LF clock | Internal RC (no 32 kHz crystal) | `USE_LFRC` | `USE_LFRC` | ✅ |

**The radio, I²C, button, LED and power-enable pins agree in both projects.** Copy this table into the schematic as-is.

### Radio wiring that follows from this (G-NiceRF LORA1262-915TCXO since 11 Dec 2026)
The faketec target uses the Ebyte E22-900M22S. JLCPCB cannot supply it, so rev A uses the G-NiceRF LORA1262-915TCXO (LCSC C5356643), which JLCPCB stocks and assembles. Same SX1262 radio chip, same SPI, NSS, BUSY, DIO1 and NRESET pins.
- **No TXEN or RXEN pins:** the module's RF switch is driven inside the module. Stock firmware's "DIO2 as RF switch" setting suits that, and the RXEN pin it drives (P0.17) is left unconnected.
- **TCXO voltage:** NiceRF's page gives 2.8 V as the default (1.8 V optional); stock firmware sets 1.8 V. **First test on a new board:** does the radio receive and transmit with stock firmware? If not, rebuild with `SX126X_DIO3_TCXO_VOLTAGE` set to 2.8 (one build flag in both firmwares). Until that test passes, "stock firmware unchanged" is unproven for the radio.
- The module brings DIO3 out on pin 11; it is left open (the TCXO uses it inside the module).
- Radio power comes from the **3V3 peripheral rail switched by P0.13**. Fit a load switch with a pull-down on EN. Both firmwares drive it HIGH at boot and leave it on. The radio is unpowered in the bootloader, which is fine.
- P0.09 and P0.10 are the nRF52840's **NFC pins**. They only work as GPIO when UICR `NFCPINS` is set to GPIO mode. Stock ProMicro boards already handle this. **Verify it on a blank module after flashing our bootloader** (symptom if wrong: the radio never interrupts or resets).

---

## 2. Pins where the two firmwares disagree, or that stock firmware drives

| nRF52840 | MeshCore | Meshtastic | Consequence for our board |
|---|---|---|---|
| **P0.06** | `PIN_SERIAL1_TX` (Arduino 1) | `PIN_SERIAL2_RX` | ⚠️ **Opposite directions.** MeshCore transmits on P0.06, Meshtastic receives on it. |
| **P0.08** | `PIN_SERIAL1_RX` (Arduino 0) | `PIN_SERIAL2_TX` | ⚠️ Same mismatch, reversed. |
| **P0.20** | `PIN_GPS_RX=3` | `GPS_TX_PIN` / `PIN_SERIAL1_TX` | GPS UART in both builds. MeshCore's ProMicro build has `ENV_INCLUDE_GPS=1`. **Don't use.** |
| **P0.22** | `PIN_GPS_TX=4` | `GPS_RX_PIN` / `PIN_SERIAL1_RX` | GPS UART. **Don't use.** |
| **P0.24** | `PIN_GPS_EN=5` | `PIN_GPS_EN` | **Firmware drives it.** Never put a load-switch enable or anything else here. |
| P1.06 | — | Optional `SX126X_TXEN` (opt-in `PROMICRO_SX126X_TXEN`), e-ink BUSY | Leave unconnected (test pad only) |
| P1.01, P1.02, P1.05 | `PIN_SPI1_SCK/MISO/MOSI` (18/19/20, unused by the radio) | P1.01/P1.02 = e-ink RES/DC in e-ink builds only | Avoid for anything critical |
| P1.07 | — | e-ink CS in e-ink builds only | Avoid for anything critical |
| P1.13/P1.15 | Also listed as `PIN_WIRE1_SDA/SCL` (13/14) in `variant.h` | — | Unused second I²C. Those are the LoRa NSS/MOSI pins. **Never add a second I²C bus there.** |
| P1.00 | Also `PIN_WIRE_SDA` (6) in `variant.h` | — | Overridden by the `PIN_BOARD_SDA/SCL` build flags. P1.00 is the button. |

**UART decision:** the observer uses **USB** (both firmwares support USB serial), as the plan already assumes. If we break out P0.06/P0.08 on the UART header, add a **2×2 jumper or 0 Ω swap** so TX/RX can match either firmware.

---

## 3. Battery sense: same pin, different maths

Both read **P0.31 (AIN7)**, 12-bit, through a resistor divider. Their conversion constants don't agree:

| Firmware | Conversion (from source) | Runtime correction |
|---|---|---|
| MeshCore | `getBattMilliVolts() = 1.815 × raw` (`ADC_MULTIPLIER 1.815f`, 8-sample average) | `setAdcMultiplier()`: settable without reflashing |
| Meshtastic | 3.0 V internal reference (`AR_INTERNAL_3_0`), `VBAT_MV_PER_LSB 0.7324` × `VBAT_DIVIDER_COMP 1.73` → **1.267 mV per raw count** | ADC multiplier override in the power config |

The two defaults assume different divider/reference combinations, so **on the same hardware at least one will report the wrong voltage.** Both were written for a **1S Li-ion (≤ 4.2 V)**, which is now our default pack (Dec 2026); the **2S LTO** build variant reaches about 5.6 V.

**Our rule:**
- **Divider: ratio 3, plus 100 nF on the ADC pin.** Rev A uses 200 kΩ (top) / 100 kΩ (bottom), JLCPCB Basic parts; it was 2 MΩ / 1 MΩ until Dec 11 2026. At 5.6 V the pin sees ~1.87 V, safely under Meshtastic's 3.0 V reference with margin for cold over-voltage. Leakage is ~14 µA on a 4.1 V Li-ion pack. **Always connected, not MOSFET-switched:** stock firmware doesn't know to switch it on, and 14 µA is about 0.2% of the budget. This replaces the "switched divider" rule in PLAN.md §6.
- **Calibrate both firmwares at commissioning:** measure pack voltage with a meter and set each firmware's multiplier. Put the values in the build/flash docs.
- Battery percentage curves in both firmwares assume Li-ion, which matches the default pack. On the LTO variant, **ignore % and use volts** (or a custom LTO curve later).

---

## 4. I²C sensors: what the stock builds actually probe

MeshCore's `ProMicro` env enables: `ENV_INCLUDE_AHTX0`, `BME280`, `BMP280`, `INA3221`, `INA219`, `INA226`, `GPS`. It **does not enable `SHT4X` or `LPS22HB`**, although the sensor manager supports both. Addresses from `EnvironmentSensorManager.cpp`:

| Sensor | MeshCore default address | In stock ProMicro build? | Our use |
|---|---|---|---|
| AHT20 (AHTX0) | 0x38 | ✅ | On board: enclosure humidity |
| BME280 | 0x76 | ✅ | **Outdoor pod candidate**: T/RH/P, rated −40 °C, read by stock firmware |
| BMP280 | 0x76 | ✅ | ⚠️ **Same address as BME280.** Fit only one of the two. |
| SHT4X | 0x44 | ❌ (needs `-D ENV_INCLUDE_SHT4X=1`) | Better outdoor RH accuracy, but needs a build flag |
| INA226 | **0x44** | ✅ | ⚠️ **Probed at 0x44 in the stock build**, which clashes with an SHT4x |
| INA3221 | **0x42** (not the chip's 0x40 default) | ✅ | On board in rev A: A0 strapped to SDA for 0x42. |
| INA219 | 0x40 | ✅ | Not used |
| LPS22HB | (supported) | ❌ | Not used with stock builds |
| — | — | — | (The BQ25798 at 0x6B was dropped in rev A: the CN3722 charger has no I²C.) |
| RV-3028-C7 (RTC) | 0x52 | ✅ (`AutoDiscoverRTCClock`, no flag) | **Not on rev A** (removed 11 Dec 2026; the mesh sets the time) |

**Consequence for PLAN.md §8 (Tier 2 weather on stock firmware):**
- The plan's **SHT45 outdoor pod is *not* read by stock MeshCore ProMicro builds.** The flag is missing, and an SHT4x at 0x44 sits where the stock build probes for an INA226.
- **Stock-compatible option:** the outdoor pod uses a **BME280 (0x76)** for temperature, humidity and pressure, and the board drops the BMP280. Stock MeshCore and Meshtastic both read it.
- **Better-accuracy option:** keep the SHT45 and get the ProMicro env changed upstream (add `ENV_INCLUDE_SHT4X=1` and resolve the 0x44 INA226 clash), or ship our own build flags.
- **Recommendation:** make the pod PCB a **dual footprint (BME280 or SHT45)**. Ship BME280 pods now and open the upstream PR. Swap to SHT45 once stock builds read it.

---

## 5. Our extras: pins neither firmware touches

These are nRF52840 GPIOs that **MeshCore's ProMicro `g_ADigitalPinMap` doesn't map at all** (so stock MeshCore can't drive them), and that **Meshtastic's variant leaves unassigned**. After reset they're floating inputs, so pull-downs keep every load switch off under stock firmware.

⚠️ **The ProMicro board doesn't bring these out. Our MCU module must.** Check the chosen module's pad list (E73-2G4M08S1C / Holyiot 18010) before locking this table.

| Function | nRF52840 | Notes |
|---|---|---|
| Sensor-pod rail enable (switched mode) | **P1.03** | Pull-down. With the solder jumper set to "always-on", stock firmware still sees the pod. |
| Aux 5 V/12 V rail enable (DNP) | **P1.08** | Snow sensor / PM sensor at powered sites |
| *(free: the LIS2DH12 interrupt until 11 Dec 2026)* | P0.16 | unused on rev A |
| CN3722 ~CHRG (charging) | **P1.12** | Open-drain. External pull-up to 3V3. Low while charging. |
| Wind pulse (anemometer reed) | **P1.14** | ≥ 470 kΩ pull-up + RC debounce + TVS |
| Rain pulse (tipping bucket reed) | **P0.12** | Same as wind |
| Wind vane analog | **P0.03** (AIN1) | Divider powered from P1.10 only while reading |
| Vane divider power | **P1.10** | |
| 1-wire (DS18B20) | **P0.14** | 4.7 kΩ pull-up to the pod rail |
| Pack NTC direct (DNP; the charger's TS pin is primary) | **P0.30** (AIN6) | |
| Spare analog | **P0.04** (AIN2), **P0.28** (AIN4) | Unused: the J9 header was dropped in Dec 2026 |
| ESP32-C3 enable (DNP) | **P1.09** | |
| ESP32-C3 UART TX / RX (DNP) | **P0.26** / **P0.27** | Custom firmware only |
| QSPI NOR flash (DNP) | **TBD after module choice.** Candidates P0.19, P0.21, P0.23, P0.25, P0.05, P1.01/P1.02. | Check the nRF52840 datasheet's QSPI pin guidance. Keep clear of P0.20/P0.22 (GPS). |

To use these from our own firmware, our build adds them to a variant (MeshCore: extend `g_ADigitalPinMap` in our own variant folder, or use `nrf_gpio_*` directly). **Stock builds never see them.**

## 6. Never use

| Pin | Why |
|---|---|
| P0.00, P0.01 | 32 kHz crystal pads. Unused (both firmwares use the RC oscillator) but keep them free for a crystal option. |
| P0.18 | nRESET |
| P0.20, P0.22, P0.24 | GPS UART/enable in both stock builds (§2) |
| P0.06, P0.08 | UART with opposite directions in the two firmwares (§2). Unused since J9 was dropped (Dec 2026); USB serial carries the observer link. |
| P1.06 | Optional TXEN in Meshtastic |
| SWDIO, SWCLK | Dedicated debug pins to the Tag-Connect pads |

---

## 7. Open checks (Phase 0)
- [ ] Flash both stock builds on the fakeTec board and confirm radio TX/RX, button, LED and I²C detection (AHT20, BME280)
- [ ] Measure the battery reading error in both firmwares with the 200 kΩ/100 kΩ divider, and record the calibration multipliers
- [ ] Confirm the NFC-pins-as-GPIO setting on a blank module flashed with our bootloader
- [ ] Pick the MCU module, then confirm every §5 pin is broken out and assign the QSPI pins
- [ ] Check the nRF52840 datasheet for pins that are restricted to low-frequency I/O near the radio, and keep the pulse/1-wire lines off them if needed
- [ ] Open the upstream MeshCore PR: add `ENV_INCLUDE_SHT4X` (and optionally `LPS22HB`) to the ProMicro env, and resolve the 0x44 INA226/SHT4x clash
- [ ] Re-pull both variant files before freezing the rev A schematic, and diff them against the commits named at the top of this file
