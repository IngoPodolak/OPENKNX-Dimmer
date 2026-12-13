"""Platzierung Basis (Grundplatine) 101 x 86 mm, Ansicht von vorne im eingebauten Zustand (y nach unten).

Oben (y 0..19): Abgänge J3/J4.  Darunter: MOSFET-Reihe, Shunts, (Unterseite) Treiber, INA381, Freilaufdioden.
Mitte (y 36..64, unter der Frontkappe): Logik am SPI, Versorgung, Puffer-Elkos; in den Innenlagen
die Bahnen SF1..12 (Shunt -> Sicherung).  Unten (y 66..86): KNX-Busklemme, Einspeisung + + - -,
Sicherungen F1..F12 (3 Reihen x 4 Spalten).  Links unten: KNX-/SELV-Insel mit X1 und Isolator.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from design import parts
from pcbtool import Board

W, H = 101.0, 86.0
FRONT_Y0 = 28.0                       # Frontplatine liegt über y 28..64 (Gehäuse-Mittelteil)
# MOSFET-Raster (Kanal 1..12 von links nach rechts)
XQ0, XQ1 = 16.5, 96.0
XQ = [XQ0 + (XQ1 - XQ0) * i / 11 for i in range(12)]
YQ, YRS = 23.4, 32.0
# Sicherungen: eine Reihe rechts neben der Einspeisung (KNX · + + - - · F1..F12), Raster 5,4 mm
F_X0, F_P, F_Y = 37.7, 5.4, 76.5
F_DY = 3.2                            # Clipmitte über/unter der Sicherungsmitte (Messerabstand 6,4 mm)
# KNX-Insel
ISO_X = 12.5                          # Mitte Isolator / Frässchlitz
ISL_X1 = 8.4                          # Inselkupfer bis x = 8.4
SEP_X = 16.4                          # Netzseite (24 V) ab x = 16.4 (8 mm)
ISL_Y0 = 38.0                         # ab hier gilt die Trennung
X1_X, X1_Y = 2.73, 47.0               # Pin 1 von X1
HOLES = [(2.0, 31.0), (99.3, 41.5)]


CL_X, CR_X, CV_X = 2.3, 4.8, 3.55     # Kleinteil-Spalten und GND-Via-Spalte relativ zum Kanal
CM_X0, CM_Y = F_X0 + F_P / 2, 67.4


# TLC59711 (um 180° gedreht): oben PW6..PW1, unten PW7..PW12 (jeweils von links nach rechts).
# Jeder PWM-Anschluss bekommt ein Via in der Lücke zwischen den SF-Bahnen; von dort geht es auf der Unterseite
# zum Pull-up und (Autorouter) weiter zum Treiber.
TLC_TOP = [6, 5, 4, 3, 2, 1]
TLC_BOT = [7, 8, 9, 10, 11, 12]


def pw_via(i):
    """Via des PWM-Anschlusses: Treppe rechts neben dem TLC59711, in der Lücke zwischen den SF-Bahnen."""
    if i in TLC_TOP:
        k = TLC_TOP.index(i)
        return 44.6 - 0.28 * (5 - k), 42.9 - 0.6 * (5 - k)
    k = TLC_BOT.index(i)
    return 44.1 + 0.3465 * (5 - k), 52.6 + 0.55 * (5 - k)


def rpu_xy(i):
    """Pull-ups auf der Unterseite als Kamm: oben-Gruppe unter dem TLC, unten-Gruppe darunter; PW-Pad oben."""
    if i in TLC_TOP:
        k = TLC_TOP.index(i)
        return 43.0 - 1.1 * (5 - k), 45.0, 270
    k = TLC_BOT.index(i)
    return 43.0 - 1.1 * k, 57.2, 270


def filt_xy(i):
    """Masse-Via des Filterstreifens von Kanal i (Zeile i-1, Raster 1,4 mm)."""
    y = 44.2 + 1.4 * (i - 1)
    t = (y - 37.4) / 26.6
    return 56.25 + 11.135 * t, y


def fuse_xy(i):
    return F_X0 + F_P * (i - 1), F_Y


def lane_x(i):
    return fuse_xy(i)[0]


def build():
    bd = Board(W, H, 6)
    MH = dict(fp="MountingHole:MountingHole_2.7mm_M2.5", value="M2.5", pins={})
    for k, (x, y) in enumerate(HOLES, 1):
        bd.place(f"MH{k}", MH, x, y)
    pl = lambda r, x, y, rot=0, side=None: bd.place(r, parts[r], x, y, rot, side)

    # ---- Klemmen
    pl("J3", 28.2, 12.2, 180)
    pl("J4", 76.0, 12.2, 180)
    pl("J1", 24.8, 76.7, 0)
    pl("J2", 6.2, 78.3, 180)                    # KNX-Busklemme
    # ---- Sicherungen
    for i in range(1, 13):
        x, y = fuse_xy(i)
        pl(f"F{i}A", x, y - F_DY, 180)       # SF-Seite oben
        pl(f"F{i}B", x, y + F_DY, 180)       # GND unten
    # ---- Leistungsteil je Kanal
    for i, x in enumerate(XQ, 1):
        pl(f"Q{i}", x, YQ, 0)
        pl(f"RS{i}", x, YRS, 270)
        pl(f"DF{i}", x, 18.5, 180, "B")          # Kathode (Pin 1) an +24 V
        pl(f"UA{i}", x, YRS + 0.4, 0, "B")
        # Kanalzelle (alles relativ zur Kanalmitte x, Verdrahtung fest in build_power.cell):
        last = i == len(XQ)
        pl(f"RB{i}", x + 2.3, 34.8, 180, "B")       # SF | +5V   (SF zur Shunt-Via-Spalte)
        pl(f"RT{i}", x + 2.3, 36.0, 0, "B")         # SF | CHS
        if not last:
            pl(f"CA{i}", x + 4.8, 34.8, 180, "B")   # GND | +3V3
            pl(f"CT{i}", x + 4.8, 36.0, 0, "B")     # CHS | GND
        else:                                        # letzter Kanal: rechte Spalte läge außerhalb der Platine
            pl(f"CT{i}", x + 2.3, 37.2, 180, "B")   # GND | CHS
            pl(f"CA{i}", x + 4.3, 35.3, 90, "B")   # +3V3 oben, GND unten
        pl(f"RE{i}", x - 1.75, 29.75, 0, "B")       # DRV_EN | EN, direkt über dem INA381
        pl(f"RGP{i}", x + 2.3, 27.9, 270, "F")      # G oben, SH unten (zum Shunt-Pad)
        pl(f"RG{i}", x + 3.3, 27.9, 90, "F")        # G oben, GD unten
    for k in range(6):
        xa = (XQ[2 * k] + XQ[2 * k + 1]) / 2
        pl(f"U{10+k}", xa, 26.4, 270, "B")          # Eingänge links (ungerader Kanal), Ausgänge rechts
        pl(f"C{40+k}", xa, 22.3, 270, "B")
        pl(f"CM{k+1}", CM_X0 + 2 * F_P * k, CM_Y, 90, "B")   # zwischen den senkrechten SF-Bahnen vor den Sicherungen
    # Pull-ups der PWM-Leitungen am TLC59711, Mittelwertfilter am Messwandler (Unterseite)
    for i in range(1, len(XQ) + 1):
        k = i - 1
        rx, ry, rr = rpu_xy(i)
        pl(f"RPU{i}", rx, ry, rr, "B")
        # Mittelwertfilter als Streifen rechts vom Messwandler; die Lage folgt der Lücke zwischen den SF-Bahnen 6 und 7,
        # damit das Masse-Via am linken Ende frei durch die Innenlagen geht:  Via | CF.GND CF.ISF | RF.ISF RF.ISN
        fx, fy = filt_xy(i)
        pl(f"CF{i}", fx + 1.23, fy, 180, "F")
        pl(f"RF{i}", fx + 3.13, fy, 180, "F")

    # ---- Versorgung (rechts, über der Einspeisung)
    pl("D1", 20.6, 64.6, 0, "B")
    pl("QV1", 30.0, 65.8, 0, "B")
    pl("DZ1", 35.6, 61.4, 90, "B")
    pl("RZ1", 35.6, 65.0, 90, "B")
    pl("RZ2", 35.6, 67.0, 90, "B")
    pl("CB1", 82.0, 55.5, 90)
    pl("CB2", 93.9, 55.5, 90)
    pl("D2", 78.6, 42.2, 90)
    pl("C1", 83.4, 39.0, 0)
    pl("C2", 81.8, 41.6, 0)
    pl("U1", 85.4, 44.0, 0)
    pl("C3", 85.4, 41.2, 0)
    pl("L1", 90.4, 44.4, 0)
    pl("R1", 84.6, 46.8, 0)
    pl("R2", 86.6, 46.8, 0)
    pl("C4", 94.6, 42.8, 90)
    pl("C5", 94.6, 46.4, 90)
    pl("U2", 86.0, 47.6, 0, "B")
    pl("C6", 86.0, 52.6, 0, "B")
    pl("U3", 78.2, 48.6, 0, "B")
    pl("C7", 78.2, 52.2, 0, "B")
    pl("C8", 74.8, 48.6, 90, "B")

    # ---- KNX-/SELV-Insel
    pl("X1", X1_X, X1_Y, 0)
    pl("U20", ISO_X, 52.0, 270)
    pl("C20", 6.6, 44.9, 0, "B")
    pl("C21", 4.0, 45.0, 0, "B")
    pl("RID", 4.0, 66.4, 0)
    pl("C22", 19.6, 49.0, 90, "B")
    pl("C23", 19.6, 55.0, 90, "B")
    pl("R20", 37.0, 59.6, 90, "B")
    pl("R21", 38.4, 59.6, 90, "B")
    pl("R22", 39.8, 59.6, 90, "B")

    # ---- Logik am SPI (Mitte, rechts neben dem Isolator)
    pl("U21", 21.0, 40.4, 0)
    pl("U26", 21.0, 43.6, 0)
    pl("U29", 38.6, 40.6, 0)
    pl("R24", 34.4, 40.6, 90)
    pl("R25", 11.2, 29.75, 0, "B")             # Pull-down DRV_EN am linken Ende der Sammelleitung
    pl("C31", 36.2, 43.2, 90)
    pl("C32", 36.2, 40.6, 90)
    pl("R6", 36.8, 45.4, 0)
    pl("U24", 28.4, 47.0, 0)                # 74HC165
    pl("U25", 28.4, 55.0, 0)
    pl("C26", 34.6, 47.0, 90)
    pl("C27", 34.6, 55.0, 90)
    pl("U23", 42.0, 47.0, 180)                # TLC59711
    pl("R23", 45.95, 43.3, 90)
    pl("C24", 46.3, 50.3, 0)
    pl("U27", 54.0, 49.0, 270)               # ADS7953
    pl("C28", 49.3, 44.0, 0)
    pl("C29", 48.7, 45.3, 0)
    pl("R9", 47.0, 51.9, 0)
    pl("R10", 49.2, 51.9, 0)
    pl("C10", 49.2, 53.1, 0)
    pl("R12", 47.0, 54.3, 0)
    pl("R13", 49.2, 54.3, 0)
    pl("TH1", 49.2, 55.5, 0)
    pl("R11", 47.0, 55.5, 0)
    pl("R7", 46.6, 57.8, 90)
    pl("R8", 48.0, 57.8, 90)
    pl("C9", 49.4, 57.8, 90)
    pl("U28", 47.0, 48.2, 0)
    pl("C30", 49.6, 48.0, 90)
    return bd


if __name__ == "__main__":
    bd = build()
    import os
    os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"), exist_ok=True)
    bd.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "power_placed.kicad_pcb"))
    print("ok", len(bd.fps), "Footprints")
