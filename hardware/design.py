"""Netzliste LED-Dimmer 12-fach (24 V CV, Low-Side, Strommessung, KNX via NanoBCU).

P = Leistungsplatine: Klemmen, Sicherungen, MOSFETs, Shunts, INA381, Gatetreiber,
    Portexpander/ADC, Versorgung 24V -> 5V/3V3/12V
F = Frontplatine: RP2040 + Flash + USB, NanoBCU (gesteckt) + Isolator,
    Ein/Bus/Aus-Schalter, Duo-LEDs (rot/grün), Prog-Taster
Verbindung: 2x16 Wannenstecker + Flachbandkabel.
"""
from collections import OrderedDict

NCH = 12
parts = OrderedDict()


def add(ref, board, fp, value, pins, mpn="", lcsc="", side="F", note=""):
    assert ref not in parts, ref
    parts[ref] = dict(board=board, fp=fp, value=value, pins=pins, mpn=mpn, lcsc=lcsc, side=side, note=note)


# ---------------------------------------------------------------- Footprints
R0402 = "Resistor_SMD:R_0402_1005Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
L = "lcsc:"  # EasyEDA/LCSC-Footprints (exakt passend zu den JLC-Teilen)
SOIC8 = L + "SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL"
VSSOP10 = "Package_SO:VSSOP-10_3x3mm_P0.5mm"
IDC = L + "CONN-TH_32P-P2.54_KINGHELM_KH-2.54PH180-2X16P-L8.9"

RES = {"10k": "C25744", "1k": "C11702", "100k": "C25741", "10R": "C25077", "2k2": "C25879",
       "5k1": "C25905", "27R": "C25100", "12k": "C25752", "27k": "C25771", "47k": "C25792"}
CAP = {"100n": "C1525", "1u": "C52923", "10n": "C15195", "15p": "C1548"}


def R(ref, board, val, a, b, fp=R0402, side="F"):
    add(ref, board, fp, val, {"1": a, "2": b}, lcsc=RES[val], mpn=f"0402 {val} 1%", side=side)


def C(ref, board, val, a, b, fp=C0402, side="F", lcsc=None, mpn=None):
    add(ref, board, fp, val, {"1": a, "2": b}, lcsc=lcsc or CAP[val], mpn=mpn or f"{val}", side=side)


# Flachband 2x16 (gleiche Belegung auf beiden Platinen)
RIBBON = {1: "+3V3", 2: "GND", 3: "SDA", 4: "SCL", 5: "EXP_INT", 6: "MCU_TX", 7: "MCU_RX", 8: "BCU_SAVE_M"}
for i in range(1, 13):
    RIBBON[7 + 2 * i] = f"IN{i}"
    RIBBON[8 + 2 * i] = f"EN{i}"
assert sorted(RIBBON) == list(range(1, 33))

# =========================================================== Leistungsplatine
P = "P"
add("J1", P, L + "WAGO_2604-1104", "2604-1104 24V", {"1": "+24V", "2": "+24V", "3": "VIN-", "4": "VIN-"},
    mpn="WAGO 2604-1104", lcsc="C3309598")
add("J2", P, L + "WAGO_2604-1102", "2604-1102 KNX", {"1": "KNX+", "2": "KNX-"}, mpn="WAGO 2604-1102", lcsc="C3309286")
for blk, ref in ((0, "J3"), (1, "J4")):
    pins = {}
    for g in range(3):
        ch = blk * 6 + g * 2 + 1
        pins[str(g * 3 + 1)] = "+24V"
        pins[str(g * 3 + 2)] = f"CH{ch}"
        pins[str(g * 3 + 3)] = f"CH{ch+1}"
    add(ref, P, L + "WAGO_2604-1109", "2604-1109 Ausgänge", pins, mpn="WAGO 2604-1109", lcsc="",
        note="bei JLC ggf. als Fremdteil (global sourcing)")

add("D1", P, "Diode_SMD:D_SMB", "SMBJ30A", {"1": "+24V", "2": "GND"}, mpn="SMBJ30A", lcsc="C3720247")
add("CB1", P, L + "CAP-SMD_BD10.0-L10.3-W10.3-FD", "470u/35V Hybrid", {"1": "+24V", "2": "GND"}, mpn="EEH-ZS1V471P", lcsc="C403803")
add("CB2", P, L + "CAP-SMD_BD10.0-L10.3-W10.3-FD", "470u/35V Hybrid", {"1": "+24V", "2": "GND"}, mpn="EEH-ZS1V471P", lcsc="C403803",
    side="B")
# Verpolschutz: N-MOSFET im Minuspfad (Drain = Klemme, Source = GND), Gate über 10k an +24V, Z-Diode 12 V
add("QV1", P, L + "PG-TDSON-8-FL_L5.0-W6.0-P1.27-LS6.2-BL", "BSC010N04LS Verpolschutz",
    {"1": "GND", "2": "GND", "3": "GND", "4": "VP_G", "5": "VIN-", "6": "VIN-", "7": "VIN-", "8": "VIN-"},
    mpn="BSC010N04LS", lcsc="C501508", side="B")
add("DZ1", P, L + "SOD-123_L2.8-W1.8-LS3.7-RD", "BZT52C12", {"1": "VP_G", "2": "GND"}, mpn="BZT52C12", lcsc="C43491", side="B")
R("RZ1", P, "10k", "+24V", "VP_G", side="B")
R("RZ2", P, "100k", "VP_G", "GND", side="B")

# Logikversorgung
add("D2", P, "Diode_SMD:D_SMA", "SS34", {"1": "V24L", "2": "+24V"}, mpn="SS34", lcsc="C8678")
C("C1", P, "10u/50V", "V24L", "GND", fp=C1206, lcsc="C13585", mpn="CL31A106KBHNNNE")
C("C2", P, "100n", "V24L", "GND")
add("U1", P, L + "SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BR", "TPS560430XF",
    {"1": "BUCK_CB", "2": "GND", "3": "BUCK_FB", "4": "V24L", "5": "V24L", "6": "BUCK_SW"},
    mpn="TPS560430XFDBVR", lcsc="C523980")
C("C3", P, "100n", "BUCK_CB", "BUCK_SW")
add("L1", P, L + "IND-SMD_L4.0-W4.0", "10uH", {"1": "BUCK_SW", "2": "+5V"}, mpn="SWPA4030S100MT", lcsc="C38117")
R("R1", P, "47k", "+5V", "BUCK_FB")
R("R2", P, "12k", "BUCK_FB", "GND")
C("C4", P, "22u", "+5V", "GND", fp=C0805, lcsc="C45783", mpn="CL21A226MAQNNNE")
C("C5", P, "22u", "+5V", "GND", fp=C0805, lcsc="C45783", mpn="CL21A226MAQNNNE")
add("U2", P, "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "AMS1117-3.3", {"1": "GND", "2": "+3V3", "3": "+5V"},
    mpn="AMS1117-3.3", lcsc="C6186")
C("C6", P, "22u", "+3V3", "GND", fp=C0805, lcsc="C45783", mpn="CL21A226MAQNNNE")
add("U3", P, L + "SOT-89-3_L4.5-W2.5-P1.50-LS4.2-TL", "L78L12", {"1": "+12V", "2": "GND", "3": "V24L"},
    mpn="L78L12ACUTR", lcsc="C69601")
C("C7", P, "1u", "V24L", "GND", fp=C0603, lcsc="C15849", mpn="CL10A105KB8NNNC")
C("C8", P, "10u", "+12V", "GND", fp=C0805, lcsc="C15850", mpn="CL21A106KAYNNNE")

# I2C-Peripherie
R("R3", P, "2k2", "+3V3", "SDA")
R("R4", P, "2k2", "+3V3", "SCL")
R("R5", P, "10k", "+3V3", "EXP_INT")
R("R6", P, "10k", "OC_RESET", "GND")
R("R7", P, "10k", "+3V3", "OC_REF")          # 3,3V*27k/37k = 2,41V -> 12 A
R("R8", P, "27k", "OC_REF", "GND")
C("C9", P, "100n", "OC_REF", "GND")
R("R9", P, "100k", "V24L", "V24_MON")         # 24V -> 2,18V
R("R10", P, "10k", "V24_MON", "GND")
C("C10", P, "100n", "V24_MON", "GND")
add("TH1", P, R0402, "NTC 10k", {"1": "NTC", "2": "GND"}, mpn="NCP15XH103F03RC", lcsc="C77131")
R("R11", P, "10k", "+3V3", "NTC")


def tca(ref, a0, nets):
    pads = ["4", "5", "6", "7", "8", "9", "10", "11", "13", "14", "15", "16", "17", "18", "19", "20"]
    pins = {"1": "EXP_INT", "24": "+3V3", "12": "GND", "22": "SCL", "23": "SDA",
            "21": "+3V3" if a0 else "GND", "2": "GND", "3": "GND"}
    for k, pad in enumerate(pads):
        pins[pad] = nets[k] if k < len(nets) else ""
    add(ref, P, L + "TSSOP-24_L7.8-W4.4-P0.65-LS6.4-BL", "TCA9555", pins, mpn="TCA9555PWR", lcsc="C465732")


tca("U4", 0, [f"EN{i}" for i in range(1, 13)])                       # 0x20 EN-Rücklesen
tca("U5", 1, [f"CHS{i}" for i in range(1, 13)] + ["OC_RESET"])       # 0x21 Lasterkennung + OC-Reset
C("C11", P, "100n", "+3V3", "GND")
C("C12", P, "100n", "+3V3", "GND")


def ads(ref, a0, nets, cref):
    pins = {"9": "GND", "11": "GND", "16": "+3V3", "14": "SCL", "15": "SDA", "12": "+3V3" if a0 else "GND",
            "13": "GND", "10": f"REF_{ref}"}
    for k in range(8):
        pins[str(k + 1)] = nets[k] if k < len(nets) else "GND"
    add(ref, P, L + "TSSOP-16_L5.0-W4.4-P0.65-LS6.4-BL", "ADS7828", pins, mpn="ADS7828EIPWRQ1", lcsc="C701651")
    C(cref, P, "2u2", f"REF_{ref}", "GND", fp=C0603, lcsc="C23630", mpn="CL10A225KO8NNNC")


ads("U6", 0, [f"ISN{i}" for i in range(1, 9)], "C13")                       # 0x48
ads("U7", 1, [f"ISN{i}" for i in range(9, 13)] + ["V24_MON", "NTC"], "C14")   # 0x49
C("C15", P, "100n", "+3V3", "GND")
C("C16", P, "100n", "+3V3", "GND")


def cd4050(ref, nin, nout):
    io = [("3", "2"), ("5", "4"), ("7", "6"), ("9", "10"), ("11", "12"), ("14", "15")]
    pins = {"1": "+3V3", "8": "GND", "13": "", "16": ""}
    for k, (i, o) in enumerate(io):
        pins[i] = nin[k]
        pins[o] = nout[k]
    add(ref, P, L + "SOIC-16_L9.9-W3.9-P1.27-LS6.0-BL", "CD4050B", pins, mpn="CD4050BM", lcsc="C22397245")


cd4050("U8", [f"CHD{i}" for i in range(1, 7)], [f"CHS{i}" for i in range(1, 7)])
cd4050("U9", [f"CHD{i}" for i in range(7, 13)], [f"CHS{i}" for i in range(7, 13)])
C("C17", P, "100n", "+3V3", "GND")
C("C18", P, "100n", "+3V3", "GND")

for k in range(6):
    a, b = 2 * k + 1, 2 * k + 2
    add(f"U{10+k}", P, SOIC8, "UCC27524",
        {"1": f"EN{a}", "2": f"IN{a}", "3": "GND", "4": f"IN{b}", "5": f"GD{b}", "6": "+12V", "7": f"GD{a}", "8": f"EN{b}"},
        mpn="UCC27524DR", lcsc="C465729", side="B")
    C(f"C{20+k}", P, "1u", "+12V", "GND", fp=C0603, lcsc="C15849", mpn="CL10A105KB8NNNC", side="B")

for i in range(1, NCH + 1):
    add(f"F{i}", P, L + "FUSE_3568", "Mini-Flachsicherung", {"1": f"CH{i}", "2": f"DR{i}"},
        mpn="Keystone 3568", lcsc="C5249699")
    add(f"Q{i}", P, L + "PG-TDSON-8-FL_L5.0-W6.0-P1.27-LS6.2-BL", "BSC016N06NS 60V",
        {"1": f"SH{i}", "2": f"SH{i}", "3": f"SH{i}", "4": f"G{i}", "5": f"DR{i}", "6": f"DR{i}",
         "7": f"DR{i}", "8": f"DR{i}"}, mpn="BSC016N06NS", lcsc="C454269")
    add(f"DF{i}", P, L + "SMA_L4.4-W2.8-LS5.4-R-RD", "SS54 Freilauf", {"1": f"DR{i}", "2": "+24V"},
        mpn="SS54", lcsc="C22452", side="B")
    add(f"RS{i}", P, L + "RES-SMD_L6.4-W3.2-1", "2mR 3W", {"1": f"SH{i}", "2": "GND"},
        mpn="HoLLR2512-3W-2mR-1%", lcsc="C2994640")
    add(f"UA{i}", P, VSSOP10, "INA381A3",
        {"1": f"SH{i}", "2": "+3V3", "3": f"EN{i}", "4": "OC_RESET", "5": "GND", "6": "",
         "7": "OC_REF", "8": f"ISN{i}", "9": f"ISN{i}", "10": "GND"}, mpn="INA381A3IDGSR", lcsc="C1849466")
    C(f"CA{i}", P, "100n", "+3V3", "GND")
    R(f"RG{i}", P, "10R", f"GD{i}", f"G{i}", side="B")
    R(f"RGP{i}", P, "10k", f"G{i}", "GND", side="B")
    R(f"RIP{i}", P, "10k", f"IN{i}", "GND", side="B")
    R(f"RE{i}", P, "10k", "+3V3", f"EN{i}", side="B")
    R(f"RT{i}", P, "100k", f"CH{i}", f"CHD{i}", side="B")
    R(f"RB{i}", P, "100k", f"CHD{i}", "GND", side="B")
    C(f"CT{i}", P, "100n", f"CHD{i}", "GND", side="B")

for k in range(6):
    C(f"CM{k+1}", P, "10u/50V", "+24V", "GND", fp=C1206, lcsc="C13585", mpn="CL31A106KBHNNNE", side="B")

# KNX: NanoBCU (stehend eingelötet) + galvanische Trennung
add("J6", P, "Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical", "NanoBCU",
    {"1": "KNX+", "2": "KNX-", "3": "BCU_SAVE", "4": "BCU_RX", "5": "BCU_TX", "6": "BCU_3V3", "7": ""},
    mpn="NanoBCU (OpenKNX), selbst einlöten", lcsc="", note="DNP")
add("U16", P, L + "SSOP-16_L4.9-W3.9-P0.64-LS6.0-BL", "ISO7731F",
    {"1": "BCU_3V3", "2": "KNX-", "3": "BCU_TX", "4": "BCU_SAVE", "5": "BCU_RX", "6": "", "7": "BCU_3V3",
     "8": "KNX-", "9": "GND", "10": "+3V3", "11": "", "12": "MCU_TX", "13": "BCU_SAVE_M", "14": "MCU_RX",
     "15": "GND", "16": "+3V3"}, mpn="ISO7731FDBQR", lcsc="C2866763", side="B")
C("C26", P, "100n", "BCU_3V3", "KNX-", side="B")
C("C27", P, "100n", "+3V3", "GND", side="B")

add("J5", P, IDC, "2x16 Wanne", {str(k): v for k, v in RIBBON.items()}, mpn="KH-2.54PH180-2X16P-L8.9", lcsc="C5157639")

# ================================================================ Frontplatine
FB = "F"
add("J101", FB, IDC, "2x16 Wanne", {str(k): v for k, v in RIBBON.items()}, mpn="KH-2.54PH180-2X16P-L8.9",
    lcsc="C5157639", side="B")
C("C101", FB, "10u", "+3V3", "GND", fp=C0805, lcsc="C15850", mpn="CL21A106KAYNNNE", side="B")

# RP2040
gpio_pad = {0: "2", 1: "3", 2: "4", 3: "5", 4: "6", 5: "7", 6: "8", 7: "9", 8: "11", 9: "12", 10: "13", 11: "14",
            12: "15", 13: "16", 14: "17", 15: "18", 16: "27", 17: "28", 18: "29", 19: "30", 20: "31", 21: "32",
            22: "34", 23: "35", 24: "36", 25: "37", 26: "38", 27: "39", 28: "40", 29: "41"}
gpio_net = {i: f"PWM{i+1}" for i in range(12)}
gpio_net.update({12: "MCU_TX", 13: "MCU_RX", 14: "SDA", 15: "SCL", 16: "EXP_INT", 17: "PROG_BTN",
                 18: "PROG_LED", 19: "BCU_SAVE_M", 20: "AW_INT"})
rp = {"1": "+3V3", "10": "+3V3", "22": "+3V3", "33": "+3V3", "42": "+3V3", "49": "+3V3",
      "23": "+1V1", "50": "+1V1", "45": "+1V1", "44": "+3V3", "43": "+3V3", "48": "+3V3",
      "19": "GND", "57": "GND", "20": "XIN", "21": "XOUT_R", "24": "SWCLK", "25": "SWDIO", "26": "RUN",
      "46": "USB_DM_C", "47": "USB_DP_C",
      "51": "QSPI_SD3", "52": "QSPI_SCLK", "53": "QSPI_SD0", "54": "QSPI_SD2", "55": "QSPI_SD1", "56": "QSPI_SS"}
for g, pad in gpio_pad.items():
    rp[pad] = gpio_net.get(g, "")
add("U101", FB, L + "LQFN-56_L7.0-W7.0-P0.4-EP", "RP2040", rp, mpn="RP2040", lcsc="C2040", side="B")
for k in range(6):
    C(f"C{110+k}", FB, "100n", "+3V3", "GND", side="B")
C("C116", FB, "1u", "+1V1", "GND", side="B")
C("C117", FB, "100n", "+1V1", "GND", side="B")
C("C118", FB, "1u", "+3V3", "GND", side="B")
add("U102", FB, L + "SOIC-8_L5.3-W5.3-P1.27-LS8.0-BL", "W25Q128JVS",
    {"1": "QSPI_SS", "2": "QSPI_SD1", "3": "QSPI_SD2", "4": "GND", "5": "QSPI_SD0", "6": "QSPI_SCLK",
     "7": "QSPI_SD3", "8": "+3V3"}, mpn="W25Q128JVSIQ", lcsc="C97521", side="B")
C("C119", FB, "100n", "+3V3", "GND", side="B")
R("R101", FB, "10k", "+3V3", "QSPI_SS", side="B")
R("R102", FB, "1k", "QSPI_SS", "BOOT_R", side="B")
add("SW101", FB, L + "SW-SMD_4P-L5.1-W5.1-P3.70-LS6.5-TL_H1.5", "BOOTSEL", {"1": "BOOT_R", "2": "", "3": "", "4": "GND"},
    mpn="TS-1187A-B-A-B", lcsc="C318884", side="B")
R("R103", FB, "10k", "+3V3", "RUN", side="B")
C("C120", FB, "100n", "RUN", "GND", side="B")
add("Y101", FB, "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "12MHz", {"1": "XIN", "2": "GND", "3": "XOUT", "4": "GND"},
    mpn="X322512MSB4SI", lcsc="C9002", side="B")
R("R104", FB, "1k", "XOUT_R", "XOUT", side="B")
C("C121", FB, "15p", "XIN", "GND", side="B")
C("C122", FB, "15p", "XOUT", "GND", side="B")
add("J102", FB, L + "USB-C-SMD_SOUHAN_TYPE-C-16PLT-H6.5", "USB-C stehend (Front)",
    {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "A4": "", "A9": "", "B4": "", "B9": "",
     "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM", "A8": "", "B8": "",
     "0": "GND"}, mpn="TYPE-C 16PLT-H6.5", lcsc="C3151748",
    note="nur Daten; Gerät zum Flashen mit 24 V versorgen")
R("R105", FB, "5k1", "CC1", "GND", side="B")
R("R106", FB, "5k1", "CC2", "GND", side="B")
R("R107", FB, "27R", "USB_DP", "USB_DP_C", side="B")
R("R108", FB, "27R", "USB_DM", "USB_DM_C", side="B")
for n, net in (("TP101", "SWCLK"), ("TP102", "SWDIO"), ("TP103", "GND")):
    add(n, FB, "TestPoint:TestPoint_Pad_D1.0mm", net, {"1": net}, side="B")
for i in range(1, 13):
    R(f"RI{i}", FB, "1k", f"PWM{i}", f"IN{i}", side="B")
R("R109", FB, "10k", "+3V3", "AW_INT", side="B")

def aw(ref, ad0, nets, order=None):
    # Pinzuordnung nach Lage der LEDs (Firmware ordnet frei zu): siehe AW_MAP in der Firmware-Doku
    order = order or ["5", "6", "7", "8", "10", "11", "12", "13", "1", "2", "3", "4", "14", "15", "16", "17"]
    pins = {"21": "+3V3", "9": "GND", "25": "GND", "19": "SCL", "20": "SDA", "22": "AW_INT", "23": "+3V3",
            "18": "+3V3" if ad0 else "GND", "24": "GND"}
    for k, pad in enumerate(order):
        pins[pad] = nets[k] if k < len(nets) else ""
    add(ref, FB, L + "VFQFPN-24_L4.0-W4.0-P0.50-BL-EP2.8", "AW9523B", pins, mpn="AW9523BTQR", lcsc="C148077", side="B")


la = sum(([f"LG{i}", f"LR{i}"] for i in range(1, 9)), [])
lb = sum(([f"LG{i}", f"LR{i}"] for i in range(9, 13)), []) + ["L24V", "LHG", "LHR"]
aw("U104", 0, la, ["1", "17", "2", "16", "3", "15", "4", "14", "13", "5", "12", "6", "11", "7", "10", "8"])   # 0x58
aw("U105", 1, lb, ["4", "5", "6", "7", "8", "10", "11", "12", "13", "14", "15", "1", "2", "3", "16", "17"])  # 0x59
C("C125", FB, "100n", "+3V3", "GND", side="B")
C("C126", FB, "100n", "+3V3", "GND", side="B")
for i in range(1, 13):
    add(f"LED{i}G", FB, LED0603, "grün", {"1": f"LG{i}", "2": "+3V3"}, mpn="19-217/GHC-YR1S2/3T", lcsc="C72043")
    add(f"LED{i}R", FB, LED0603, "rot", {"1": f"LR{i}", "2": "+3V3"}, mpn="KT-0603R", lcsc="C2286")
    # DP3T: Reihe A (1-4): Stellung EIN brückt 1-2 -> IN auf 3V3
    #       Reihe B (5-8): Stellung AUS brückt 5-6 -> EN auf GND (6,7,8 = GND -> unabhängig vom Kontaktaufbau)
    add(f"S{i}", FB, L + "SW-TH_MSS23D19G20-B", "EIN/BUS/AUS",
        {"1": f"IN{i}", "2": "+3V3", "3": "", "4": "", "5": f"EN{i}", "6": "GND", "7": "GND", "8": "GND"},
        mpn="MSS23D19G20-B", lcsc="C22435674")
add("LED14", FB, LED0603, "grün 24V", {"1": "L24V", "2": "+3V3"}, mpn="19-217/GHC-YR1S2/3T", lcsc="C72043")
add("LED15G", FB, LED0603, "grün HAND", {"1": "LHG", "2": "+3V3"}, mpn="19-217/GHC-YR1S2/3T", lcsc="C72043")
add("LED15R", FB, LED0603, "rot HAND", {"1": "LHR", "2": "+3V3"}, mpn="KT-0603R", lcsc="C2286")
add("LED13", FB, LED0603, "rot PROG", {"1": "GND", "2": "PROG_LED_K"}, mpn="KT-0603R", lcsc="C2286")
R("R110", FB, "1k", "PROG_LED", "PROG_LED_K")
add("SW102", FB, L + "SW-SMD_4P-L5.1-W5.1-P3.70-LS6.5-TL_H1.5", "PROG", {"1": "PROG_BTN", "2": "", "3": "", "4": "GND"},
    mpn="TS-1187A-B-A-B", lcsc="C318884")
R("R111", FB, "10k", "+3V3", "PROG_BTN")


def nets(board):
    s = set()
    for r, p in parts.items():
        if p["board"] == board:
            s |= {n for n in p["pins"].values() if n}
    return sorted(s)


if __name__ == "__main__":
    from collections import Counter
    for b in "PF":
        refs = [r for r, p in parts.items() if p["board"] == b]
        c = Counter()
        for r in refs:
            for n in parts[r]["pins"].values():
                if n:
                    c[n] += 1
        print(b, len(refs), "Bauteile,", len(c), "Netze; Einzelnetze:", [n for n, k in c.items() if k == 1])
