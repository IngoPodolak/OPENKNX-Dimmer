"""Basis: Platzierung + Leistungskupfer + Ebenen + KNX-Insel, Export für den Autorouter.

Lagen: F | In1 GND | In2 SF-Bahnen + Signale | In3 SF-Bahnen + Signale | In4 +24V | B
stage "route": Leistungskupfer als feste Bahnen/Sperrflächen, keine Flächen (für Freerouting)
stage "final": zusätzlich Flächen (CH, SH, VIN-, GND, KNX-Insel), werden nach dem Routing gefüllt
"""
import os
import sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from place_power import build, W, H, XQ, YQ, fuse_xy, lane_x, ISO_X, F_DY, HOLES, CV_X, CM_Y
from pcbtool import FromMM

F, B, I1, I2, I3, I4 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu
ALL = (F, I1, I2, I3, I4, B)

ISL_X = 8.0          # Inselkupfer bis hier
SEP_X = 16.0         # 24-V-Kupfer ab hier (unterhalb SEP_Y)
SEP_Y = 36.5
ISL_Y = 44.0
LANE_W = 1.8
YA, YB = 37.4, 64.0  # Schrägbereich der SF-Bahnen


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def line_poly(a, b, w):
    dx, dy = b[0] - a[0], b[1] - a[1]
    l = math.hypot(dx, dy) or 1
    nx, ny = -dy / l * w / 2, dx / l * w / 2
    return [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]


MAIN = [(0.4, 0.4), (W - 0.4, 0.4), (W - 0.4, H - 0.4), (SEP_X + 0.4, H - 0.4), (SEP_X + 0.4, SEP_Y),
        (0.4, SEP_Y)]
ISLAND = rect(0.4, ISL_Y, ISL_X - 0.2, H - 0.4)


def lane_path(i):
    """Polylinie der SF-Bahn von den Shunt-Vias bis zum Sicherungspin 1."""
    x = XQ[i - 1]
    lx = lane_x(i)
    fx, fy = fuse_xy(i)
    return [(x, 35.6), (x, YA), (lx, YB), (lx, fy - F_DY - 1.7)]


def make(stage="route"):
    bd = build()
    b = bd.b
    bd.rules(clearance=0.2, track=0.25, via_d=0.3, via_s=0.6)
    b.SetLayerType(I1, pcbnew.LT_POWER)
    b.SetLayerType(I2, pcbnew.LT_SIGNAL)
    b.SetLayerType(I3, pcbnew.LT_SIGNAL)
    b.SetLayerType(I4, pcbnew.LT_POWER)

    # ---- Frässchlitz unter dem Isolator (Trennung KNX <-> 24 V)
    for a, c in ((ISO_X - 0.5, ISO_X + 0.5),):
        pts = rect(a, 45.0, c, 84.6)
        for p0, p1 in zip(pts, pts[1:] + pts[:1]):
            s = pcbnew.PCB_SHAPE(b)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(pcbnew.VECTOR2I(FromMM(100 + p0[0]), FromMM(100 + p0[1])))
            s.SetEnd(pcbnew.VECTOR2I(FromMM(100 + p1[0]), FromMM(100 + p1[1])))
            s.SetLayer(pcbnew.Edge_Cuts)
            s.SetWidth(FromMM(0.1))
            b.Add(s)
    # Trennstreifen 8 mm: kein Kupfer außer den Isolator-Pads
    # (oben rechts um 0,8 mm zurückgenommen: dort läuft SF1; zur Insel bleiben > 10 mm)
    bd.keepout([(ISL_X + 0.5, SEP_Y), (SEP_X - 0.8, SEP_Y), (SEP_X - 0.8, 40.0), (SEP_X, 40.0), (SEP_X, H),
                (ISL_X + 0.5, H)], ALL, tracks=True, vias=True, name="KEEP_ISO", pour=True)
    bd.keepout([(0.0, SEP_Y), (SEP_X - 0.8, SEP_Y), (SEP_X - 0.8, 40.0), (SEP_X, 40.0), (SEP_X, ISL_Y - 0.6),
                (0.0, ISL_Y - 0.6)], ALL, tracks=True, vias=True, name="KEEP_ISO_TOP", pour=True)
    # Befestigungsbohrungen: kein Kupfer im Umkreis (Kunststoffschraube/-hülse, trotzdem Abstand)
    for hx, hy in HOLES:
        bd.keepout(rect(hx - 1.9, hy - 1.9, hx + 1.9, hy + 1.9), ALL, tracks=True, vias=True, name="KEEP_MH", pour=True)

    # ---- Ebenen
    bd.zone(MAIN, I1, "GND", prio=0, clearance=0.3, name="GND_PLANE")
    bd.zone(MAIN, I4, "+24V", prio=0, clearance=0.3, name="24V_PLANE")
    bd.zone(ISLAND, I1, "KNX-", prio=0, clearance=0.3, name="KNX_PLANE")

    keep = []
    fixed = []   # (polygon, layers, net) -> Fläche in final, Sperrfläche in route

    for i, x in enumerate(XQ, 1):
        ch, sh, sf = f"CH{i}", f"SH{i}", f"SF{i}"
        # ---- CH: Klemmenpin (untere Reihe) -> Drain
        jref = "J3" if i <= 6 else "J4"
        k = (i - 1) % 6
        idx = (k // 2) * 3 + 1 + (k % 2)
        (px, py), = [p for p in bd.pad_xy(jref, str(9 - idx)) if p[1] > 12.2]
        (_, pyu), = [p for p in bd.pad_xy(jref, str(9 - idx)) if p[1] <= 12.2]
        poly = [(px - 1.7, pyu - 1.4), (px + 1.7, pyu - 1.4), (x + 2.6, 19.8), (x + 2.6, 24.6), (x - 2.6, 24.6),
                (x - 2.6, 19.8)]
        fixed.append((poly, (F, I2, I3), ch))
        for vx in (x - 0.7, x + 0.7):               # innerhalb der Drain-Fläche, frei von den Gate-Widerständen (Unterseite)
            for vy in (21.0, 22.2, 23.6):
                bd.via(vx, vy, ch, drill=0.4, size=0.8)
        # Freilaufdiode (Unterseite): Anode -> CH-Via, Kathode -> +24V-Ebene
        (ax, ay), = bd.pad_xy(f"DF{i}", "1")
        (kx, ky), = bd.pad_xy(f"DF{i}", "2")
        # Anode (CH) liegt unten, direkt am Drain-Via; Kathode oben -> Via zur +24V-Ebene
        bd.track((ax, ay), (x - 0.7, 21.0), 1.0, B, ch)
        bd.via(kx + 1.5, ky, "+24V", drill=0.4, size=0.8)   # seitlich neben der Drain-Fläche zur +24V-Ebene
        bd.track((kx, ky), (kx + 1.5, ky), 1.0, B, "+24V")
        # Kleinteile im Band: GND über die Via-Spalte in der Mitte
        for ref in (f"CA{i}", f"CT{i}", f"CF{i}"):
            (gx, gy), = bd.pad_xy(ref, "2")
            vx = x + CV_X if i < len(XQ) else gx - 1.02
            bd.via(vx, gy, "GND", drill=0.2, size=0.45)
            bd.track((gx, gy), (vx, gy), 0.3, B, "GND")

        # ---- SH: Source -> Shunt
        fixed.append((rect(x - 2.7, 25.2, x + 1.3, 30.6), (F,), sh))

        # ---- SF: Shunt -> Vias -> Innenlagen -> Sicherung
        for vx in (x - 0.8, x, x + 0.8):
            for vy in (35.4, 36.2):
                bd.via(vx, vy, sf, drill=0.3, size=0.6)
        path = lane_path(i)
        for L in (I2, I3):
            for a, c in zip(path, path[1:]):
                bd.track(a, c, LANE_W, L, sf)
        # unterhalb der Logik zusätzlich auf den Außenlagen
        for L in (F, B):
            bd.track((path[-2][0], YB + 1.5), path[-1], LANE_W, L, sf)
        # Kanalnummer unter der Sicherung
        fx, fy = fuse_xy(i)
        bd.text(str(i), fx, fy + F_DY + 4.0, 1.2, pcbnew.F_SilkS, bold=True)

    # ---- Stützkondensatoren CM zwischen den senkrechten SF-Bahnen: je zwei Vias über/unter den Pads
    for k in range(6):
        for num, net in (("1", "+24V"), ("2", "GND")):
            (cx, cy), = bd.pad_xy(f"CM{k+1}", num)
            vy = cy - 1.5 if cy < CM_Y else cy + 1.5
            for dx in (-0.45, 0.45):
                bd.via(cx + dx, vy, net, drill=0.3, size=0.6)
                bd.track((cx, cy), (cx + dx, vy), 0.5, B, net)

    # ---- Einspeisung: J1 (+ + - -), Verpolschutz QV1 (Unterseite), TVS, Puffer
    vin = [(25.6, 68.9), (34.6, 68.9), (34.6, 85.6), (25.6, 85.6)]
    fixed.append((vin, (B, F), "VIN-"))
    fixed.append((rect(26.4, 59.2, 33.6, 63.4), (B,), "GND"))
    for vx in (27.4, 28.6, 29.8, 31.0, 32.2):
        bd.via(vx, 59.8, "GND", drill=0.4, size=0.8)
    (d1x, d1y), = bd.pad_xy("D1", "1")
    (d2x, d2y), = bd.pad_xy("D1", "2")
    for dy in (-1.6, 1.6):
        bd.via(d1x, d1y + dy, "+24V", drill=0.4, size=0.8)
        bd.via(d2x, d2y + dy, "GND", drill=0.4, size=0.8)
    for ref in ("CB1", "CB2"):
        (p1x, p1y), = bd.pad_xy(ref, "1")
        (p2x, p2y), = bd.pad_xy(ref, "2")
        for dy in (-1.5, 1.5):
            bd.via(p1x, p1y + dy, "+24V", drill=0.4, size=0.8)
            bd.via(p2x, p2y + dy, "GND", drill=0.4, size=0.8)

    # ---- Leistungskupfer: in "final" als Flächen, in "route" als Sperrflächen
    for poly, layers, net in fixed:
        if stage == "route":
            keep.append((poly, layers))
        else:
            for L in layers:
                bd.zone(poly, L, net, prio=6, clearance=0.3, name=f"PWR_{net}")
    if stage != "route":
        # GND im Sicherungsfeld und rundum, KNX- auf der Insel (Ober-/Unterseite)
        bd.zone(MAIN, F, "GND", prio=0, clearance=0.3, full=False, name="GND_TOP")
        bd.zone(MAIN, B, "GND", prio=0, clearance=0.3, full=False, name="GND_BOT")
        bd.zone(ISLAND, F, "KNX-", prio=0, clearance=0.3, full=False, name="KNX_TOP")
        bd.zone(ISLAND, B, "KNX-", prio=0, clearance=0.3, full=False, name="KNX_BOT")

    # ---- Beschriftung (Ansicht von vorne)
    T = pcbnew.F_SilkS
    bd.text("+    +    -    -", 24.8, 68.6, 1.0, T)
    bd.text("KNX", 3.6, 70.6, 1.0, T)
    bd.text("LED-DIMMER 12x  Basis  V2.0", 58.0, 39.0, 1.0, T)
    bd.text("X1", 4.0, 44.6, 0.9, T)
    if stage == "route":
        e = 0.6
        for pts in (rect(0, 0, W, e), rect(0, H - e, W, H), rect(0, 0, e, H), rect(W - e, 0, W, H)):
            keep.append((pts, ALL))
        for pts, layers in keep:
            bd.keepout(pts, layers, tracks=True, vias=True, name="PWRKEEP")
    if stage == "route":
        from pcbtool import fanout
        print("Fanout", fanout(bd, {"GND", "+24V", "KNX-"}, 0.3, 0.6, 0.22))
    return bd


if __name__ == "__main__":
    import os
    os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"), exist_ok=True)
    bd = make("route")
    bd.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "power_pre.kicad_pcb"))
    bd2 = make("final")
    bd2.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "power_final_pre.kicad_pcb"))
    print("ok", len(list(bd.b.GetFootprints())), "Footprints")
