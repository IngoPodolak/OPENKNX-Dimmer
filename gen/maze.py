"""Kleiner Labyrinth-Verleger (Lee, 2 Außenlagen + Vias) für Restverbindungen, die der Autorouter liegen lässt.

maze.py <fertiges Board> <Route-Board mit Sperrflächen> <Ausgabe> [max]
Liest die offenen Verbindungen aus der DRC, verlegt jede einzeln auf F/B (Vias nur, wo alle Lagen frei sind),
prüft nach jeder Verbindung die Abstände mit der KiCad-DRC und nimmt sie sonst wieder heraus.
"""
import sys, re, os, math, tempfile
import numpy as np
from PIL import Image, ImageDraw
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

S = 20                      # Pixel je mm
TW, VD, VH = 0.2, 0.45, 0.2
CLR = 0.15
INF_T = CLR + TW / 2 + 0.005
INF_V = CLR + VD / 2 + 0.01
PLANES = {"GND", "+24V", "KNX-"}
LAY = [pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu]
RL = [pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In2_Cu]      # Verlegelagen (Index 0, 1, 2)

pcb, prefile, out = sys.argv[1:4]
MAXN = int(sys.argv[4]) if len(sys.argv) > 4 else 999
RIP = len(sys.argv) > 6 and sys.argv[6] == "rip"
b = pcbnew.LoadBoard(pcb)
pre = pcbnew.LoadBoard(prefile)
bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = ToMM(bb.GetX()), ToMM(bb.GetY())
Wm, Hm = ToMM(bb.GetWidth()), ToMM(bb.GetHeight())
W, H = int(Wm * S) + 1, int(Hm * S) + 1
px = lambda x: (x - X0) * S
py = lambda y: (y - Y0) * S
def tkey(t):
    if t.GetClass() == "PCB_VIA":
        return ("v", round(t.GetPosition().x / 5000), round(t.GetPosition().y / 5000))
    a = (round(t.GetStart().x / 5000), round(t.GetStart().y / 5000)); c = (round(t.GetEnd().x / 5000), round(t.GetEnd().y / 5000))
    return ("t", t.GetLayer(), min(a, c), max(a, c))


FIXED = {tkey(t) for t in pcbnew.LoadBoard(sys.argv[5] if len(sys.argv) > 5 else prefile).GetTracks()}
SOFT = False
PROTECT = {"GND", "+24V", "KNX-", "+3V3", "+5V", "+12V", "DRV_EN", "OC_RESET", "OC_REF", "V24L", "VIN-"}
keep = [(z, [(ToMM(z.Outline().CVertex(i).x), ToMM(z.Outline().CVertex(i).y)) for i in range(z.Outline().TotalVertices())])
        for z in pre.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowTracks()]


def drc():
    t = tempfile.mktemp(); pcbnew.WriteDRCReport(b, t, pcbnew.EDA_UNITS_MILLIMETRES, True); s = open(t).read(); os.remove(t)
    return s


def nerr(s):
    return len(re.findall(r"\n\[(clearance|hole_clearance|shorting_items|tracks_crossing|hole_to_hole|copper_edge_clearance|items_not_allowed)\]", s))


def opens(s):
    res = []
    for blk in s.split("\n[")[1:]:
        if not blk.startswith("unconnected_items"):
            continue
        L = [l.strip() for l in blk.split("\n")[2:4]]
        if all("Zone" in l for l in L):
            continue
        it = []
        for l in L:
            m = re.match(r"@\(([\d.]+) mm, ([\d.]+) mm\): (.*)", l)
            it.append((float(m.group(1)), float(m.group(2)), m.group(3)))
        net = re.search(r"\[([^\]]+)\]", L[0]).group(1)
        res.append((net, it))
    return res


LANEMASK = None


def lanemask():
    """Bild der SF-Flächen auf In3 (um den Via-Halbmesser aufgeweitet)."""
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im); n = 0
    for z in b.Zones():
        if z.GetZoneName() == "SFLANE":
            o = z.Outline().Outline(0)
            q = [(px(ToMM(o.CPoint(k).x)), py(ToMM(o.CPoint(k).y))) for k in range(o.PointCount())]
            d.polygon(q, fill=255); d.line(q + [q[0]], fill=255, width=int(2 * INF_V * S + 1)); n += 1
    return (np.asarray(im) > 0) if n else None


EXTRA = 0.0


def soft_ok(t):
    """Darf diese verlegte Bahn weichen? Signalnetze ja; Versorgungsnetze nur dünne Stichleitungen."""
    n_ = t.GetNetname()
    if n_.startswith(("SF", "CH", "SH")) or n_ in ("+24V", "KNX-", "VIN-", "V24L"):
        return False
    if n_ in PROTECT:
        return t.GetClass() == "PCB_TRACK" and ToMM(t.GetWidth()) <= 0.26
    return True


def maps(net):
    """Hindernisbilder je Lage (Bahn- und Via-Aufweitung) für das Netz."""
    imT = {L: Image.new("L", (W, H), 0) for L in LAY}
    imV = {L: Image.new("L", (W, H), 0) for L in LAY}
    dT = {L: ImageDraw.Draw(imT[L]) for L in LAY}
    dV = {L: ImageDraw.Draw(imV[L]) for L in LAY}

    def seg(L, x1, y1, x2, y2, w):
        for d, inf in ((dT, INF_T), (dV, INF_V)):
            r = (w / 2 + inf + EXTRA) * S
            d[L].line([px(x1), py(y1), px(x2), py(y2)], fill=255, width=int(2 * r + 1))
            for (x, y) in ((x1, y1), (x2, y2)):
                d[L].ellipse([px(x) - r, py(y) - r, px(x) + r, py(y) + r], fill=255)

    def box(L, x1, y1, x2, y2):
        for d, inf in ((dT, INF_T), (dV, INF_V)):
            d[L].rectangle([px(x1 - inf - EXTRA), py(y1 - inf - EXTRA), px(x2 + inf + EXTRA), py(y2 + inf + EXTRA)], fill=255)

    for t in b.GetTracks():
        if t.GetNetname() == net:
            continue
        if SOFT and tkey(t) not in FIXED and soft_ok(t):
            continue                              # weiche Suche: verlegte Signalbahnen anderer Netze dürfen weichen
        if t.GetClass() == "PCB_VIA":
            x, y = ToMM(t.GetPosition().x), ToMM(t.GetPosition().y)
            for L in LAY:
                seg(L, x, y, x, y, ToMM(t.GetWidth()))
        elif t.GetLayer() in LAY:
            seg(t.GetLayer(), ToMM(t.GetStart().x), ToMM(t.GetStart().y), ToMM(t.GetEnd().x), ToMM(t.GetEnd().y), ToMM(t.GetWidth()))
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() == net and net:
                continue
            r = p.GetBoundingBox()
            x1, y1, x2, y2 = ToMM(r.GetX()), ToMM(r.GetY()), ToMM(r.GetRight()), ToMM(r.GetBottom())
            tht = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
            for L in LAY:
                if tht or p.IsOnLayer(L):
                    box(L, x1, y1, x2, y2)
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                for L in LAY:
                    box(L, x1 - 0.2, y1 - 0.2, x2 + 0.2, y2 + 0.2)
    for z, pts in keep:
        for L in LAY:
            if z.GetLayerSet().Contains(L):
                for d, inf in ((dT, INF_T), (dV, INF_V)):
                    q = [(px(x), py(y)) for x, y in pts]
                    d[L].polygon(q, fill=255)
                    d[L].line(q + [q[0]], fill=255, width=int(2 * inf * S + 1))
    freeT = {L: (np.asarray(imT[L]) == 0) for L in LAY}
    freeV = np.ones((H, W), bool)
    for L in LAY:
        freeV &= (np.asarray(imV[L]) == 0)
    # SF-Flächen auf In3: Vias erlaubt, aber höchstens eines je Bahnquerschnitt und nicht am Rand entlang gereiht
    if LANEMASK is not None:
        blk = Image.new("L", (W, H), 0); db = ImageDraw.Draw(blk)
        for t in b.GetTracks():
            if t.GetClass() == "PCB_VIA" and not t.GetNetname().startswith("SF"):
                x, y = ToMM(t.GetPosition().x), ToMM(t.GetPosition().y)
                if LANEMASK[min(max(int(py(y)), 0), H - 1), min(max(int(px(x)), 0), W - 1)]:
                    db.rectangle([px(x - 3.7), py(y - 1.3), px(x + 3.7), py(y + 1.3)], fill=255)
        freeV &= ~((np.asarray(blk) > 0) & LANEMASK)
    e = int(0.45 * S)
    for L in LAY:
        freeT[L] = freeT[L].copy()
        freeT[L][:e, :] = False; freeT[L][-e:, :] = False; freeT[L][:, :e] = False; freeT[L][:, -e:] = False
    return freeT, freeV


def endpoint(net, x, y, desc):
    """(x, y, [Lagen]) eines offenen Endes; bei Bahnen das Ende, das am Meldepunkt liegt."""
    if "PTH pad" in desc or "Via" in desc:
        return x, y, [0, 1]
    if "Pad" in desc:
        return x, y, [0 if "F.Cu" in desc else 1]
    L = 0 if "F.Cu" in desc else (1 if "B.Cu" in desc else (2 if "In2.Cu" in desc else None))
    if L is None:                       # Bahn auf Innenlage: nächstes Via/Pad des Netzes suchen
        best = None
        for t in b.GetTracks():
            if t.GetClass() == "PCB_VIA" and t.GetNetname() == net:
                d = math.hypot(ToMM(t.GetPosition().x) - x, ToMM(t.GetPosition().y) - y)
                if best is None or d < best[0]:
                    best = (d, ToMM(t.GetPosition().x), ToMM(t.GetPosition().y))
        return (best[1], best[2], [0, 1]) if best else None
    return x, y, [L]


def ownmask(net):
    """Eigenes Kupfer des Netzes je Außenlage (für Start-/Zielmengen und zum Freigeben der eigenen Pads)."""
    im = [Image.new("L", (W, H), 0) for _ in RL]
    d = [ImageDraw.Draw(i_) for i_ in im]
    vias = []
    for t in b.GetTracks():
        if t.GetNetname() != net:
            continue
        if t.GetClass() == "PCB_VIA":
            x, y = px(ToMM(t.GetPosition().x)), py(ToMM(t.GetPosition().y))
            for k in range(len(RL)):
                d[k].ellipse([x - 3, y - 3, x + 3, y + 3], fill=255)
            vias.append((int(y), int(x)))
        elif t.GetLayer() in RL:
            k = RL.index(t.GetLayer())
            d[k].line([px(ToMM(t.GetStart().x)), py(ToMM(t.GetStart().y)), px(ToMM(t.GetEnd().x)), py(ToMM(t.GetEnd().y))], fill=255, width=3)
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() != net:
                continue
            r = p.GetBoundingBox()
            tht = p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
            for k, L in enumerate(RL):
                if tht or p.IsOnLayer(L):
                    d[k].rectangle([px(ToMM(r.GetX())) + 1, py(ToMM(r.GetY())) + 1, px(ToMM(r.GetRight())) - 1, py(ToMM(r.GetBottom())) - 1], fill=255)
            if tht:
                c = p.GetPosition(); vias.append((int(py(ToMM(c.y))), int(px(ToMM(c.x)))))
    return np.stack([np.asarray(i_) > 0 for i_ in im]), vias


def component(mask, vias, seed):
    """Zusammenhängendes eigenes Kupfer ab dem Startpunkt (Lagenwechsel an eigenen Vias/THT-Pads)."""
    comp = np.zeros_like(mask)
    L0, y0, x0 = seed
    ys, xs = np.nonzero(mask[L0, max(0, y0 - 4):y0 + 5, max(0, x0 - 4):x0 + 5])
    if len(ys) == 0:
        comp[L0, y0, x0] = True
        return comp
    comp[L0, max(0, y0 - 4) + ys[0], max(0, x0 - 4) + xs[0]] = True
    front = comp.copy()
    while front.any():
        nb = np.zeros_like(front)
        nb[:, 1:, :] |= front[:, :-1, :]; nb[:, :-1, :] |= front[:, 1:, :]
        nb[:, :, 1:] |= front[:, :, :-1]; nb[:, :, :-1] |= front[:, :, 1:]
        for (vy, vx) in vias:
            if comp[:, vy, vx].any() or front[:, vy, vx].any():
                nb[:, vy - 1:vy + 2, vx - 1:vx + 2] = True
        nb &= mask & ~comp
        comp |= nb
        front = nb
    return comp


VIA_COST = 30


SS = 8
SVIA = 120


def route(net, A, Bp, margin=14.0, plane=False, soft=False):
    global SOFT
    freeT, freeV = maps(net)
    if soft:
        SOFT = True
        freeTs, freeVs = maps(net)
        SOFT = False
    own, vias = ownmask(net)
    fr_full = np.stack([freeT[L] for L in RL]) | own
    ax, ay, aL = A; bx, by, bL = Bp
    src = component(own, vias, (aL[0], int(py(ay)), int(px(ax))))
    if plane:
        dst = np.zeros_like(src)
        margin = 4.0
    else:
        dst = component(own, vias, (bL[0], int(py(by)), int(px(bx))))
        if (src & dst).any():
            return "verbunden"
    ys, xs = np.nonzero((src | dst).any(axis=0))
    x1 = max(0, xs.min() - int(margin * S)); x2 = min(W, xs.max() + int(margin * S))
    y1 = max(0, ys.min() - int(margin * S)); y2 = min(H, ys.max() + int(margin * S))
    fr = fr_full[:, y1:y2, x1:x2]
    fv = freeV[y1:y2, x1:x2]
    if soft:
        frs = (np.stack([freeTs[L] for L in RL]) | own)[:, y1:y2, x1:x2]
        fvs = freeVs[y1:y2, x1:x2]
        hard = fr.copy()
        fr = frs                               # begehbar: alles, was ohne die weichen Hindernisse frei ist
        fv_hard = fv; fv = fvs
    src = src[:, y1:y2, x1:x2]; dst = dst[:, y1:y2, x1:x2]
    if plane:                                   # Ziel: irgendein Punkt, an dem ein Via zur Innenlage passt
        o_ = own[:, y1:y2, x1:x2].any(axis=0)
        dst = np.broadcast_to(fv & ~o_, src.shape).copy()
        dst[2] = False
    dist = np.full(fr.shape, -1, np.int32)
    front = src.copy()
    dist[front] = 0
    pend = {}
    n = 0
    goal = None
    while front.any() or pend:
        if not front.any():
            n = min(pend) - 1                    # Lücke überspringen
        n += 1
        nb = np.zeros_like(front)
        nb[:, 1:, :] |= front[:, :-1, :]; nb[:, :-1, :] |= front[:, 1:, :]
        nb[:, :, 1:] |= front[:, :, :-1]; nb[:, :, :-1] |= front[:, :, 1:]
        if soft:
            # Schritte in weiche Hindernisse (verlegte fremde Bahnen) kosten SS statt 1
            late = nb & ~hard
            nb = nb & hard
            if late.any():
                k_ = n - 1 + SS
                pend[k_] = pend[k_] | late if k_ in pend else late
            va = front.any(axis=0) & fv_hard
            vs = front.any(axis=0) & fv & ~fv_hard
            if vs.any():
                k_ = n + VIA_COST + SVIA
                x_ = np.broadcast_to(vs, front.shape).copy()
                pend[k_] = pend[k_] | x_ if k_ in pend else x_
        else:
            va = front.any(axis=0) & fv
        if va.any():
            k_ = n + VIA_COST
            x_ = np.broadcast_to(va, front.shape).copy()
            pend[k_] = pend[k_] | x_ if k_ in pend else x_
        if n in pend:
            nb |= pend.pop(n)
        nb &= fr & (dist < 0)
        if soft and not nb.any() and pend and not front.any():
            pass
        dist[nb] = n
        front = nb
        h = nb & dst
        if h.any():
            L, y, x = [int(v[0]) for v in np.nonzero(h)]
            goal = (L, y, x); break
        if n > 60000:
            break
    if goal is None:
        return None
    path = [goal]
    L, y, x = goal
    guard = 0
    while dist[L, y, x] > 0:
        guard += 1
        if guard > 400000:
            return None
        d = dist[L, y, x]
        best = None
        for (dy, dx) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < dist.shape[1] and 0 <= xx < dist.shape[2]:
                dd = dist[L, yy, xx]
                if 0 <= dd < d and (d - dd in (1, SS)) and (best is None or dd < best[0]):
                    if d - dd == 1:
                        best = (dd, L, yy, xx); break
                    best = (dd, L, yy, xx)
        if best is None:
            for o in range(dist.shape[0]):
                dd = dist[o, y, x]
                if o != L and 0 <= dd < d and d - dd in (VIA_COST + 1, VIA_COST + SVIA + 1):
                    best = (dd, o, y, x); break
        if best is None:
            return None
        _, L, y, x = best
        path.append((L, y, x))
    path.reverse()

    def los(L, p, q):
        k = int(max(abs(q[0] - p[0]), abs(q[1] - p[1]))) + 1
        ys_ = np.linspace(p[0], q[0], k + 1).round().astype(int); xs_ = np.linspace(p[1], q[1], k + 1).round().astype(int)
        return (hard if soft else fr)[L, ys_, xs_].all()

    segs = []
    cur = [path[0]]
    for p in path[1:]:
        if p[0] != cur[-1][0]:
            segs.append(cur); cur = [p]
        else:
            cur.append(p)
    segs.append(cur)
    res = []
    for sg in segs:
        L = sg[0][0]
        pts = [(p[1], p[2]) for p in sg]
        simp = [pts[0]]; i = 0
        while i < len(pts) - 1:
            j = len(pts) - 1
            while j > i + 1 and not los(L, pts[i], pts[j]):
                j -= max(1, (j - i) // 8)
            simp.append(pts[j]); i = j
        res.append((L, [(float((x + x1 + 0.5) / S + X0), float((y + y1 + 0.5) / S + Y0)) for (y, x) in simp]))
    return res


def add(net, res, A, Bp, plane_end=False):
    n = b.FindNet(net); items = []

    def T(p, q, L):
        if math.hypot(p[0] - q[0], p[1] - q[1]) < 0.01:
            return
        t = pcbnew.PCB_TRACK(b); t.SetStart(VECTOR2I(FromMM(p[0]), FromMM(p[1]))); t.SetEnd(VECTOR2I(FromMM(q[0]), FromMM(q[1])))
        t.SetWidth(FromMM(TW)); t.SetLayer(RL[L]); t.SetNet(n); b.Add(t); items.append(t)
    for k, (L, pts) in enumerate(res):
        for p, q in zip(pts, pts[1:]):
            T(p, q, L)
        if plane_end and k == len(res) - 1:
            vx, vy = pts[-1]
            v = pcbnew.PCB_VIA(b); v.SetPosition(VECTOR2I(FromMM(vx), FromMM(vy))); v.SetWidth(FromMM(VD)); v.SetDrill(FromMM(VH)); v.SetNet(n)
            b.Add(v); items.append(v)
        if k < len(res) - 1:
            vx, vy = pts[-1]
            v = pcbnew.PCB_VIA(b); v.SetPosition(VECTOR2I(FromMM(vx), FromMM(vy))); v.SetWidth(FromMM(VD)); v.SetDrill(FromMM(VH)); v.SetNet(n)
            b.Add(v); items.append(v)
            res[k + 1][1][0] = (vx, vy)
    return items


def viol_items(rep_):
    """Bahnen/Vias fremder Netze, die laut DRC mit etwas kollidieren (Netz, x, y, Text)."""
    res = []
    for blk in rep_.split("\n[")[1:]:
        if not blk.startswith(("clearance", "hole_clearance", "shorting_items", "tracks_crossing", "hole_to_hole")):
            continue
        for l in blk.split("\n")[2:4]:
            m = re.match(r"\s*@\(([\d.]+) mm, ([\d.]+) mm\): ((Track|Via) \[([^\]]+)\].*)", l)
            if m:
                res.append((m.group(5), float(m.group(1)), float(m.group(2)), m.group(3)))
            elif "Pad" in l or "Zone" in l:
                res.append((None, 0, 0, l.strip()))
    return res


def ripup(net, A, Bp):
    """Weg suchen, als wären verlegte Signalbahnen anderer Netze nicht da; was im Weg liegt, herausnehmen."""
    global SOFT
    res = route(net, A, Bp, margin=25.0, soft=True)
    if res is None or res == "verbunden":
        print("   auch weich kein Weg"); return False
    items = add(net, res, A, Bp)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    mine = {tkey(i) for i in items}
    victims = []
    ok = True
    for rnd in range(4):
        r_ = drc()
        if nerr(r_) <= base:
            break
        vi = viol_items(r_)
        newv = []
        for (n_, x, y, txt) in vi:
            if n_ is None:
                print("   Konflikt mit Pad/Fläche:", txt[:60]); ok = False; break
            if n_ == net:
                continue
            cand = None
            for t in b.GetTracks():
                if t.GetNetname() != n_:
                    continue
                pts = [t.GetPosition()] if t.GetClass() == "PCB_VIA" else [t.GetStart(), t.GetEnd()]
                if any(abs(ToMM(q.x) - x) < 0.003 and abs(ToMM(q.y) - y) < 0.003 for q in pts) and (("Via" in txt) == (t.GetClass() == "PCB_VIA")):
                    if t.GetClass() != "PCB_VIA" and b.GetLayerName(t.GetLayer()) not in txt:
                        continue
                    cand = t; break
            if cand is None or tkey(cand) in FIXED or not soft_ok(cand) or tkey(cand) in mine:
                print("   nicht verdrängbar:", n_, txt[:40], "nicht gefunden" if cand is None else ("fest" if tkey(cand) in FIXED else "geschützt/eigen"))
                ok = False; break
            if tkey(cand) not in {tkey(v) for v in newv}:
                newv.append(cand)
        if not ok or not newv:
            ok = ok and bool(newv); break
        for v in newv:
            b.Remove(v)
        victims += newv
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        if len(victims) > 60 or len({v.GetNetname() for v in victims}) > 3:
            print("   zu viele im Weg:", len(victims), sorted({v.GetNetname() for v in victims})); ok = False; break
    if ok and nerr(drc()) <= base:
        vn = {v.GetNetname() for v in victims}
        added = []; good = True
        for rnd in range(3):
            op = [(n_, it_) for n_, it_ in opens(drc()) if n_ in vn and n_ not in PLANES]
            if not op:
                break
            prog = False
            for n_, it_ in op:
                r2 = try_normal(n_, it_)
                if r2:
                    added += r2; prog = True
            if not prog:
                good = False; break
        if good and not [1 for n_, it_ in opens(drc()) if n_ in vn and n_ not in PLANES]:
            print("   verdrängt und neu verlegt:", len(victims), sorted(vn))
            return True
        print("   Verdrängte finden keinen neuen Weg:", sorted(vn))
        for i_ in added:
            b.Remove(i_)
        ok = False
    if ok:
        print("   nach Verdrängen nicht sauber")
    for v in victims:
        b.Add(v)
    for i in items:
        b.Remove(i)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    return False


def try_normal(net, it):
    """Eine offene Verbindung ohne Verdrängen verlegen; gibt die neuen Stücke zurück oder None."""
    global EXTRA
    A = endpoint(net, *it[0]); Bp = endpoint(net, *it[1])
    if not A or not Bp:
        return None
    for extra in (0.0, 0.04, 0.09):
        EXTRA = extra
        res = route(net, A, Bp, margin=30.0)
        EXTRA = 0.0
        if res == "verbunden":
            return []
        if res is None:
            continue
        items = add(net, res, A, Bp)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        if nerr(drc()) <= base:
            return items
        for i_ in items:
            b.Remove(i_)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    return None


LANEMASK = lanemask()
s = drc(); base = nerr(s); todo = opens(s)
print("Start: Abstandsfehler", base, "offen", len(todo))
import os
PRIO = os.environ.get("PRIO", "").split(",")
todo.sort(key=lambda t: (0 if t[0] in PRIO else 1))
done = fail = 0
for net, it in todo[:MAXN]:
    isplane = net in PLANES
    A = endpoint(net, *it[0]); Bp = endpoint(net, *it[1])
    if isplane:                                  # das Ende nehmen, das ein SMD-Pad oder eine Bahn ist
        if "Pad" not in it[0][2] and "Track" not in it[0][2]:
            A, Bp = Bp, A
        res = route(net, A, Bp, plane=True)
        if res is None or res == "verbunden":
            A, Bp = Bp, A
            res = route(net, A, Bp, plane=True)
        if res is None or res == "verbunden":
            print("kein Via-Platz", net, it[0][2][:30]); fail += 1; continue
        items = add(net, res, A, Bp, plane_end=True)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        s2 = drc(); e = nerr(s2)
        if e > base or len(opens(s2)) >= len(opens(s)):
            for i in items:
                b.Remove(i)
            pcbnew.ZONE_FILLER(b).Fill(b.Zones())
            r2 = try_normal(net, it)
            if r2:
                done += 1; s = drc(); print("ok (Masse als Bahn)", net); b.Save(out)
            else:
                print("Via ohne Wirkung", net); fail += 1
        else:
            done += 1; s = s2; print("ok Via", net); b.Save(out)
        continue
    if not A or not Bp:
        print("kein Endpunkt", net); fail += 1; continue
    res = route(net, A, Bp)
    if res is None:
        res = route(net, A, Bp, margin=45.0)
    if res == "verbunden":
        print("bereits verbunden", net); continue
    if res is None:
        if RIP and ripup(net, A, Bp):
            done += 1; print("ok (mit Verdrängen)", net); b.Save(out); continue
        print("kein Weg", net, it[0][2][:28], "|", it[1][2][:28]); fail += 1; continue
    okk = False
    for extra in (0.0, 0.04, 0.09):
        if extra:
            EXTRA = extra
            res = route(net, A, Bp, margin=30.0)
            EXTRA = 0.0
            if res is None or res == "verbunden":
                continue
        items = add(net, res, A, Bp)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        e = nerr(drc())
        if e > base:
            for i in items:
                b.Remove(i)
        else:
            okk = True; break
    if not okk:
        print("DRC schlechter", net); fail += 1
    else:
        done += 1; print("ok", net, sum(len(p) - 1 for _, p in res), "Stücke,", len(res) - 1, "Vias"); b.Save(out)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
s = drc(); print("Ende: Abstandsfehler", nerr(s), "offen", len(opens(s)), "| verlegt", done, "gescheitert", fail)
