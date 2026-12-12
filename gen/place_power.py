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
    pl("J3", 24.6, 12.2, 180)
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
        pl(f"DF{i}", x, 18.5, 0, "B")
        pl(f"UA{i}", x, YRS + 0.4, 0, "B")
        # Kleinteile im lanefreien Band rechts neben den SF-Vias (y 34,8 .. 37,2), GND-Vias in der Mittelspalte
        if i == len(XQ):
            # letzter Kanal: kein Platz für zwei Spalten bis zum Rand -> eine Spalte rechts neben SF12, um die Bohrung herum
            for ref, yy, rot in ((f"RB{i}", 34.8, 0), (f"RT{i}", 35.8, 0), (f"CA{i}", 36.8, 180), (f"CT{i}", 37.8, 180),
                                 (f"CF{i}", 38.8, 180), (f"RF{i}", 44.6, 0)):
                pl(ref, x + 3.4, yy, rot, "B")
            continue_small = False
        else:
            continue_small = True
        if continue_small:
          pl(f"CA{i}", x + CL_X, 34.8, 0, "B")       # +3V3 | GND
          pl(f"RB{i}", x + CR_X, 34.8, 0, "B")       # +5V | SF
          pl(f"CT{i}", x + CL_X, 36.0, 0, "B")       # CHS | GND
          pl(f"RT{i}", x + CR_X, 36.0, 180, "B")     # CHS | SF
          pl(f"CF{i}", x + CL_X, 37.2, 0, "B")       # ISF | GND
          pl(f"RF{i}", x + CR_X, 37.2, 180, "B")     # ISF | ISN
        s = 1 if i % 2 else -1                  # zum Treiber hin
        pl(f"RG{i}", x - 2.4 * s, 21.8, 0, "B")
        pl(f"RGP{i}", x - 2.4 * s, 23.1, 0, "B")
        pl(f"RPU{i}", x + 2.4 * s, 21.8, 0, "B")
        pl(f"RE{i}", x + 2.4 * s, 23.1, 0, "B")
    for k in range(6):
        xa = (XQ[2 * k] + XQ[2 * k + 1]) / 2
        pl(f"U{10+k}", xa, 26.4, 90, "B")
        pl(f"C{40+k}", xa, 20.1, 0, "B")
        pl(f"CM{k+1}", CM_X0 + 2 * F_P * k, CM_Y, 90, "B")   # zwischen den senkrechten SF-Bahnen vor den Sicherungen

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
    pl("R24", 41.0, 40.4, 90)
    pl("C31", 42.4, 38.4, 0)
    pl("C32", 36.2, 40.6, 90)
    pl("R6", 36.8, 45.4, 0)
    pl("U24", 28.4, 47.0, 0)                # 74HC165
    pl("U25", 28.4, 55.0, 0)
    pl("C26", 34.6, 47.0, 90)
    pl("C27", 34.6, 55.0, 90)
    pl("U23", 42.0, 47.0, 0)                # TLC59711
    pl("R23", 42.0, 51.4, 0)
    pl("C24", 42.0, 42.2, 0)
    pl("U27", 54.0, 49.0, 90)               # ADS7953
    pl("C28", 50.8, 42.2, 90)
    pl("C29", 52.4, 42.2, 90)
    pl("R9", 57.4, 43.0, 90)
    pl("R10", 58.8, 43.0, 90)
    pl("C10", 60.2, 43.0, 90)
    pl("R12", 57.4, 55.6, 90)
    pl("R13", 58.8, 55.6, 90)
    pl("TH1", 60.2, 55.6, 90)
    pl("R11", 61.6, 55.6, 90)
    pl("R7", 46.6, 56.4, 90)
    pl("R8", 48.0, 56.4, 90)
    pl("C9", 49.4, 54.2, 90)
    pl("U28", 51.6, 57.6, 0)
    pl("C30", 54.4, 57.6, 90)
    return bd


if __name__ == "__main__":
    bd = build()
    import os
    os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"), exist_ok=True)
    bd.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "power_placed.kicad_pcb"))
    print("ok", len(bd.fps), "Footprints")
