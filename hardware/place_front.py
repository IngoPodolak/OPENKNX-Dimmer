"""Platzierung Frontplatine (101 x 30 mm, Designlinie wie Schaltaktor). Lage: über der Leistungsplatine, y-Versatz 23.0 mm.
Montage über 4 Abstandsbolzen M2.5 auf der Leistungsplatine -> Sicherungsreihe bleibt frei."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from design import parts
from pcbtool import Board
from place_power import XS

W, H = 101.0, 30.0
YOFF = 23.0
SW_Y, LED_Y = 12.6, 5.0          # Designlinie: LED-Reihe oben, Schalter darunter
HOLES = [(2.0, 9.2), (98.4, 21.0), (98.4, 27.0)]
J101_X, J101_Y = 51.4, 24.6      # fluchtet mit J5 auf der Leistungsplatine
MH = dict(fp="MountingHole:MountingHole_2.7mm_M2.5", value="M2.5", pins={})


def build():
    bd = Board(W, H, 6)
    pl = lambda r, x, y, rot=0, side=None: bd.place(r, parts[r], x, y, rot, side)
    for k, (x, y) in enumerate(HOLES, 1):
        bd.place(f"MH{k}", MH, x, y)
    # ---------------- Oberseite: Bedienfeld
    for i, x in enumerate(XS, 1):
        pl(f"LED{i}G", x - 0.9, LED_Y, 90)
        pl(f"LED{i}R", x + 0.9, LED_Y, 90)
        pl(f"S{i}", x, SW_Y, 270)
        pl(f"RI{i}", x + 3.7, SW_Y, 90, "F")
    # KNX-Spalte links: Prog-LED, Prog-Taste, USB-C stehend
    pl("LED13", 4.4, 4.4, 90)
    pl("SW102", 3.6, 15.0, 90)
    pl("J102", 4.2, 25.0, 90)
    # Gerätespalte rechts: 24V, HAND (rot+grün = orange)
    pl("LED14", 96.8, LED_Y, 90)
    pl("LED15G", 95.9, SW_Y, 90)
    pl("LED15R", 97.7, SW_Y, 90)
    # ---------------- Unterseite
    pl("J101", J101_X, J101_Y, 0, "B")
    pl("C101", 77.6, 24.6, 90, "B")
    pl("R110", 6.6, 2.6, 0, "B")
    pl("R111", 6.6, 6.4, 0, "B")
    # Flash + RP2040-Kleinteile im oberen Band (Unterseite, y 0.5..8.5)
    pl("U102", 12.5, 4.5, 90, "B")       # Flash
    pl("C119", 18.0, 4.5, 90, "B")
    pl("R101", 19.6, 6.2, 90, "B")
    pl("C118", 21.2, 2.6, 90, "B")
    pl("R103", 22.7, 2.6, 90, "B")
    pl("C120", 19.7, 2.6, 90, "B")
    pl("U104", 34.9, 4.5, 0, "B")
    pl("C125", 39.5, 4.5, 90, "B")
    pl("R109", 41.1, 4.5, 90, "B")
    pl("SW101", 46.0, 4.5, 0, "B")       # BOOTSEL
    pl("R102", 50.2, 4.5, 90, "B")
    pl("U105", 64.5, 4.5, 0, "B")
    pl("C126", 69.1, 4.5, 90, "B")
    for r, x in (("TP101", 76.0), ("TP102", 78.5), ("TP103", 81.0)):
        pl(r, x, 3.0, 0, "B")
    # RP2040 links unten, nah am USB-C
    ux, uy = 16.2, 23.4
    pl("U101", ux, uy, 90, "B")          # GPIO oben, Quarz/I2C rechts, USB/QSPI links
    # Abblockkondensatoren auf der Oberseite direkt über dem QFN (Vias), hält die Pinreihen frei
    for k, (x, y) in enumerate([(11.6, 21.4), (13.2, 21.4), (14.8, 21.4), (16.4, 21.4),
                                (11.6, 28.2), (13.2, 28.2), (14.8, 28.2), (16.4, 28.2)]):
        pl(f"C{110+k}", x, y, 90, "F")
    pl("Y101", 24.4, 21.8, 90, "B")
    pl("C121", 24.4, 25.0, 0, "B")
    pl("C122", 24.4, 26.6, 0, "B")
    pl("R104", 24.4, 28.2, 0, "B")
    # USB-Beschaltung direkt neben der Buchse
    pl("R107", 8.2, 21.2, 90, "B")
    pl("R108", 8.2, 23.6, 90, "B")
    pl("R105", 8.2, 26.0, 90, "B")
    pl("R106", 8.2, 28.4, 90, "B")
    return bd


if __name__ == "__main__":
    bd = build()
    bd.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "front_placed.kicad_pcb"))
