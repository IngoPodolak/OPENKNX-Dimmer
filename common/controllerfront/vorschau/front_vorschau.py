"""10 Vorschaubilder Frontoptik der OpenKNX-Controllerfront (adressierbare RGB-LEDs).
Ansicht von vorne, eingebaut. Maße in mm, Maßstab S px/mm."""
import math, sys, os
import cairocffi as cairo

OUT = sys.argv[1] if len(sys.argv) > 1 else "vorschau"
os.makedirs(OUT, exist_ok=True)
S = 9.0
FONT = "Liberation Sans"

BG = (0.11, 0.115, 0.125)
BODY = (0.05, 0.05, 0.055)
SHOULDER = (0.08, 0.08, 0.085)
FIELD = (0.22, 0.225, 0.235)
WHITE = (0.95, 0.95, 0.95)
GREY = (0.55, 0.56, 0.58)
OFFWIN = (0.16, 0.18, 0.18)
KEY = (0.17, 0.17, 0.18)
WAGO_O = (0.93, 0.47, 0.12)

COL = {"on": (0.18, 0.90, 0.35), "dim": (0.10, 0.45, 0.18), "fault": (1.0, 0.16, 0.12),
       "hand": (1.0, 0.68, 0.08), "blink": (1.0, 0.16, 0.12), "off": None, "info": (0.20, 0.55, 1.0)}
STATES = ["on", "on", "off", "fault", "hand", "on", "off", "dim", "on", "off", "blink", "on"]
STATES2 = ["off", "off", "off", "fault", "off", "info", "off", "off", "off", "off", "blink", "off"]


def rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def text(c, s, x, y, size, col=WHITE, bold=False, anchor="c"):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    xb, yb, w, h, _, _ = c.text_extents(s)
    dx = {"c": -w / 2 - xb, "l": -xb, "r": -w - xb}[anchor]
    c.set_source_rgb(*col)
    c.move_to(x + dx, y + h / 2)
    c.show_text(s)


def glow(c, x, y, col, r):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *col, 0.55)
    g.add_color_stop_rgba(1, *col, 0.0)
    c.set_source(g)
    c.arc(x, y, r, 0, 2 * math.pi)
    c.fill()


def led(c, x, y, state, shape="dot", size=2.2):
    col = COL.get(state)
    if col:
        glow(c, x, y, col, size * 1.7)
    fill = col if col else OFFWIN
    c.set_source_rgb(*fill)
    if shape == "dot":
        c.arc(x, y, size / 2, 0, 2 * math.pi)
    elif shape == "bar":
        rrect(c, x - 0.75, y - size, 1.5, size * 2, 0.7)
    elif shape == "wide":
        rrect(c, x - size, y - 0.7, size * 2, 1.4, 0.7)
    c.fill()
    if col:  # heller Kern
        c.set_source_rgba(1, 1, 1, 0.45)
        c.arc(x, y, size / 5, 0, 2 * math.pi)
        c.fill()


def key(c, x, y, sz=4.2, lit=None, ring=None):
    if ring:
        glow(c, x, y, ring, sz * 1.3)
        c.set_source_rgb(*ring)
        c.arc(x, y, sz / 2 + 0.9, 0, 2 * math.pi)
        c.fill()
        c.set_source_rgb(*BODY)
        c.arc(x, y, sz / 2 + 0.35, 0, 2 * math.pi)
        c.fill()
    if lit:
        glow(c, x, y, lit, sz * 1.1)
        c.set_source_rgb(*[0.35 + 0.65 * v for v in lit])
    else:
        c.set_source_rgb(*KEY)
    rrect(c, x - sz / 2, y - sz / 2, sz, sz, 0.8 if not ring else sz / 2)
    c.fill()
    c.set_source_rgba(1, 1, 1, 0.08)
    rrect(c, x - sz / 2, y - sz / 2, sz, sz * 0.45, 0.8 if not ring else sz / 2)
    c.fill()


def slider(c, x, y, pos):
    c.set_source_rgb(0.02, 0.02, 0.02)
    rrect(c, x - 1.2, y - 4.6, 2.4, 9.2, 0.6)
    c.fill()
    yy = {"EIN": y - 3.0, "BUS": y, "AUS": y + 3.0}[pos]
    c.set_source_rgb(0.75, 0.76, 0.78)
    rrect(c, x - 0.8, yy - 1.3, 1.6, 2.6, 0.3)
    c.fill()


def usbc(c, x, y):
    c.set_source_rgb(0.02, 0.02, 0.02)
    rrect(c, x - 4.9, y - 1.9, 9.8, 3.8, 1.9)
    c.fill()
    c.set_source_rgb(0.55, 0.56, 0.58)
    rrect(c, x - 4.3, y - 1.4, 8.6, 2.8, 1.4)
    c.fill()
    c.set_source_rgb(0.05, 0.05, 0.05)
    rrect(c, x - 3.3, y - 0.45, 6.6, 0.9, 0.4)
    c.fill()


def device(c, ox, oy, te, n, variant, title, cap=False):
    """Zeichnet ein Gerät (Schultern + Buckel) mit oberer linker Ecke ox,oy (mm)."""
    W = te * 17.5
    # Schultern mit Klemmen
    for yy, lab in ((0, "Abgänge"), (63, "Eingänge / KNX")):
        c.set_source_rgb(*SHOULDER)
        rrect(c, ox, oy + yy, W, 17, 1.2)
        c.fill()
    nk = int(W // 5.0) - 1
    for i in range(nk):
        x = ox + 3 + i * (W - 6) / nk
        for yy in (4, 70):
            if yy == 70 and x < ox + 10:
                continue
            c.set_source_rgb(0.85, 0.85, 0.85)
            rrect(c, x, oy + yy, 3.6, 6, 0.6)
            c.fill()
            c.set_source_rgb(*WAGO_O)
            rrect(c, x + 0.3, oy + yy + (6.4 if yy == 4 else -3.4), 3.0, 3.0, 0.5)
            c.fill()
    # KNX-Klemme unten links
    c.set_source_rgb(0.85, 0.1, 0.1)
    rrect(c, ox + 2, oy + 69, 3.4, 6.5, 0.6); c.fill()
    c.set_source_rgb(0.1, 0.1, 0.1)
    rrect(c, ox + 5.6, oy + 69, 3.4, 6.5, 0.6); c.fill()
    # Buckel
    bx, by, bh = ox, oy + 17, 46
    c.set_source_rgb(*BODY)
    rrect(c, bx, by, W, bh, 1.8)
    c.fill()
    c.set_source_rgba(1, 1, 1, 0.05)
    c.set_line_width(0.3)
    rrect(c, bx + 0.15, by + 0.15, W - 0.3, bh - 0.3, 1.7)
    c.stroke()
    variant(c, bx, by, W, bh, n, cap)
    # Typzeile
    text(c, title, bx + W / 2, by + bh - 3.0, 2.2, GREY)
    text(c, "OpenKNX", bx + W - 3, by + bh - 3.0, 2.0, WHITE, True, "r")


def side_cols(c, bx, by, W, bh, cap, service_open=False, dev_shape="dot"):
    xl = bx + 6.5
    text(c, "KNX", xl, by + 6.5, 2.0, WHITE, True)
    # PROG-LED diskret rot (aus)
    c.set_source_rgb(0.30, 0.06, 0.06)
    c.arc(xl, by + 12.5, 1.0, 0, 2 * math.pi); c.fill()
    text(c, "PROG", xl, by + 15.6, 1.4, GREY)
    if not cap:
        c.set_source_rgb(*KEY)
        c.arc(xl, by + 20.5, 1.4, 0, 2 * math.pi); c.fill()
    if service_open:
        usbc(c, xl, by + 28.5)
        text(c, "USB-C", xl, by + 32.2, 1.3, GREY)
        for i, l in enumerate(("BOOT", "RST")):
            x = xl - 2.6 + i * 5.2
            c.set_source_rgb(*KEY)
            c.arc(x, by + 36.0, 1.0, 0, 2 * math.pi); c.fill()
            text(c, l, x, by + 38.6, 1.1, GREY)
    xr = bx + W - 6.0
    text(c, "BUS", xr, by + 6.5, 1.5, WHITE, True)
    led(c, xr, by + 10.0, "on", dev_shape, 1.8)
    text(c, "HAND", xr, by + 14.5, 1.5, WHITE, True)
    led(c, xr, by + 18.0, "off", dev_shape, 1.8)
    return bx + 13.5, bx + W - 11.5


def xs_for(x0, x1, n):
    p = (x1 - x0) / n
    return [x0 + p * (i + 0.5) for i in range(n)], p


def field(c, x0, x1, y, labels=None, p=None):
    c.set_source_rgb(*FIELD)
    rrect(c, x0, y - 3, x1 - x0, 6, 0.6)
    c.fill()
    if labels:
        for x, s in labels:
            text(c, s, x, y, 1.0, (0.85, 0.85, 0.85))


LAB = ["Küche", "Essen", "Flur", "Bad", "Spiegel", "Theke", "Treppe", "Nische", "Wohnen", "Galerie", "Außen", "Kind"]


def v_simple(shape="dot", two=False, ctrl="key", lit_key=False, ring=False, numlit=False, size=2.2):
    def f(c, bx, by, W, bh, n, cap):
        x0, x1 = side_cols(c, bx, by, W, bh, cap, dev_shape="dot")
        xs, p = xs_for(x0, x1, n)
        for i, x in enumerate(xs):
            st = STATES[i % 12]
            if numlit:
                col = COL.get(st)
                if col:
                    glow(c, x, by + 7.5, col, 3.6)
                text(c, str(i + 1), x, by + 7.5, 3.4, col if col else (0.30, 0.31, 0.32), True)
            else:
                text(c, str(i + 1), x, by + 6.5, 2.2, WHITE, True)
            if not numlit and not lit_key and not ring:
                if two:
                    led(c, x - 1.6, by + 12.0, st, shape, 1.8)
                    led(c, x + 1.6, by + 12.0, STATES2[i % 12], shape, 1.8)
                else:
                    led(c, x, by + 12.0, st, shape, size)
            if not cap:
                if ctrl == "key":
                    key(c, x, by + 21.0, min(4.4, p * 0.62),
                        lit=COL.get(st) if lit_key else None, ring=COL.get(st) if ring else None)
                    if ring and not COL.get(st):
                        key(c, x, by + 21.0, min(4.4, p * 0.62), ring=(0.22, 0.23, 0.24))
                elif ctrl == "slide":
                    slider(c, x, by + 22.0, ["EIN", "BUS", "BUS", "AUS", "BUS", "BUS"][i % 6])
        if ctrl == "slide" and not cap:
            text(c, "EIN", x0 - 0.5, by + 19.0, 1.1, GREY, anchor="r")
            text(c, "AUS", x0 - 0.5, by + 25.0, 1.1, GREY, anchor="r")
        field(c, x0 - 1, x1 + 1, by + 33.0, [(x, LAB[i % 12]) for i, x in enumerate(xs)])
    return f


def v_tworow(c, bx, by, W, bh, n, cap):
    x0, x1 = side_cols(c, bx, by, W, bh, cap)
    half = n // 2
    xs, p = xs_for(x0, x1, half)
    for r in range(2):
        yo = r * 17.0
        for j, x in enumerate(xs):
            i = r * half + j
            st = STATES[i % 12]
            text(c, str(i + 1), x - 2.6, by + 6.5 + yo, 2.2, WHITE, True)
            led(c, x - 2.6, by + 11.5 + yo, st, "dot", 2.0)
            key(c, x + 2.4, by + 9.5 + yo, 4.6)
    field(c, x0 - 1, x1 + 1, by + 37.3)


def v_cap(c, bx, by, W, bh, n, cap):
    # geschlossene Magnetkappe: nur Lichtpunkte + Nummern sichtbar
    c.set_source_rgb(0.075, 0.075, 0.08)
    rrect(c, bx + 1.0, by + 1.0, W - 2.0, bh - 2.0, 1.4); c.fill()
    x0, x1 = bx + 13.5, bx + W - 11.5
    text(c, "KNX", bx + 6.5, by + 6.5, 2.0, WHITE, True)
    c.set_source_rgb(0.30, 0.06, 0.06)
    c.arc(bx + 6.5, by + 12.5, 1.0, 0, 2 * math.pi); c.fill()
    xr = bx + W - 6.0
    text(c, "BUS", xr, by + 6.5, 1.5, WHITE, True)
    led(c, xr, by + 10.0, "on", "dot", 1.8)
    text(c, "HAND", xr, by + 14.5, 1.5, WHITE, True)
    led(c, xr, by + 18.0, "off", "dot", 1.8)
    xs, p = xs_for(x0, x1, n)
    for i, x in enumerate(xs):
        text(c, str(i + 1), x, by + 6.5, 2.2, WHITE, True)
        led(c, x, by + 12.0, STATES[i % 12], "dot", 2.2)
    field(c, x0 - 1, x1 + 1, by + 22.0, [(x, LAB[i % 12]) for i, x in enumerate(xs)])
    pass
    # Griffmulde
    c.set_source_rgb(0.12, 0.12, 0.13)
    rrect(c, bx + W / 2 - 8, by + bh - 7.5, 16, 1.4, 0.7); c.fill()


def v_service(c, bx, by, W, bh, n, cap):
    x0, x1 = side_cols(c, bx, by, W, bh, cap, service_open=True)
    xs, p = xs_for(x0, x1, n)
    for i, x in enumerate(xs):
        st = STATES[i % 12]
        text(c, str(i + 1), x, by + 6.5, 2.2, WHITE, True)
        led(c, x, by + 12.0, st, "dot", 2.2)
        key(c, x, by + 21.0, 4.4)
    field(c, x0 - 1, x1 + 1, by + 33.0, [(x, LAB[i % 12]) for i, x in enumerate(xs)])


VARIANTS = [
    ("01_lichtpunkt", "Lichtpunkt", "Ein runder RGB-Lichtpunkt je Kanal, Taster darunter.\nFarbe zeigt den Zustand: grün ein, rot Fehler, gelb Hand.", v_simple("dot"), 6, 12),
    ("02_doppelpunkt", "Doppelpunkt", "Zwei RGB-Lichtpunkte je Kanal: links Zustand, rechts Fehler/Info\n(wie bisher grün + rot, aber frei einfärbbar).", v_simple("dot", two=True), 6, 12),
    ("03_lichtbalken", "Lichtbalken", "Schmaler senkrechter Lichtleiter je Kanal.\nWirkt ruhiger, gut von der Seite erkennbar.", v_simple("bar", size=2.4), 6, 12),
    ("04_leuchttaster", "Leuchttaster", "Die LED leuchtet durch die klare Tasterkappe.\nKein separates LED-Fenster, sehr aufgeräumt.", v_simple("dot", lit_key=True), 6, 12),
    ("05_lichtring", "Lichtring", "Lichtring um einen runden Taster.\nAuffällig, braucht etwas mehr Breite je Kanal.", v_simple("dot", ring=True), 6, 12),
    ("06_leuchtziffer", "Leuchtziffer", "Die Kanalnummer selbst ist der Lichtleiter.\nAus = dunkelgraue Ziffer, Ein = farbig leuchtend.", v_simple("dot", numlit=True), 6, 12),
    ("07_zweireihig", "Zweireihig", "2 × 6 Kanäle, Lichtpunkt links, großer Taster rechts.\nBessere Bedienung bei 6 TE, kein Beschriftungsfeld je Kanal.", v_tworow, 6, 12),
    ("08_schieber", "Schieber + Lichtpunkt", "Dimmer-Variante mit Schiebeschalter EIN / BUS / AUS\nje Kanal, Lichtpunkt darüber.", v_simple("dot", ctrl="slide"), 6, 12),
    ("09_kappe_zu", "Kappe geschlossen", "Magnetkappe zu: Lichtpunkte, Nummern und Beschriftung\nbleiben sichtbar, Bedienelemente sind verdeckt.", v_cap, 6, 12),
    ("10_servicefeld", "Servicefeld + Familie 12 TE", "Kappe offen: USB-C, BOOT, RESET, PROG links im Servicefeld.\nHier am Schaltaktor 12 TE mit Lichtpunkt-Stil.", v_service, 12, 12),
]

for fn, name, desc, var, te, n in VARIANTS:
    Wmm = te * 17.5
    pagew = max(Wmm, 105) + 20
    pageh = 80 + 30
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, int(pagew * S), int(pageh * S))
    c = cairo.Context(surf)
    c.scale(S, S)
    c.set_source_rgb(*BG)
    c.paint()
    title = {12: "Schaltaktor 12×  ·  230 V  ·  20 A"}.get(te, "LED-Dimmer 12×  ·  24 V  ·  10 A/Kanal")
    device(c, (pagew - Wmm) / 2, 4, te, n, var, title)
    num = fn[:2]
    text(c, f"Variante {num} – {name}", 10, 88, 4.0, WHITE, True, "l")
    for k, line in enumerate(desc.split("\n")):
        text(c, line, 10, 95 + k * 4.2, 2.8, (0.78, 0.79, 0.8), False, "l")
    surf.write_to_png(os.path.join(OUT, f"Frontoptik_{fn}.png"))
print("ok")
