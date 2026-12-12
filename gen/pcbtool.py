"""Hilfsfunktionen für die Platinenerzeugung mit KiCad 7 (pcbnew)."""
import os
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM

HW = os.path.dirname(os.path.abspath(__file__))
STD = os.environ.get("KICAD7_FOOTPRINT_DIR", "/usr/share/kicad/footprints")
OX, OY = 100.0, 100.0   # Platinenursprung im Blatt


def P(x, y):
    return VECTOR2I(FromMM(OX + x), FromMM(OY + y))


def libpath(lib):
    if lib == "lcsc":
        return os.path.join(HW, "..", "lib", "lcsc.pretty")
    return os.path.join(STD, lib + ".pretty")


class Board:
    def __init__(self, w, h, layers=4):
        self.b = pcbnew.BOARD()
        self.b.SetCopperLayerCount(layers)
        self.w, self.h = w, h
        self.nets = {}
        self.fps = {}
        ds = self.b.GetDesignSettings()
        ds.SetCopperLayerCount(layers)
        self.outline(0, 0, w, h)

    def net(self, name):
        if not name:
            return None
        if name not in self.nets:
            ni = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(ni)
            self.nets[name] = ni
        return self.nets[name]

    def outline(self, x0, y0, x1, y1, r=1.0):
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for a, c in zip(pts, pts[1:] + pts[:1]):
            s = pcbnew.PCB_SHAPE(self.b)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(P(*a))
            s.SetEnd(P(*c))
            s.SetLayer(pcbnew.Edge_Cuts)
            s.SetWidth(FromMM(0.1))
            self.b.Add(s)

    def place(self, ref, part, x, y, rot=0, side=None):
        lib, name = part["fp"].split(":", 1)
        fp = pcbnew.FootprintLoad(libpath(lib), name)
        if fp is None:
            raise RuntimeError(f"Footprint fehlt: {part['fp']}")
        fp.SetReference(ref)
        fp.SetValue(part["value"])
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(rot)
        side = side or part.get("side", "F")
        self.b.Add(fp)
        if side == "B":
            fp.Flip(P(x, y), False)
        for pad in fp.Pads():
            n = part["pins"].get(pad.GetNumber())
            if n:
                pad.SetNet(self.net(n))
        self.fps[ref] = fp
        return fp

    def pad_xy(self, ref, num):
        """Mittelpunkte aller Pads mit dieser Nummer (mm, Platinenkoordinaten)."""
        out = []
        for pad in self.fps[ref].Pads():
            if pad.GetNumber() == num:
                p = pad.GetPosition()
                out.append((ToMM(p.x) - OX, ToMM(p.y) - OY))
        return out

    def track(self, a, b, w, layer, net):
        t = pcbnew.PCB_TRACK(self.b)
        t.SetStart(P(*a))
        t.SetEnd(P(*b))
        t.SetWidth(FromMM(w))
        t.SetLayer(layer)
        t.SetNet(self.net(net))
        self.b.Add(t)
        return t

    def via(self, x, y, net, drill=0.3, size=0.6):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(P(x, y))
        v.SetDrill(FromMM(drill))
        v.SetWidth(FromMM(size))
        v.SetNet(self.net(net))
        self.b.Add(v)
        return v

    def zone(self, pts, layer, net, prio=0, clearance=0.25, minw=0.25, full=True, name=""):
        z = pcbnew.ZONE(self.b)
        z.SetLayer(layer)
        if net:
            z.SetNet(self.net(net))
        ol = z.Outline()
        ol.NewOutline()
        for x, y in pts:
            ol.Append(FromMM(OX + x), FromMM(OY + y))
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(FromMM(clearance))
        z.SetMinThickness(FromMM(minw))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if full else pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(FromMM(0.3))
        z.SetThermalReliefSpokeWidth(FromMM(0.5))
        if name:
            z.SetZoneName(name)
        self.b.Add(z)
        return z

    def keepout(self, pts, layers, tracks=True, vias=False, name="", pour=False):
        z = pcbnew.ZONE(self.b)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(tracks)
        z.SetDoNotAllowVias(vias)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetDoNotAllowCopperPour(pour)
        ls = pcbnew.LSET()
        for l in layers:
            ls.AddLayer(l)
        z.SetLayerSet(ls)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in pts:
            ol.Append(FromMM(OX + x), FromMM(OY + y))
        if name:
            z.SetZoneName(name)
        self.b.Add(z)
        return z

    def mask_open(self, pts, layer=pcbnew.F_Mask):
        """Lötstopplack-Öffnung (zum Verzinnen der Leistungsbahnen)."""
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_POLY)
        s.SetPolyPoints([P(x, y) for x, y in pts])
        s.SetFilled(True)
        s.SetLayer(layer)
        s.SetWidth(0)
        self.b.Add(s)

    def text(self, s, x, y, size=1.2, layer=pcbnew.F_SilkS, rot=0, bold=False):
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(s)
        t.SetPosition(P(x, y))
        t.SetLayer(layer)
        t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
        t.SetTextThickness(FromMM(size * (0.2 if bold else 0.15)))
        t.SetTextAngleDegrees(rot)
        if layer in (pcbnew.B_SilkS,):
            t.SetMirrored(True)
        self.b.Add(t)

    def rules(self, clearance=0.2, track=0.25, via_d=0.3, via_s=0.6):
        ds = self.b.GetDesignSettings()
        ds.m_MinClearance = FromMM(min(0.15, clearance))
        ds.m_TrackMinWidth = FromMM(min(0.15, track))
        ds.m_ViasMinSize = FromMM(0.45)
        ds.m_MinThroughDrill = FromMM(0.2)
        ds.m_CopperEdgeClearance = FromMM(0.3)
        nc = ds.m_NetSettings.m_DefaultNetClass
        nc.SetClearance(FromMM(clearance))
        nc.SetTrackWidth(FromMM(track))
        nc.SetViaDrill(FromMM(via_d))
        nc.SetViaDiameter(FromMM(via_s))

    def fill(self):
        f = pcbnew.ZONE_FILLER(self.b)
        f.Fill(self.b.Zones())

    def save(self, path):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self.b.Save(path)


def fanout(bd, nets, via_d=0.3, via_s=0.6, clr=0.22, ep_nets=None, layers_ok=None):
    """Plane-Netz-Pads (SMD) mit einem Via an die Innenlage anbinden."""
    import math
    b = bd.b
    W, H = bd.w, bd.h
    obst = []   # (x0,y0,x1,y1,net)
    for f in b.GetFootprints():
        for p in f.Pads():
            bb = p.GetBoundingBox()
            obst.append((ToMM(bb.GetX()) - OX, ToMM(bb.GetY()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY, p.GetNetname(),
                         (f.GetReference(), p.GetNumber(), p.GetPosition().x, p.GetPosition().y)))
    for t in b.GetTracks():
        bb = t.GetBoundingBox()
        obst.append((ToMM(bb.GetX()) - OX, ToMM(bb.GetY()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY, t.GetNetname(), t))
    keep = []
    for z in b.Zones():
        if z.GetIsRuleArea():
            bb = z.GetBoundingBox()
            keep.append((ToMM(bb.GetX()) - OX, ToMM(bb.GetY()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY))
    r = via_s / 2

    def free(x, y, net, own):
        if x < r + 0.6 or y < r + 0.6 or x > W - r - 0.6 or y > H - r - 0.6:
            return False
        for (a, c, d, e) in keep:
            if a - r < x < d + r and c - r < y < e + r:
                return False
        for (a, c, d, e, n, o) in obst:
            if o is not None and o == own:
                continue
            m = r + (0.05 if n == net else clr)
            if a - m < x < d + m and c - m < y < e + m:
                return False
        return True

    def path_free(x0, y0, x1, y1, w, net, own, layer):
        """Bahn vom Pad zum Via darf keine fremden Pads/Bahnen schneiden."""
        m = w / 2 + clr
        n_s = max(2, int(math.hypot(x1 - x0, y1 - y0) / 0.1))
        for k in range(1, n_s + 1):
            x = x0 + (x1 - x0) * k / n_s
            y = y0 + (y1 - y0) * k / n_s
            for (a, c, d, e, n, o) in obst:
                if n == net or (o is not None and o == own):
                    continue
                if a - m < x < d + m and c - m < y < e + m:
                    return False
        return True

    added = 0
    miss = []
    for f in b.GetFootprints():
        fc = f.GetPosition()
        fx, fy = ToMM(fc.x) - OX, ToMM(fc.y) - OY
        for p in f.Pads():
            n = p.GetNetname()
            if n not in nets or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            q = p.GetPosition()
            px, py = ToMM(q.x) - OX, ToMM(q.y) - OY
            pb = p.GetBoundingBox()
            sx, sy = ToMM(pb.GetWidth()), ToMM(pb.GetHeight())
            big = sx * sy > 6.0      # große Pads (EP): Via direkt im Pad
            done = False
            if big:
                steps = (0, -0.4, 0.4, -0.8, 0.8, -1.2, 1.2)
                cand = [(px + dx, py + dy) for dy in steps for dx in steps
                        if abs(dx) < sx / 2 - 0.2 and abs(dy) < sy / 2 - 0.2]
                is_ep = math.hypot(px - fx, py - fy) < 0.8 and len(list(f.Pads())) > 8
                ok = False
                for x, y in cand:
                    if free(x, y, n, (f.GetReference(), p.GetNumber(), p.GetPosition().x, p.GetPosition().y)):
                        bd.via(x, y, n, via_d, via_s)
                        obst.append((x - r, y - r, x + r, y + r, n, None))
                        added += 1
                        ok = True
                        break
                if ok:
                    continue
                if is_ep:      # Thermal-Pad unter dem IC: kein Herausführen durch die Pinreihen
                    miss.append(f"{f.GetReference()}.{p.GetNumber()}")
                    continue
            # Richtung weg von der Bauteilmitte bevorzugen
            ang0 = math.atan2(py - fy, px - fx) if (abs(px - fx) + abs(py - fy)) > 0.01 else 0
            hb = p.GetBoundingBox()
            bw, bh = ToMM(hb.GetWidth()), ToMM(hb.GetHeight())
            half = max(bw, bh) / 2
            narrow = min(bw, bh) < 0.45
            tw = max(0.15, min(bw, bh) * 0.8) if narrow else 0.3
            if narrow:   # nur entlang der Padachse nach außen
                if bw > bh:
                    angs = [0.0 if px >= fx else math.pi]
                else:
                    angs = [math.pi / 2 if py >= fy else -math.pi / 2]
                dists = (half + r + 0.35, half + r + 0.7, half + r + 1.1, half + r + 1.6)
            else:
                angs = [ang0 + (k // 2) * (math.pi / 8) * (1 if k % 2 == 0 else -1) for k in range(16)]
                dists = (half + r + 0.25, half + r + 0.6, half + r + 1.0, half + r + 1.6)
            for dist in dists:
                for ang in angs:
                    x, y = px + dist * math.cos(ang), py + dist * math.sin(ang)
                    own = (f.GetReference(), p.GetNumber(), p.GetPosition().x, p.GetPosition().y)
                    L = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
                    if free(x, y, n, own) and path_free(px, py, x, y, tw, n, own, L):
                        tr = bd.track((px, py), (x, y), tw, L, n)
                        bd.via(x, y, n, via_d, via_s)
                        obst.append((x - r, y - r, x + r, y + r, n, None))
                        bb = tr.GetBoundingBox()
                        obst.append((ToMM(bb.GetX()) - OX, ToMM(bb.GetY()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY, n, tr))
                        added += 1
                        done = True
                        break
                if done:
                    break
            if not done:
                miss.append(f"{f.GetReference()}.{p.GetNumber()}")
    if miss:
        print("ohne Via:", miss)
    return added
