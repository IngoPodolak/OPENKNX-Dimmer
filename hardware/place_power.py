"""Platzierung Leistungsplatine (101 x 86 mm)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from design import parts
from pcbtool import Board

W, H = 101.0, 86.0
X0, PITCH = 9.0, 7.4
XS = [X0 + PITCH * i for i in range(12)]


def build():
    bd = Board(W, H, 6)
    # Abstandsbolzen M2.5 x 28 für die Frontplatine
    MH = dict(fp="MountingHole:MountingHole_2.7mm_M2.5", value="M2.5", pins={})
    for k, (x, y) in enumerate([(2.0, 32.2), (98.4, 44.0), (98.4, 50.0)], 1):
        bd.place(f"MH{k}", MH, x, y)
    pl = lambda r, x, y, rot=0, side=None: bd.place(r, parts[r], x, y, rot, side)
    # Klemmen
    pl("J1", 87.2, 12.2, 180)
    pl("J2", 7.2, 12.2, 180)
    pl("J3", 26.0, 73.8, 0)
    pl("J4", 75.0, 73.8, 0)
    pl("J5", 51.4, 8.6, 0)
    pl("CB1", 21.8, 7.4, 90)
    pl("CB2", 21.8, 7.4, 90, "B")
    pl("D1", 98.6, 12.2, 90, "B")
    pl("J6", 14.3, 1.9, 0)
    pl("U16", 20.0, 17.0, 270, "B")
    pl("C26", 15.2, 19.0, 0, "B")
    pl("C27", 24.4, 17.0, 90, "B")
    for i, x in enumerate(XS, 1):
        pl(f"F{i}", x, 57.5, 90)
        pl(f"Q{i}", x, 45.2, 180)
        pl(f"RS{i}", x, 36.4, 90)
        pl(f"UA{i}", x, 28.6, 90)
        pl(f"CA{i}", x + 2.6, 25.0, 90)
        # Unterseite
        pl(f"RG{i}", x - 1.6, 40.6, 90)
        pl(f"RGP{i}", x + 1.6, 40.6, 90)
        pl(f"RIP{i}", x - 1.6, 50.0, 90)
        pl(f"RE{i}", x + 1.6, 50.0, 90)
        pl(f"CT{i}", x, 55.4, 0)
        pl(f"RB{i}", x, 57.5, 0)
        pl(f"RT{i}", x, 59.6, 0)
        pl(f"DF{i}", x + 2.6, 56.9, 270, "B")
    for k in range(6):
        xa = (XS[2 * k] + XS[2 * k + 1]) / 2
        pl(f"U{10+k}", xa, 45.2, 90)
        pl(f"C{20+k}", xa, 40.6, 0)
        pl(f"CM{k+1}", xa, 36.6, 0, "B")
    # Logik Unterseite, Band y 19..35
    pl("U8", 27.0, 24.0, 90, "B")    # CD4050
    pl("C17", 30.0, 29.8, 90, "B")
    pl("U6", 38.0, 24.0, 0, "B")     # ADS
    pl("C13", 38.0, 29.4, 0, "B")
    pl("C15", 34.0, 28.6, 90, "B")
    pl("U4", 47.5, 24.0, 0, "B")     # TCA
    pl("C11", 47.5, 29.4, 0, "B")
    pl("U5", 57.5, 24.0, 0, "B")
    pl("C12", 57.5, 29.4, 0, "B")
    pl("U7", 67.0, 24.0, 0, "B")
    pl("C14", 67.0, 29.4, 0, "B")
    pl("C16", 71.0, 28.6, 90, "B")
    pl("U9", 77.5, 24.0, 90, "B")
    pl("C18", 80.5, 29.8, 90, "B")
    for r, x, y, rot in [("R3", 52.5, 29.0, 90), ("R4", 53.5, 29.0, 90), ("R5", 54.5, 29.0, 90), ("R6", 61.8, 29.0, 90),
                         ("R7", 83.0, 22.0, 90), ("R8", 84.0, 22.0, 90), ("C9", 85.2, 22.0, 90),
                         ("R9", 83.0, 26.5, 90), ("R10", 84.0, 26.5, 90), ("C10", 85.2, 26.5, 90),
                         ("TH1", 50.0, 41.5, 0), ("R11", 50.0, 37.0, 0)]:
        pl(r, x, y, rot, "B")
    # Versorgung Unterseite links oben (x 3..21, y 20..36)
    pl("D2", 6.0, 22.5, 90, "B")
    pl("C1", 9.0, 22.5, 90, "B")
    pl("C2", 10.8, 22.5, 90, "B")
    pl("U1", 13.5, 22.5, 0, "B")
    pl("C3", 13.5, 25.2, 0, "B")
    pl("L1", 18.0, 22.5, 0, "B")
    pl("R1", 13.0, 27.5, 0, "B")
    pl("R2", 15.0, 27.5, 0, "B")
    pl("C4", 18.0, 27.0, 0, "B")
    pl("C5", 18.0, 29.4, 0, "B")
    pl("U2", 93.5, 24.5, 0, "B")
    pl("C6", 88.6, 29.2, 0, "B")
    pl("U3", 65.0, 16.9, 0, "B")
    pl("C7", 60.8, 16.9, 90, "B")
    pl("C8", 69.2, 16.9, 90, "B")
    # Verpolschutz unter J1 (Unterseite)
    pl("QV1", 78.1, 12.2, 90, "B")
    pl("DZ1", 85.6, 12.2, 90, "B")
    pl("RZ1", 83.1, 10.3, 0, "B")
    pl("RZ2", 83.1, 14.1, 0, "B")
    return bd


if __name__ == "__main__":
    bd = build()
    bd.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "power_placed.kicad_pcb"))
    for r in ("F1", "Q1", "RS1", "UA1", "J1", "J3"):
        print(r, {n: [tuple(round(v, 2) for v in p) for p in bd.pad_xy(r, n)] for n in sorted({p.GetNumber() for p in bd.fps[r].Pads()})})
