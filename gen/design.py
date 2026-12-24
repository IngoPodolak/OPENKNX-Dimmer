"""Netzliste LED-Dimmer 12-fach (24 V CV, Low-Side, Strommessung) nach OpenKNX-Designrichtlinie 4. Fassung.

P = Basis (Grundplatine): Klemmen (Abgänge oben, Einspeisung + KNX + Sicherungen unten), Leistungsteil,
    Strommessung, Versorgung. Basis-Controller STM32G0B1 als SPI-Slave der Front (getrennt durch ISO6762):
    PWM 16 bit mit versetzten Kanälen und wählbarer Frequenz, Messung, Sicherungseingänge.
    Ohne gültige Rahmen von der Front schaltet er alle Kanäle ab; im Reset sperrt ein Pull-down die Gate-Treiber.
F = Controllerfront (gemeinsamer Baustein, common/controllerfront): NanoBCU V2, RP2040 + 16 MB Flash,
    USB-C vorne, RGB-Lichtpunkte (WS2812B-2020), Taster über 74HC165, PROG-LED diskret.
Verbindung: X1 2 x 7, Raster 2,54 (Buchse Front, Stiftleiste Basis), Belegung siehe common/controllerfront.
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
L = "lcsc:"  # EasyEDA/LCSC-Footprints (exakt passend zu den JLC-Teilen)
SOIC8 = L + "SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL"
SOIC16 = L + "SOIC-16_L9.9-W3.9-P1.27-LS6.0-BL"
SOT5 = L + "SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BR"
VSSOP10 = "Package_SO:VSSOP-10_3x3mm_P0.5mm"
SW = L + "SW-SMD_4P-L5.1-W5.1-P3.70-LS6.5-TL_H1.5"

RES = {"10k": "C25744", "1k": "C11702", "100k": "C25741", "10R": "C25077", "2k2": "C25879", "4k7": "C25900",
       "5k1": "C25905", "470R": "C25117", "680R": "C25130", "33k": "C25779", "27R": "C25100", "12k": "C25752", "27k": "C25771", "47k": "C25792", "22k": "C25768"}
CAP = {"100n": "C307331", "1u": "C52923", "10n": "C15195", "15p": "C1548"}  # 100n: 50 V, C2 liegt an der 24-V-Versorgung


def R(ref, board, val, a, b, fp=R0402, side="F"):
    add(ref, board, fp, val, {"1": a, "2": b}, lcsc=RES[val], mpn=f"0402 {val} 1%", side=side)


def C(ref, board, val, a, b, fp=C0402, side="F", lcsc=None, mpn=None):
    add(ref, board, fp, val, {"1": a, "2": b}, lcsc=lcsc or CAP[val], mpn=mpn or f"{val}", side=side)


# X1 Front <-> Basis (common/controllerfront/pinbelegung_X1.csv). Alles KNX-/SELV-seitig.
X1_BASE = {1: "KNX+", 2: "KNX-", 3: "KNX-", 4: "KNX-", 5: "", 6: "+3V3_K", 7: "K_SCK", 8: "K_MOSI",
           9: "K_MISO", 10: "K_CS", 11: "K_LATCH", 12: "K_IRQ", 13: "", 14: "BASE_ID"}
X1_FRONT = {1: "KNX+", 2: "GND", 3: "GND", 4: "GND", 5: "+5V", 6: "+3V3", 7: "SPI_SCK", 8: "SPI_MOSI",
            9: "SPI_MISO", 10: "CS_ADC", 11: "LATCH", 12: "IRQ", 13: "", 14: "BASE_ID"}

# =========================================================== Basis (Leistungsplatine)
P = "P"
# ---- Klemmen: oben Abgänge, unten Einspeisung (+ + - -) und KNX
add("J1", P, L + "WAGO_2604-1104", "2604-1104 24V", {"1": "+24V", "2": "+24V", "3": "VIN-", "4": "VIN-"},
    mpn="WAGO 2604-1104", lcsc="C3309598")
add("J2", P, L + "KNX_Busklemme", "KNX rot/schwarz", {"1": "KNX+", "2": "KNX-"}, mpn="WAGO 243-211 o. ä. (Stifte)",
    note="Stifte für Standard-Busklemme")
for blk, ref in ((0, "J3"), (1, "J4")):
    # Klemme um 180° gedreht eingebaut (Leitereinführung nach oben): Pin 9 liegt links.
    # Von links nach rechts: +24V, CHa, CHb, +24V, ... (ein + je zwei Kanäle, z. B. für CCT)
    pins = {}
    for idx in range(9):
        g, k = divmod(idx, 3)
        ch = blk * 6 + g * 2 + 1
        pins[str(9 - idx)] = ["+24V", f"CH{ch}", f"CH{ch+1}"][k]
    add(ref, P, L + "WAGO_2604-1109", "2604-1109 Abgänge", pins, mpn="WAGO 2604-1109", lcsc="",
        note="bei JLC ggf. als Fremdteil (global sourcing)")

# ---- Einspeisung, Verpolschutz, Puffer
add("D1", P, "Diode_SMD:D_SMB", "SMBJ30A", {"1": "+24V", "2": "GND"}, mpn="SMBJ30A", lcsc="C113998")
add("CB1", P, L + "CAP-SMD_BD10.0-L10.3-W10.3-FD", "470u/35V Hybrid", {"1": "+24V", "2": "GND"},
    mpn="EEH-ZS1V471P", lcsc="C403803")
add("CB2", P, L + "CAP-SMD_BD10.0-L10.3-W10.3-FD", "470u/35V Hybrid", {"1": "+24V", "2": "GND"},
    mpn="EEH-ZS1V471P", lcsc="C403803")
add("QV1", P, L + "PG-TDSON-8-FL_L5.0-W6.0-P1.27-LS6.2-BL", "BSC010N04LS Verpolschutz",
    {"1": "GND", "2": "GND", "3": "GND", "4": "VP_G", "5": "VIN-", "6": "VIN-", "7": "VIN-", "8": "VIN-"},
    mpn="BSC010N04LS", lcsc="C501508", side="B")
add("DZ1", P, L + "SOD-123_L2.8-W1.8-LS3.7-RD", "BZT52C12", {"1": "VP_G", "2": "GND"}, mpn="BZT52C12",
    lcsc="C43491", side="B")
R("RZ1", P, "10k", "+24V", "VP_G", side="B")
R("RZ2", P, "100k", "VP_G", "GND", side="B")
for k in range(6):
    C(f"CM{k+1}", P, "10u/50V", "+24V", "GND", fp=C1206, lcsc="C13585", mpn="CL31A106KBHNNNE", side="B")

# ---- Logikversorgung 24 V -> 5 V -> 3,3 V, 12 V für die Gate-Treiber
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

# ---- KNX-/SELV-Insel: Busklemme, X1, Seite 1 des Isolators, Kennung
add("X1", P, "Connector_PinHeader_2.54mm:PinHeader_2x07_P2.54mm_Vertical", "X1 Stiftleiste 2x7",
    {str(k): v for k, v in X1_BASE.items()}, mpn="Stiftleiste 2x7 RM 2,54 mit langen Stiften (Stiftende 19-22 mm über der Platine, Stapelabstand 24 mm)",
    note="selbst einlöten (THT)")
R("RID", P, "4k7", "BASE_ID", "KNX-")                     # Kennung Dimmer-Basis
# F-Typ (Ausgänge low, solange die Front nicht versorgt ist): LATCH low hält den Basis-Controller dann im Reset, MOSI low
# wählt beim Start das Programm statt des Startladers. Der Typ ohne F (Ausgänge high) passt elektrisch, ist hier aber falsch.
add("U20", P, L + "SOIC-16_L10.3-W7.5-P1.27-LS10.3-BL", "ISO6762F (ISO7762F)",
    {"1": "+3V3_K", "2": "K_SCK", "3": "K_MOSI", "4": "K_CS", "5": "K_LATCH", "6": "K_MISO", "7": "K_IRQ",
     "8": "KNX-", "9": "GND", "10": "IRQ", "11": "MISO", "12": "LATCH", "13": "CS", "14": "MOSI", "15": "SCK",
     "16": "+3V3"}, mpn="ISO6762FDWR (Ersatz: ISO7762FDWR, C5216457)", lcsc="C5216396")
C("C20", P, "100n", "+3V3_K", "KNX-")
C("C21", P, "1u", "+3V3_K", "KNX-", fp=C0603, lcsc="C15849", mpn="CL10A105KB8NNNC")
C("C22", P, "100n", "+3V3", "GND")
C("C23", P, "1u", "+3V3", "GND", fp=C0603, lcsc="C15849", mpn="CL10A105KB8NNNC")
R("R20", P, "10k", "+3V3", "IRQ")                           # IRQ frei (Reserve), High = inaktiv
R("R21", P, "10k", "CS", "+3V3")                            # ohne Front: Register/Wandler inaktiv
R("R22", P, "10k", "LATCH", "GND")

# ---- Basis-Controller STM32G0B1 (LQFP-64): PWM 16 bit auf 7 Zeitgebern (versetzte Einschaltzeitpunkte),
# Strom/Spannung/Temperatur über den eigenen ADC (Referenz 2,5 V), Sicherungseingänge, SPI2 als Slave zur Front.
# Seine Firmware spielt die Front über den eingebauten SPI-Startlader auf (PB12..PB15).
# PW-Zuordnung (Kanal -> Zeitgeberkanal) steht in PWM_PINS und wird in die Firmware übernommen.
PWM_PINS = {  # Kanal: (Pad, Pin, Zeitgeberkanal)
    1: ("14", "PC1", "TIM15_CH1"), 2: ("15", "PC2", "TIM15_CH2"),
    3: ("63", "PB9", "TIM17_CH1"), 4: ("62", "PB8", "TIM16_CH1"),
    5: ("61", "PB7", "TIM4_CH2"), 6: ("60", "PB6", "TIM4_CH1"),
    7: ("59", "PB5", "TIM3_CH2"), 8: ("58", "PB4", "TIM3_CH1"),
    9: ("49", "PC9", "TIM1_CH2"), 10: ("48", "PC8", "TIM1_CH1"),
    11: ("39", "PC7", "TIM2_CH4"), 12: ("38", "PC6", "TIM2_CH3"),
}
ADC_PINS = {str(28 - k): f"ISF{k + 1}" for k in range(12)}    # Pad 28 (PB1) = Kanal 1 ... Pad 17 (PA0) = Kanal 12
ADC_PINS.update({"29": "V24_MON", "30": "NTC", "31": "V12_MON"})  # PB2, PB10, PB11
CHS_PINS = {"52": 1, "53": 2, "54": 3, "55": 4, "56": 5, "57": 6,                           # PD2..PD6, PB3
            "64": 7, "1": 8, "2": 9, "3": 10, "50": 11, "51": 12}                           # PC10..PC13, PD0, PD1
mcu = {"6": "+3V3", "7": "VREF", "8": "+3V3", "9": "GND", "12": "NRST",
       "32": "CS", "33": "SCK", "34": "MISO", "35": "MOSI",                                 # SPI2 (auch Startlader)
       "36": "DRV_EN", "40": "OC_RESET", "41": "IRQ",                                       # PA8, PD8, PD9
       "45": "SWDIO", "46": "SWCLK_BOOT0"}
for k in range(1, 65):
    mcu.setdefault(str(k), "")
for pad, net in ADC_PINS.items():
    mcu[pad] = net
for pad, ch in CHS_PINS.items():
    mcu[pad] = f"CHS{ch}"
for ch, (pad, pin, tim) in PWM_PINS.items():
    mcu[pad] = f"PW{ch}"
add("U30", P, "Package_QFP:LQFP-64_10x10mm_P0.5mm", "STM32G0B1RBT6", mcu, mpn="STM32G0B1RBT6", lcsc="C5143679",
    note="Basis-Controller: PWM, Messung, Sicherungen; Firmware kommt von der Front")
C("C33", P, "100n", "+3V3", "GND")
C("C34", P, "4u7", "+3V3", "GND", fp=C0603, lcsc="C19666", mpn="CL10A475KO8NNNC")
C("C35", P, "100n", "+3V3", "GND")                          # VBAT
C("C36", P, "100n", "VREF", "GND")
C("C37", P, "100n", "NRST", "GND")
# Reset durch die Front über LATCH (nur ziehen, nicht treiben: der Controller setzt sich auch selbst zurück)
add("DR1", P, L + "SOD-123_L2.8-W1.8-LS3.7-RD", "Schottky Reset", {"1": "LATCH", "2": "NRST"}, mpn="B5819W", lcsc="C8598")
# BOOT0 (PA14) folgt MOSI: Reset bei MOSI = high startet den Startlader, bei low die Firmware
R("RB0", P, "4k7", "MOSI", "SWCLK_BOOT0")
for n, net in (("TP1", "SWDIO"), ("TP2", "SWCLK_BOOT0"), ("TP3", "NRST"), ("TP4", "GND"), ("TP5", "+3V3")):
    add(n, P, "TestPoint:TestPoint_Pad_D1.0mm", net, {"1": net})

# ---- Referenz 2,5 V für den ADC des Controllers, Spannungs- und Temperaturmessung
add("U28", P, L + "SOT-23-3_L2.9-W1.6-P1.90-LS2.8-BR", "REF3025", {"1": "+3V3", "2": "VREF", "3": "GND"},
    mpn="REF3025AIDBZR", lcsc="C11334")
C("C30", P, "10u", "VREF", "GND", fp=C0603, lcsc="C19702", mpn="CL10A106KP8NNNC")
R("R9", P, "100k", "V24L", "V24_MON")                       # 24 V -> 2,18 V
R("R10", P, "10k", "V24_MON", "GND")
C("C10", P, "100n", "V24_MON", "GND")
R("R12", P, "100k", "+12V", "V12_MON")                      # 12 V -> 2,16 V
R("R13", P, "22k", "V12_MON", "GND")
add("TH1", P, R0402, "NTC 10k", {"1": "NTC", "2": "GND"}, mpn="NCP15XH103F03RC", lcsc="C77131")
R("R11", P, "10k", "VREF", "NTC")
R("R7", P, "10k", "+3V3", "OC_REF")                         # 3,3 V * 27k/37k = 2,41 V -> 12 A
R("R8", P, "27k", "OC_REF", "GND")
C("C9", P, "100n", "OC_REF", "GND")
R("R6", P, "10k", "+3V3", "OC_RESET")                       # Ruhezustand high = Überstrom verriegelt (INA381); Rücksetzen: kurz low
# Treiberfreigabe: Ausgang des Controllers; ohne Firmware, im Reset und im Startlader hält der Pull-down gesperrt
R("R25", P, "680R", "DRV_EN", "GND", side="B")

# ---- Gate-Treiber (invertierend): IN high (TLC aus, Pull-up) -> Gate low -> Kanal aus
for k in range(6):
    a, b = 2 * k + 1, 2 * k + 2
    add(f"U{10+k}", P, SOIC8, "UCC27523",
        {"1": f"EN{a}", "2": f"PW{a}", "3": "GND", "4": f"PW{b}", "5": f"GD{b}", "6": "+12V", "7": f"GD{a}",
         "8": f"EN{b}"}, mpn="UCC27523D", lcsc="C206023", side="B")
    C(f"C{40+k}", P, "1u", "+12V", "GND", fp=C0603, lcsc="C15849", mpn="CL10A105KB8NNNC", side="B")

# ---- Kanäle: Abgang CH (oben) -> MOSFET -> Shunt -> SF -> Sicherung (unten, im Massezweig) -> GND
# Die Sicherung sitzt im Low-Side-Pfad hinter dem Shunt: sie schützt bei Kurzschluss der Last (CH an +24 V)
# genauso und ihre zweite Seite ist GND (Fläche). Ausgelöst: SF geht bei eingeschaltetem Kanal auf ~24 V.
for i in range(1, NCH + 1):
    # Mini-Flachsicherung 10 A (ATM) stehend in zwei Einzelclips, alle 12 in einer Reihe (Raster 5,4 mm)
    add(f"F{i}A", P, L + "CONN-TH_3557", f"F{i} Clip", {"1": f"SF{i}", "2": f"SF{i}"},
        mpn="Keystone 3557", lcsc="", note="selbst einlöten (bei JLCPCB 12/2026 kein Bestand, sonst C2680614); Sicherung ATM 10 A separat")
    add(f"F{i}B", P, L + "CONN-TH_3557", f"F{i} Clip", {"1": "GND", "2": "GND"},
        mpn="Keystone 3557", lcsc="")
    add(f"Q{i}", P, L + "PG-TDSON-8-FL_L5.0-W6.0-P1.27-LS6.2-BL", "BSC016N06NS 60V",
        {"1": f"SH{i}", "2": f"SH{i}", "3": f"SH{i}", "4": f"G{i}", "5": f"CH{i}", "6": f"CH{i}",
         "7": f"CH{i}", "8": f"CH{i}"}, mpn="BSC016N06NS", lcsc="C454269")
    add(f"DF{i}", P, L + "SOD-123FL_L2.8-W1.9-LS3.7-RD", "Schottky 60V 3A Freilauf", {"1": "+24V", "2": f"CH{i}"},   # Pin 1 = Kathode an +24 V
        mpn="S-LMBR360FT1G", lcsc="C5383051", side="B")
    add(f"RS{i}", P, L + "RES-SMD_L6.4-W3.2-1", "2mR 3W", {"1": f"SH{i}", "2": f"SF{i}"},
        mpn="HoLLR2512-3W-2mR-1%", lcsc="C2994640")
    add(f"UA{i}", P, VSSOP10, "INA381A3",
        {"1": f"SH{i}", "2": "+3V3", "3": f"EN{i}", "4": "OC_RESET", "5": "GND", "6": "",
         "7": "OC_REF", "8": f"ISN{i}", "9": f"ISN{i}", "10": f"SF{i}"}, mpn="INA381A3IDGSR", lcsc="C1849466",
        side="B")
    C(f"CA{i}", P, "100n", "+3V3", "GND", side="B")
    R(f"RG{i}", P, "10R", f"GD{i}", f"G{i}", side="F")
    R(f"RGP{i}", P, "10k", f"G{i}", f"SH{i}", side="F")      # Gate-Source: hält den MOSFET auch bei offener Sicherung aus
    if i in (9, 10, 11):
        # Kanäle 9-11: Widerstand nach GND statt nach +3V3. Ihre Pull-up-Plätze in der Reihe sind von den Nachbarleitungen
        # eingeschlossen; die drei Widerstände sitzen an anderer Stelle direkt an einem Via ihrer PWM-Leitung, dort gibt es
        # nur Masse. Aus bleibt der Kanal trotzdem: im Reset sperrt DRV_EN (R25) alle Treiber, im Betrieb treibt der
        # Controller die Leitung. Der Widerstand begrenzt nur die Spannung am hochohmigen Pin (interner Pull-up des Treibers).
        if i == 9:
            R(f"RPU{i}", P, "10k", f"PW{i}", "GND", side="B")
        else:
            R(f"RPU{i}", P, "10k", "GND", f"PW{i}", side="B")
    else:
        R(f"RPU{i}", P, "10k", "+3V3", f"PW{i}", side="B")     # hält den Kanal aus, solange der Controller im Reset ist
    R(f"RE{i}", P, "2k2", "DRV_EN", f"EN{i}", side="B")      # EN hat intern 200k nach +12V; ALERT (INA381) zieht über 2k2 sicher low
    # Sicherungserkennung unabhängig vom Kanalzustand: Sicherung ok -> SF = 0 V (CHS low);
    # ausgelöst -> SF über 10k auf +12 V (Kanal aus) bzw. ca. 10 V (Kanal an, MOSFET als Sourcefolger) -> CHS high.
    R(f"RT{i}", P, "100k", f"SF{i}", f"CHS{i}", side="B")
    R(f"RB{i}", P, "10k", "+12V", f"SF{i}", side="B")
    R(f"RD{i}", P, "47k", f"CHS{i}", "GND")                  # Teiler 100k/47k: 12 V -> 3,6 V, 9 V -> 2,7 V (sicher über 2,31 V)
    C(f"CT{i}", P, "100n", f"CHS{i}", "GND", side="B")
    # Mittelwertfilter (10 ms) für die Leistungsmessung; der Überstromvergleicher bleibt ungefiltert an ISN
    R(f"RF{i}", P, "10k", f"ISN{i}", f"ISF{i}", side="F")    # sitzt beim Messwandler
    C(f"CF{i}", P, "1u", f"ISF{i}", "GND", side="F")

# ================================================================ Controllerfront
FB = "F"
def x1_rev(k):
    """Buchse auf der Unterseite der Front ist gespiegelt: Footprint-Pin k sitzt über X1-Kontakt x1_rev(k)."""
    r, c = divmod(k - 1, 2)
    return 2 * (6 - r) + c + 1


add("X101", FB, L + "HDR-TH_14P-P2.54-V-F-R2-C7-S2.54-1", "X1 Buchse 2x7",
    {str(k): X1_FRONT[x1_rev(k)] for k in range(1, 15)}, mpn="Buchsenleiste 2x7 RM 2,54, 8,5 mm", lcsc="C38844", side="B",
    note="selbst einlöten (THT)")
add("M101", FB, L + "NanoBCU", "NanoBCU V2 (VCC2 5 V)",
    {"1": "KNX+", "2": "GND", "3": "KNX_SAVE", "4": "KNX_TX", "5": "KNX_RX", "6": "", "7": "BCU_5V"},
    mpn="OpenKNX NanoBCU V2, VCC2 = 5 V", note="steckbar, Unterseite; Pin 6/7 laut NanoBCU-V2-Doku prüfen")
add("D101", FB, L + "SOD-123_L2.8-W1.8-LS3.7-RD", "Schottky", {"1": "+5V", "2": "BCU_5V"}, mpn="B5819W",
    lcsc="C8598", side="B")
add("D102", FB, L + "SOD-123_L2.8-W1.8-LS3.7-RD", "Schottky", {"1": "+5V", "2": "VBUS"}, mpn="B5819W",
    lcsc="C8598", side="B")
C("C101", FB, "10u", "+5V", "GND", fp=C0805, lcsc="C15850", mpn="CL21A106KAYNNNE", side="B")
add("U103", FB, L + "SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BL", "ME6211C33",
    {"1": "+5V", "2": "GND", "3": "+5V", "4": "", "5": "+3V3"}, mpn="ME6211C33M5G-N", lcsc="C82942", side="B")
C("C102", FB, "1u", "+5V", "GND", side="B")
C("C103", FB, "10u", "+3V3", "GND", fp=C0805, lcsc="C15850", mpn="CL21A106KAYNNNE", side="B")
R("R112", FB, "100k", "KNX+", "VKNX_MON", side="B")        # 30 V -> 2,7 V
R("R113", FB, "10k", "VKNX_MON", "GND", side="B")
R("R114", FB, "10k", "+5V", "V5_MON", side="B")
R("R115", FB, "10k", "V5_MON", "GND", side="B")
R("R116", FB, "10k", "+3V3", "BASE_ID", side="B")
R("R117", FB, "10k", "+3V3", "IRQ", side="B")

# USB-C vorne (stehend, unter der Magnetkappe)
add("J102", FB, L + "USB-C-SMD_SOUHAN_TYPE-C-16PLT-H6.5", "USB-C stehend",
    {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
     "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM", "A8": "", "B8": "",
     "0": "GND"}, mpn="TYPE-C 16PLT-H6.5", lcsc="C3151748")
R("R105", FB, "5k1", "CC1", "GND", side="B")
R("R106", FB, "5k1", "CC2", "GND", side="B")
add("U109", FB, L + "SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BL", "USBLC6-2SC6",
    {"1": "USB_DP", "2": "GND", "3": "USB_DM", "4": "USB_DM", "5": "VBUS", "6": "USB_DP"},
    mpn="USBLC6-2SC6", lcsc="C7519", side="B")

# RP2040 (GPIO nach common/controllerfront/gpio_front.csv)
gpio_pad = {0: "2", 1: "3", 2: "4", 3: "5", 4: "6", 5: "7", 6: "8", 7: "9", 8: "11", 9: "12", 10: "13", 11: "14",
            12: "15", 13: "16", 14: "17", 15: "18", 16: "27", 17: "28", 18: "29", 19: "30", 20: "31", 21: "32",
            22: "34", 23: "35", 24: "36", 25: "37", 26: "38", 27: "39", 28: "40", 29: "41"}
gpio_net = {0: "KNX_TX", 1: "KNX_RX", 2: "KNX_SAVE", 4: "SPI_MISO", 5: "CS_ADC", 6: "SPI_SCK", 7: "SPI_MOSI",
            8: "LED_DATA3", 9: "PROG_LED", 10: "PROG_BTN", 11: "IN_CLK", 12: "IN_LOAD", 13: "IN_DATA", 14: "IRQ",
            15: "LATCH", 26: "VKNX_MON", 27: "V5_MON", 28: "BASE_ID"}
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
add("SW101", FB, SW, "BOOT", {"1": "BOOT_R", "2": "", "3": "", "4": "GND"}, mpn="TS-1187A-B-A-B", lcsc="C318884")
add("SW103", FB, SW, "RESET", {"1": "RUN", "2": "", "3": "", "4": "GND"}, mpn="TS-1187A-B-A-B", lcsc="C318884")
R("R103", FB, "10k", "+3V3", "RUN", side="B")
C("C120", FB, "100n", "RUN", "GND", side="B")
add("Y101", FB, "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "12MHz", {"1": "XIN", "2": "GND", "3": "XOUT", "4": "GND"},
    mpn="X322512MSB4SI", lcsc="C9002", side="B")
R("R104", FB, "1k", "XOUT_R", "XOUT", side="B")
C("C121", FB, "15p", "XIN", "GND", side="B")
C("C122", FB, "15p", "XOUT", "GND", side="B")
R("R107", FB, "27R", "USB_DP", "USB_DP_C", side="B")
R("R108", FB, "27R", "USB_DM", "USB_DM_C", side="B")
for n, net in (("TP101", "SWCLK"), ("TP102", "SWDIO"), ("TP103", "GND")):
    add(n, FB, "TestPoint:TestPoint_Pad_D1.0mm", net, {"1": net}, side="B")

# PROG
add("LED13", FB, L + "LED-SMD_L1.6-W0.8-R-RD", "rot PROG", {"1": "PROG_LED_K", "2": "GND"}, mpn="KT-0603R", lcsc="C2286")
R("R110", FB, "1k", "PROG_LED", "PROG_LED_K", side="B")
add("SW102", FB, SW, "PROG", {"1": "PROG_BTN", "2": "", "3": "", "4": "GND"}, mpn="TS-1187A-B-A-B", lcsc="C318884")
R("R111", FB, "10k", "+3V3", "PROG_BTN", side="B")
C("C123", FB, "100n", "PROG_BTN", "GND", side="B")

# RGB-Lichtpunkte: Index 0 NETZ, 1 HAND, 2..13 Kanal 1..12
add("U106", FB, SOT5, "74AHCT1G125", {"1": "GND", "2": "LED_DATA3", "3": "GND", "4": "LED_D0", "5": "+5V"},
    mpn="SN74AHCT1G125DBVR", lcsc="C7484", side="B")
C("C124", FB, "100n", "+5V", "GND", side="B")
chain = ["NETZ", "HAND"] + [f"K{i}" for i in range(1, 13)]
for k, name in enumerate(chain):
    din = f"LED_D{k}"
    dout = f"LED_D{k+1}" if k + 1 < len(chain) else ""
    add(f"LD{k}", FB, L + "LED-SMD_4P-L2.0-W2.0-TL_WS2812B-2020", f"RGB {name}",
        {"1": dout, "2": "GND", "3": din, "4": "+5V"}, mpn="WS2812B-2020", lcsc="C965555")
    C(f"CL{k}", FB, "100n", "+5V", "GND", side="B")

# Taster: HAND + 12 Kanäle über 2 x 74HC165 (Bit 0 = HAND, Bit 1..12 = Kanal 1..12)
btn = ["B_HAND"] + [f"B{i}" for i in range(1, 13)] + ["+3V3", "+3V3", "+3V3"]
add("SW104", FB, SW, "HAND", {"1": "B_HAND", "2": "", "3": "", "4": "GND"}, mpn="TS-1187A-B-A-B", lcsc="C318884")
R("RBH", FB, "10k", "+3V3", "B_HAND", side="B")
for i in range(1, 13):
    add(f"S{i}", FB, SW, f"Taster {i}", {"1": f"B{i}", "2": "", "3": "", "4": "GND"}, mpn="TS-1187A-B-A-B",
        lcsc="C318884")
    R(f"RB1{i:02d}", FB, "10k", "+3V3", f"B{i}", side="B")


D165 = ["11", "12", "13", "14", "3", "4", "5", "6"]          # D0..D7


def hc165f(ref, ser, q, d):
    pins = {"1": "IN_LOAD", "2": "IN_CLK", "15": "GND", "8": "GND", "16": "+3V3", "10": ser, "9": q, "7": ""}
    for k, pad in enumerate(D165):
        pins[pad] = d[k]
    add(ref, FB, SOIC16, "74HC165", pins, mpn="MC74HC165ADR2G", lcsc="C7334", side="B")


hc165f("U107", "IN_MID", "IN_DATA", btn[0:8])
hc165f("U108", "GND", "IN_MID", btn[8:16])
C("C125", FB, "100n", "+3V3", "GND", side="B")
C("C126", FB, "100n", "+3V3", "GND", side="B")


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
