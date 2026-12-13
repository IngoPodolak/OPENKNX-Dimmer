"""Schaltplan der OpenKNX-Controllerfront (Universal-Front, Designrichtlinie 4. Fassung, Stand 13.12.2026).

Eine Front für alle Geräte der Familie (heute Schaltaktor, LED-Dimmer, Heizungsaktor; künftige Geräte):
- bis 12 Kanäle: je Kanal ein RGB-Lichtpunkt und ein Taster. Bei weniger Kanälen bleiben die übrigen
  Lichtpunkte/Taster frei oder werden in der Firmware anders belegt (Mehrfarb-LEDs).
- KNX/SELV-Seite, nur aus dem Bus versorgt (NanoBCU V2, VCC2 = 5 V); USB-C nur zum Flashen.
- X1 (2 x 7, 2,54 mm) zur Basis, Belegung siehe ../../README.md Abschnitt 3.
Alle Bauteile mit LCSC-Nummer (bei JLCPCB bestückbar); Ersatzteile stehen im Feld "Alternative".
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from schem import Sheet, write_project

NCH = 12                                     # Höchstzahl der Kanäle (fest)

R0402 = "Resistor_SMD:R_0402_1005Metric"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
WS = "LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm"

GND, V33, V5 = "GND", "+3V3", "+5V"
# LCSC-Nummern der Standardwerte (Basisteile, soweit vorhanden)
LCSC_R = {"10k": "C25744", "1k": "C11702", "4.7k": "C25900", "5.1k": "C25905", "27R": "C25100", "33R": "C25105",
          "100k": "C25741"}
LCSC_C = {"100n": "C1525", "1u": "C52923", "10u": "C15850", "33p": "C1562"}
cnt = {}


def ref(p):
    cnt[p] = cnt.get(p, 0) + 1
    return "%s%d" % (p, cnt[p])


def R(s, val, a, b, fp=R0402):
    return s.add("Device:R", ref("R"), val, fp, {"1": a, "2": b}, fields={"LCSC": LCSC_R.get(val, "")})


def C(s, val, a, b, fp=C0402):
    return s.add("Device:C", ref("C"), val, fp, {"1": a, "2": b}, fields={"LCSC": LCSC_C.get(val, "")})


def flag(s, net):
    s.add("power:PWR_FLAG", ref("#FLG"), "PWR_FLAG", "", {"1": net})


def rp2040(s, gpio):
    nets = {}
    for p in ["1", "10", "22", "33", "42", "49", "43", "44", "48"]:
        nets[p] = V33
    nets["23"] = nets["50"] = nets["45"] = "DVDD"
    nets["57"] = nets["19"] = GND
    nets.update({"20": "XIN", "21": "XOUT", "24": "SWCLK", "25": "SWDIO", "26": "RUN",
                 "46": "USB_DM", "47": "USB_DP"})
    for p, n in {"51": "SD3", "52": "SCLK", "53": "SD0", "54": "SD2", "55": "SD1", "56": "SS"}.items():
        nets[p] = "QSPI_" + n
    gp = {0: 2, 1: 3, 2: 4, 3: 5, 4: 6, 5: 7, 6: 8, 7: 9, 8: 11, 9: 12, 10: 13, 11: 14, 12: 15, 13: 16, 14: 17,
          15: 18, 16: 27, 17: 28, 18: 29, 19: 30, 20: 31, 21: 32, 22: 34, 23: 35, 24: 36, 25: 37, 26: 38, 27: 39,
          28: 40, 29: 41}
    for g, pin in gp.items():
        if gpio.get(g):
            nets[str(pin)] = gpio[g]
    s.add("MCU_RaspberryPi:RP2040", ref("U"), "RP2040", "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm",
          nets, fields={"LCSC": "C2040"})
    s.add("Memory_Flash:W25Q128JVS", ref("U"), "W25Q128JVSIQ", "Package_SO:SOIC-8_5.23x5.23mm_P1.27mm",
          {"1": "QSPI_SS", "2": "QSPI_SD1", "3": "QSPI_SD2", "4": GND, "5": "QSPI_SD0", "6": "QSPI_SCLK",
           "7": "QSPI_SD3", "8": V33}, fields={"LCSC": "C97521"})
    C(s, "100n", V33, GND)
    # Quarz X322512MSB4SI: Lastkapazität 20 pF -> 2 x 33 pF (nicht 15 pF wie bei 10-pF-Quarzen)
    s.add("Device:Crystal_GND24", ref("Y"), "12MHz X322512MSB4SI", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
          {"1": "XIN", "2": GND, "3": "XOSC", "4": GND}, fields={"LCSC": "C9002", "Alternative": "ABM8-272-T3 (10 pF, dann 15 pF)"})
    R(s, "1k", "XOUT", "XOSC")
    C(s, "33p", "XIN", GND)
    C(s, "33p", "XOSC", GND)
    R(s, "10k", "RUN", V33)
    for _ in range(6):
        C(s, "100n", V33, GND)
    C(s, "1u", V33, GND, C0402)
    C(s, "1u", "DVDD", GND, C0402)
    C(s, "100n", "DVDD", GND)
    C(s, "100n", "DVDD", GND)


def build():
    cnt.clear()
    sheets = []
    s = Sheet("controller.kicad_sch", "Controller, KNX, USB-C, Verbinder X1", "A2")
    s.note("OpenKNX-Controllerfront (Universal-Front): KNX-/SELV-Seite, nur aus dem Bus versorgt (NanoBCU V2, VCC2 = 5 V).")
    s.note("USB-C nur zum Flashen; Bus und USB ueber je eine Schottky-Diode auf +5V entkoppelt; 3,3 V aus LDO.")
    s.note("X1 (2x7, 2,54 mm) zur Basis: nur KNX-/SELV-Signale, Trennung (ISO7762F) auf der Basis.")
    # X1
    s.add("Connector_Generic:Conn_02x07_Odd_Even", "J1", "X1 Buchse 2x7", "Connector_PinSocket_2.54mm:PinSocket_2x07_P2.54mm_Vertical",
          {"1": "KNX+", "2": GND, "3": GND, "4": GND, "5": V5, "6": V33, "7": "SPI_SCK", "8": "SPI_MOSI",
           "9": "SPI_MISO", "10": "CS_ADC", "11": "LATCH", "12": "IRQ", "13": "OW_IO", "14": "BASE_ID"},
          fields={"LCSC": "C38844"})
    cnt["J"] = 1
    # KNX
    s.add("ckf:NanoBCU2", ref("M"), "NanoBCU V2 (VCC2 5 V)", "",
          {"1": "KNX+", "2": GND, "3": "KNX_SAVE", "4": "KNX_TX", "5": "KNX_RX", "7": "5V_BCU"},
          fields={"Bestueckung": "selbst (OpenKNX-Modul)"})
    C(s, "10u", "5V_BCU", GND, C0805)
    R(s, "100k", "KNX+", "KNX_ADC")
    R(s, "10k", "KNX_ADC", GND)
    C(s, "100n", "KNX_ADC", GND)
    for a in ("5V_BCU", "VBUS"):
        s.add("Device:D_Schottky", ref("D"), "B5819W", "Diode_SMD:D_SOD-123", {"1": V5, "2": a},
              fields={"LCSC": "C8598", "Alternative": "SS14 (C2480, SMA)"})
    C(s, "10u", V5, GND, C0805)
    s.add("Regulator_Linear:AP2112K-3.3", ref("U"), "ME6211C33M5G-N", "Package_TO_SOT_SMD:SOT-23-5",
          {"1": V5, "2": GND, "3": V5, "5": V33}, fields={"LCSC": "C82942", "Alternative": "AP2112K-3.3TRG1 (C51118)"})
    C(s, "1u", V5, GND)
    C(s, "10u", V33, GND, C0805)
    R(s, "10k", V5, "V5_ADC")
    R(s, "10k", "V5_ADC", GND)
    # USB-C
    s.add("Connector:USB_C_Receptacle_USB2.0_16P", ref("J"), "USB-C stehend 8,8 mm", "ckf:USB_C_ShouHan_TYPE-C-16P-LTH8.8",
          {"A1": GND, "A12": GND, "B1": GND, "B12": GND, "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
           "A5": "CC1", "B5": "CC2", "A6": "USB_CDP", "B6": "USB_CDP", "A7": "USB_CDM", "B7": "USB_CDM", "S1": GND},
          fields={"LCSC": "C5187469", "Alternative": "GCT USB4115-03-C (gleiches Loetbild)"})
    R(s, "5.1k", "CC1", GND)
    R(s, "5.1k", "CC2", GND)
    s.add("Power_Protection:USBLC6-2SC6", ref("U"), "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
          {"1": "USB_CDP", "6": "USB_CDP", "3": "USB_CDM", "4": "USB_CDM", "2": GND, "5": "VBUS"},
          fields={"LCSC": "C7519"})
    R(s, "27R", "USB_CDP", "USB_DP")
    R(s, "27R", "USB_CDM", "USB_DM")
    # RP2040
    gpio = {0: "KNX_TX", 1: "KNX_RX", 2: "KNX_SAVE", 3: "TP_GP3", 4: "SPI_MISO", 5: "CS_ADC", 6: "SPI_SCK",
            7: "SPI_MOSI", 8: "LED_DATA3", 9: "PROG_LED", 10: "PROG_BTN", 11: "IN_CLK", 12: "IN_LOAD",
            13: "IN_DATA", 14: "IRQ", 15: "LATCH", 16: "I2C_SDA", 17: "I2C_SCL", 26: "KNX_ADC", 27: "V5_ADC",
            28: "BASE_ID"}
    rp2040(s, gpio)
    R(s, "1k", "QSPI_SS", "BOOTSEL")
    s.add("ckf:TS1187A", ref("SW"), "BOOT", "", {"1": "BOOTSEL", "4": GND}, fields={"LCSC": "C318884"})
    s.add("ckf:TS1187A", ref("SW"), "RESET", "", {"1": "RUN", "4": GND}, fields={"LCSC": "C318884"})
    s.add("ckf:TS1187A", ref("SW"), "PROG", "", {"1": "PROG_BTN", "4": GND}, fields={"LCSC": "C318884"})
    R(s, "10k", "PROG_BTN", V33)
    # PROG-LED: KiCad-Lötbild LED_0603, Pad 1 = Kathode
    s.add("Device:LED", ref("D"), "rot PROG", "LED_SMD:LED_0603_1608Metric", {"1": GND, "2": "PROG_A"},
          fields={"LCSC": "C2286"})
    R(s, "1k", "PROG_LED", "PROG_A")
    # Signale zur Basis: definierte Pegel, wenn keine Basis steckt bzw. beim Start
    R(s, "10k", "SPI_MISO", V33)
    R(s, "10k", "CS_ADC", V33)
    R(s, "10k", "LATCH", GND)
    R(s, "10k", "IRQ", V33)
    R(s, "10k", "BASE_ID", V33)
    R(s, "4.7k", "I2C_SDA", V33)
    R(s, "4.7k", "I2C_SCL", V33)
    # 1-Wire
    s.add("ckf:DS2484", ref("U"), "DS2484R+T", "",
          {"6": V33, "2": "I2C_SDA", "3": "I2C_SCL", "1": V33, "5": "OW_IO", "4": GND},
          fields={"LCSC": "C124886"})
    C(s, "100n", V33, GND)
    for n in ("SWCLK", "SWDIO", "TP_GP3", V33, GND):
        s.add("Connector:TestPoint", ref("TP"), n, "TestPoint:TestPoint_Pad_D1.0mm", {"1": n})
    for n in (V33, V5, GND, "VBUS", "5V_BCU", "DVDD", "KNX+"):
        flag(s, n)
    sheets.append(s)

    s = Sheet("bedienung.kicad_sch", "Lichtpunkte (RGB) und Taster", "A2")
    s.note("Bis 12 Kanaele: Lichtpunkt + Taster je Kanal. Freie Kanaele: nicht genutzt oder in der Firmware umbelegt.")
    s.note("LED-Kette: NETZ, HAND, K1..K12. Tasterkette 74HC165: Bit0 HAND, Bit1..12 Kanal 1..12, Rest +3V3.")
    s.add("74xGxx:74AHCT1G125", ref("U"), "SN74AHCT1G125DBVR", "Package_TO_SOT_SMD:SOT-23-5",
          {"1": GND, "2": "LED_DATA3", "3": GND, "4": "LED_DATA5", "5": V5}, fields={"LCSC": "C7484"})
    C(s, "100n", V5, GND)
    R(s, "33R", "LED_DATA5", "LED_D0")
    names = ["NETZ", "HAND"] + ["K%d" % i for i in range(1, NCH + 1)]
    for i, nm in enumerate(names):
        if i % 4 == 0:
            s.newrow()
        din, dout = "LED_D%d" % i, ("LED_D%d" % (i + 1)) if i < len(names) - 1 else None
        s.add("LED:WS2812B-2020", ref("LED"), "RGB %s" % nm, WS, {"1": dout, "2": GND, "3": din, "4": V5},
              fields={"LCSC": "C965555", "Alternative": "XINGLIGHT XL-2020RGBC-WS2812B (C5349955), gleiche Pinfolge"})
        C(s, "100n", V5, GND)
    s.newrow()
    inputs = ["BTN_HAND"] + ["BTN_K%d" % i for i in range(1, NCH + 1)]
    pins_d = ["11", "12", "13", "14", "3", "4", "5", "6"]
    for k in range(2):
        d = inputs[8 * k: 8 * k + 8]
        d += [V33] * (8 - len(d))
        q7 = "IN_DATA" if k == 0 else "IN_C1"
        ds = "IN_C1" if k == 0 else GND
        nets = {"1": "IN_LOAD", "2": "IN_CLK", "8": GND, "9": q7, "10": ds, "15": GND, "16": V33}
        nets.update({p: n for p, n in zip(pins_d, d)})
        s.add("74xx:74HC165", ref("U"), "74HC165D", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", nets,
              fields={"LCSC": "C5613"})
        C(s, "100n", V33, GND)
    for i, b in enumerate(inputs):
        if i % 6 == 0:
            s.newrow()
        s.add("ckf:TS1187A", ref("SW"), "Taster " + names[i + 1], "", {"1": b, "4": GND}, fields={"LCSC": "C318884"})
        R(s, "10k", b, V33)
    sheets.append(s)
    return sheets


if __name__ == "__main__":
    out = sys.argv[1]
    write_project(out, os.path.basename(out.rstrip("/")), build(), "OpenKNX-Controllerfront")
    print("geschrieben:", out)
