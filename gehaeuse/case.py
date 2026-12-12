"""Druckbare Gehäuse für den LED-Dimmer 12x (OpenKNX-Designrichtlinie 4. Fassung).

Koordinaten: x = Breite (Hutschienenrichtung), y = Höhe (oben = +y), z = Tiefe (von der Schiene weg).
Platinen-Koordinaten (px, py; Ansicht von vorne, py nach unten) -> Gehäuse: x = px - 50.5, y = 43 - py.
Basis 101 x 86 mm: Abgänge oben, unten KNX · Einspeisung + + - - · Sicherungen F1..F12 in einer Reihe.
Controllerfront 101 x 36 mm über Basis-y 28..64, Abstand 22 mm (X1 2 x 7 + 2 Abstandshülsen).
"""
import cadquery as cq
import math

FONT = "Liberation Sans"

# ---------------------------------------------------------------- gemeinsame Maße
PW, PH, PT = 101.0, 86.0, 1.6           # Basis
FWD, FHT = 101.0, 36.0                  # Controllerfront
FYOFF = 28.0                            # Front: Basis-y = Front-y + 28
MAG_D, MAG_H = 4.0, 3.0                 # Neodym-Scheibenmagnete 4 x 3 mm
STANDOFFS = [(2.0, 31.0), (99.3, 41.5)]   # Basis-Koordinaten (gleiche Löcher in der Front); dritter Halt ist X1
SVC_W, DEV_W = 13.5, 11.5
PITCH = (FWD - SVC_W - DEV_W) / 12
CHX = [SVC_W + PITCH * (i + 0.5) - 50.5 for i in range(12)]
CLR = 0.3                                # Spiel Druckteile
FUSE_X = [37.7 + 5.4 * k for k in range(12)]   # eine Reihe, Mini-Flachsicherungen in Einzelclips
FUSE_Y = 76.5


def pc(px, py):
    return px - 50.5, 43.0 - py


def box(sx, sy, sz, x=0, y=0, z=0):
    return cq.Workplane("XY").box(sx, sy, sz, centered=(True, True, False)).translate((x, y, z))


def cyl(r, h, x, y, z):
    return cq.Workplane("XY").circle(r).extrude(h).translate((x, y, z))


def ycyl(r, length, x, y0, z):
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(r, length, cq.Vector(x, y0, z), cq.Vector(0, 1, 0)))


def txt(s, size, x, y, z, h=0.6, halign="center", bold=False):
    return cq.Workplane("XY").text(s, size, h, font=FONT, kind="bold" if bold else "regular",
                                   halign=halign, valign="center").translate((x, y, z))


# Klemmen (Basis-Koordinaten der Polmitten)
J1_POLES = [17.3, 22.3, 27.3, 32.3]            # + + - -  (unten, rechts neben KNX)
J2_POLES = [6.6]                               # KNX-Busklemme (unten links)
J3_POLES = [4.6 + 5 * k for k in range(9)]     # Abgänge oben links
J4_POLES = [56.0 + 5 * k for k in range(9)]    # Abgänge oben rechts
WIRE_Z = 6.0


# ================================================================ Frontblende (Variante 1 "Lichtpunkt")
FP_W, FP_H, FP_T = 103.0, 44.0, 2.0
fx = lambda x: x - 50.5
fy = lambda y: 43.0 - (FYOFF + y)
LED_Y = fy(6.4)                    # RGB-Lichtpunkte
BTN_Y = fy(13.6)                   # Taster
NUM_Y = LED_Y + 4.2                # Kanalnummern
FIELD_Y = fy(22.6)                 # Beschriftungsfeld
TITLE_Y = fy(31.6)                 # Typzeile unten
DEV_X = fx(FWD - DEV_W / 2)        # Gerätespalte rechts (NETZ, HAND)
HLED_Y, HBTN_Y = fy(19.2), fy(25.8)
KNX_X = fx(6.4)                    # Servicefeld links
PLED_X, PLED_Y = fx(6.4), fy(4.8)  # PROG-LED (diskret rot)
PROG_X, PROG_Y = fx(5.0), fy(11.4) # PROG-Taster
USB_X, USB_Y = fx(10.6), fy(15.6)  # USB-C stehend (unter der Kappe)
SO_XY = [pc(x, y) for x, y in STANDOFFS]
DOT_R = 1.1                        # Lichtpunkt Ø 2,2 mm
STEM_R = 2.2                       # runde Tastenkappe Ø 4,4 mm (gemeinsame Gehäusevorgabe)
COLORS_C = dict(grund="schwarz", schrift="weiß", fenster="klar/transparent", feld="dunkelgrau")


def front_plate():
    """Frontblende in Einbaulage (Sichtseite oben, z = FP_T). Zum Drucken 180° um X drehen.
    Liefert (Grundkörper, Schrift, klare Lichtpunkte mit Lichtleiter, Beschriftungsfeld)."""
    t = FP_T
    base = box(FP_W, FP_H, t)
    try:
        base = base.edges("|Z").fillet(1.5)
    except Exception:
        pass
    win, txts = [], []
    zt = t - 0.6
    lab = lambda s_, sz, x, y, b=False, ha="center": txts.append(txt(s_, sz, x, y, zt, 0.6, bold=b, halign=ha))
    light = LIGHT_H

    def dot(x, y, r=DOT_R):
        nonlocal base
        base = base.cut(cyl(r + 0.05, t + 1, x, y, -0.5))
        win.append(cyl(r, t + light, x, y, -light))     # Lichtleiter bis kurz über die LED

    def stem_hole(x, y):
        nonlocal base
        base = base.cut(cyl(STEM_R + CLR, t + 1, x, y, -0.5))

    for i, x in enumerate(CHX, 1):
        lab(str(i), 2.4, x, NUM_Y, True)
        dot(x, LED_Y)
        stem_hole(x, BTN_Y)
    # Beschriftungsfeld (dunkelgrau, 0,5 mm vertieft, durchgehend unter den Kanälen)
    x0, x1 = CHX[0] - PITCH / 2 + 0.4, CHX[-1] + PITCH / 2 - 0.4
    base = base.cut(box(x1 - x0, 6.0, 0.5, (x0 + x1) / 2, FIELD_Y, t - 0.5))
    field = box(x1 - x0, 6.0, 0.5, (x0 + x1) / 2, FIELD_Y, t - 0.5)
    # Servicefeld links: KNX, PROG-LED (rot), PROG-Taster (USB-C, BOOT, RESET unter der Kappe)
    lab("KNX", 2.0, KNX_X, NUM_Y, True)
    dot(PLED_X, PLED_Y, 0.8)
    stem_hole(PROG_X, PROG_Y)
    lab("PROG", 1.3, PROG_X, PROG_Y - 3.4)
    # Gerätespalte rechts: NETZ, HAND
    lab("NETZ", 1.6, DEV_X, NUM_Y, True)
    dot(DEV_X, LED_Y)
    lab("HAND", 1.6, DEV_X, HLED_Y + 3.0, True)
    dot(DEV_X, HLED_Y)
    stem_hole(DEV_X, HBTN_Y)
    # Typzeile + OpenKNX
    lab("LED-Dimmer 12×  ·  24 V  ·  10 A/Kanal", 2.0, -6.0, TITLE_Y)
    lab("OpenKNX", 2.0, DEV_X - 1.0, TITLE_Y, True)
    tx = txts[0]
    for o in txts[1:]:
        tx = tx.union(o)
    base = base.cut(tx)
    wn = win[0]
    for o in win[1:]:
        wn = wn.union(o)
    return base, tx, wn, field


def btn_stem():
    """Tasterstößel (13 x Kanal/HAND + 1 x PROG): Kopf in der Blende, Kragen darunter, drückt auf den Taster."""
    L = STEM_L
    return cyl(STEM_R, L, 0, 0, 0).union(cyl(STEM_R + 0.8, 0.8, 0, 0, L - FP_T - 0.8))


def prog_pin():
    return btn_stem()


# ================================================================ Hutschienengehäuse 6 TE
DW, DH = 105.0, 90.0
SH_Z = 44.0           # Schulterhöhe
FR_Z = 58.8           # Frontfläche
FW = 45.0             # Frontbreite (y)
WALL = 1.8
PCB_Z = 22.0          # Unterseite Basis
FPCB_Z = PCB_Z + PT + 22.0   # Unterseite Controllerfront (Stapelabstand 22 mm)
BAY_Z = 27.0          # Oberkante Gehäusewand im Klemmenbereich (Platine 23.6, Leitereinführung ca. 29.6)
TERM_H = 16.7         # WAGO 2604, Höhe über der Platine
KZ = PCB_Z + PT + TERM_H + 0.1   # Oberkante Klemmenblende = Oberkante Klemmen
BT = 1.6              # Blendenstärke
KL = 0.3              # Luft ringsum um Klemmen/Stecker/Sicherungen


# Lichtleiter- und Stößellänge aus der Bauhöhe (LED 0,9 mm, Taster 1,5 mm über der Front)
LIGHT_H = (58.8 - 2.0) - (PCB_Z + PT + 22.0 + PT + 0.9) - 0.4
STEM_L = (58.8 + 0.6) - (PCB_Z + PT + 22.0 + PT + 1.5)
MAGNETS = [(-1, 4.0), (1, 6.0), (1, -10.0)]   # (Seite, y): frei von X1, Elkos und Abstandshülsen
MAG_ZB = 37.4          # Oberkante Magnetblock Unterteil / Unterkante Magnetbock Kappe = +0.1
MAG_W = MAG_D + 1.4    # Blockbreite (x), passt links neben die Sicherung F1


def mag_block(sx, y, z0, z1, up):
    """Magnetblock an der Seitenwand. up=True: Tasche oben (Unterteil), sonst unten (Kappe)."""
    xw = sx * (DW / 2 - WALL)                 # Wand-Innenseite
    xi = xw - sx * MAG_W
    h = z1 - z0
    pts = [(xw, z0), (xw, z1), (xi, z1), (xi, z0 + MAG_W)] if up else [(xw, z0), (xw, z1), (xi, z1 - MAG_W), (xi, z0)]
    blk = cq.Workplane("XZ").polyline(pts).close().extrude(-MAG_D - 1.4).translate((0, y - (MAG_D + 1.4) / 2, 0))
    xc = (xw + xi) / 2
    pz = z1 - MAG_H - 0.1 if up else z0 - 0.01
    return blk.cut(cyl(MAG_D / 2 + 0.1, MAG_H + 0.11, xc, y, pz))


def din_base():
    b = box(DW, DH, SH_Z)
    try:
        b = b.edges("|Z").fillet(1.0)
    except Exception:
        pass
    # innen hohl (Boden 2.4 mm)
    b = b.cut(box(DW - 2 * WALL, DH - 2 * WALL, SH_Z, 0, 0, 2.4))
    # Öffnung zur Frontkappe
    b = b.cut(box(DW - 2 * WALL, FW - 2 * WALL + 0.01, 5, 0, 0, SH_Z - 3))
    # Hutschiene: Nut 35.2 mm, 7.5 mm tief + Haken oben fest, Schieber unten
    b = b.cut(box(DW + 2, 35.4, 1.2, 0, 0, -0.01))
    hook = box(DW - 8, 3.0, 2.6, 0, 17.7 + 1.0, -2.59).cut(box(DW, 2.2, 1.2, 0, 17.7 + 0.6, -2.6))
    b = b.union(box(DW - 8, 3.4, 2.6, 0, 17.7 + 1.7, -2.6)).union(hook)
    # Führung für Rastschieber (unten)
    b = b.union(box(DW - 30, 2.0, 3.0, 0, -45 + 1.0, -3.0))
    # Auflageleisten für die Leistungsplatine (links/rechts)
    for sx in (-1, 1):
        b = b.union(box(2.2, DH - 2 * WALL, PCB_Z - 2.4, sx * (DW / 2 - WALL - 1.1), 0, 2.4))
        # Haltenasen oben (Platine wird von der Kappe niedergehalten)
    # Fenster für Klemmenhebel in den Schultern (oben/unten), Leitereinführungen in den Stirnseiten
    def lever_win(px0, px1, top):
        x0, _ = pc(px0, 0)
        x1, _ = pc(px1, 0)
        cx, w = (x0 + x1) / 2, abs(x1 - x0) + 4.6
        y = (DH / 2 - 11.0) if top else -(DH / 2 - 11.0)
        return box(w, 16.0, 6, cx, y, SH_Z - 4)
    def wire_win(px0, px1, top):
        x0, _ = pc(px0, 0)
        x1, _ = pc(px1, 0)
        cx, w = (x0 + x1) / 2, abs(x1 - x0) + 4.4
        y = DH / 2 if top else -DH / 2
        return box(w, 6, 11.0, cx, y, PCB_Z + PT + 1.0)
    for (a, c, top) in ((17.3, 32.3, False), (6.6, 6.6, False), (4.6, 44.6, True), (56.0, 96.0, True)):
        b = b.cut(lever_win(a, c, top)).cut(wire_win(a, c, top))
    # NanoBCU / Flachbandstecker: Freiraum ist innen vorhanden; Lüftungsschlitze seitlich
    for k in range(6):
        for sx in (-1, 1):
            b = b.cut(box(4, 1.6, 10, sx * DW / 2, -15 + k * 6, 6).rotate((sx * DW / 2, -15 + k * 6, 6), (sx * DW / 2, -15 + k * 6, 7), 90))
    # Klemmenschächte oben/unten: innen offen ab BAY_Z, Außenwand bis unter die Klemmenblende,
    # Seitenwände bis zur Blendenoberkante. Die Blende (eigenes Druckteil) liegt auf der Außenwand
    # und auf Leisten an den Seitenwänden und wird innen vom Kragen der Frontkappe gehalten.
    for sy in (-1, 1):
        d = DH / 2 - FW / 2 - CLR
        b = b.cut(box(DW - 2 * WALL, d - WALL, SH_Z, 0, sy * (FW / 2 + CLR + (d - WALL) / 2), BAY_Z))
        b = b.cut(box(DW + 2, WALL + 2, SH_Z, 0, sy * DH / 2, KZ - BT))
        b = b.cut(box(DW + 2, d + 1, SH_Z, 0, sy * (FW / 2 + CLR + d / 2 + 0.5), KZ))
        for sx in (-1, 1):
            b = b.union(box(0.9, d - WALL - 1.0, 2.0, sx * (DW / 2 - WALL - 0.45), sy * (FW / 2 + CLR + (d - WALL) / 2), KZ - BT - 2.0))
    # Magnetblöcke für die Frontkappe (Magnet von oben eingepresst, 45°-Stütze zum Drucken)
    for sx, y in MAGNETS:
        b = b.union(mag_block(sx, y, MAG_ZB - 7.0, MAG_ZB, up=True))
    return b


# Fenster in der Klemmenblende (Gehäusekoordinaten: x0, x1, y0, y1)
def _poles_win(poles, y0, y1, w=7.4):
    xs = [pc(q, 0)[0] for q in poles]
    return (min(xs) - w / 2 - KL, max(xs) + w / 2 + KL, y0, y1)


def blende_fenster(sy):
    if sy > 0:   # oben: Abgänge J3/J4 (Körper 19,2 mm tief ab Außenkante)
        return [_poles_win(J3_POLES, 43 - 19.2 - KL, 45.1), _poles_win(J4_POLES, 43 - 19.2 - KL, 45.1)]
    kx, ky = pc(6.6, 78.5)
    fx0, _ = pc(FUSE_X[0], 0); fx1, _ = pc(FUSE_X[-1], 0); _, fy0 = pc(0, FUSE_Y)
    return [_poles_win(J1_POLES, -45.1, -43 + 16.3 + KL),                     # Einspeisung + + - -
            (kx - 5.0 - KL, kx + 5.0 + KL, ky - 5.0 - KL, ky + 5.0 + KL),       # KNX-Stecker
            (fx0 - 1.9 - KL, fx1 + 1.9 + KL, fy0 - 5.45 - KL, fy0 + 5.45 + KL)]  # Sicherungen F1-F12


def din_blende(sy):
    """Klemmenblende oben (sy=+1) / unten (sy=-1), Einbaulage. Liefert (Grundkörper, Schrift)."""
    yi = FW / 2 - WALL - CLR - 0.5                # innen unter den Kragen der Frontkappe
    y0, y1 = (yi, DH / 2) if sy > 0 else (-DH / 2, -yi)
    p = box(DW - 2 * WALL - 2 * CLR, y1 - y0, BT, 0, (y0 + y1) / 2, KZ - BT)
    for (a, c, e, f) in blende_fenster(sy):
        p = p.cut(box(c - a, f - e, BT + 2, (a + c) / 2, (e + f) / 2, KZ - BT - 1))
    if sy < 0:   # Griffmulde am KNX-Stecker (Richtung Front)
        kx, ky = pc(6.6, 78.5)
        p = p.cut(cyl(2.6, BT + 2, kx, ky + 5.0 + KL, KZ - BT - 1))
        x1x, x1y = pc(4.0, 54.6)                     # Freischnitt für die X1-Buchse der Front
        p = p.cut(box(6.4, 4.0, BT + 2, x1x, -yi - 1.0, KZ - BT - 1))
    t = []
    zt = KZ - 0.6
    if sy > 0:
        labs = ["+", "1", "2", "+", "3", "4", "+", "5", "6", "+", "7", "8", "+", "9", "10", "+", "11", "12"]
        for q, s_ in zip(J3_POLES + J4_POLES, labs):
            t.append(txt(s_, 1.8, pc(q, 0)[0], 43 - 19.2 - KL - 1.6, zt, 0.6, bold=True))
    else:
        for q, s_ in zip(J1_POLES, ["+", "+", "−", "−"]):
            t.append(txt(s_, 2.2, pc(q, 0)[0], -43 + 16.3 + KL + 1.7, zt, 0.6, bold=True))
        t.append(txt("24 V", 1.6, pc(sum(J1_POLES) / 4, 0)[0], -43 + 16.3 + KL + 4.2, zt, 0.6))
        kx, ky = pc(6.6, 78.5)
        t.append(txt("KNX", 1.8, kx, ky + 5.0 + KL + 4.0, zt, 0.6, bold=True))
        _, fy0 = pc(0, FUSE_Y)
        for k in range(12):
            t.append(txt(str(k + 1), 1.4, pc(FUSE_X[k], 0)[0], fy0 + 5.45 + KL + 1.4, zt, 0.6, bold=True))
    tx = t[0]
    for o in t[1:]:
        tx = tx.union(o)
    return p.cut(tx), tx


def din_slider():
    """Rastschieber für die Hutschiene (federnde Zunge), wird von unten eingeschoben."""
    s = box(30, 14, 2.6, 0, 0, 0)
    s = s.cut(box(26, 7, 3, 0, -2.0, -0.2))              # Federschlitz
    s = s.union(box(30, 2.2, 3.8, 0, 6.0, 0))            # Haken greift hinter die Schiene
    s = s.union(box(8, 3.0, 5.0, 0, -6.5, 0))            # Griff für Schraubendreher
    s = s.cut(box(4, 1.2, 6, 0, -6.5, 0))
    return s


def din_cap():
    """Frontkappe: Frontfenster 45 mm, hält Frontplatine und Frontblende."""
    zin = SH_Z - 3.0
    c = box(DW - 2 * WALL - 2 * CLR, FW - 2 * WALL - 2 * CLR, 3.0, 0, 0, zin)        # Einsteckkragen
    c = c.union(box(DW, FW, FR_Z - SH_Z, 0, 0, SH_Z))
    try:
        c = c.edges("|X and >Z").fillet(2.0)
    except Exception:
        pass
    c = c.cut(box(DW - 2 * WALL - 2 * CLR - 2 * 1.6, FW - 2 * WALL - 2 * CLR - 2 * 1.6, 30, 0, 0, zin - 1))
    # Aussparung für Frontblende (oben, 2 mm tief)
    c = c.cut(box(FP_W + 2 * CLR, FP_H + 2 * CLR, 3, 0, 0, FR_Z - FP_T))
    # Fenster unter der Blende (alles offen bis auf Rand 1.2 mm) – Blende liegt auf dem Rand
    c = c.cut(box(FP_W - 2.4, FP_H - 2.4, 10, 0, 0, FR_Z - 12))
    # Innenraum oben so breit, dass die Frontplatine (101 mm) frei hineinpasst
    c = c.cut(box(FWD + 0.8, FW - 2 * 1.6, FR_Z - FP_T - (FPCB_Z - 2.0), 0, 0, FPCB_Z - 2.0))
    # Freischnitte im Kragen für die Abstandshülsen
    for x, y in SO_XY:
        c = c.cut(cyl(3.0, 20, x, y, zin - 1))
    # Magnetböcke (Magnet von unten eingepresst), Gegenstück im Unterteil
    for sx, y in MAGNETS:
        blk = mag_block(sx, y, MAG_ZB + 0.1, SH_Z + 0.5, up=False)
        c = c.union(blk.translate((-sx * CLR, 0, 0)))
    return c


def standoff():
    """Abstandshülse 22 mm (Controllerfront auf Basis), für Schraube M2.5 x 25 + Mutter."""
    return cyl(2.5, FPCB_Z - (PCB_Z + PT), 0, 0, 0).cut(cyl(1.4, 40, 0, 0, -1))


# ================================================================ Aufputzgehäuse
AW, AH = 121.0, 134.0          # außen
AWALL = 2.4
A_PCB_Z = 12.0                 # Unterseite Basis
A_FPCB_Z = A_PCB_Z + (FPCB_Z - PCB_Z)
A_TOP = A_FPCB_Z + PT + (FR_Z - FP_T - (FPCB_Z + PT)) + FP_T   # Deckel-Außenfläche
A_SPLIT = A_TOP - 8.0          # Trennebene Unterteil/Deckel
GROMMET_R = 8.0


def ap_base():
    b = box(AW, AH, A_SPLIT)
    try:
        b = b.edges("|Z").fillet(6.0)
    except Exception:
        pass
    b = b.cut(box(AW - 2 * AWALL, AH - 2 * AWALL, A_SPLIT, 0, 0, 2.4))
    # Platinenauflage (links/rechts) + Niederhalter kommt vom Deckel
    for sx in (-1, 1):
        b = b.union(box(3.0, PH, A_PCB_Z - 2.4, sx * (PW / 2 - 0.3), 0, 2.4))
        b = b.union(box(2.0, PH, A_PCB_Z + PT + 2.0 - 2.4, sx * (PW / 2 + 1.0 + CLR), 0, 2.4))   # seitliche Führung
    # Anschlag oben/unten (y) an den Platinenkanten
    for sy in (-1, 1):
        for x in (-40, 0, 40):
            b = b.union(box(6, 2.0, A_PCB_Z - 2.4, x, sy * (PH / 2 + 1.0 + CLR), 2.4))
    # Schraubdome für den Deckel
    dpos = [(sx * (AW / 2 - 7), sy * (AH / 2 - 7)) for sx in (-1, 1) for sy in (-1, 1)]
    for x, y in dpos:
        b = b.union(cyl(4.2, A_SPLIT - 2.4, x, y, 2.4)).cut(cyl(1.35, A_SPLIT, x, y, 4.0))
    # Befestigungslöcher im Boden (Langlöcher)
    for x, y in ((-30, 50), (30, 50), (-30, -50), (30, -50)):
        b = b.cut(box(6.5, 4.4, 5, x, y, -1).edges("|Z").fillet(2.1))
        b = b.cut(cyl(4.5, 1.2, x, y, 1.4))
    # Kabeleinführungen oben/unten (Tüllen 16 mm)
    for sy in (-1, 1):
        for k in range(5):
            x = -44 + k * 22
            b = b.cut(ycyl(GROMMET_R, AWALL + 4, x, sy * AH / 2 - (AWALL + 2), A_PCB_Z + 7))
    return b


def ap_grommet():
    """Membrantülle aus TPU (16 mm Loch)."""
    g = cyl(GROMMET_R + 1.6, 1.2, 0, 0, 0)
    g = g.union(cyl(GROMMET_R - 0.15, AWALL, 0, 0, 1.2))
    g = g.union(cyl(GROMMET_R + 0.9, 1.0, 0, 0, 1.2 + AWALL))
    g = g.cut(cyl(GROMMET_R - 1.4, 10, 0, 0, 0.6))        # dünne Membran 0.6 mm zum Durchstechen
    return g


def ap_lid():
    h = A_TOP - A_SPLIT
    l = box(AW, AH, h, 0, 0, A_SPLIT)
    try:
        l = l.edges("|Z").fillet(6.0)
        l = l.faces(">Z").edges().fillet(2.0)
    except Exception:
        pass
    l = l.cut(box(AW - 2 * AWALL, AH - 2 * AWALL, h - 2.4, 0, 0, A_SPLIT - 0.01))
    # Fenster für Frontblende
    l = l.cut(box(FP_W + 2 * CLR, FP_H + 2 * CLR, 5, 0, 0, A_TOP - FP_T))
    l = l.cut(box(FP_W - 2.4, FP_H - 2.4, 10, 0, 0, A_TOP - 8))
    # Frontplatine sitzt auf Abstandshülsen; Niederhalter Leistungsplatine (4 Stege, neben den Hülsen)
    for sx in (-1, 1):
        for y in (20.0, -27.0):
            l = l.union(box(2.0, 6, A_TOP - 2.4 - (A_PCB_Z + PT), sx * (PW / 2 - 0.6), y, A_PCB_Z + PT))
    # Schraubenlöcher (M3 / 3x16 Blechschraube)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (AW / 2 - 7), sy * (AH / 2 - 7)
            l = l.union(cyl(4.2, h - 2.0, x, y, A_SPLIT))
            l = l.cut(cyl(1.7, h + 2, x, y, A_SPLIT - 1)).cut(cyl(3.0, 2.0, x, y, A_TOP - 2.0))
    # Beschriftung Klemmen (vertieft)
    for s, x, y in (("KNX", -43.9, -56.0), ("24V  +  +  -  -", 39.2, -56.0)):
        l = l.cut(txt(s, 3.0, x, y, A_TOP - 0.6, 1.0))
    return l
