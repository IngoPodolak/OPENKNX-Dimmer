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
YQ, YRS = 23.4, 30.8
# Sicherungen: 4 Spalten x 3 Reihen, Kanal = 3*Spalte + Reihe + 1
FCX = [22.4 + 16.1 * c for c in range(4)]
FRY = [69.0 + 6.8 * r for r in range(3)]
# Bahnspur je Sicherung (Innenlagen): Reihe 0 direkt auf Pin 1, Reihe 1/2 zwischen den Pins
LANE_DX = [-4.96, -2.2, 1.0]
# KNX-Insel
ISO_X = 12.5                          # Mitte Isolator / Frässchlitz
ISL_X1 = 8.4                          # Inselkupfer bis x = 8.4
SEP_X = 16.4                          # Netzseite (24 V) ab x = 16.4 (8 mm)
ISL_Y0 = 38.0                         # ab hier gilt die Trennung
X1_X, X1_Y = 2.73, 47.0               # Pin 1 von X1
HOLES = [(2.0, 31.0), (99.3, 41.5), (79.0, 62.5)]


def fuse_xy(i):
    c, r = divmod(i - 1, 3)
    return FCX[c], FRY[r]


def lane_x(i):
    c, r = divmod(i - 1, 3)
    return FCX[c] + LANE_DX[r]


def build():
    bd = Board(W, H, 6)
    MH = dict(fp="MountingHole:MountingHole_2.7mm_M2.5", value="M2.5", pins={})
    for k, (x, y) in enumerate(HOLES, 1):
        bd.place(f"MH{k}", MH, x, y)
    pl = lambda r, x, y, rot=0, side=None: bd.place(r, parts[r], x, y, rot, side)

    # ---- Klemmen
    pl("J3", 24.6, 12.2, 180)
    pl("J4", 76.0, 12.2, 180)
    pl("J1", 89.7, 76.7, 0)
    pl("J2", 6.2, 78.3, 180)                    # KNX-Busklemme
    # ---- Sicherungen
    for i in range(1, 13):
        x, y = fuse_xy(i)
        pl(f"F{i}", x, y, 0)
    # ---- Leistungsteil je Kanal
    for i, x in enumerate(XQ, 1):
        pl(f"Q{i}", x, YQ, 0)
        pl(f"RS{i}", x, YRS, 270)
        pl(f"DF{i}", x, 18.6, 0, "B")
        pl(f"UA{i}", x, YRS + 0.4, 0, "B")
        pl(f"CA{i}", x - 2.4, 37.4, 90, "B")
        pl(f"RT{i}", x + 0.2, 37.0, 0, "B")
        pl(f"RB{i}", x + 0.2, 38.2, 0, "B")
        pl(f"CT{i}", x + 2.4, 37.6, 90, "B")
        s = 1 if i % 2 else -1                  # zum Treiber hin
        pl(f"RG{i}", x - 2.4 * s, 21.2, 0, "B")
        pl(f"RGP{i}", x - 2.4 * s, 22.5, 0, "B")
        pl(f"RPU{i}", x + 2.4 * s, 21.2, 0, "B")
        pl(f"RE{i}", x + 2.4 * s, 22.5, 0, "B")
    for k in range(6):
        xa = (XQ[2 * k] + XQ[2 * k + 1]) / 2
        pl(f"U{10+k}", xa, 26.4, 90, "B")
        pl(f"C{40+k}", xa, 18.6, 90, "B")
        pl(f"CM{k+1}", xa, 40.6, 0, "B")

    # ---- Versorgung (rechts, über der Einspeisung)
    pl("D1", 82.6, 65.2, 0, "B")
    pl("QV1", 92.0, 65.0, 0, "B")
    pl("DZ1", 96.8, 61.8, 0, "B")
    pl("RZ1", 86.4, 62.0, 0, "B")
    pl("RZ2", 86.4, 60.6, 0, "B")
    pl("CB1", 80.0, 54.0, 0)
    pl("CB2", 90.5, 54.0, 0)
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
    pl("U29", 25.4, 40.6, 0)
    pl("R24", 28.0, 40.6, 90)
    pl("C31", 29.6, 40.6, 90)
    pl("C32", 25.4, 43.0, 0)
    pl("R6", 31.6, 40.6, 90)
    pl("U22", 28.4, 46.6, 0)                # 74HC595
    pl("U24", 28.4, 52.2, 0)                # 74HC165
    pl("U25", 28.4, 57.8, 0)
    pl("C25", 34.6, 46.6, 90)
    pl("C26", 34.6, 52.2, 90)
    pl("C27", 34.6, 57.8, 90)
    pl("U23", 42.0, 47.0, 0)                # TLC59711
    pl("R23", 42.0, 51.4, 0)
    pl("C24", 42.0, 43.6, 0)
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
    pl("C9", 49.4, 56.4, 90)
    pl("U28", 51.6, 57.6, 0)
    pl("C30", 54.4, 57.6, 90)
    return bd


if __name__ == "__main__":
    bd = build()
    import os
    os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"), exist_ok=True)
    bd.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "power_placed.kicad_pcb"))
    print("ok", len(bd.fps), "Footprints")
