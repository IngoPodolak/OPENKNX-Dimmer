import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cadquery as cq
import case as K
from render import render, C
C.update({"red": (0.75, 0.08, 0.08), "plate": (0.06, 0.06, 0.07), "white": (0.95, 0.95, 0.95), "clear": (0.85, 0.95, 0.9), "body": (0.10, 0.10, 0.11), "field": (0.17, 0.17, 0.18),
          "tpu": (0.15, 0.15, 0.16), "pcb": (0.08, 0.08, 0.09)})


def boards(pcb_z, fpcb_z, front=True):
    p = []
    p.append(("pcb", K.box(K.PW, K.PH, K.PT, 0, 0, pcb_z)))
    top = pcb_z + K.PT
    # Klemmen: oben Abgänge (Einführung nach oben), unten Einspeisung (nach unten)
    for poles in (K.J3_POLES, K.J4_POLES):
        xs = [K.pc(q, 0)[0] for q in poles]
        p.append(("wago", K.box(max(xs) - min(xs) + 7.4, 19.2, 16.7, sum(xs) / len(xs), 43 - 9.6, top)))
        for x in xs:
            p.append(("lever", K.box(3.4, 11, 2.6, x, 43 - 6.0, top + 16.7)))
    ROW = True
    j1 = K.J1_POLES
    xs = [K.pc(q, 0)[0] for q in j1]
    p.append(("wago", K.box(max(xs) - min(xs) + 7.4, 16.3, 16.7, sum(xs) / len(xs), -43 + 8.2, top)))
    for x in xs:
        p.append(("lever", K.box(3.4, 11, 2.6, x, -43 + 6.0, top + 16.7)))
    kx, ky = K.pc(6.6, 78.5)
    p.append(("red", K.box(5.0, 10.0, 12.0, kx - 2.5, ky, top)))           # KNX-Busklemme rot/schwarz
    p.append(("black", K.box(5.0, 10.0, 12.0, kx + 2.5, ky, top)))
    # Sicherungen 3 x 4 (Halter schwarz, Mini-Flachsicherung)
    if ROW:      # eine Reihe, Einzelclips (Keystone 3557), Raster 5,3 mm
        for k in range(12):
            x, y = K.pc(K.FUSE_X[k], K.FUSE_Y)
            for dy in (-3.4, 3.4):
                p.append(("metal", K.box(3.8, 3.2, 7.0, x, y + dy, top)))
            p.append(("fuse", K.box(3.8, 10.9, 12.0, x, y, top + 4.0)))
    # Leistungsteil, Logik, Elkos
    for k in range(12):
        x = 16.5 + (96.0 - 16.5) * k / 11
        p.append(("chip", K.box(5, 6, 1.1, *K.pc(x, 23.4), top)))
        p.append(("chip", K.box(3.2, 6.4, 0.8, *K.pc(x, 30.8), top)))
    for x, y in ((80.0, 54.0), (90.5, 54.0)):
        p.append(("metal", K.cyl(5.0, 10.2, *K.pc(x, y), top)))
    p.append(("chip", K.box(4.4, 9.7, 1.1, *K.pc(54.0, 49.0), top)))
    p.append(("chip", K.box(10.3, 7.5, 2.6, *K.pc(12.5, 52.0), top)))      # Isolator
    x1x, x1y = K.pc(4.0, 54.6)
    p.append(("black", K.box(5.1, 17.8, 2.5, x1x, x1y, top)))                # X1 Stiftleiste
    for x, y in K.SO_XY:
        p.append(("metal", K.cyl(2.5, fpcb_z - top, x, y, top)))
    if not front:
        return p
    # Controllerfront
    cy = K.fy(K.FHT / 2)
    p.append(("pcb", K.box(K.FWD, K.FHT, K.PT, 0, cy, fpcb_z)))
    ft = fpcb_z + K.PT
    for x in K.CHX:
        p.append(("led", K.box(2.0, 2.0, 0.9, x, K.LED_Y, ft)))
        p.append(("black", K.box(5.1, 5.1, 1.5, x, K.BTN_Y, ft)))
    for x, y in ((K.DEV_X, K.LED_Y), (K.DEV_X, K.HLED_Y)):
        p.append(("led", K.box(2.0, 2.0, 0.9, x, y, ft)))
    p.append(("black", K.box(5.1, 5.1, 1.5, K.DEV_X, K.HBTN_Y, ft)))
    p.append(("black", K.box(5.1, 5.1, 1.5, K.PROG_X, K.PROG_Y, ft)))
    p.append(("black", K.box(5.1, 5.1, 1.5, K.fx(10.4), K.fy(4.6), ft)))     # RESET
    p.append(("black", K.box(5.1, 5.1, 1.5, K.fx(10.4), K.fy(26.8), ft)))    # BOOT
    p.append(("metal", K.box(3.3, 8.9, 6.5, K.USB_X, K.USB_Y, ft)))          # USB-C stehend
    p.append(("red", K.box(1.6, 0.8, 0.6, K.PLED_X, K.PLED_Y, ft)))
    p.append(("black", K.box(5.1, 17.8, 8.5, x1x, x1y, fpcb_z - 8.5)))       # X1 Buchse
    nx, ny = K.fx(25.4), K.fy(27.4)
    p.append(("pcb", K.box(19.0, 17.0, 1.6, nx, ny, fpcb_z - 4.0)))          # NanoBCU liegend
    # Tasterstößel
    for x, y in [(x, K.BTN_Y) for x in K.CHX] + [(K.DEV_X, K.HBTN_Y), (K.PROG_X, K.PROG_Y)]:
        p.append(("black", K.btn_stem().translate((x, y, ft + 1.5))))
    return p


def plate_parts(z, flip=True):
    base, tx, win, field = K.front_plate()
    out = []
    for c, s in (("plate", base), ("white", tx), ("clear", win), ("field", field)):
        out.append((c, s.translate((0, 0, z))))
    return out


def din(explode=0):
    p = [("body", K.din_base()), ("body", K.din_slider().rotate((0, 0, 0), (1, 0, 0), 0).translate((0, -45 + 4, -2.9)))]
    p += [(c, s.translate((0, 0, explode * 0.5))) for c, s in boards(K.PCB_Z, K.FPCB_Z)[:]]
    for sy in (-1, 1):
        bl, bt = K.din_blende(sy)
        p += [(c, s.translate((0, 0, explode * 0.8))) for c, s in (("plate", bl), ("white", bt))]
    p += [(c, s.translate((0, 0, explode * 1.0))) for c, s in [("body", K.din_cap())]]
    p += [(c, s.translate((0, 0, explode * 1.4))) for c, s in plate_parts(K.FR_Z - K.FP_T)]
    return p


def ap(open_=False):
    p = [("body", K.ap_base())]
    for sy in (-1, 1):
        for k in range(5):
            g = K.ap_grommet().rotate((0, 0, 0), (1, 0, 0), -90 * sy)
            p.append(("tpu", g.translate((-44 + k * 22, sy * (K.AH / 2 + 1.2), K.A_PCB_Z + 7))))
    p += boards(K.A_PCB_Z, K.A_FPCB_Z)
    lid = [("body", K.ap_lid())] + plate_parts(K.A_TOP - K.FP_T)
    if open_:
        lid = [(c, s.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, K.AH + 30, K.A_TOP + K.A_SPLIT))) for c, s in lid]
    return p + lid


if __name__ == "__main__":
    w = sys.argv[1]
    o = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bilder") + os.sep
    os.makedirs(o, exist_ok=True)
    if w == "din":
        render(din(), o + "c1_hutschiene.png", (-170, -190, 260), (0, -5, 30))
    elif w == "din_open":
        p = [("body", K.din_base()), ("body", K.din_slider().translate((0, -45 + 4, -2.9)))] + boards(K.PCB_Z, K.FPCB_Z)
        for sy in (-1, 1):
            bl, bt = K.din_blende(sy)
            p += [("plate", bl), ("white", bt)]
        cap = [("body", K.din_cap())] + plate_parts(K.FR_Z - K.FP_T)
        p += [(c, s.translate((125, -10, 0))) for c, s in cap]
        render(p, o + "c6_hutschiene_kappe_ab.png", (-40, -190, 300), (55, -5, 30), view_angle=40)
    elif w == "din_x":
        render(din(45), o + "c2_hutschiene_explosion.png", (-260, -270, 270), (0, 0, 60), view_angle=34)
    elif w == "din_front":
        render(din(), o + "c3_frontblende.png", (0, -40, 250), (0, 0, 58), view_angle=30)
    elif w == "fuse_cmp":
        name = "vergleich_reihe.png" if os.environ.get("FUSE_ROW") == "1" else "vergleich_feld.png"
        render(din(), o + name, (0, -150, 200), (0, -30, 30), view_angle=30)
    elif w == "ap":
        render(ap(), o + "c4_aufputz.png", (-200, -240, 300), (0, 0, 25))
    elif w == "ap_open":
        render(ap(True), o + "c5_aufputz_offen.png", (-240, -300, 330), (0, 60, 25), view_angle=36)
