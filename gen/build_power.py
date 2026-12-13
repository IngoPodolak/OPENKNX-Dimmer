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
LANE_W = 3.6          # SF-Bahn nur auf In3 (2 oz), dafür doppelt so breit: In2 bleibt im Logikbereich frei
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


TRUNK = {"+12V": 26.25, "DRV_EN": 29.75, "OC_RESET": 31.3, "OC_REF": 32.3, "+3V3": 33.3, "+5V": 34.0}   # Sammelleitungen auf In2 (y)
TAP_X = 3.63          # Abgriffspalte zwischen zwei INA381 (relativ zum linken Kanal)
RISER_Y = 38.6        # bis hierher laufen die festen Steigleitungen auf der Oberseite


def cell(bd, i, x):
    """Feste Verdrahtung einer Kanalzelle.

    Oberseite, freier Streifen rechts neben dem Shunt (x+1,9 .. x+5,3): Gate-Widerstände, Durchkontaktierungen und
    die Steigleitungen PWM/ISN nach unten. Unterseite: INA381 (Anschlüsse laufen unter dem Gehäuse heraus), Treiber.
    """
    n = len(XQ)
    odd = i % 2 == 1
    last = i == n
    P = lambda ref, num: bd.pad_xy(ref, num)[0]
    T = lambda a, c, net, L=B, w=0.2: bd.track(a, c, w, L, net)
    V = lambda vx, vy, net: bd.via(vx, vy, net, drill=0.2, size=0.45)

    def poly(pts, net, L=B, w=0.2):
        for a, c in zip(pts, pts[1:]):
            T(a, c, net, L, w)

    ua = f"UA{i}"
    drv = f"U{10 + (i - 1) // 2}"
    en, sh, sf, isn, g, gd = f"EN{i}", f"SH{i}", f"SF{i}", f"ISN{i}", f"G{i}", f"GD{i}"
    # --- Gate (Oberseite): Gate-Pad -> RGP (nach SH) und RG; RG -> Via -> Treiberausgang
    g1 = P(f"RGP{i}", "1"); s2 = P(f"RGP{i}", "2"); rg_g = P(f"RG{i}", "2"); rg_d = P(f"RG{i}", "1")
    poly([(x + 2.1, 26.6), (x + 2.3, 27.0), g1, rg_g], g, F, 0.25)
    T(s2, (x + 1.5, s2[1]), sh, F, 0.3)                       # ins Shunt-Pad
    if odd:
        ox, oy = P(drv, "7")
        V(x + 3.95, 28.9, gd); poly([rg_d, (x + 3.95, 28.9)], gd, F, 0.25)
        poly([(x + 3.95, 28.9), (x + 3.95, 28.4), (x + 4.7, oy + 0.4), (ox, oy)], gd, B, 0.25)
    else:
        ox, oy = P(drv, "5")
        V(x + 4.1, oy, gd)
        poly([rg_d, (x + 3.95, rg_d[1]), (x + 3.95, 25.0), (x + 4.1, oy)], gd, F, 0.25)
        T((ox, oy), (x + 4.1, oy), gd, B, 0.25)
    # --- INA381 (Unterseite)
    p = {k: P(ua, str(k)) for k in range(1, 11)}
    inl, inr, outl = x - 1.475, x + 1.475, x - 2.925
    # SH (Pin 1) -> Via in die SH-Fläche knapp unter dem Shunt-Pad
    poly([(inl, p[1][1]), (x - 0.3, p[1][1]), (x - 0.3, 30.45)], sh); V(x - 0.3, 30.45, sh)
    # SF (Pin 10) -> Shunt-Via; SF-Pads von RB und RT
    poly([(inr, p[10][1]), (x + 0.8, 33.85), (x + 0.8, 35.4)], sf)
    poly([P(f"RB{i}", "2"), (x + 1.3, 35.3), (x + 0.8, 35.4)], sf)
    T(P(f"RT{i}", "1"), (x + 0.8, 36.2), sf)
    # GND (Pin 5) -> Via direkt über dem Pad
    V(x - 2.15, 30.55, "GND"); T((x - 2.15, p[5][1]), (x - 2.15, 30.55), "GND", B, 0.25)
    # EN (Pin 3) -> RE -> Treiber
    ex, ey = P(f"RE{i}", "2")
    poly([(inl, p[3][1]), (x - 1.0, p[3][1]), (x - 1.0, 31.0), (ex, 30.7), (ex, ey)], en)
    if odd:
        px, py = P(drv, "1")
        poly([(ex, ey), (ex, 29.2), (x - 0.3, py), (px, py)], en)
    else:
        px, py = P(drv, "8")
        poly([(ex, ey), (ex, 28.9), (px, py)], en)
    # DRV_EN: RE -> Abgriff in der Abgriffspalte
    qx, qy = P(f"RE{i}", "1")
    V(x - 3.6, TRUNK["DRV_EN"], "DRV_EN"); T((qx, qy), (x - 3.6, TRUNK["DRV_EN"]), "DRV_EN")
    # ISN (Pin 8/9): unter dem Gehäuse nach oben, Via, Steigleitung auf der Oberseite nach unten
    T((inr, p[8][1]), (x + 1.0, p[8][1]), isn); T((inr, p[9][1]), (x + 1.0, p[9][1]), isn)
    poly([(x + 1.0, p[9][1]), (x + 1.0, 30.5), (x + 4.0, 30.5)], isn)
    V(x + 4.0, 30.5, isn)
    lx = x + 4.2 if not last else x + 2.9
    if not last:
        poly([(x + 4.0, 30.5), (lx, 30.8), (lx, RISER_Y)], isn, F)
    else:
        poly([(x + 4.0, 30.5), (x + 3.7, 30.5), (lx, 30.9), (lx, RISER_Y)], isn, F)
    # Abgriffe links vom INA381: OC_RESET (Pin 4), +3V3 (Pin 2)
    cx = x - 3.6
    V(cx, TRUNK["OC_RESET"], "OC_RESET"); poly([(outl, p[4][1]), (x - 3.2, p[4][1]), (cx, TRUNK["OC_RESET"])], "OC_RESET")
    if i == 1:
        V(cx, TRUNK["+3V3"], "+3V3")
    poly([(outl, p[2][1]), (x - 3.2, p[2][1]), (cx, TRUNK["+3V3"])], "+3V3")
    # Abgriffe rechts: OC_REF (Pin 7), +3V3 für CA, +5V für RB
    rx_ = x + TAP_X - 0.003
    V(rx_, TRUNK["OC_REF"], "OC_REF"); poly([(x + 2.925, p[7][1]), (x + 3.23, p[7][1]), (rx_, TRUNK["OC_REF"])], "OC_REF")
    if not last:
        pass
    V(rx_, TRUNK["+3V3"], "+3V3") if i != 0 else None
    ax, ay = P(f"CA{i}", "1")
    if not last:
        poly([(rx_, TRUNK["+3V3"]), (rx_, 33.7), (rx_ + 0.32, 34.02), (ax, 34.02), (ax, ay)], "+3V3")
    else:
        poly([(rx_, TRUNK["+3V3"]), (ax, 34.0), (ax, ay)], "+3V3")
    bx, by = P(f"RB{i}", "1")
    V(x + 2.3, TRUNK["+5V"], "+5V"); poly([(x + 2.3, TRUNK["+5V"]), (bx, by - 0.3), (bx, by)], "+5V")
    # CHS: RT -> CT, GND der Kondensatoren
    T(P(f"RT{i}", "2"), P(f"CT{i}", "1"), f"CHS{i}")
    cgx, cgy = P(f"CA{i}", "2")
    tgx, tgy = P(f"CT{i}", "2")
    if not last:
        V(x + CV_X, cgy, "GND"); T((cgx, cgy), (x + CV_X, cgy), "GND", B, 0.25)
        V(x + 5.04, tgy + 1.0, "GND"); T((tgx, tgy), (x + 5.04, tgy + 1.0), "GND", B, 0.25)
    else:
        V(cgx, cgy + 1.0, "GND"); T((cgx, cgy), (cgx, cgy + 1.0), "GND", B, 0.25)
        V(x + 2.35, tgy + 1.1, "GND"); T((tgx, tgy), (x + 2.35, tgy + 1.1), "GND", B, 0.25)
    # --- Treiber (nur im Streifen des ungeraden Kanals): Versorgung, Masse, PWM-Eingänge mit Steigleitungen
    if odd:
        k = (i - 1) // 2
        xa = (XQ[i - 1] + XQ[i]) / 2
        pw_o, pw_e = f"PW{i}", f"PW{i + 1}"
        inner = x + 1.91
        # +12V: Abgriff auf der Sammelleitung unter dem Gehäuse, Stützkondensator darüber
        vx6, vy6 = P(drv, "6")
        tx = x + 3.7
        V(tx, TRUNK["+12V"], "+12V"); T((tx, TRUNK["+12V"]), (vx6, vy6), "+12V", B, 0.3)
        c1 = P(f"C{40+k}", "1"); c2 = P(f"C{40+k}", "2")
        poly([c1, (tx, c1[1] + 0.6), (tx, TRUNK["+12V"])], "+12V", B, 0.3)
        V(xa, c2[1] - 1.1, "GND"); T(c2, (xa, c2[1] - 1.1), "GND", B, 0.3)
        # GND (Pin 3)
        g3 = P(drv, "3")
        V(x + 2.85, 25.5, "GND"); poly([(inner, g3[1]), (x + 2.4, g3[1]), (x + 2.85, 25.5)], "GND", B, 0.25)
        # PWM gerader Kanal (Pin 4, oben): Via unter dem Gehäuse, Oberseite rechts außen nach unten
        i4 = P(drv, "4")
        V(x + 2.85, i4[1], pw_e); T((inner, i4[1]), (x + 2.85, i4[1]), pw_e)
        poly([(x + 2.85, i4[1]), (x + 3.3, 24.95), (x + 4.55, 24.95), (x + 4.55, RISER_Y)], pw_e, F)
        # PWM ungerader Kanal (Pin 2): Via knapp unter dem Gehäuse, Oberseite links nach unten
        i2 = P(drv, "2")
        V(x + 3.1, 29.15, pw_o); poly([(inner, i2[1]), (x + 2.6, i2[1] + 0.7), (x + 3.1, 28.6), (x + 3.1, 29.15)], pw_o)
        poly([(x + 3.1, 29.15), (x + 2.9, 29.6), (x + 2.9, RISER_Y)], pw_o, F)


def trunks(bd):
    """Sammelleitungen quer über alle Kanäle auf In2; der Autorouter schließt die Quellen irgendwo daran an."""
    x1, xn = XQ[0], XQ[-1]
    ext = {"+12V": (XQ[0] + 3.7, XQ[-2] + 3.7), "DRV_EN": (x1 - 3.6, xn - 3.6),
           "OC_RESET": (x1 - 3.6, xn - 3.6), "OC_REF": (x1 + TAP_X, xn + TAP_X),
           "+3V3": (x1 - 3.6, xn + TAP_X), "+5V": (x1 + 2.3, xn + 2.3)}
    for net, y in TRUNK.items():
        a, c = ext[net]
        bd.track((a, y), (c, y), 0.3, I2, net)



def lane_edges(i, y):
    """(linke, rechte) Kante der SF-Bahn i auf Höhe y (Innenlage)."""
    x = XQ[i - 1]; lx = lane_x(i)
    t = min(max((y - YA) / (YB - YA), 0.0), 1.0)
    c = x + (lx - x) * t
    import math
    w = (LANE_W if i < len(XQ) else 1.8) / 2 / math.cos(math.atan2(lx - x, YB - YA))
    return c - w, c + w


def gap_mid(i, y):
    return (lane_edges(i, y)[1] + lane_edges(i + 1, y)[0]) / 2


def lane_path(i):
    """Polylinie der SF-Bahn von den Shunt-Vias bis zum Sicherungspin 1."""
    x = XQ[i - 1]
    lx = lane_x(i)
    fx, fy = fuse_xy(i)
    return [(x, 35.6), (x, YA), (lx, YB), (lx, fy - F_DY + 1.7)]


def make(stage="route"):
    bd = build()
    b = bd.b
    bd.rules(clearance=0.15, track=0.2, via_d=0.3, via_s=0.6)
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
    bd.keepout([(ISL_X + 0.5, SEP_Y), (SEP_X - 2.1, SEP_Y), (SEP_X - 2.1, 40.6), (SEP_X, 40.6), (SEP_X, H),
                (ISL_X + 0.5, H)], ALL, tracks=True, vias=True, name="KEEP_ISO", pour=True)
    bd.keepout([(0.0, SEP_Y), (SEP_X - 2.1, SEP_Y), (SEP_X - 2.1, 40.6), (SEP_X, 40.6), (SEP_X, ISL_Y - 0.6),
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
        poly = [(px - 1.7, pyu - 1.4), (px + 1.7, pyu - 1.4), (px + 1.7, py - 1.4), (x + 2.6, 19.8), (x + 2.6, 24.6),
                (x - 2.6, 24.6), (x - 2.6, 19.8), (px - 1.7, py - 1.4)]
        fixed.append((poly, (F, I2, I3), ch))
        for vx in (x - 0.7, x + 0.7):               # innerhalb der Drain-Fläche, frei von den Gate-Widerständen (Unterseite)
            for vy in (21.0, 22.2, 23.6):
                bd.via(vx, vy, ch, drill=0.4, size=0.8)
        # Freilaufdiode (Unterseite): Anode -> CH-Via, Kathode -> +24V-Ebene
        (ax, ay), = bd.pad_xy(f"DF{i}", "2")     # Anode an CH
        (kx, ky), = bd.pad_xy(f"DF{i}", "1")     # Kathode an +24 V
        # Anode (CH) liegt unten, direkt am Drain-Via; Kathode oben -> Via zur +24V-Ebene
        bd.track((ax, ay), (x - 0.7, 21.0), 1.0, B, ch)
        bd.via(kx + 1.5, ky, "+24V", drill=0.4, size=0.8)   # seitlich neben der Drain-Fläche zur +24V-Ebene
        bd.track((kx, ky), (kx + 1.5, ky), 1.0, B, "+24V")
        cell(bd, i, x)

        # ---- SH: Source -> Shunt
        fixed.append((rect(x - 2.7, 25.2, x + 1.3, 30.85), (F,), sh))

        # ---- SF: Shunt -> Vias -> Innenlagen -> Sicherung
        for vx in (x - 0.8, x, x + 0.8):
            for vy in (35.4, 36.2):
                bd.via(vx, vy, sf, drill=0.3, size=0.6)
        path = lane_path(i)
        # letzter Kanal läuft an der Befestigungsbohrung vorbei: dort schmal auf zwei Lagen
        for L, lw in (((I3, LANE_W),) if i < len(XQ) else ((I2, 1.8), (I3, 1.8))):
            for a, c in zip(path, path[1:]):
                bd.track(a, c, lw, L, sf)
        # unterhalb der Logik zusätzlich auf den Außenlagen
        for L in (F, B):
            bd.track((path[-2][0], YB + 1.5), path[-1], 1.8, L, sf)
        # Kanalnummer unter der Sicherung
        fx, fy = fuse_xy(i)
        bd.text(str(i), fx, fy + F_DY + 4.0, 1.2, pcbnew.F_SilkS, bold=True)

    trunks(bd)
    # Mittelwertfilter am Messwandler: ISF-Pads verbinden, Masse-Via am linken Ende; Pull-ups: gemeinsame +3V3-Leitung
    from place_power import filt_xy
    for i in range(1, len(XQ) + 1):
        fx, fy = filt_xy(i)
        (ax, ay), = bd.pad_xy(f"CF{i}", "1"); (rx2, ry2), = bd.pad_xy(f"RF{i}", "2"); (gx, gy), = bd.pad_xy(f"CF{i}", "2")
        bd.track((ax, ay), (rx2, ry2), 0.25, F, f"ISF{i}")
        bd.via(fx, fy, "GND", drill=0.2, size=0.45); bd.track((gx, gy), (fx, fy), 0.25, F, "GND")
    # TLC59711: jeder PWM-Anschluss -> Via in der Bahnlücke (Oberseite), von dort auf der Unterseite zum Pull-up
    from place_power import pw_via, TLC_TOP, TLC_BOT
    pin_of = {i: str(i + 2) for i in range(1, 7)}
    pin_of.update({i: str(i + 6) for i in range(7, 13)})
    for grp in (TLC_TOP, TLC_BOT):
        for i in grp:
            net = f"PW{i}"
            (px, py), = bd.pad_xy("U23", pin_of[i])
            vx, vy = pw_via(i)
            # Oberseite: Pin -> senkrecht bis auf Höhe des Vias -> waagrecht zum Via (verschachtelt, kreuzungsfrei)
            bd.track((px, py), (px, vy), 0.2, F, net); bd.track((px, vy), (vx, vy), 0.2, F, net)
            bd.via(vx, vy, net, drill=0.2, size=0.45)
            # Unterseite: Via -> waagrecht nach links -> senkrecht zum Pull-up (Kamm)
            (rx2, ry2), = bd.pad_xy(f"RPU{i}", "2")
            bd.track((vx, vy), (rx2, vy), 0.2, B, net); bd.track((rx2, vy), (rx2, ry2), 0.2, B, net)
        (ax, ay), = bd.pad_xy(f"RPU{grp[0]}", "1"); (cx2, cy2), = bd.pad_xy(f"RPU{grp[-1]}", "1")
        bd.track((ax, ay), (cx2, cy2), 0.25, B, "+3V3")
    # Masse Pin 2 direkt an die Kühlfläche, +3V3 Pin 19/20 verbinden und an C24, IREF an R23
    (g2x, g2y), = bd.pad_xy("U23", "2"); bd.track((g2x, g2y), (g2x, g2y + 1.6), 0.25, F, "GND")
    (ax, ay), = bd.pad_xy("U23", "19"); (cx2, cy2), = bd.pad_xy("U23", "20"); (kx, ky), = bd.pad_xy("C24", "1")
    bd.track((ax, ay + 0.5), (cx2, cy2 + 0.5), 0.25, F, "+3V3"); bd.track((cx2, cy2 + 0.3), (kx, ky), 0.25, F, "+3V3")
    (ix, iy), = bd.pad_xy("U23", "1"); (jx, jy), = bd.pad_xy("R23", "1")
    bd.track((ix, iy + 0.3), (jx, jy), 0.2, F, "IREF")

    # ---- Stützkondensatoren CM zwischen den senkrechten SF-Bahnen: je zwei Vias über/unter den Pads
    for k in range(6):
        for num, net in (("1", "+24V"), ("2", "GND")):
            (cx, cy), = bd.pad_xy(f"CM{k+1}", num)
            vy = cy - 1.1 if cy < CM_Y else cy + 1.1
            for dx in (-0.4, 0.4):
                bd.via(cx + dx, vy, net, drill=0.2, size=0.45)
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
        il = 9 if ref == "CB1" else 11                      # linke Nachbarbahn; Vias in die Mitte der Lücke legen
        for (qx, qy, net) in ((p1x, p1y, "+24V"), (p2x, p2y, "GND")):
            for dy in (-1.5, 1.5):
                vx = gap_mid(il, qy + dy)
                bd.via(vx, qy + dy, net, drill=0.4, size=0.8)
                bd.track((qx, qy), (vx, qy + dy), 0.8, F, net)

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
