"""Druckbare Gehäuse für den LED-Dimmer 12x.

Koordinaten: x = Breite (Hutschienenrichtung), y = Höhe (oben = +y), z = Tiefe (von der Wand/Schiene weg).
Leistungsplatine (101 x 86) mittig, Frontplatine (101 x 30) auf 4 Abstandshülsen (Platinen-y 23..53).
Sicherungsreihe (Platinen-y 49.5..65.5) liegt nach Abnehmen der Magnet-Frontkappe frei.
Platinen-Koordinaten (px, py; py nach unten) -> Gehäuse: x = px - 50.5, y = 43 - py.
"""
import cadquery as cq
import math

FONT = "Open Sans"

# ---------------------------------------------------------------- gemeinsame Maße
PW, PH, PT = 101.0, 86.0, 1.6           # Leistungsplatine
FWD, FHT = 101.0, 30.0                  # Frontplatine
FYOFF = 23.0                            # Frontplatine Versatz auf Leistungsplatine
MAG_D, MAG_H = 4.0, 3.0                 # Neodym-Scheibenmagnete 4 x 3 mm
STANDOFFS = [(2.8, 10.0), (2.6, 27.0), (98.2, 12.0), (98.2, 27.0)]   # Frontplatinen-Koordinaten
X0, PITCH = 9.0, 7.4                    # Kanalraster (Platine)
CHX = [X0 + PITCH * i - 50.5 for i in range(12)]
CLR = 0.3                                # Spiel Druckteile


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


# Klemmen (Platinenkoordinaten der Polmitten)
J1_POLES = [94.7, 89.7, 84.7, 79.7]           # +, +, -, - (oben rechts)
J2_POLES = [9.7, 4.7]                          # KNX +, - (oben links, wie Schaltaktor)
J3_POLES = [6 + 5 * k for k in range(9)]       # unten links
J4_POLES = [55 + 5 * k for k in range(9)]      # unten rechts
WIRE_Z = 6.0                                   # Leitereinführung über Platinenoberkante (ca.)


# ================================================================ Frontblende (für beide Gehäuse)
FP_W, FP_H, FP_T = 103.0, 44.0, 2.0
# Lagen aus der Frontplatine (Frontplatinen-x/y -> Gehäuse: x - 50.5, 43 - (FYOFF + y))
fx = lambda x: x - 50.5
fy = lambda y: 43.0 - (FYOFF + y)
LED_Y = fy(5.0)                    # Duo-LEDs (oben)
SW_Y = fy(12.6)                    # Schiebeschalter (darunter)
KNX_X = fx(4.3)                    # KNX-Spalte links
KLED_X, KLED_Y = fx(4.4), fy(4.4)  # Prog-LED
PROG_X, PROG_Y = fx(3.6), fy(15.0) # Prog-Taste
USB_X, USB_Y = fx(4.2), fy(25.0)   # USB-C stehend
DEV_X = fx(96.8)                   # Gerätespalte rechts (24V, HAND)
FIELD_Y = -4.6                     # Beschriftungsfeld
PLED_X, PLED_Y = KLED_X, KLED_Y
SO_XY = [(fx(x), fy(y)) for x, y in STANDOFFS]
COLORS_C = dict(grund="schwarz", schrift="weiß", fenster="klar/transparent", feld="grau")


def front_plate():
    """Frontblende (Designlinie Dimmer/Schaltaktor) in Einbaulage (Sichtseite oben, z = FP_T).
    Zum Drucken 180° um X drehen. Liefert (Grundkörper, Schrift, klare Fenster, Beschriftungsfeld)."""
    t = FP_T
    base = box(FP_W, FP_H, t)
    try:
        base = base.edges("|Z").fillet(1.5)
    except Exception:
        pass
    win, txts = [], []
    zt = t - 0.6
    lab = lambda s_, sz, x, y, b=False: txts.append(txt(s_, sz, x, y, zt, 0.6, bold=b))
    for i, x in enumerate(CHX, 1):
        lab(str(i), 2.2, x, 19.2, True)
        base = base.cut(box(3.4, 2.0, t + 1, x, LED_Y, -0.5))
        win.append(box(3.3, 1.9, t, x, LED_Y, 0))
        base = base.cut(box(2.4, 9.2, t + 1, x, SW_Y, -0.5))
    # Beschriftungsfeld (0,5 mm vertieft, eigenes Filament)
    x0, x1 = CHX[0] - 2.6, CHX[-1] + 3.0
    base = base.cut(box(x1 - x0, 6.0, 0.5, (x0 + x1) / 2, FIELD_Y, t - 0.5))
    field = box(x1 - x0, 6.0, 0.5, (x0 + x1) / 2, FIELD_Y, t - 0.5)
    # KNX-Spalte: Prog-LED, Prog-Taste, USB-C
    lab("KNX", 1.6, KNX_X, 19.2, True)
    base = base.cut(box(2.2, 2.0, t + 1, KLED_X, KLED_Y, -0.5))
    win.append(box(2.1, 1.9, t, KLED_X, KLED_Y, 0))
    base = base.cut(cyl(2.0, t + 1, PROG_X, PROG_Y, -0.5))
    lab("PROG", 1.1, PROG_X, PROG_Y - 3.6)
    usb = cq.Workplane("XY").rect(3.6, 9.4).extrude(t + 1).edges("|Z").fillet(1.3).translate((USB_X, USB_Y, -0.5))
    base = base.cut(usb)
    lab("USB", 1.1, USB_X, USB_Y - 6.6)
    # Gerätespalte: 24V, HAND
    lab("24V", 1.4, DEV_X, 19.2, True)
    base = base.cut(box(2.2, 2.0, t + 1, DEV_X, LED_Y, -0.5))
    win.append(box(2.1, 1.9, t, DEV_X, LED_Y, 0))
    base = base.cut(box(3.4, 2.0, t + 1, DEV_X, SW_Y, -0.5))
    win.append(box(3.3, 1.9, t, DEV_X, SW_Y, 0))
    lab("HAND", 1.1, DEV_X, SW_Y - 3.0)
    lab("LED-DIMMER 12x  ·  24 V DC  ·  10 A/Kanal", 2.0, 0, -12.6, True)
    lab("grün = an   rot blinkt = Sicherung   rot = Überstrom   orange = Hand   ·   "
        "Schalter: oben EIN · Mitte BUS · unten AUS", 1.25, 0, -17.2)
    tx = txts[0]
    for o in txts[1:]:
        tx = tx.union(o)
    base = base.cut(tx)
    wn = win[0]
    for o in win[1:]:
        wn = wn.union(o)
    return base, tx, wn, field


def prog_pin():
    """Betätigungsstift für den Prog-Taster."""
    return cyl(1.7, 2.0, 0, 0, 0).union(cyl(2.6, 0.8, 0, 0, 0))


# ================================================================ Hutschienengehäuse 6 TE
DW, DH = 105.0, 90.0
SH_Z = 44.0           # Schulterhöhe
FR_Z = 58.8           # Frontfläche
FW = 45.0             # Frontbreite (y)
WALL = 1.8
PCB_Z = 22.0          # Unterseite Leistungsplatine
FPCB_Z = 51.6         # Unterseite Frontplatine
BAY_Z = 27.0          # Oberkante Gehäusewand im Klemmenbereich (Platine 23.6, Leitereinführung ca. 29.6)


MAG_Y = 16.0           # y-Lage der Magnetpaare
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
    for (a, c, top) in ((6.5, 21.5, True), (92.5, 97.5, True), (6, 46, False), (55, 95, False)):
        b = b.cut(lever_win(a, c, top)).cut(wire_win(a, c, top))
    # NanoBCU / Flachbandstecker: Freiraum ist innen vorhanden; Lüftungsschlitze seitlich
    for k in range(6):
        for sx in (-1, 1):
            b = b.cut(box(4, 1.6, 10, sx * DW / 2, -15 + k * 6, 6).rotate((sx * DW / 2, -15 + k * 6, 6), (sx * DW / 2, -15 + k * 6, 7), 90))
    # Klemmenschächte oben/unten offen bis knapp über die Platine: Hebel frei schwenkbar (bis 90°),
    # Leiter von außen einführbar. Seitenwände bleiben stehen.
    for sy in (-1, 1):
        d = DH / 2 - FW / 2 - CLR
        b = b.cut(box(DW - 2 * WALL, d + 1, SH_Z, 0, sy * (FW / 2 + CLR + d / 2 + 0.5), BAY_Z))
    # Magnetblöcke für die Frontkappe (Magnet von oben eingepresst, 45°-Stütze zum Drucken)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b = b.union(mag_block(sx, sy * MAG_Y, MAG_ZB - 7.0, MAG_ZB, up=True))
    return b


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
    for sx in (-1, 1):
        for sy in (-1, 1):
            blk = mag_block(sx, sy * MAG_Y, MAG_ZB + 0.1, SH_Z + 0.5, up=False)
            c = c.union(blk.translate((-sx * CLR, 0, 0)))
    return c


def standoff():
    """Abstandshülse 28 mm (Frontplatine auf Leistungsplatine), für Schraube M2.5 x 35 + Mutter."""
    return cyl(2.5, FPCB_Z - (PCB_Z + PT), 0, 0, 0).cut(cyl(1.4, 40, 0, 0, -1))


# ================================================================ Aufputzgehäuse
AW, AH = 121.0, 134.0          # außen
AWALL = 2.4
A_PCB_Z = 20.0                 # Unterseite Leistungsplatine (Platz für 16,8-mm-Elko unten)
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
    for s, x, y in (("KNX  -  +", -43.3, 56.0), ("-  -  +  +  24V", 36.7, 56.0)):
        l = l.cut(txt(s, 3.0, x, y, A_TOP - 0.6, 1.0))
    return l
