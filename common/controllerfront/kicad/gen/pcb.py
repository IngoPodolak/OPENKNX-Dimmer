"""Platine der Universal-Controllerfront platzieren: pcb.py <projektordner>

101 x 36 mm (6 TE), 4 Lagen (In1 = GND, In2 = +3V3). Ansicht von vorne, Ursprung oben links, mm.
Vorderseite: Lichtpunkte, Taster, PROG-LED, USB-C, BOOT/RESET (Lage wie die bisherige Dimmer-Front).
Rückseite: X1 (links, Mitte x = 4,05 / y = 26,67, wie Schaltaktor- und Dimmer-Basis), NanoBCU, RP2040, Logik.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
import design

MM = pcbnew.FromMM
HERE = os.path.dirname(os.path.abspath(__file__))
FPDIRS = ["/usr/share/kicad/footprints", os.path.join(HERE, "..", "lib")]
proj = sys.argv[1].rstrip("/")
OUT = os.path.join(proj, os.path.basename(proj) + ".kicad_pcb")
W, H = 101.0, 36.0

# feste Lagen (siehe README „Feste Maße“)
Y_LED, Y_KEY = 6.45, 13.65
CH_X0, CH_P = 16.72, 19.0 / 3.0                 # Kanal 1 bei x = 16,72, Raster 6,333 mm
X_DEV = 95.3
X1_C = (4.05, 26.67)                            # Mitte X1
HOLES = [(2.05, 3.05), (99.35, 13.55)]

board = pcbnew.BOARD()
board.SetCopperLayerCount(4)
board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
board.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_SIGNAL)
nets = {}


def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


def load_fp(fpid):
    lib, name = fpid.split(":")
    for d in FPDIRS:
        p = os.path.join(d, lib + ".pretty")
        if os.path.exists(os.path.join(p, name + ".kicad_mod")):
            return pcbnew.FootprintLoad(p, name)
    raise FileNotFoundError(fpid)


comps, order = {}, []
for sh in design.build():
    for c in sh.comps:
        if c == "BR" or c.ref.startswith("#"):
            continue
        fp = load_fp(c.fp)
        fp.SetReference(c.ref)
        fp.SetValue(c.value)
        for k, v in c.fields.items():
            fp.SetProperty(k, v)
        for p in fp.Pads():
            n = c.nets.get(p.GetNumber())
            if n:
                p.SetNet(net(n))
        board.Add(fp)
        comps[c.ref] = (c, fp)
        order.append(c.ref)

C = lambda r: comps[r][0]
val = lambda v: [r for r in order if C(r).value == v][0]
used = set()


def place(ref, x, y, rot=0, bottom=False):
    fp = comps[ref][1]
    if bottom != fp.IsFlipped():
        fp.Flip(fp.GetPosition(), True)
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    used.add(ref)


def padpos(ref, num):
    for p in comps[ref][1].Pads():
        if p.GetNumber() == num:
            v = p.GetPosition()
            return pcbnew.ToMM(v.x), pcbnew.ToMM(v.y)


def bbox(ref):
    fp = comps[ref][1]
    cy = fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd)
    if cy.OutlineCount():
        bb = cy.BBox()
    else:
        bb = fp.GetBoundingBox(False, False)
    return pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())


def after(ref, lib="Device:C"):
    """das Bauteil, das im Schaltplan direkt nach ref kommt (Abblock-C der LED)"""
    i = order.index(ref) + 1
    assert C(order[i]).lib_id == lib
    return order[i]


def pull(netname):
    return [r for r in order if C(r).lib_id == "Device:R" and netname in C(r).nets.values() and r not in used][0]


# --- Vorderseite -------------------------------------------------------------------
for i in range(1, 13):
    x = CH_X0 + CH_P * (i - 1)
    place(val("RGB K%d" % i), x, Y_LED)
    place(val("Taster K%d" % i), x, Y_KEY, 90)
    place(after(val("RGB K%d" % i)), x, Y_LED, 0, bottom=True)          # Abblock-C direkt unter der LED
    place(pull("BTN_K%d" % i), x, Y_KEY, 0, bottom=True)
place(val("RGB NETZ"), X_DEV, Y_LED)
place(after(val("RGB NETZ")), X_DEV, Y_LED, 0, bottom=True)
place(val("RGB HAND"), X_DEV, 19.25)
place(after(val("RGB HAND")), X_DEV, 19.25, 0, bottom=True)
place(val("Taster HAND"), X_DEV, 25.85, 90)
place(pull("BTN_HAND"), X_DEV, 30.2, 0, bottom=True)
place(val("rot PROG"), 6.0, 6.6, 180)
place(val("PROG"), 5.05, 11.45, 90)
place(val("RESET"), 10.45, 4.65, 90)
place(val("USB-C stehend 10,5 mm"), 10.65, 19.4, 90)
place(val("BOOT"), 10.45, 29.6, 90)

# --- Rückseite: feste Blöcke ---------------------------------------------------------
x1 = "J1"
for rot in (0, 90, 180, 270):
    place(x1, 0, 0, rot, bottom=True)
    p1, p2, p13 = padpos(x1, "1"), padpos(x1, "2"), padpos(x1, "13")
    if abs(p2[0] - p1[0] - 2.54) < 0.05 and abs(p2[1] - p1[1]) < 0.05 and abs(p13[1] - p1[1] - 15.24) < 0.05:
        place(x1, X1_C[0] - 1.27 - p1[0], X1_C[1] - 7.62 - p1[1], rot, bottom=True)
        break
else:
    raise SystemExit("X1-Ausrichtung nicht gefunden")
nano = [r for r in order if C(r).lib_id == "ckf:NanoBCU2"][0]
place(nano, 33.05, 18.85, 90, bottom=True)
mcu = [r for r in order if C(r).lib_id == "MCU_RaspberryPi:RP2040"][0]
place(mcu, 60.05, 22.05, 0, bottom=True)
flash = [r for r in order if C(r).lib_id.startswith("Memory_Flash")][0]
place(flash, 58.5, 31.3, 0, bottom=True)
xtal = [r for r in order if C(r).lib_id.startswith("Device:Crystal")][0]
place(xtal, 53.2, 16.3, 0, bottom=True)
regs = [r for r in order if C(r).lib_id == "74xx:74HC165"]
place(regs[0], 84.05, 21.6, 90, bottom=True)
place(regs[1], 84.05, 30.4, 90, bottom=True)
place(val("ME6211C33M5G-N"), 43.85, 23.65, 270, bottom=True)
place(val("SN74AHCT1G125DBVR"), 39.65, 31.45, 270, bottom=True)
place(val("USBLC6-2SC6"), 14.3, 27.6, 270, bottom=True)
place(val("DS2484R+T"), 47.2, 31.6, 0, bottom=True)


# Kern: Abblockkondensatoren direkt an den Versorgungspins (Rückseite, RP2040 bei 60,05 / 22,05)
def core_parts():
    i0 = order.index(mcu)
    seq = order[i0 + 1:i0 + 22]
    caps33 = [r for r in seq if C(r).lib_id == "Device:C" and set(C(r).nets.values()) == {"+3V3", "GND"} and C(r).value == "100n"]
    flash_c = caps33[0]; caps33 = caps33[1:]
    c1u33 = [r for r in seq if C(r).value == "1u" and "+3V3" in C(r).nets.values()][0]
    cdv = [r for r in seq if "DVDD" in C(r).nets.values()]
    xr = [r for r in seq if set(C(r).nets.values()) & {"XIN", "XOSC", "XOUT"} and C(r).lib_id != "Device:Crystal_GND24"]
    run = [r for r in seq if "RUN" in C(r).nets.values()][0]
    pos33 = [(54.9, 24.65, 90), (54.9, 21.05, 90), (60.25, 16.6, 0), (65.2, 21.05, 90), (65.2, 24.65, 90), (60.3, 27.5, 0)]
    for r, (x, y, rot) in zip(caps33, pos33):
        place(r, x, y, rot, bottom=True)
    place(flash_c, 64.3, 31.3, 90, bottom=True)
    place(c1u33, 64.4, 27.6, 0, bottom=True)
    dv1u = [r for r in cdv if C(r).value == "1u"][0]
    dv100 = [r for r in cdv if C(r).value == "100n"]
    place(dv1u, 62.4, 16.6, 0, bottom=True)
    place(dv100[0], 62.2, 27.5, 0, bottom=True)
    place(dv100[1], 66.5, 18.2, 90, bottom=True)
    # Quarz: 33 pF an XIN/XOSC, 1 k in XOUT
    for r in xr:
        n = set(C(r).nets.values())
        if "XOUT" in n:
            place(r, 57.4, 16.4, 0, bottom=True)
        elif "XIN" in n:
            place(r, 50.4, 15.4, 90, bottom=True)
        else:
            place(r, 54.3, 19.0, 0, bottom=True)
    place(run, 64.6, 16.6, 0, bottom=True)
    bs = [r for r in order if C(r).lib_id == "Device:R" and "BOOTSEL" in C(r).nets.values()][0]
    place(bs, 53.0, 30.0, 90, bottom=True)
    pa = [r for r in order if C(r).lib_id == "Device:R" and "PROG_A" in C(r).nets.values()][0]
    place(pa, 8.3, 6.6, 0, bottom=True)   # Vorwiderstand PROG-LED direkt hinter der LED


core_parts()

# --- Rest packen -----------------------------------------------------------------------
def boxes(bottom=True):
    out = []
    for r in used:
        fp = comps[r][1]
        if fp.IsFlipped() == bottom or any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads()):
            out.append(bbox(r))
    return out


def pack(refs, reg, gap=0.35, rot=0):
    """jedes Teil an die erste freie Stelle im Bereich (Raster 0,25 mm), ohne Überlappung mit Platziertem"""
    x0, y0, x1_, y1 = reg
    over = []
    for ref in refs:
        place(ref, 0, 0, rot, bottom=True)
        used.discard(ref)
        bx0, by0, bx1, by1 = bbox(ref)
        w, h = bx1 - bx0, by1 - by0
        occ = boxes()
        ok = False
        y = y0
        while y + h <= y1 and not ok:
            x = x0
            while x + w <= x1_:
                if all(x + w + gap <= a0 or x - gap >= a1 or y + h + gap <= b0 or y - gap >= b1 for a0, b0, a1, b1 in occ):
                    place(ref, x - bx0, y - by0, rot, bottom=True)
                    ok = True
                    break
                x += 0.25
            y += 0.25
        if not ok:
            over.append(ref)
    return over


rest = [r for r in order if r not in used]
netset = lambda r: set(C(r).nets.values())
g_mcu = [r for r in rest if netset(r) & {"DVDD", "XIN", "XOSC", "XOUT", "RUN", "QSPI_SS", "BOOTSEL"} or
         (C(r).lib_id == "Device:C" and netset(r) == {"+3V3", "GND"} and order.index(mcu) < order.index(r) < order.index(mcu) + 25)]
g_usb = [r for r in rest if netset(r) & {"CC1", "CC2", "USB_CDP", "USB_CDM", "VBUS"}]
g_pwr = [r for r in rest if netset(r) & {"5V_BCU", "KNX_ADC", "V5_ADC"} or (C(r).lib_id == "Device:D_Schottky")]
g_tp = [r for r in rest if C(r).lib_id == "Connector:TestPoint"]
g_x1 = [r for r in rest if C(r).lib_id == "Device:R" and netset(r) & {"SPI_MISO", "CS_ADC", "LATCH", "IRQ", "BASE_ID", "PROG_BTN"}]
for g in (g_mcu, g_usb, g_pwr, g_tp, g_x1):
    for r in g:
        if r in rest:
            rest.remove(r)
over = pack([r for r in g_mcu if r not in used], (66.0, 23.0, 78.0, 35.4))
over += pack(g_usb, (12.7, 22.7, 15.9, 35.4))
over += pack(g_x1, (6.9, 23.0, 12.4, 35.4), rot=90)
over += pack(g_pwr, (34.5, 15.0, 50.0, 35.4))
for r in g_tp:
    n = set(C(r).nets.values())
    if "SWCLK" in n: place(r, 69.2, 16.3, 0, bottom=True); g_tp = [q for q in g_tp if q != r]
    elif "SWDIO" in n: place(r, 71.6, 16.3, 0, bottom=True); g_tp = [q for q in g_tp if q != r]
over += pack(g_tp, (66.5, 24.5, 80.0, 35.4))
over = pack(rest + over, (66.5, 24.5, 78.5, 35.4))
over = pack(over, (88.5, 15.0, 98.5, 35.4))
over = pack(over, (34.5, 15.0, 50.5, 35.4))
over = pack(over, (12.7, 22.7, 15.9, 35.4))
print("nicht platziert:", over)


# --- Umriss, Bohrungen, Innenlagen ---------------------------------------------------
def seg(x0, y0, x1_, y1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0)))
    s.SetEnd(pcbnew.VECTOR2I(MM(x1_), MM(y1)))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(MM(0.1))
    board.Add(s)


for a, b_ in [((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))]:
    seg(a[0], a[1], b_[0], b_[1])
for i, (x, y) in enumerate(HOLES, 1):
    h = load_fp("MountingHole:MountingHole_2.7mm_M2.5")
    h.SetReference("H%d" % i)
    h.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    board.Add(h)
for lay, nn in ((pcbnew.In1_Cu, "GND"),):
    z = pcbnew.ZONE(board)
    z.SetLayer(lay)
    z.SetNet(net(nn))
    z.SetZoneName("PLANE_" + nn)
    ol = z.Outline(); ol.NewOutline()
    for x, y in ((0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)):
        ol.Append(MM(x), MM(y))
    z.SetLocalClearance(MM(0.25))
    z.SetMinThickness(MM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)


def silk(text, x, y, size=1.0, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(size * 0.15))
    t.SetLayer(layer)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


silk("OpenKNX-Controllerfront v1.0 (Universal, 12 Kanaele)", 55.0, 34.6, 1.0, pcbnew.B_SilkS)
silk("X1", X1_C[0], X1_C[1] - 9.6, 0.8, pcbnew.B_SilkS)
pcbnew.SaveBoard(OUT, board)
b2 = pcbnew.LoadBoard(OUT)
for fp in b2.GetFootprints():
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(MM(0.6), MM(0.6)))
    fp.Reference().SetTextThickness(MM(0.1))
pcbnew.SaveBoard(OUT, b2)
print("gespeichert", OUT, len(comps), "Bauteile")
