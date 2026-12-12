"""Leistungsplatine: Platzierung + Leistungskupfer + Ebenen, Export für Autorouter."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from place_power import build, XS, W, H
from pcbtool import FromMM

F, B, I1, I2, I3, I4 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def line_poly(a, b, w):
    import math
    dx, dy = b[0] - a[0], b[1] - a[1]
    l = math.hypot(dx, dy) or 1
    nx, ny = -dy / l * w / 2, dx / l * w / 2
    return [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]


def add_pours(bd):
    # --- Einspeisung: +24V Oberseite an J1, GND Unterseite
    bd.zone(rect(87.0, 0.5, 100.5, 19.0), F, "+24V", prio=4, clearance=0.3, name="24V_IN_TOP")
    bd.zone(rect(20.0, 0.5, 26.9, 19.0), F, "+24V", prio=3, clearance=0.3)
    # +24V Unterseite unter den Ausgangsklemmen (Pluspole)
    bd.zone(rect(0.5, 67.6, W - 0.5, H - 0.5), B, "+24V", prio=1, clearance=0.3, name="24V_OUT_BOT")
    # GND-Flächen (niedrige Priorität) auf Ober- und Unterseite
    bd.zone(rect(0.5, 19.4, W - 0.5, 67.4), F, "GND", prio=0, clearance=0.3, full=False, name="GND_TOP")
    bd.zone(rect(0.5, 19.4, W - 0.5, 67.4), B, "GND", prio=0, clearance=0.3, full=False, name="GND_BOT")



def make(stage="route"):
    bd = build()
    b = bd.b
    bd.rules(clearance=0.2, track=0.25, via_d=0.3, via_s=0.6)
    # 6 Lagen: F | In1 GND | In2 Signal | In3 Signal | In4 +24V | B
    b.SetLayerType(I1, pcbnew.LT_POWER)
    b.SetLayerType(I2, pcbnew.LT_SIGNAL)
    b.SetLayerType(I3, pcbnew.LT_SIGNAL)
    b.SetLayerType(I4, pcbnew.LT_POWER)

    # Ebenen
    m = 0.4
    bd.zone(rect(m, m, W - m, H - m), I1, "GND", prio=0, clearance=0.3, name="GND_PLANE")
    bd.zone(rect(m, m, W - m, H - m), I4, "+24V", prio=0, clearance=0.3, name="24V_PLANE")

    # --- Verpolschutz QV1: Klemmen-Minus (VIN-) -> Drain, Source -> GND-Insel mit Vias auf In1
    vin_b = [(74.3, 0.5), (86.6, 0.5), (86.6, 9.3), (79.9, 9.3), (79.9, 15.1), (86.6, 15.1), (86.6, 19.0), (74.3, 19.0)]
    bd.zone(vin_b, B, "VIN-", prio=5, clearance=0.3, name="VIN_BOT")
    bd.zone(rect(76.2, 0.5, 86.6, 19.0), F, "VIN-", prio=5, clearance=0.3, name="VIN_TOP")
    bd.zone(rect(80.1, 9.5, 100.5, 14.9), B, "GND", prio=5, clearance=0.3, name="GND_QV1")
    for vx in (82.2, 87.7, 88.7, 89.7, 90.7, 91.7, 92.7, 93.7, 94.7, 95.7, 96.7):
        for vy in (11.2, 12.2, 13.2):
            if vx == 82.2 and vy == 12.2:
                continue
            bd.via(vx, vy, "GND", drill=0.4, size=0.8)
    # TVS-Kathode (+24V) per Vias an die +24V-Ebene
    (kx, ky), = bd.pad_xy("D1", "1")
    for dx in (-0.9, 0.9):
        bd.via(kx + dx, ky + (1.6 if ky > 12.2 else -1.6), "+24V", drill=0.4, size=0.8)

    # KNX-Insel (SELV getrennt): keine Ebenen/Flächen, Sperrstreifen gegen fremde Leiterbahnen
    knx = rect(0.0, 0.0, 19.4, 20.6)
    bd.keepout(knx, (I1, I2, I3, I4), tracks=True, vias=False, name="KEEP_KNX_PLANES", pour=True)
    if stage != "route":
        bd.keepout(knx, (F, B), tracks=False, vias=False, name="KEEP_KNX_POUR", pour=True)

    keep = []   # Sperrflächen für den Autorouter (werden nach dem Routing entfernt)

    for i, x in enumerate(XS, 1):
        ch = f"CH{i}"
        # Klemmenpin dieses Kanals
        jref = "J3" if i <= 6 else "J4"
        k = (i - 1) % 6
        pole = str((k // 2) * 3 + 2 + (k % 2))
        tx = min(p[0] for p in bd.pad_xy(jref, pole))
        ytop, ybot = 69.7, 77.9
        yrun = 65.7
        # --- CH: Sicherung unten -> Klemme, diagonal, Ober- und Unterseite
        sx = x + 1.7 if tx >= x else x - 1.7
        for L in (F, B):
            bd.track((x - 1.7, 62.46), (x + 1.7, 62.46), 2.4, L, ch)
            bd.track((sx, 62.46), (tx, ytop), 3.0, L, ch)
            bd.track((tx, ytop), (tx, ybot), 2.4, L, ch)
        for Lm in (pcbnew.F_Mask, pcbnew.B_Mask):
            bd.mask_open(line_poly((sx, 63.3), (tx, 68.6), 2.2), Lm)
        keep.append((line_poly((sx, 62.46), (tx, ytop), 3.6) , (F, B)))
        keep.append((rect(x - 3.0, 60.9, x + 3.0, 64.0), (F, B)))
        keep.append((rect(tx - 1.8, ytop - 0.5, tx + 1.8, ybot + 1.5), (F, B)))

        # --- DR: Sicherung oben -> Drain
        dr = f"DR{i}"
        bd.track((x - 1.7, 52.54), (x + 1.7, 52.54), 2.4, F, dr)
        bd.track((x, 52.54), (x, 46.6), 5.0, F, dr)
        bd.zone(rect(x - 3.1, 44.0, x + 3.1, 54.2), F, dr, prio=6, clearance=0.3, name=f"{dr}")
        bd.mask_open(rect(x - 2.4, 49.2, x + 2.4, 51.0), pcbnew.F_Mask)
        keep.append((rect(x - 3.3, 43.6, x + 3.3, 54.4), (F,)))

        # --- Rückmeldung Sicherung: RT (CH-Seite) direkt an den CH-Sicherungspin
        (rx, ry), = bd.pad_xy(f"RT{i}", "1")          # R(): Pad 1 = CH
        bd.track((rx, ry), (rx, 62.46), 0.3, B, ch)

        # --- Freilaufdiode DF (Unterseite): Anode an DR-Sicherungspin, Kathode per Vias an +24V
        (ax, ay), = bd.pad_xy(f"DF{i}", "1")
        (kx, ky), = bd.pad_xy(f"DF{i}", "2")
        bd.track((ax, ay), (x + 1.7, 52.54), 1.2, B, dr)
        bd.track((kx, ky), (x + 3.9, ky), 1.2, B, "+24V")
        for vy in (ky - 0.6, ky + 0.6):
            bd.via(x + 3.9, vy, "+24V", drill=0.4, size=0.8)

        # --- Gate: Pad liegt in der SH-Sperrfläche -> kurz nach links herausführen, Via für den Treiber auf der Unterseite
        bd.track((x - 1.91, 42.38), (x - 2.8, 42.38), 0.4, F, f"G{i}")
        bd.via(x - 2.8, 42.38, f"G{i}", drill=0.3, size=0.6)

        # --- SH: Source -> Shunt
        sh = f"SH{i}"
        bd.track((x - 0.64, 42.38), (x + 1.91, 42.38), 1.0, F, sh)
        bd.track((x + 0.3, 41.8), (x, 39.6), 2.4, F, sh)
        bd.zone([(x - 1.0, 43.0), (x + 2.5, 43.0), (x + 2.5, 41.0), (x + 1.6, 38.0), (x - 1.6, 38.0), (x - 1.6, 40.6),
                 (x - 1.0, 41.3)], F, sh, prio=7, clearance=0.25, name=sh)
        keep.append((rect(x - 1.8, 37.8, x + 2.7, 43.2), (F,)))

        # --- Shunt-GND: Kupfer nach rechts + Vias auf GND-Ebene
        bd.track((x, 33.3), (x + 2.4, 33.3), 2.0, F, "GND")
        for vy in (32.4, 34.2):
            for vx in (x + 2.4,):
                bd.via(vx, vy, "GND", drill=0.4, size=0.8)
        bd.via(x + 1.0, 31.9, "GND", drill=0.3, size=0.6)
        keep.append((rect(x - 1.7, 31.4, x + 3.3, 35.2), (F,)))

        # --- Kelvin-Leitung IN+ (INA Pin 1) zum Shunt (SH-Seite)
        bd.track((x - 1.0, 30.8), (x - 2.4, 32.0), 0.3, F, sh)
        bd.track((x - 2.4, 32.0), (x - 2.4, 38.8), 0.3, F, sh)
        bd.track((x - 2.4, 38.8), (x - 1.4, 39.5), 0.3, F, sh)

    if stage != "route":
        add_pours(bd)

    # Beschriftung
    T = pcbnew.F_SilkS
    bd.text("LED-DIMMER 12x  Leistung  V1.1", 51.4, 15.8, 1.1, T)
    bd.text("-  -  +24V  +24V", 87.2, 20.4, 0.9, T)
    bd.text("KNX  -  +", 7.2, 21.6, 0.9, T)
    bd.text("NanoBCU", 14.3, 23.0, 0.8, T)
    if stage == "route":
        e = 0.6
        for pts in (rect(0, 0, W, e), rect(0, H - e, W, H), rect(0, 0, e, H), rect(W - e, 0, W, H)):
            keep.append((pts, (F, B, I1, I2, I3, I4)))
        # Trennstreifen um die KNX-Insel (nur Leiterbahnen anderer Netze sollen nicht hinein)
        keep.append((rect(18.6, 0.0, 19.4, 20.6), (F,)))
        keep.append((rect(0.0, 19.6, 19.4, 20.2), (F, B)))
        for pts, layers in keep:
            bd.keepout(pts, layers, tracks=True, vias=True, name="PWRKEEP")
        from pcbtool import fanout
        print("Fanout", fanout(bd, {"GND", "+24V"}, 0.3, 0.6, 0.22))
    return bd


if __name__ == "__main__":
    bd = make()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "power_pre.kicad_pcb")
    bd.save(out)
    print("ok", len(list(bd.b.GetFootprints())), "Footprints")
