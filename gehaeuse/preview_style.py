"""Vorschaubilder: einheitliche Designlinie LED-Dimmer 6 TE + Schaltaktor 12 TE."""
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cadquery as cq
import case as K
import render_case as RC
from render import render, C

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vorschau") + os.sep

STYLES = {
    "A": dict(body=(0.86, 0.87, 0.86), plate=(0.20, 0.21, 0.23), text=(0.96, 0.96, 0.96), field=(0.93, 0.93, 0.90),
              accent=(0.96, 0.55, 0.10), name="Lichtgrau + Anthrazit"),
    "B": dict(body=(0.95, 0.95, 0.94), plate=(0.80, 0.81, 0.82), text=(0.12, 0.12, 0.13), field=(0.98, 0.98, 0.97),
              accent=(0.10, 0.45, 0.80), name="Weiß + Hellgrau"),
    "C": dict(body=(0.24, 0.25, 0.27), plate=(0.13, 0.13, 0.14), text=(0.95, 0.95, 0.95), field=(0.30, 0.31, 0.33),
              accent=(0.96, 0.55, 0.10), name="Anthrazit komplett"),
}


def setstyle(st):
    s = STYLES[st]
    C.update({"body": s["body"], "plate": s["plate"], "white": s["text"], "field": s["field"], "accent": s["accent"],
              "clear": (0.85, 0.95, 0.9), "key": (0.55, 0.56, 0.58), "tpu": (0.15, 0.15, 0.16),
              "ink": (0.15, 0.15, 0.17) if st != "C" else (0.9, 0.9, 0.9)})


def plate(xs, w, op="slide", label=None, small="", h=44.0, t=2.0, labels=None):
    """Einheitliche Frontblende: Nummern / Duo-LED / Bedienelement / Beschriftungsfeld / Typzeile.
    Links KNX-Spalte (Prog-LED, Prog-Taste, USB-C), rechts Gerätespalte (Versorgung, Hand)."""
    base = K.box(w, h, t)
    try:
        base = base.edges("|Z").fillet(1.5)
    except Exception:
        pass
    Y_NUM, Y_LED, Y_OP, Y_FIELD = 19.2, 15.0, 6.2, -4.6
    win, keys, txt, field = [], [], [], []
    zt = t - 0.6
    lab = lambda s, sz, x, y, b=False: txt.append(K.txt(s, sz, x, y, zt, 0.6, bold=b))
    for i, x in enumerate(xs, 1):
        lab(str(i), 2.2, x, Y_NUM, True)
        base = base.cut(K.box(3.4, 2.0, t + 1, x, Y_LED, -0.5))
        win.append(K.box(3.3, 1.9, t, x, Y_LED, 0))
        if op == "slide":
            base = base.cut(K.box(2.4, 9.2, t + 1, x, Y_OP, -0.5))
            keys.append(K.box(1.6, 2.6, 2.6, x, Y_OP + 2.6, t - 1.2))          # Schieber in Stellung EIN/BUS
        else:
            base = base.cut(K.box(5.0, 5.0, t + 1, x, Y_OP, -0.5))
            keys.append(K.box(4.4, 4.4, 1.2, x, Y_OP, t - 0.6))
    # Beschriftungsfeld (vertieft, eigene Farbe)
    x0, x1 = min(xs) - 3.0, max(xs) + 3.0
    base = base.cut(K.box(x1 - x0, 6.0, 0.5, (x0 + x1) / 2, Y_FIELD, t - 0.5))
    field.append(K.box(x1 - x0, 6.0, 0.5, (x0 + x1) / 2, Y_FIELD, t - 0.5))
    if labels:
        for x, s in zip(xs, labels):
            txt.append(K.txt(s, 1.3, x, Y_FIELD, t - 0.05, 0.1))
    # KNX-Spalte links
    xl = -w / 2 + 5.2
    lab("KNX", 1.6, xl, Y_NUM, True)
    base = base.cut(K.box(2.2, 2.0, t + 1, xl, Y_LED, -0.5))
    win.append(K.box(2.1, 1.9, t, xl, Y_LED, 0))
    base = base.cut(K.cyl(2.0, t + 1, xl, Y_OP, -0.5))
    keys.append(K.cyl(1.7, 1.2, xl, Y_OP, t - 0.6))
    lab("PROG", 1.1, xl, Y_OP - 3.6)
    usb = cq.Workplane("XY").rect(3.4, 9.0).extrude(t + 1).edges("|Z").fillet(1.2).translate((xl, Y_FIELD - 2.0, -0.5))
    base = base.cut(usb)
    keys.append(K.box(2.6, 8.2, 0.6, xl, Y_FIELD - 2.0, 0.2))
    lab("USB", 1.1, xl, Y_FIELD - 8.0)
    # Gerätespalte rechts
    xr = w / 2 - 5.2
    lab(small or "24V", 1.4, xr, Y_NUM, True)
    base = base.cut(K.box(2.2, 2.0, t + 1, xr, Y_LED, -0.5))
    win.append(K.box(2.1, 1.9, t, xr, Y_LED, 0))
    base = base.cut(K.box(2.2, 2.0, t + 1, xr, Y_OP, -0.5))
    win.append(K.box(2.1, 1.9, t, xr, Y_OP, 0))
    lab("HAND", 1.1, xr, Y_OP - 3.0)
    # Typzeile + Legende
    if label:
        lab(label[0], 2.0, 0, -12.6, True)
        lab(label[1], 1.25, 0, -17.2)
    tx = txt[0]
    for o in txt[1:]:
        tx = tx.union(o)
    base = base.cut(tx)
    u = lambda L: L[0] if len(L) == 1 else L[0].union(*L[1:]) if hasattr(L[0], "union") else None
    wn = win[0]
    for o in win[1:]:
        wn = wn.union(o)
    ky = keys[0]
    for o in keys[1:]:
        ky = ky.union(o)
    fd = field[0]
    return [("plate", base), ("white", tx), ("clear", wn), ("key", ky), ("field", fd)]


DIM_LABEL = ("LED-DIMMER 12x  ·  24 V DC  ·  10 A/Kanal",
             "grün = an   rot blinkt = Sicherung   rot = Überstrom   orange = Hand   ·   Schalter: oben EIN · Mitte BUS · unten AUS")
SA_LABEL = ("SCHALTAKTOR 16x  ·  230/400 V AC  ·  20 A/Kanal  ·  Leistungsmessung",
            "grün = ein   rot = Sicherung/FI   rot blinkt = Grenzwert   grün blinkt = Lastausfall   orange = Hand")
NAMES = ["Küche", "Essen", "Wohnen", "TV", "Flur", "Bad", "Spiegel", "Sauna", "Treppe", "Büro", "Garten", "Terr."]


def dimmer(st, labels=None, x=0.0):
    p = [("body", K.din_base()), ("body", K.din_slider().translate((0, -45 + 4, -2.9)))]
    K.J1_POLES, K.J2_POLES = [97.5, 92.5, 87.5, 82.5], [6.5, 11.5]      # KNX oben links (wie Schaltaktor)
    p += RC.boards(K.PCB_Z, K.FPCB_Z, front=False)
    fy = 43 - (K.FYOFF + K.FHT / 2)
    p.append(("black", K.box(K.FWD, K.FHT, K.PT, 0, fy, K.FPCB_Z)))      # Frontplatine schwarz
    p += [("body", K.din_cap())]
    p += [(c, s.translate((0, 0, K.FR_Z - K.FP_T))) for c, s in plate(K.CHX, K.FP_W, "slide", DIM_LABEL, "24V",
                                                                          labels=labels)]
    return [(c, s.translate((x, 0, 0))) for c, s in p]


def schaltaktor(x=0.0):
    W, n, pitch = 210.0, 16, 12.0
    xs = [(i - (n - 1) / 2) * pitch for i in range(n)]
    b = K.box(W, 90, 44)
    try:
        b = b.edges("|Z").fillet(1.0)
    except Exception:
        pass
    b = b.cut(K.box(W - 3.6, 90 - 3.6, 50, 0, 0, 2.4))
    for sy in (-1, 1):                                   # offene Klemmenschächte wie beim Dimmer
        b = b.cut(K.box(W - 3.6, 23.0, 50, 0, sy * 34.5, K.BAY_Z))
    cap = K.box(W, 45, K.FR_Z - 44, 0, 0, 44)
    try:
        cap = cap.edges("|X and >Z").fillet(2.0)
    except Exception:
        pass
    p = [("body", b), ("body", cap)]
    top = 24.0
    p.append(("pcb", K.box(W - 4, 86, 1.6, 0, 0, 22)))
    for k in range(n):                                   # Ausgänge oben (Hebel orange)
        xx = (k - (n - 1) / 2) * 12.6
        p.append(("wago", K.box(11.8, 19, 16.7, xx, 33.5, top)))
        p.append(("lever", K.box(4.0, 11, 2.6, xx, 37, top + 16.7)))
    for k in range(n + 4):                               # Eingänge + L L N N unten
        xx = (k - (n + 3) / 2) * 10.0
        p.append(("wago", K.box(9.4, 19, 16.7, xx, -33.5, top)))
        p.append(("lever", K.box(3.6, 11, 2.6, xx, -37, top + 16.7)))
    p += [(c, s.translate((0, 0, K.FR_Z))) for c, s in plate(xs, W - 4, "button", SA_LABEL, "NETZ", h=43.0)]
    return [(c, s.translate((x, 0, 0))) for c, s in p]


def rail(L, x=0.0):
    return [("metal", K.box(L, 35, 1.0, x, 0, -8.5)), ("metal", K.box(L, 25, 7.5, x, 0, -8.5))]


if __name__ == "__main__":
    import os
    os.makedirs(OUT, exist_ok=True)
    which = sys.argv[1]
    st = sys.argv[2] if len(sys.argv) > 2 else "A"
    setstyle(st)
    if which == "front":
        render(dimmer(st), OUT + f"{sys.argv[3]}_dimmer_front_{st}.png", (0, -8, 330), (0, -2, 58), view_angle=21)
    elif which == "iso":
        render(dimmer(st), OUT + f"{sys.argv[3]}_dimmer_3d_{st}.png", (-150, -200, 250), (0, -3, 30), view_angle=34)
    elif which == "pair":
        p = rail(340, 30) + dimmer(st, x=-80) + schaltaktor(x=82)
        render(p, OUT + f"{sys.argv[3]}_dimmer_schaltaktor_{st}.png", (25, -170, 300), (25, 0, 30), view_angle=48)
    elif which == "detail":
        render(dimmer(st), OUT + f"{sys.argv[3]}_detail_knx_usb_{st}.png", (-48, -30, 135), (-38, 2, 58), view_angle=28)
    elif which == "labels":
        render(dimmer(st, labels=NAMES), OUT + f"{sys.argv[3]}_beschriftung_{st}.png", (0, -8, 330), (0, -2, 58),
               view_angle=21)
