"""SMD-Pads von GND und +3V3 per Via an die Innenlagen anbinden: fanout.py <board>
In1 = GND, In2 = +3V3. Das Via sitzt so nah wie möglich am Pad (kurze Spur), bei großen Pads (EP) im Pad.
Vorher vorhandene Fanout-Spuren (gesperrt, Kennung 'FANOUT') werden neu erzeugt."""
import sys, math
import pcbnew

MM, TM = pcbnew.FromMM, pcbnew.ToMM
bp = sys.argv[1]
b = pcbnew.LoadBoard(bp)
NETS = {"GND"}
VD, VDR, TW, CLR = 0.6, 0.3, 0.3, 0.2

# alte Fanouts entfernen (Vias/Spuren mit Netz GND/+3V3, die gesperrt sind und kurz)
old = [t for t in b.GetTracks() if t.GetNetname() in NETS and t.IsLocked() and t.GetClass() in ("PCB_VIA", "PCB_TRACK")
       and (t.GetClass() == "PCB_VIA" or t.GetLength() < MM(2.5))]
for t in old:
    b.Delete(t)

obst = []        # (x0, y0, x1, y1, net, layers) Rechtecke in mm
for fp in b.GetFootprints():
    for p in fp.Pads():
        if not (p.IsOnLayer(pcbnew.F_Cu) or p.IsOnLayer(pcbnew.B_Cu)) and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
            continue                                  # reine Pasten-Pads (z. B. EP-Segmente) sind kein Kupfer
        bb = p.GetBoundingBox()
        th = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
        lay = "FB" if th else ("F" if p.IsOnLayer(pcbnew.F_Cu) else "B")
        e = 0.35 if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else 0.0
        obst.append((TM(bb.GetX()) - e, TM(bb.GetY()) - e, TM(bb.GetRight()) + e, TM(bb.GetBottom()) + e, p.GetNetname(), lay))
    # Gehäuse der Bauteile auf der Rückseite (Courtyard) für THT-Bauteile meiden wir nicht – Vias dürfen darunter
bb_edge = b.GetBoardEdgesBoundingBox()
EX0, EY0, EX1, EY1 = TM(bb_edge.GetX()) + 0.7, TM(bb_edge.GetY()) + 0.7, TM(bb_edge.GetRight()) - 0.7, TM(bb_edge.GetBottom()) - 0.7
vias = []        # (x, y)
holes = []
for fp in b.GetFootprints():
    if fp.GetReference().startswith("H"):
        p = fp.GetPosition()
        holes.append((TM(p.x), TM(p.y), 3.2))


def free(x, y, net, layer, skip_pad=None):
    r = VD / 2 + CLR
    if not (EX0 < x < EX1 and EY0 < y < EY1):
        return False
    for hx, hy, hr in holes:
        if math.hypot(x - hx, y - hy) < hr + r:
            return False
    for (x0, y0, x1, y1, n, lay) in obst:
        if (x0, y0, x1, y1) == skip_pad:
            continue
        dx = max(x0 - x, 0, x - x1)
        dy = max(y0 - y, 0, y - y1)
        need = r if n != net else VD / 2 + 0.05
        if math.hypot(dx, dy) < need:
            return False
    for vx, vy in vias:
        if math.hypot(x - vx, y - vy) < VD + CLR:
            return False
    return True


def seg_free(x0, y0, x1, y1, net, layer, skip_pad, tw=TW):
    L = "F" if layer == pcbnew.F_Cu else "B"
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 0.1))
    for i in range(1, n + 1):
        x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
        for (a0, b0, a1, b1, nn, lay) in obst:
            if nn == net or L not in lay or (a0, b0, a1, b1) == skip_pad:
                continue
            dx = max(a0 - x, 0, x - a1); dy = max(b0 - y, 0, y - b1)
            if math.hypot(dx, dy) < tw / 2 + 0.16:
                return False
    return True


def add_via(x, y, net):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    v.SetWidth(MM(VD)); v.SetDrill(MM(VDR))
    v.SetNet(b.FindNet(net)); v.SetLocked(True)
    b.Add(v)
    vias.append((x, y))


def add_track(x0, y0, x1, y1, net, layer, w=TW):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0))); t.SetEnd(pcbnew.VECTOR2I(MM(x1), MM(y1)))
    t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(b.FindNet(net)); t.SetLocked(True)
    b.Add(t)


done = fail = 0
failed = []
for fp in b.GetFootprints():
    c = fp.GetPosition()
    cx, cy = TM(c.x), TM(c.y)
    for p in fp.Pads():
        net = p.GetNetname()
        if net not in NETS or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
            continue
        layer = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        bb = p.GetBoundingBox()
        x0, y0, x1, y1 = TM(bb.GetX()), TM(bb.GetY()), TM(bb.GetRight()), TM(bb.GetBottom())
        px, py = (x0 + x1) / 2, (y0 + y1) / 2
        w, h = x1 - x0, y1 - y0
        if w > 2.5 and h > 2.5:                       # Exposed Pad: Vias im Pad
            for dx, dy in ((-0.8, -0.8), (0.8, -0.8), (-0.8, 0.8), (0.8, 0.8), (0, 0)):
                if free(px + dx, py + dy, net, layer, (x0, y0, x1, y1)):
                    add_via(px + dx, py + dy, net)
            done += 1
            continue
        # Richtung: bei länglichen Pads quer zur Längsachse nach außen, sonst weg vom Bauteilzentrum
        if h > w * 1.3:
            ang0 = 0.0 if px >= cx else math.pi
        elif w > h * 1.3:
            ang0 = math.pi / 2 if py >= cy else -math.pi / 2
        else:
            ang0 = math.atan2(py - cy, px - cx) if (abs(py - cy) + abs(px - cx)) > 0.05 else 0.0
        ok = False
        steps = [0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7, 8]
        for dist in (0.7, 0.9, 1.15, 1.45, 1.8, 2.2, 2.7, 3.2):
            for k in steps:
                a = ang0 + k * math.pi / 8
                ex = px + math.cos(a) * (abs(math.cos(a)) * w / 2 + abs(math.sin(a)) * h / 2 + dist)
                ey = py + math.sin(a) * (abs(math.cos(a)) * w / 2 + abs(math.sin(a)) * h / 2 + dist)
                if free(ex, ey, net, layer, (x0, y0, x1, y1)) and seg_free(px, py, ex, ey, net, layer, (x0, y0, x1, y1), min(TW, w, h)):
                    add_track(px, py, ex, ey, net, layer, min(TW, w, h))
                    add_via(ex, ey, net)
                    obst.append((min(px, ex) - TW / 2, min(py, ey) - TW / 2, max(px, ex) + TW / 2, max(py, ey) + TW / 2, net,
                                 "F" if layer == pcbnew.F_Cu else "B"))
                    ok = True
                    break
            if ok:
                break
        if ok:
            done += 1
        else:
            fail += 1
            failed.append("%s.%s" % (fp.GetReference(), p.GetNumber()))

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(bp, b)
print("Fanout:", done, "ohne Platz:", fail, failed)
