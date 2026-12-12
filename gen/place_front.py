"""Platzierung Controllerfront (101 x 36 mm), Ansicht von vorne. Lage über der Basis: y_Basis = y_Front + 28.

Oberseite (sichtbar): links Servicefeld (KNX, PROG-LED, PROG, USB-C, BOOT, RESET), Mitte 12 Kanäle
(RGB-Lichtpunkt, Taster), rechts Gerätespalte (NETZ, HAND-LED, HAND-Taster).
Unterseite: RP2040, Flash, Quarz, NanoBCU (gesteckt), X101 (Buchse zu X1 der Basis), 74HC165, LDO.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from design import parts
from pcbtool import Board
import place_power as PP

W, H = 101.0, 36.0
YOFF = PP.FRONT_Y0                    # 28
SVC_W, DEV_W = 13.5, 11.5
PITCH = (W - SVC_W - DEV_W) / 12
XC = [SVC_W + PITCH * (i + 0.5) for i in range(12)]
LED_Y, BTN_Y = 6.4, 13.6
DEV_X = W - DEV_W / 2
HOLES = [(x, y - YOFF) for x, y in PP.HOLES]
MH = dict(fp="MountingHole:MountingHole_2.7mm_M2.5", value="M2.5", pins={})


def build():
    bd = Board(W, H, 6)
    pl = lambda r, x, y, rot=0, side=None: bd.place(r, parts[r], x, y, rot, side)
    for k, (x, y) in enumerate(HOLES, 1):
        bd.place(f"MH{k}", MH, x, y)
    # ---- Kanalfeld
    for i, x in enumerate(XC, 1):
        pl(f"LD{i+1}", x, LED_Y, 0)
        pl(f"S{i}", x, BTN_Y, 90)
        pl(f"CL{i+1}", x, LED_Y, 90, "B")
        pl(f"RB1{i:02d}", x + 2.2, BTN_Y - 3.8, 90, "B")
    # ---- Gerätespalte rechts
    pl("LD0", DEV_X, LED_Y, 0)                # NETZ
    pl("LD1", DEV_X, BTN_Y + 5.6, 0)          # HAND
    pl("SW104", DEV_X, BTN_Y + 12.2, 90)
    pl("CL0", DEV_X, LED_Y, 90, "B")
    pl("CL1", DEV_X, BTN_Y + 5.6, 90, "B")
    pl("RBH", DEV_X + 2.6, BTN_Y + 16.6, 90, "B")
    # ---- Servicefeld links
    x1x, x1y = PP.X1_X, PP.X1_Y - YOFF      # Pin 1 der Basis-Stiftleiste
    pl("X101", x1x + 1.27, x1y + 7.62, 270, "B")
    pl("LED13", 6.4, 4.8, 0)
    pl("SW102", 5.0, 11.4, 90)                # PROG
    pl("SW103", 10.4, 4.6, 90)                # RESET
    pl("J102", 10.6, 15.6, 90)               # USB-C stehend
    pl("SW101", 10.4, 26.8, 90)               # BOOT
    pl("R110", 7.2, 2.0, 0, "B")
    pl("R111", 7.2, 8.4, 90, "B")
    pl("C123", 1.4, 10.6, 90, "B")
    pl("R105", 12.6, 25.6, 0, "B")
    pl("R106", 12.6, 26.8, 0, "B")
    pl("U109", 12.6, 21.8, 90, "B")
    pl("R107", 14.6, 18.4, 0, "B")
    pl("R108", 14.6, 19.6, 0, "B")
    pl("D102", 12.2, 9.0, 90, "B")
    pl("R102", 13.8, 30.8, 0, "B")
    pl("R103", 13.8, 4.4, 90, "B")
    pl("C120", 15.0, 4.4, 90, "B")
    # ---- Unterseite: NanoBCU (liegend, Kontakte unter dem Beschriftungsfeld), Versorgung
    pl("M101", 33.0, 18.8, 270, "B")
    pl("D101", 37.8, 22.4, 0, "B")
    pl("C101", 38.8, 25.6, 0, "B")
    pl("U103", 43.8, 23.6, 90, "B")
    pl("C102", 43.8, 27.6, 0, "B")
    pl("C103", 46.8, 23.6, 90, "B")
    pl("R112", 50.0, 33.6, 90, "B")
    pl("R113", 51.4, 33.6, 90, "B")
    pl("R114", 52.8, 33.6, 90, "B")
    pl("R115", 54.2, 33.6, 90, "B")
    pl("R116", 8.4, 28.0, 0, "B")
    pl("R117", 8.4, 29.4, 0, "B")
    pl("U106", 39.6, 31.4, 90, "B")
    pl("C124", 42.0, 31.4, 90, "B")
    # ---- RP2040, Flash, Quarz
    pl("U101", 60.0, 22.0, 0, "B")
    for k, (x, y) in enumerate([(62.4, 28.2), (64.6, 22.0), (57.6, 16.6), (60.0, 26.6), (56.0, 18.0), (64.0, 26.0)]):
        pl(f"C{110+k}", x, y, 90 if k == 1 else 0, "B")
    pl("C116", 64.2, 18.0, 0, "B")
    pl("C117", 56.0, 26.0, 0, "B")
    pl("C118", 66.0, 22.0, 90, "B")
    pl("U102", 71.8, 22.0, 90, "B")
    pl("C119", 77.6, 22.0, 90, "B")
    pl("R101", 71.8, 27.6, 0, "B")
    pl("Y101", 59.0, 13.4, 0, "B")
    pl("R104", 60.4, 16.6, 90, "B")
    pl("C121", 55.8, 13.4, 90, "B")
    pl("C122", 62.2, 13.4, 90, "B")
    for k, (n, x) in enumerate((("TP101", 62.0), ("TP102", 64.0), ("TP103", 66.0))):
        pl(n, x, 32.2, 0, "B")
    # ---- Taster-Schieberegister
    pl("U107", 84.0, 20.8, 0, "B")
    pl("U108", 84.0, 30.0, 0, "B")
    pl("C125", 90.4, 20.8, 90, "B")
    pl("C126", 90.4, 30.0, 90, "B")
    return bd


if __name__ == "__main__":
    bd = build()
    bd.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "front_placed.kicad_pcb"))
    print("ok", len(bd.fps))
