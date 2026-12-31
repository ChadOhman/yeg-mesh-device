"""Rev A netlist: the source of truth for gen_schematic.py.

Pin assignments follow docs/pinmap.md. Component values and their reasoning
are in docs/schematic-revA.md. Net names are global across sheets.
"""

PAPER = "A2"
SHEET_WIDTH, SHEET_HEIGHT = 594, 420

R0402 = "Resistor_SMD:R_0402_1005Metric"
R0603 = "Resistor_SMD:R_0603_1608Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
# Field connectors must be rated -40 C. JST-PH is only -25 C, so it is not used.
# Phoenix MC 1,5 pluggable headers (-40 to +100 C): screw plugs, wired in the field with a screwdriver.
MC = "Connector_Phoenix_MC:PhoenixContact_MC_1,5_{n}-G-3.81_1x0{n}_P3.81mm_Horizontal"


class Part:
    def __init__(self, ref, lib_id, value, pins, footprint=None, dnp=False, **fields):
        self.ref, self.lib_id, self.value = ref, lib_id, value
        self.pins, self.footprint, self.dnp = dict(pins), footprint, dnp
        acronyms = {"mpn": "MPN", "lcsc": "LCSC"}
        self.fields = {acronyms.get(k, k.replace("_", " ").title()): v for k, v in fields.items()}


def R(ref, value, a, b, fp=R0402, dnp=False, **kw):
    return Part(ref, "Device:R", value, {"1": a, "2": b}, fp, dnp, **kw)


def C(ref, value, a, b="GND", fp=C0402, dnp=False, **kw):
    return Part(ref, "Device:C", value, {"1": a, "2": b}, fp, dnp, **kw)


def L(ref, value, a, b, fp, **kw):
    return Part(ref, "Device:L", value, {"1": a, "2": b}, fp, **kw)


def CONN(ref, value, nets, fp=None, dnp=False, **kw):
    n = len(nets)
    return Part(ref, f"Connector_Generic:Conn_01x{n:02d}", value,
                {str(i + 1): net for i, net in enumerate(nets)}, fp or MC.format(n=n), dnp, **kw)


# Bare 2.54 mm through-hole pads, not assembled: take a pin header, Dupont leads or soldered wires.
PADS = "Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical"


def FLAG(ref, net):
    return Part(ref, "power:PWR_FLAG", "PWR_FLAG", {"1": net}, "")


class Sheet:
    def __init__(self, name, file, title, comment, parts, notes=()):
        self.name, self.file, self.title, self.comment = name, file, title, comment
        self.parts, self.notes = parts, list(notes)


# ======================================================================= power
power = Sheet("Power", "power.kicad_sch", "Power: charger, power path, cutout, 3V3", "Sheet 2 of 5", [
    # --- Input: 12 V-class solar panel or 12 V DC (PoE splitter / adapter) ---
    Part("J1", "Connector:Screw_Terminal_01x02", "VIN 7.5-24V", {"1": "VIN_RAW", "2": "GND"},
         "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"),
    R("R1", "0.1R 1%", "VIN_RAW", "VIN_SH", R1206, note="INA3221 ch1 shunt: input current"),
    Part("D1", "Diode:SS34", "SS34", {"1": "VCHG", "2": "VIN_SH"}, "Diode_SMD:D_SMA"),
    C("C1", "10uF 50V X5R", "VCHG", fp=C1206),
    C("C2", "10uF 50V X5R", "VCHG", fp=C1206),
    R("R41", "20k", "VCHG", "GND", R0603,
      note="CN3722 datasheet: bleeds D1/D5 leakage off VCC at night (~0.85 mA at 17 V in daylight, negligible)"),
    FLAG("#FLG01", "VCHG"),
    # Surge and ESD clamp right at J1 (panel cable). Flat clamp: 27 V standoff, VBR 29.3 V min,
    # <= 34.1 V at 40 A 8/20 us, so the CN3722 (30 V abs max) sits behind D1 and 20 uF.
    # Unidirectional: a reversed panel is clamped near -0.5 V (500 mA DC forward max, panel Isc ~0.3 A).
    Part("U19", "Power_Protection:TVS2700DRV", "TVS2700", {
        "4": "VIN_RAW", "5": "VIN_RAW", "6": "VIN_RAW", "1": "GND", "2": "GND", "3": "GND", "7": "GND"},
         manufacturer="Texas Instruments", mpn="TVS2700DRVR", lcsc="C523797",
         note="27 V standoff, VBR 29.3-33.9 V, clamp <= 34.1 V at 40 A 8/20 us, IEC 61000-4-2 level 4, -40 to +125 C (SLVSED6A)"),

    # --- CN3722 charger: VREG 4.13 V (1S Li-ion, default), ICH 200 mA, MPPT 16.6 V (solar) / 8.8 V (JP1 closed) ---
    # 2S LTO: fit a shunt on each of J10-J12 (5.33 V, about 0.94 A, cutout 4.14 / 4.52 V). See schematic-revA.md.
    Part("U1", "yeg:CN3722", "CN3722", {
        "15": "VCHG", "1": "CHG_VG", "7": "CHG_MPPT", "6": "CHG_TEMP", "8": "CHG_COM1", "9": "CHG_COM2",
        "11": "CHG_COM3", "12": None, "16": "CHG_DRV", "13": "CHG_CSP", "14": "VBAT", "10": "CHG_FB",
        "4": "CHG_STAT_N", "5": "GND", "3": "GND", "2": "GND"}),
    C("C3", "100nF 50V", "CHG_VG", "VCHG"),
    C("C4", "470pF", "CHG_COM1"),
    R("R2", "120R", "CHG_COM2", "CHG_COM2_RC"),
    C("C5", "220nF", "CHG_COM2_RC"),
    C("C6", "100nF", "CHG_COM3"),
    Part("Q1", "Transistor_FET:Q_PMOS_GSD", "DMP4065S", {"1": "CHG_DRV", "2": "VCHG", "3": "CHG_Q"},
         "Package_TO_SOT_SMD:SOT-23", manufacturer="Diodes Inc", mpn="DMP4065S-7", lcsc="C182476",
         note="-40 V, +/-20 V Vgs, 100 mOhm max at Vgs -4.5 V, Qg 6.1 nC, -55 to +150 C (DS37646 rev 3). "
              "CN3722 drives the gate ~6.5 V below VCC. DMP4065SQ is the AEC-Q101 drop-in"),
    # D5 in series after Q1, as in CN3722 fig. 1: blocks Q1's body diode, which otherwise lets the
    # pack power the charger's VCC at night (battery -> R3 -> L1 -> body diode -> VCHG).
    Part("D5", "Diode:SS34", "SS34", {"1": "CHG_SW", "2": "CHG_Q"}, "Diode_SMD:D_SMA",
         note="Series blocking diode per CN3722 fig. 1. Costs ~0.45 V at 1 A (~5 % while charging)"),
    Part("D2", "Diode:SS34", "SS34", {"1": "CHG_SW", "2": "GND"}, "Diode_SMD:D_SMA"),
    L("L1", "33uH 1.8A", "CHG_SW", "CHG_CSP", "Inductor_SMD:L_Bourns_SRN6045TA",
      manufacturer="Bourns", mpn="SRN6045TA-330M",
      note="Ripple 0.37 A at the 16.6 V MPPT point, 0.42 A at 24 V (CN3722 guide: 0.4 x ICH). "
           "Irms 1.8 A, Isat 2.5 A, DCR 145 mOhm; peak ~1.2 A. AEC-Q200, -55 to +125 C"),
    R("R3", "1R 1%", "CHG_CSP", "VBAT", R1206, note="ICH = 200 mV / RCS = 200 mA, under 0.05 C into a 1S2P 18650 pack on J2 (cold charging). LTO: shunt J11 turns Q2 on (R43 across R3), about 0.94 A"),
    C("C7", "10uF 25V X5R", "VBAT", fp=C0805),
    C("C8", "10uF 25V X5R", "VBAT", fp=C0805),
    R("R4", "330k 1%", "VBAT", "CHG_FB", note="VREG = 2.416 x (1 + 330k/470k) + IB x 330k = 4.13 V. LTO: shunt J10 (R42 across R5), 5.33 V. "
      "330k/470k are JLCPCB Promotional parts (no feeder fee)"),
    R("R5", "470k 1%", "CHG_FB", "GND"),
    C("C9", "6.8pF C0G", "VBAT", "CHG_FB", note="C7 in CN3722 fig. 1; datasheet: 8 x (R6/R7) pF. Verify placement"),
    R("R6", "510k 1%", "VCHG", "CHG_MPPT_A"),
    R("R7", "510k 1%", "CHG_MPPT_A", "CHG_MPPT"),
    Part("JP1", "Jumper:SolderJumper_2_Open", "MPPT: open=solar, closed=DC", {"1": "CHG_MPPT_A", "2": "CHG_MPPT"},
         "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm"),
    R("R8", "68k 1%", "CHG_MPPT", "GND", note="VMPPT = 1.04 x (1 + Rtop/68k): 16.6 V open (1.02M), 8.8 V closed (510k)"),
    R("R9", "10k", "CHG_TEMP", "GND", note="Fixed: no charger temperature cutoff (see schematic doc)"),
    R("R10", "0R", "CHG_TEMP", "BAT_NTC", dnp=True, note="Fit with R11 and remove R9 to use the pack NTC"),
    R("R11", "27k 1%", "BAT_NTC", "GND", dnp=True),
    R("R12", "100k", "CHG_STAT_N", "3V3"),

    # Chemistry headers (12 Dec 2026): no shunts = 1S Li-ion; a shunt on each of J10-J12 = 2S LTO.
    # Separate 1x2 headers, spaced apart, so a stray shunt can't join two settings or short VBAT to GND.
    R("R42", "665k 1%", "CHG_FB", "LTO_VSET",
      note="Shunt on J10 puts it across R5: VREG = 2.416 x (1 + 330k/(470k||665k)) + IB x 330k = 5.33 V. Place at R5"),
    CONN("J10", "LTO V", ["LTO_VSET", "GND"], fp=PADS.format(n=2),
         manufacturer="hanxia", mpn="HX PZ2.54-1x2P ZZ", lcsc="C32713268",
         note="Charge voltage. Open: 4.13 V (Li-ion). Shunt: 5.33 V (2S LTO). NEVER shunt with a Li-ion pack on J2"),
    # Charge current: J11 only switches a P-MOSFET's gate; the 0.75 A branch (Q2 + R43) sits beside R3.
    Part("Q2", "Transistor_FET:Q_PMOS_GSD", "AO3401A", {"1": "LTO_IGATE", "2": "CHG_CSP", "3": "LTO_ISET"},
         "Package_TO_SOT_SMD:SOT-23", lcsc="C15127",
         note="On when J11 pulls the gate to GND: puts R43 across R3. Rds(on) 60 mOhm at -4.5 V. Body diode points CSP-ward, never forward biased "
              "(CSP sits at most 200 mV above VBAT). -55 to +150 C. Place beside R3"),
    R("R43", "0.2R 1%", "LTO_ISET", "VBAT", R1206,
      note="With Q2 on: ICH = 200 mV / (1R || (0.2R + Rds(on) + tracks, about 0.27R)) = about 0.94 A. Carries about 0.75 A, 0.11 W; 0.5 W metal film"),
    R("R45", "1M", "LTO_IGATE", "CHG_CSP", note="Holds Q2 off (Vgs = 0) with J11 open. With a shunt it draws about 5 uA from the pack"),
    CONN("J11", "LTO I", ["LTO_IGATE", "GND"], fp=PADS.format(n=2),
         manufacturer="hanxia", mpn="HX PZ2.54-1x2P ZZ", lcsc="C32713268",
         note="Charge current. Open: 200 mA. Shunt: about 0.94 A. Signal only: the current flows through Q2 and R43"),
    R("R44", "200k 1%", "LVCO_SENSE", "LTO_LVCO",
      note="Shunt on J12 puts it across R18: cutout off at 4.14 V, back on at 4.52 V. Place at R18"),
    CONN("J12", "LTO OFF", ["LTO_LVCO", "GND"], fp=PADS.format(n=2),
         manufacturer="hanxia", mpn="HX PZ2.54-1x2P ZZ", lcsc="C32713268",
         note="Low-voltage cutout. Open: 3.19 V / 3.49 V (1S Li-ion). Shunt: 4.14 V / 4.52 V (2S LTO)"),

    # --- Battery: always an external pack on J2 (1S Li-ion by default, or a 2S LTO pack with its own balancer) ---
    Part("J2", "Connector_Generic:Conn_01x03", "BATT PACK", {"1": "VBAT_PACK", "2": "GND", "3": "BAT_NTC"},
         "Connector_Molex:Molex_Micro-Fit_3.0_43650-0300_1x03_P3.00mm_Horizontal",
         manufacturer="Molex", mpn="43650-0300",
         note="Fitted by JLCPCB on every board (since 12 Dec 2026), so any node can take an external pack. "
              "The battery is always an external pack here (Li-ion by default, or 2S LTO with its own balancer). Micro-Fit 3.0, -40 to +105 C, keyed and latching. Pack harness: 43645-0300 + crimps"),
    Part("F1", "Device:Polyfuse", "2A hold", {"1": "VBAT_PACK", "2": "VBAT_FUSED"}, "Fuse:Fuse_1206_3216Metric"),
    R("R13", "0.1R 1%", "VBAT_FUSED", "VBAT", R1206, note="INA3221 ch2 shunt: battery current, bidirectional"),
    FLAG("#FLG02", "VBAT"),
    R("R14", "200k 1%", "VBAT", "VBAT_SENSE", note="pinmap.md section 3: always connected. Same 3:1 ratio as 2M/1M; ~14 uA, Basic parts"),
    R("R15", "100k 1%", "VBAT_SENSE", "GND"),
    C("C10", "100nF", "VBAT_SENSE"),

    # --- Power path: ideal-diode OR of battery and USB VBUS ---
    # Each CE goes to the other source (TI SLVSEZ8A section 9.2.1, figure 15): a part is on only while its own
    # input is the higher one, so the two sources are never joined. With CE on GND (as drawn until 30 Dec 2026)
    # both parts were always on and USB could push current into the pack.
    Part("U2", "Power_Management:LM66100DCK", "LM66100",
         {"VIN": "VBAT", "VOUT": "VSYS_OR", "~{CE}": "VBUS", "ST": None, "NC": None, "GND": "GND"},
         note="CE on VBUS: off while USB is above the battery"),
    Part("U3", "Power_Management:LM66100DCK", "LM66100",
         {"VIN": "VBUS", "VOUT": "VSYS_OR", "~{CE}": "VBAT", "ST": None, "NC": None, "GND": "GND"},
         note="CE on VBAT: off while the battery is above USB. With no pack fitted, R14 + R15 hold VBAT low"),
    R("R46", "10k", "VBUS", "GND",
      note="Holds VBUS, and so U2's CE, at 0 V with USB unplugged: CE must not float, and U3 leaks up to 2.7 uA into VBUS"),
    R("R16", "0.1R 1%", "VSYS_OR", "VSYS", R1206, note="INA3221 ch3 shunt: system load"),
    C("C11", "10uF 25V X5R", "VSYS", fp=C0805),
    FLAG("#FLG03", "VSYS"),

    # --- Power monitor (stock MeshCore reads INA3221 at 0x42) ---
    Part("U4", "Power_Management:INA3221", "INA3221", {
        "IN+1": "INA_IN1P", "IN-1": "INA_IN1N", "IN+2": "VBAT_FUSED", "IN-2": "VBAT", "IN+3": "VSYS_OR", "IN-3": "VSYS",
        "VS": "3V3_SW", "GND": "GND", "EP": "GND", "VPU": "3V3_SW", "SDA": "I2C_SDA", "SCL": "I2C_SCL",
        "A0": "I2C_SDA", "PV": None, "CRITICAL": None, "WARNING": None, "TC": None}),
    C("C12", "100nF", "3V3_SW"),
    # Channel 1 sees the panel cable: 10 ohm in each input (TI's dV/dt protection, SBOS576 sec. 7.4.3)
    R("R39", "10R", "VIN_RAW", "INA_IN1P", note="TI: 10 ohm in series with each input protects against dV/dt overstress"),
    R("R40", "10R", "VIN_SH", "INA_IN1N"),
    C("C30", "100nF 50V X7R", "INA_IN1P", "INA_IN1N", fp=C0603, note="Differential filter, TI recommends 0.1-1 uF"),

    # --- Low-voltage cutout: off below 3.19 V, on above 3.49 V (VSYS). LTO (shunt on J12): 4.14 / 4.52 V ---
    Part("U5", "yeg:TPS3808DRV", "TPS3808G01DRV", {
        "1": "VSYS", "5": "GND", "7": "GND", "2": "LVCO_SENSE", "4": None, "3": None, "6": "EN_3V3"}),
    R("R17", "510k 1%", "VSYS", "LVCO_SENSE", note="LTO: shunt J12 (R44 across R18)"),
    R("R18", "68k 1%", "LVCO_SENSE", "GND"),
    R("R19", "4.7M 1%", "EN_3V3", "LVCO_SENSE", R0603, note="Hysteresis. 0603: a JLCPCB Promotional part only in 0603"),
    R("R20", "1M", "VSYS", "EN_3V3", note="Pull-up for open-drain RESET"),
    C("C13", "100nF", "VSYS"),

    # --- 3V3 buck, 60 nA Iq ---
    Part("U6", "yeg:TPS62842DGR", "TPS62842DGR", {
        "6": "VSYS", "5": "EN_3V3", "3": "GND", "4": "BUCK_VSET", "2": "BUCK_SW", "1": "3V3", "8": "GND", "9": "GND", "7": None}),
    C("C14", "4.7uF 25V X5R", "VSYS", fp=C0805),
    R("R21", "52.3k 1%", "BUCK_VSET", "GND", note="TPS62840 datasheet Table 1, TPS62842DGR column: 3.3 V"),
    L("L2", "2.2uH", "BUCK_SW", "3V3", "Inductor_SMD:L_Cenker_CKCS201610"),
    C("C15", "22uF 6.3V X5R", "3V3", fp=C0805),
    FLAG("#FLG04", "3V3"),
    FLAG("#FLG05", "GND"),
], notes=[
    "Input is 7.5-24 V only (CN3722 UVLO 6 V): a 12 V-class panel (Vmp ~17 V), or 12 V DC at powered sites with JP1 closed.",
    "USB-C VBUS powers the node through U3 but does not charge the battery: U2 and U3 each have CE on the other source, so only the higher one is on.",
    "INA3221 inputs are rated 26 V: choose a panel whose cold Voc stays below 26 V.",
    "U19 clamps surges and ESD on the panel input; R39/R40 (10 ohm) protect the INA3221 inputs behind it.",
])

# ======================================================================= mcu
GPIO = {
    # LoRa (pinmap.md section 1)
    "P1.11": "LORA_SCK", "P1.15": "LORA_MOSI", "P0.02": "LORA_MISO", "P1.13": "LORA_NSS",
    "P0.10": "LORA_DIO1", "P0.29": "LORA_BUSY", "P0.09": "LORA_RST",
    # board (pinmap.md sections 1, 3)
    "P0.13": "EN_3V3_SW", "P0.31": "VBAT_SENSE", "P1.04": "I2C_SDA", "P0.11": "I2C_SCL",
    "P1.00": "BTN", "P0.15": "LED", "P0.18": "NRESET",
    # extras (pinmap.md section 5)
    "P1.03": "EN_POD", "P1.08": "EN_AUX", "P1.12": "CHG_STAT_N",
    "P1.14": "WIND", "P0.12": "RAIN", "P0.03": "VANE_ADC", "P1.10": "VANE_PWR", "P0.14": "ONEWIRE",
    "P0.30": "NTC_ADC",
    "P1.09": "ESP_EN", "P0.26": "ESP_UART_A", "P0.27": "ESP_UART_B",
}
# P0.04, P0.06, P0.08, P0.28 went to the serial/expansion pads J9, dropped Dec 2026 to free routing space.
# P0.16 (accelerometer interrupt) freed when the LIS2DH12 was removed, 11 Dec 2026.
# P0.17 (E22 RXEN) freed when U9 became the NiceRF LORA1262, whose RF switch is internal, 11 Dec 2026.
UNUSED = ["P0.17", "P0.16", "P0.00", "P0.01", "P0.04", "P0.05", "P0.06", "P0.07", "P0.08", "P0.28", "P0.19", "P0.20", "P0.21", "P0.22", "P0.23", "P0.24", "P0.25",
          "P1.01", "P1.02", "P1.05", "P1.06", "P1.07", "DCCH"]

mcu = Sheet("MCU", "mcu.kicad_sch", "MCU: nRF52840 module, USB, SWD, UI", "Sheet 3 of 5", [
    Part("U7", "RF_Module:MDBT50Q-P1MV2", "MDBT50Q-P1MV2", {
        **GPIO, **{p: None for p in UNUSED},
        "VDD": "3V3", "VDDH": "3V3", "VBUS": "VBUS", "D+": "USB_DP", "D-": "USB_DM", "GND": "GND",
        "SWDIO": "SWDIO", "SWDCLK": "SWCLK"}),
    C("C16", "10uF 6.3V X5R", "3V3", fp=C0805),
    C("C17", "100nF", "3V3"),
    C("C18", "4.7uF 25V X5R", "VBUS", fp=C0805),

    # USB-C (device, USB 2.0)
    Part("J3", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", {
        "VBUS": "VBUS_C", "GND": "GND", "SHIELD": "GND", "CC1": "USB_CC1", "CC2": "USB_CC2",
        "D+": "USB_DP", "D-": "USB_DM", "SBU1": None, "SBU2": None},
         "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal"),
    Part("F2", "Device:Polyfuse", "500mA hold", {"1": "VBUS_C", "2": "VBUS"}, "Fuse:Fuse_1206_3216Metric"),
    R("R22", "5.1k", "USB_CC1", "GND"),
    R("R23", "5.1k", "USB_CC2", "GND"),
    Part("U8", "Power_Protection:SRV05-4", "SRV05-4",
         {"1": "USB_DP", "6": "USB_DP", "3": "USB_DM", "4": "USB_DM", "5": "VBUS", "2": "GND"},
         note="Pin-compatible with the USBLC6-2SC6 (1/3/4/6 I/O, 2 GND, 5 VCC); D+ and D- are joined on the board. "
              "1 pF, -55 to +125 C. The USBLC6-2SC6 (C7519) had 25 in stock"),
    FLAG("#FLG06", "VBUS"),

    # SWD (Tag-Connect, no legs)
    Part("J4", "Connector:Conn_ARM_SWD_TagConnect_TC2030-NL", "SWD TC2030", {
        "VCC": "3V3", "GND": "GND", "~{RESET}": "NRESET", "SWCLK": "SWCLK", "SWDIO": "SWDIO", "SWO": None}),

    # UI: user button, reset, LED (default off)
    Part("SW1", "Switch:SW_Push", "USER", {"1": "BTN", "2": "GND"}, "Button_Switch_SMD:SW_SPST_PTS810"),
    Part("SW2", "Switch:SW_Push", "RESET", {"1": "NRESET", "2": "GND"}, "Button_Switch_SMD:SW_SPST_PTS810"),
    R("R24", "4.7k", "LED", "LED_A", note="~0.28 mA with the red LED (Vf ~2.0 V)"),
    Part("D3", "Device:LED", "RED", {"1": "GND", "2": "LED_A"}, "LED_SMD:LED_0603_1608Metric"),

    # Board temperature (enclosure), read on P0.30
    R("R25", "10k 1%", "3V3_SW", "NTC_ADC"),
    Part("TH1", "Device:Thermistor_NTC", "10k B3950", {"1": "NTC_ADC", "2": "GND"}, R0402),
], notes=[
    "GPIO assignment follows docs/pinmap.md: ProMicro / faketec compatible, so stock MeshCore and Meshtastic builds run unchanged.",
    "P0.09 / P0.10 are NFC pins: UICR NFCPINS must be set to GPIO (the bootloader does this on faketec boards).",
    "No 32.768 kHz crystal: firmware uses LFRC, as on the ProMicro.",
])

# ======================================================================= radio
radio = Sheet("Radio", "radio.kicad_sch", "Radio: G-NiceRF LORA1262-915TCXO", "Sheet 4 of 5", [
    Part("U9", "yeg:LORA1262-915TCXO", "LORA1262-915TCXO", {
        "13": "3V3", "5": "LORA_NSS", "4": "LORA_SCK", "3": "LORA_MOSI", "2": "LORA_MISO", "6": "LORA_RST",
        "16": "LORA_BUSY", "15": "LORA_DIO1", "9": "RF_ANT", "1": "GND", "8": "GND", "10": "GND",
        # DIO3 is brought out but used inside the module (TCXO); 7, 12 and 14 are NC.
        "11": None, "7": None, "12": None, "14": None},
         manufacturer="G-NiceRF", mpn="LORA1262-915TCXO",
         note="SX1262 with TCXO and an internal RF switch, -40 to +85 C. No TXEN/RXEN pins. "
              "TCXO is 2.8 V by default per NiceRF: firmware must set the DIO3 TCXO voltage to match "
              "(the faketec/E22 target sets 1.8 V)"),
    C("C19", "22uF 6.3V X5R", "3V3", fp=C0805),
    C("C20", "100nF", "3V3"),
    R("R26", "100k", "LORA_NSS", "3V3", note="Keeps the radio deselected during boot"),
    Part("J5", "Connector:Conn_Coaxial", "SMA", {"1": "RF_ANT", "2": "GND"},
         "yeg:SMA_BWSMA-KE-P001_EdgeMount", manufacturer="BAT Wireless", mpn="BWSMA-KE-P001",
         note="Side-mount SMA jack on the top edge, in line with the radio's ANT pad, -45 to +85 C. Screws on, "
              "unlike a u.FL (about 30 matings, can pop off). Pigtail to the N bulkhead: SMA male to N female bulkhead"),
    # Static drain for the antenna (docs/antenna-protection.md): a DC short, ~575 ohm at 915 MHz
    L("L3", "100nH", "RF_ANT", "GND", "Inductor_SMD:L_0603_1608Metric",
      note="Wire-wound RF inductor, self-resonance well above 915 MHz. Drains static from the radiator; "
           "~27 dB return loss, ~0.01 dB loss. Not a surge path. Set the final value with the VNA. Place beside J5"),
], notes=[
    "The RF switch is inside the module, driven by the SX1262 (firmware: DIO2 as RF switch). P0.17, the E22's RXEN, is unused.",
    "TCXO: NiceRF gives 2.8 V as the default (1.8 V optional). Set the firmware's DIO3 TCXO voltage to match; confirm on the first boards.",
    "Antenna: side-mount SMA jack (J5) to an N female bulkhead on the enclosure, by an SMA-male pigtail.",
])

# ======================================================================= io
io = Sheet("Sensors and IO", "io.kicad_sch", "Sensors, switched rails and connectors", "Sheet 5 of 5", [
    # Switched rails
    Part("U10", "Power_Management:TPS22917DBV", "TPS22917", {
        "VIN": "3V3", "ON": "EN_3V3_SW", "VOUT": "3V3_SW", "GND": "GND", "CT": None, "QOD": None}),
    R("R27", "1M", "EN_3V3_SW", "GND", note="Off until firmware drives P0.13 high (both firmwares do)"),
    C("C21", "1uF", "3V3_SW"),
    Part("U11", "Power_Management:TPS22917DBV", "TPS22917", {
        "VIN": "3V3", "ON": "EN_POD", "VOUT": "POD_3V3", "GND": "GND", "CT": None, "QOD": None}),
    R("R28", "1M", "EN_POD", "3V3", note="On by default, so stock firmware sees the pod; P1.03 low turns it off"),
    C("C22", "1uF", "POD_3V3"),
    Part("U12", "Power_Management:TPS22917DBV", "TPS22917", {
        "VIN": "3V3", "ON": "EN_AUX", "VOUT": "AUX_3V3", "GND": "GND", "CT": None, "QOD": None}),
    R("R29", "1M", "EN_AUX", "GND", note="Off by default; add-on kits need custom firmware"),
    C("C23", "1uF", "AUX_3V3"),

    # I2C bus
    R("R30", "4.7k", "I2C_SDA", "3V3_SW"),
    R("R31", "4.7k", "I2C_SCL", "3V3_SW"),

    # On-board sensors
    R("R32", "330R", "3V3_SW", "AHT_VDD", note="AHT20 datasheet fig. 16: 330-390 R supply filter"),
    C("C24", "10uF 6.3V X5R", "AHT_VDD", fp=C0805, note="AHT20 datasheet: 10 uF required"),
    FLAG("#FLG07", "AHT_VDD"),
    Part("U13", "yeg:AHT20", "AHT20", {"2": "AHT_VDD", "4": "I2C_SDA", "3": "I2C_SCL", "5": "GND", "1": None, "6": None}),
    # No accelerometer or RTC: both removed 11 Dec 2026 to cut cost (the mesh sets the time).

    # Outdoor sensor pod (BME280 now, SHT45 later): I2C on a switched rail
    CONN("J6", "POD", ["POD_3V3", "I2C_SDA", "I2C_SCL", "GND"],
         fp="yeg:Kangnex_WJ15EDGRC-3.81-04P_1x04_P3.81mm_Horizontal",
         manufacturer="Ningbo Kangnex", mpn="WJ15EDGRC-3.81-04P-14-00A", lcsc="C7245",
         note="-40 to +105 C right-angle pluggable header, assembled by JLCPCB. Pin-compatible with "
              "Phoenix MC 1,5/ 4-G-3,81. Mates with WJ15EDGK-3.81-04P-14-00A screw plug (LCSC C7244), "
              "bought loose with the order"),
    # ESD on every line of the pod cable: 1 pF/line, so the I2C bus is barely loaded
    Part("U16", "Power_Protection:SRV05-4", "SRV05-4",
         {"1": "POD_3V3", "3": "I2C_SDA", "4": "I2C_SCL", "6": None, "5": None, "2": "GND"},
         lcsc="C7420376", note="SOT-23-6, I/O on 1/3/4/6, GND 2. VDD (5) left open on purpose: tied to a rail, its steering diodes would "
              "back-feed the switched pod/add-on rails from the always-on pull-ups. Open, it clamps through its 6 V zener. "
              "80 W 8/20 us, 1 pF, -55 to +125 C. Replaced a TPD4E05U06 (USON, needs X-ray) in Dec 2026. Place at J6"),

    # Tier 3 add-on kits: weather meter (wind, rain, vane) and 1-Wire
    CONN("J7", "AUX", ["AUX_3V3", "WIND", "RAIN", "VANE_PWR", "VANE_ADC", "ONEWIRE", "GND", "GND"],
         manufacturer="Phoenix Contact", mpn="MC 1,5/ 8-G-3,81 (1803332)", lcsc="C480545",
         note="-40 to +100 C pluggable header; mates with MC 1,5/ 8-ST-3,81 screw plug. "
              "Fitted by JLCPCB on every board since 12 Dec 2026 (was hand-soldered with the weather kit)"),
    R("R33", "1M", "WIND", "3V3", note="Reed switch pull-up, always on so counts are never missed"),
    C("C26", "1nF", "WIND", note="1 ms debounce: fast enough for ~40 Hz anemometer pulses"),
    R("R34", "1M", "RAIN", "3V3"),
    C("C27", "10nF", "RAIN"),
    R("R35", "10k", "VANE_ADC", "GND", note="Vane resistor network sits between VANE_PWR and VANE_ADC"),
    R("R36", "4.7k", "ONEWIRE", "AUX_3V3"),
    # Bonding point: a plated GND hole near J1/J6/J7, wired to the N bulkhead's ground lug
    # (docs/antenna-protection.md), so field-cable surges leave the box without crossing the board
    Part("H1", "Mechanical:MountingHole_Pad", "GND bond", {"1": "GND"},
         "MountingHole:MountingHole_3.2mm_M3_Pad_Via",
         note="M3 plated hole on GND, beside the field connectors. Short heavy lead to the N bulkhead lug"),
    # Mounting: four plain M3 holes near the corners to fix the board in the enclosure (the board was
    # widened 7 mm on the left in Dec 2026 to make room for them; see docs/schematic-revA.md)
    *[Part(h, "Mechanical:MountingHole", "M3 mount", {}, "MountingHole:MountingHole_3.2mm_M3",
           note="Non-plated M3 mounting hole, no copper within the screw head") for h in ("H2", "H3", "H4", "H5")],
    # ESD on all six live lines of the add-on cable (two of the same part as U16)
    Part("U17", "Power_Protection:SRV05-4", "SRV05-4",
         {"1": "AUX_3V3", "3": "WIND", "4": "RAIN", "6": "VANE_PWR", "5": None, "2": "GND"},
         lcsc="C7420376", note="SOT-23-6, I/O on 1/3/4/6, GND 2. VDD (5) left open on purpose: tied to a rail, its steering diodes would "
              "back-feed the switched pod/add-on rails from the always-on pull-ups. Open, it clamps through its 6 V zener. "
              "80 W 8/20 us, 1 pF, -55 to +125 C. Replaced a TPD4E05U06 (USON, needs X-ray) in Dec 2026. Place at J7"),
    Part("U18", "Power_Protection:SRV05-4", "SRV05-4",
         {"1": "VANE_ADC", "3": "ONEWIRE", "4": None, "6": None, "5": None, "2": "GND"},
         lcsc="C7420376", note="SOT-23-6, I/O on 1/3/4/6, GND 2. VDD (5) left open on purpose: tied to a rail, its steering diodes would "
              "back-feed the switched pod/add-on rails from the always-on pull-ups. Open, it clamps through its 6 V zener. "
              "80 W 8/20 us, 1 pF, -55 to +125 C. Replaced a TPD4E05U06 (USON, needs X-ray) in Dec 2026. Place at J7"),

    # ESP32 companion (powered sites). (J9 serial/expansion dropped Dec 2026.)
    CONN("J8", "ESP32", ["VSYS", "ESP_EN", "ESP_UART_A", "ESP_UART_B", "GND"], fp=PADS.format(n=5),
         manufacturer="hanxia", mpn="HX PZ2.54-1x5P ZZ", lcsc="C32713271",
         note="Vertical 2.54 mm pin header, -40 to +105 C, fitted by JLCPCB on every board since 12 Dec 2026 "
              "(was bare pads). Take Dupont leads to an ESP32 at sites that use one"),
], notes=[
    "I2C addresses: AHT20 0x38, INA3221 0x42, pod BME280 0x76 (SHT45 0x44 later). No clashes with the stock ProMicro sensor table.",
    "Field connectors: U16 (pod) and U17/U18 (add-ons) clamp ESD at J6/J7; place them at the connectors, GND straight to the plane.",
])

SHEETS = [power, mcu, radio, io]

# ---------------------------------------------------------------- LCSC part numbers (JLCPCB assembly)
# Looked up Dec 2026 (jlcsearch index, LCSC/JLCPCB listings). Every part is rated -40 C or lower.
# Resistor values, the LED and U8 were moved to JLCPCB Basic or Promotional parts (no feeder fee) on 11 Dec 2026.
# Check stock in the JLCPCB BOM upload before ordering: L1 (C2044311) had under 50.
LCSC_BY_VALUE = {
    # resistors (value, footprint size)
    ("0.1R 1%", "1206"): "C25334", ("1R 1%", "1206"): "C17928", ("20k", "0603"): "C4184",
    ("120R", "0402"): "C25079", ("330k 1%", "0402"): "C25778", ("200k 1%", "0402"): "C25764", ("665k 1%", "0402"): "C56583", ("0.2R 1%", "1206"): "C160920",
    ("470k 1%", "0402"): "C25790", ("510k 1%", "0402"): "C11616", ("68k 1%", "0402"): "C36871", ("100k 1%", "0402"): "C25741", ("100k", "0402"): "C25741",
    ("10k", "0402"): "C25744", ("10k 1%", "0402"): "C25744", ("0R", "0402"): "C17168", ("27k 1%", "0402"): "C25771",
    ("1M 1%", "0402"): "C26083", ("1M", "0402"): "C26083", ("10R", "0402"): "C25077",
    ("4.7M 1%", "0603"): "C23163", ("52.3k 1%", "0402"): "C26982",
    ("5.1k", "0402"): "C25905", ("1k", "0402"): "C11702", ("4.7k", "0402"): "C25900", ("330R", "0402"): "C25104",
    # capacitors. X5R (-55 to +85 C) where a JLCPCB Basic part exists (no loading fee); X7R/C0G otherwise
    ("10uF 50V X5R", "1206"): "C13585", ("100nF 50V", "0402"): "C307331", ("470pF", "0402"): "C1537",
    ("220nF", "0402"): "C16772", ("100nF", "0402"): "C1525", ("10uF 25V X5R", "0805"): "C15850",
    ("6.8pF C0G", "0402"): "C1576", ("100nF 50V X7R", "0603"): "C14663",
    ("4.7uF 25V X5R", "0805"): "C1779", ("22uF 6.3V X5R", "0805"): "C45783", ("10uF 6.3V X5R", "0805"): "C15850",
    ("1uF", "0402"): "C52923", ("1nF", "0402"): "C1523", ("10nF", "0402"): "C15195",
}
LCSC_BY_REF = {
    "J1": "C480516", "D1": "C8678", "D2": "C8678", "D5": "C8678", "L1": "C2044311", "U1": "C77905",
    "U2": "C2869734", "U3": "C2869734", "U4": "C181255", "U5": "C477447", "U6": "C2873354", "F1": "C20988",
    "J2": "C503478", "L2": "C354533", "U7": "C5119772", "U8": "C7420376", "J3": "C2894897", "F2": "C43379",
    "SW1": "C221895", "SW2": "C221895", "D3": "C2286", "TH1": "C41366926", "J5": "C496550", "L3": "C142168",
    "U9": "C5356643", "U10": "C2681320", "U11": "C2681320", "U12": "C2681320", "U13": "C2757850",
}
# Not assembled or not on LCSC: J4 (Tag-Connect pads), JP1/H1-H5 (pads and PCB features).
NO_LCSC = {"J4", "JP1", "H1", "H2", "H3", "H4", "H5"}


def _apply_lcsc():
    import re
    for sh in SHEETS:
        for p in sh.parts:
            if p.lib_id.startswith("power:") or p.ref in NO_LCSC or "LCSC" in p.fields:
                continue
            size = re.search(r"_(0402|0603|0805|1206)_", p.footprint or "")
            code = LCSC_BY_REF.get(p.ref) or LCSC_BY_VALUE.get((p.value, size and size.group(1)))
            if code:
                p.fields["LCSC"] = code
            elif not p.dnp:
                raise SystemExit(f"no LCSC number for {p.ref} {p.value} {p.footprint}")


_apply_lcsc()

ROOT_NOTES = [
    "YEG mesh node, rev A: nRF52840 (Raytac MDBT50Q-P1MV2) + SX1262 (G-NiceRF LORA1262-915TCXO).",
    "Pin-compatible with the ProMicro nRF52840 'faketec' target: see docs/pinmap.md.",
    "Design notes and calculations: docs/schematic-revA.md.",
    "Scaffold: every pin carries a global label. Draw wires as the schematic is refined.",
]
