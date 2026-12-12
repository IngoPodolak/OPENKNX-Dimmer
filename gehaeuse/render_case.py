import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cadquery as cq
import case as K
from render import render, C
C.update({"plate": (0.05, 0.05, 0.05), "white": (0.95, 0.95, 0.95), "clear": (0.85, 0.95, 0.9), "body": (0.07, 0.07, 0.075), "field": (0.30, 0.31, 0.33),
          "tpu": (0.15, 0.15, 0.16)})


def boards(pcb_z, fpcb_z, front=True):
    p = []
    p.append(("pcb", K.box(K.PW, K.PH, K.PT, 0, 0, pcb_z)))
    top = pcb_z + K.PT
    # Klemmen
    for poles, py in ((K.J1_POLES, 8.0), (K.J2_POLES, 8.0)):
        xs = [K.pc(q, 0)[0] for q in poles]
        p.append(("wago", K.box(max(xs) - min(xs) + 7.4, 19.2, 16.7, sum(xs) / len(xs), 43 - 9.6, top)))
        for x in xs:
            p.append(("lever", K.box(3.4, 11, 2.6, x, 43 - 6.0, top + 16.7)))
    for poles in (K.J3_POLES, K.J4_POLES):
        xs = [K.pc(q, 0)[0] for q in poles]
        p.append(("wago", K.box(max(xs) - min(xs) + 7.4, 19.2, 16.7, sum(xs) / len(xs), -43 + 9.6, top)))
        for x in xs:
            p.append(("lever", K.box(3.4, 11, 2.6, x, -43 + 6.0, top + 16.7)))
    for x in K.CHX:
        p.append(("black", K.box(6.7, 16, 8.6, x, 43 - 57.5, top)))
        p.append(("fuse", K.box(3.8, 10.9, 10.5, x, 43 - 57.5, top + 8.6)))
        p.append(("chip", K.box(5, 6, 1.1, x, 43 - 45.2, top)))
    p.append(("chip", K.box(45.7, 8.9, 9, K.pc(51.4, 0)[0], 43 - 8.6, top)))
    p.append(("pcb", K.box(1.6, 18, 18, K.pc(14.3, 0)[0], 43 - 9.5, top + 1)))   # NanoBCU stehend
    p.append(("metal", K.box(10, 10, 16.8, K.pc(21.8, 0)[0], 43 - 7.4, top)))
    if not front:
        return p
    # Frontplatine
    fy = 43 - (K.FYOFF + K.FHT / 2)
    p.append(("pcb", K.box(K.FWD, K.FHT, K.PT, 0, fy, fpcb_z)))
    ft = fpcb_z + K.PT
    for x in K.CHX:
        p.append(("black", K.box(3.5, 9.0, 3.5, x, K.SW_Y, ft)))
        p.append(("chip", K.box(1.8, 2.2, 2.0, x, K.SW_Y + 2.6, ft + 3.5)))
        p.append(("led", K.box(1.0, 0.8, 0.6, x - 0.9, K.LED_Y, ft)))
        p.append(("fuse", K.box(1.0, 0.8, 0.6, x + 0.9, K.LED_Y, ft)))
    p.append(("chip", K.box(45.7, 8.9, 9, K.pc(51.4, 0)[0], 43 - K.FYOFF - 24.6, fpcb_z - 9)))
    p.append(("metal", K.box(3.3, 8.9, 6.5, K.USB_X, K.USB_Y, ft)))                                   # USB-C stehend
    p.append(("black", K.box(3.0, 3.0, 1.5, K.PROG_X, K.PROG_Y, ft)))
    for x, y in K.SO_XY:
        p.append(("metal", K.cyl(2.5, fpcb_z - top, x, y, top)))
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
    if w == "din":
        render(din(), o + "c1_hutschiene.png", (-170, -190, 260), (0, -5, 30))
    elif w == "din_open":
        p = [("body", K.din_base()), ("body", K.din_slider().translate((0, -45 + 4, -2.9)))] + boards(K.PCB_Z, K.FPCB_Z)
        cap = [("body", K.din_cap())] + plate_parts(K.FR_Z - K.FP_T)
        p += [(c, s.translate((125, -10, 0))) for c, s in cap]
        render(p, o + "c6_hutschiene_kappe_ab.png", (-40, -190, 300), (55, -5, 30), view_angle=40)
    elif w == "din_x":
        render(din(45), o + "c2_hutschiene_explosion.png", (-260, -270, 270), (0, 0, 60), view_angle=34)
    elif w == "din_front":
        render(din(), o + "c3_frontblende.png", (0, -40, 250), (0, 0, 58), view_angle=30)
    elif w == "ap":
        render(ap(), o + "c4_aufputz.png", (-200, -240, 300), (0, 0, 25))
    elif w == "ap_open":
        render(ap(True), o + "c5_aufputz_offen.png", (-240, -300, 330), (0, 60, 25), view_angle=36)
