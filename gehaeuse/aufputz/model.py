"""Konzeptmodelle LED-Dimmer 12-fach: Hutschiene 6 TE und Aufputz (AP)."""
import cadquery as cq

FONT = "Open Sans"
C = {
    "housing": (0.90, 0.90, 0.88),
    "front": (0.22, 0.23, 0.25),
    "wago": (0.74, 0.75, 0.77),
    "lever": (0.95, 0.55, 0.16),
    "knx_red": (0.80, 0.12, 0.12),
    "knx_dark": (0.18, 0.18, 0.20),
    "led": (0.25, 0.90, 0.45),
    "led_off": (0.55, 0.60, 0.58),
    "black": (0.08, 0.08, 0.09),
    "fuse": (0.86, 0.12, 0.12),
    "text": (0.97, 0.97, 0.97),
    "text_dark": (0.25, 0.25, 0.27),
    "pcb": (0.04, 0.33, 0.20),
    "chip": (0.10, 0.10, 0.11),
    "metal": (0.78, 0.80, 0.82),
    "gold": (0.85, 0.70, 0.30),
    "grommet": (0.30, 0.31, 0.33),
}

W, H = 105.0, 90.0          # 6 TE
FW = 45.0                   # Frontfenster
NCH = 12
PITCH = 7.4
X0 = -46.0                  # x Kanal 1
XPROG = 44.0


def box(sx, sy, sz, x=0, y=0, z=0):
    """Box mit Mittelpunkt x,y und Unterkante z."""
    return cq.Workplane("XY").box(sx, sy, sz, centered=(True, True, False)).translate((x, y, z))


def cyl(r, h, x, y, z):
    return cq.Workplane("XY").circle(r).extrude(h).translate((x, y, z))


def text(s, size, x, y, z, h=0.3, halign="center"):
    return cq.Workplane("XY").text(s, size, h, font=FONT, halign=halign, valign="center").translate((x, y, z))


def wago(n, xc, y_in, z0, outward):
    """WAGO 2604 (5 mm Raster). y_in = Innenkante, outward = +1 oben / -1 unten."""
    L = (n - 1) * 5 + 7.4
    d = 19.2
    yc = y_in + outward * d / 2
    parts = []
    body = box(L, d, 16.7, xc, yc, z0)
    for i in range(n):
        px = xc - (n - 1) * 2.5 + i * 5
        hole = box(3.6, 6, 3.6, px, y_in + outward * (d - 2), z0 + 5)
        body = body.cut(hole)
        lev = box(3.4, 11, 2.6, px, y_in + outward * (d - 6.5), z0 + 16.7)
        parts.append(("lever", lev))
    parts.insert(0, ("wago", body))
    return parts, L


def knx_terminal(xc, y_in, z0, outward):
    d = 12
    yc = y_in + outward * d / 2
    return [("knx_red", box(5, d, 11, xc - 2.6, yc, z0 + 24.6)),
            ("knx_dark", box(5, d, 11, xc + 2.6, yc, z0 + 24.6))]


def ch_x(i):
    return X0 + i * PITCH


# ---------------------------------------------------------------- Front-Inlay
def front_details(z, sw_pos=None, cut_from=None):
    """Bedienfeld: Beschriftung, LEDs, Schalter, Sicherungsschlitze, Nummern."""
    sw_pos = sw_pos or [0, 0, 1, 0, 0, -1, 0, 0, 0, 1, 0, 0]
    parts = []
    plate = box(W - 3, FW - 3, 0.8, 0, 0, z)
    for i in range(NCH):
        plate = plate.cut(box(4.4, 12.4, 3, ch_x(i), -8, z - 1))     # Sicherungsschlitz
    parts.append(("front", plate))
    zt = z + 0.8
    parts.append(("text", text("LED-DIMMER 12×  ·  24 V DC  ·  10 A / Kanal", 2.4, -46, 18.2, zt, halign="left")))
    parts.append(("text", text("EIN", 1.6, XPROG, 8.2, zt)))
    parts.append(("text", text("BUS", 1.6, XPROG, 5.0, zt)))
    parts.append(("text", text("AUS", 1.6, XPROG, 1.8, zt)))
    parts.append(("text", text("PROG", 1.6, XPROG, 18.2, zt)))
    for i in range(NCH):
        x = ch_x(i)
        on = sw_pos[i] == 1 or (sw_pos[i] == 0 and i % 3 != 2)
        parts.append(("led" if on else "led_off", cyl(1.1, 0.9, x, 12.8, zt)))
        parts.append(("black", box(3.4, 8.4, 0.5, x, 5.0, zt)))
        parts.append(("chip", box(2.2, 2.4, 2.6, x, 5.0 + sw_pos[i] * 2.6, zt + 0.5)))
        parts.append(("text", text(str(i + 1), 2.2, x, -18.4, zt)))
    parts.append(("black", cyl(2.4, 1.6, XPROG, 13.0, zt)))
    parts.append(("led_off", cyl(1.0, 0.9, XPROG, -6.0, zt)))
    parts.append(("text", text("KNX", 1.6, XPROG, -10.0, zt)))
    return parts


# ---------------------------------------------------------------- Leistungsplatine
def power_pcb(z):
    parts = []
    pcb = box(101, 86, 1.6, 0, 0, z)
    parts.append(("pcb", pcb))
    zt = z + 1.6
    # unten: 18-pol (6 x [+ , K, K])
    w, L = wago(18, 0, -25.8, zt, -1)
    parts += w
    # oben: Einspeisung 2x + / 2x -
    w, L2 = wago(4, -34, 25.8, zt, +1)
    parts += w
    parts += knx_terminal(40, 30, zt - 24.6 + 0, +1) if False else [
        ("knx_red", box(5, 10, 19, 37.4, 37, zt)), ("knx_dark", box(5, 10, 19, 42.6, 37, zt))]
    for i in range(NCH):
        x = ch_x(i)
        parts.append(("black", box(5.2, 13.5, 15, x, -8, zt)))                 # Sicherungshalter
        parts.append(("fuse", box(3.6, 10.9, 16.5, x, -8, zt + 15)))           # Mini-Flachsicherung
        parts.append(("chip", box(5.0, 6.0, 1.1, x, 9, zt)))                  # MOSFET
        parts.append(("metal", box(2.5, 5.0, 0.8, x, 16, zt)))                # Shunt
    parts.append(("chip", box(7, 7, 1, 0, 32, zt)))                           # RP2040
    parts.append(("pcb", box(18, 17, 1.6, 18, 33, zt + 2)))                   # NanoBCU
    parts.append(("chip", box(5, 5, 1, 18, 33, zt + 3.6)))
    parts.append(("chip", box(7, 4, 1.2, -12, 33, zt)))                       # ADC
    parts.append(("chip", box(10, 10, 4, -2, 22, zt)))                        # Wandler
    parts.append(("black", box(12.7, 5, 22, 30, 20, zt)))                     # Pinleiste
    return parts


def front_pcb(z, sw_pos=None):
    parts = []
    pcb = box(101, 43, 1.6, 0, 0, z)
    for i in range(NCH):
        pcb = pcb.cut(box(6, 15, 4, ch_x(i), -8, z - 1))
    parts.append(("pcb", pcb))
    zt = z + 1.6
    for i in range(NCH):
        x = ch_x(i)
        parts.append(("led", box(1.6, 1.0, 0.8, x, 12.8, zt)))
        parts.append(("metal", box(3.4, 8.4, 3.4, x, 5.0, zt)))
    parts.append(("metal", box(6, 6, 3.4, XPROG, 13.0, zt)))
    parts.append(("chip", box(6, 6, 1, 30, 18, zt)))                          # I/O-Expander
    parts.append(("black", box(12.7, 5, 2.5, 30, 20, z - 2.5)))
    return parts


# ---------------------------------------------------------------- Hutschienengehäuse
def din_base():
    b = box(W, H, 44)
    try:
        b = b.edges("|Z").fillet(1.5)
    except Exception:
        pass
    # Klemmentaschen
    b = b.cut(box(96, 21.5, 22, 0, -45 + 10.2, 23))
    b = b.cut(box(26, 21.5, 22, -34, 45 - 10.2, 23))
    b = b.cut(box(14, 14, 22, 40, 45 - 7, 23))
    b = b.cut(box(W - 4, H - 4, 30, 0, 0, 4))            # Hohlraum
    b = b.cut(box(W - 4, FW - 4, 41, 0, 0, 4))
    b = b.cut(box(W + 2, 35.5, 7.5, 0, 0, -0.01))        # Hutschienennut
    return [("housing", b)]


def din_cap():
    c = box(W, FW, 14.8, 0, 0, 44)
    try:
        c = c.edges("|X and >Z").fillet(2.0)
    except Exception:
        pass
    c = c.cut(box(W - 4, FW - 4, 10, 0, 0, 43.9))
    for i in range(NCH):
        c = c.cut(box(4.4, 12.4, 12, ch_x(i), -8, 50))
    # Lippe als Abdeckung über den Schultern
    lip = box(W, H, 0.01, 0, 0, 44)
    return [("housing", c)]


def din_rail(length=200):
    r = box(length, 35, 1, 0, 0, -1)
    r = r.union(box(length, 5, 7.5, 0, 15, -1)).union(box(length, 5, 7.5, 0, -15, -1))
    r = r.cut(box(length + 2, 25, 9, 0, 0, -0.5))
    r = r.union(box(length, 25, 1, 0, 0, 6.5))
    r = r.translate((0, 0, -6.5))
    return [("metal", r)]


def din_device(explode=0.0, sw_pos=None):
    parts = []
    parts += din_base()
    parts += [(c, s.translate((0, 0, explode * 1.0))) for c, s in power_pcb(22)]
    parts += [(c, s.translate((0, 0, explode * 1.9))) for c, s in front_pcb(47.5, sw_pos)]
    parts += [(c, s.translate((0, 0, explode * 2.8))) for c, s in din_cap()]
    parts += [(c, s.translate((0, 0, explode * 2.8))) for c, s in front_details(58.8, sw_pos)]
    return parts


# ---------------------------------------------------------------- Aufputzgehäuse
APW, APH, APD = 150.0, 130.0, 64.0
LID_Z = 42.0


def ap_base():
    b = box(APW, APH, LID_Z)
    try:
        b = b.edges("|Z").fillet(6)
    except Exception:
        pass
    b = b.cut(box(APW - 5, APH - 5, LID_Z, 0, 0, 2.5))
    # Laschen
    for sx in (-1, 1):
        tab = box(14, 24, 3, sx * (APW / 2 + 5), 0, 0)
        try:
            tab = tab.edges("|Z").fillet(3)
        except Exception:
            pass
        tab = tab.cut(cyl(2.6, 5, sx * (APW / 2 + 6), 0, -1))
        b = b.union(tab)
    # Kabeleinführungen oben/unten
    gr = []
    for sy in (-1, 1):
        for k in range(5):
            x = -48 + k * 24
            b = b.cut(cq.Workplane("XZ").circle(8).extrude(10).translate((x, sy * (APH / 2) + (5 if sy > 0 else 5), 20)))
            g = cq.Workplane("XZ").circle(8.6).circle(2.5).extrude(3).translate((x, sy * (APH / 2) + (1.5 if sy > 0 else 1.5), 20))
            gr.append(("grommet", g))
    # Domes
    for sx in (-1, 1):
        for sy in (-1, 1):
            b = b.union(cyl(4, LID_Z - 3, sx * (APW / 2 - 9), sy * (APH / 2 - 9), 0))
    return [("housing", b)] + gr


def ap_lid():
    l = box(APW, APH, APD - LID_Z, 0, 0, LID_Z)
    try:
        l = l.edges("|Z").fillet(6)
        l = l.faces(">Z").edges().fillet(3)
    except Exception:
        pass
    l = l.cut(box(APW - 5, APH - 5, APD - LID_Z - 2.5, 0, 0, LID_Z - 0.01))
    l = l.cut(box(W - 1, FW - 1, 10, 0, 0, APD - 4))        # Fenster für Bedienfeld
    for sx in (-1, 1):
        for sy in (-1, 1):
            l = l.cut(cyl(2.8, 30, sx * (APW / 2 - 9), sy * (APH / 2 - 9), 40))
    parts = [("housing", l)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(("metal", cyl(2.7, 0.6, sx * (APW / 2 - 9), sy * (APH / 2 - 9), APD - 0.7)))
    parts.append(("text_dark", text("LED-DIMMER 12×", 4.5, 0, 42, APD, h=0.4)))
    parts.append(("text_dark", text("24 V DC  ·  KNX", 3.0, 0, -42, APD, h=0.4)))
    return parts


def ap_device(open_lid=False, sw_pos=None):
    dz = 64 - 58.8 + 0.0   # Stack so verschieben, dass Bedienfeld bündig im Deckel sitzt
    dz = APD - 0.8 - 58.8 - 0.4
    parts = ap_base()
    stack = power_pcb(22) + front_pcb(47.5, sw_pos)
    face = front_details(58.8, sw_pos)
    parts += [(c, s.translate((0, 0, dz))) for c, s in stack]
    lid = ap_lid() + [(c, s.translate((0, 0, dz))) for c, s in face]
    if open_lid:
        # Deckel nach oben abgehoben und gekippt neben dem Unterteil
        lid = [(c, s.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, APH + 40, APD + LID_Z))) for c, s in lid]
        lid = lid[:len(ap_lid())]
    parts += lid
    return parts
