"""Routing in Gruppen.
route_step.py export <board> <dsn> <pattern,...>   -> DSN nur mit diesen (Kleinspannungs-)Netzen
route_step.py import <board> <ses>                 -> SES einlesen, neue Spuren sperren"""
import sys, fnmatch
import pcbnew

mode, bpath = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(bpath)
b.SynchronizeNetsAndNetClasses(True)
if mode == "export":
    dsn, pats = sys.argv[3], sys.argv[4].split(",")
    nonet = b.FindNet("")
    keep_hv = lambda n: b.FindNet(n).GetNetClassName() == "HV"
    def wanted(n):
        return any(fnmatch.fnmatchcase(n, p) for p in pats)
    routed = set(t.GetNetname() for t in b.GetTracks())
    cnt = 0
    for fp in b.GetFootprints():
        for p in fp.Pads():
            n = p.GetNetname()
            if not n or keep_hv(n) or wanted(n) or (n in routed and not n.startswith('GND')):
                continue
            p.SetNet(nonet)
            cnt += 1
    blanked = set()
    for fp in b.GetFootprints():
        for p in fp.Pads():
            pass
    keepn = set()
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname():
                keepn.add(p.GetNetname())
    rm = [t for t in b.GetTracks() if t.GetNetname() not in keepn]
    for t in rm:
        b.Delete(t)
    pcbnew.SaveBoard("/tmp/_export.kicad_pcb", b)
    b = pcbnew.LoadBoard("/tmp/_export.kicad_pcb")
    print("entfernte Fremdspuren:", len(rm))
    for t in b.GetTracks():
        t.SetLocked(True)
    import os
    if os.environ.get("IN1BLOCK"):
        zs = [z for z in b.Zones() if z.GetLayer() == pcbnew.In1_Cu and not z.GetIsRuleArea()]
        for z in zs:
            b.Remove(z)
        print("In1-Flaechen fuer Export entfernt:", len(zs))
        z = pcbnew.ZONE(b)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False)
        z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowFootprints(False)
        z.SetLayer(pcbnew.In1_Cu)
        ol = z.Outline(); ol.NewOutline()
        for x, y in ((-1, -1), (300, -1), (300, 200), (-1, 200)):
            ol.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
        b.Add(z)
    boxes = [tuple(map(float, bx.split(","))) for bx in filter(None, os.environ.get("KEEP", "").split(";"))]
    for fp in b.GetFootprints():          # NPTH-Bohrungen: 0,35 mm Kupferabstand zur Lochkante
        for pd in fp.Pads():
            if pd.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                bb = pd.GetBoundingBox(); e = 0.35
                boxes.append((pcbnew.ToMM(bb.GetX()) - e, pcbnew.ToMM(bb.GetY()) - e, pcbnew.ToMM(bb.GetRight()) + e, pcbnew.ToMM(bb.GetBottom()) + e))
    for x0, y0, x1, y1 in boxes:
        z = pcbnew.ZONE(b)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False)
        z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)
        if b.GetCopperLayerCount() >= 4: ls.AddLayer(pcbnew.In2_Cu)
        z.SetLayerSet(ls)
        ol = z.Outline(); ol.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            ol.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
        b.Add(z)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    print("ausgeblendete Pads:", cnt, "Export:", pcbnew.ExportSpecctraDSN(b, dsn))
else:
    sys.path.insert(0, __import__("os").path.dirname(__file__))
    import kilib
    ses = sys.argv[3]
    t = kilib.parse(open(ses).read())[0]

    def find(node, key):
        for e in node:
            if isinstance(e, list) and e and e[0] == key:
                yield e
    routes = next(find(t, "routes"))
    res = next(find(routes, "resolution"))
    scale = {"um": 1e-3, "mm": 1.0, "mil": 0.0254, "inch": 25.4}[res[1]] / float(res[2])
    def P(x, y):
        return pcbnew.VECTOR2I(pcbnew.FromMM(float(x) * scale), pcbnew.FromMM(-float(y) * scale))
    vsize = {}
    lib = next(find(routes, "library_out"), [])
    for ps in find(lib, "padstack"):
        name = kilib.unq(ps[1])
        for sh in find(ps, "shape"):
            c = sh[1]
            if c[0] == "circle":
                vsize[name] = float(c[2]) * scale
    old = [x for x in b.GetTracks() if x.GetClass() != "PCB_VIA"]
    keepv = set((x.GetPosition().x, x.GetPosition().y) for x in b.GetTracks() if x.GetClass() == "PCB_VIA")
    have = set()
    for x in old:
        s, e = x.GetStart(), x.GetEnd()
        have.add((x.GetNetname(), round(s.x / 5000), round(s.y / 5000), round(e.x / 5000), round(e.y / 5000)))
        have.add((x.GetNetname(), round(e.x / 5000), round(e.y / 5000), round(s.x / 5000), round(s.y / 5000)))
    nw = nv = 0
    layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu}
    for netn in find(next(find(routes, "network_out")), "net"):
        nname = kilib.unq(netn[1])
        ni = b.FindNet(nname)
        for w in find(netn, "wire"):
            path = next(find(w, "path"))
            lay, width = kilib.unq(path[1]), float(path[2]) * scale
            pts = path[3:]
            xy = [(pts[i], pts[i + 1]) for i in range(0, len(pts) - 1, 2)]
            for (x0, y0), (x1, y1) in zip(xy, xy[1:]):
                ps_, pe_ = P(x0, y0), P(x1, y1)
                if (nname, round(ps_.x / 5000), round(ps_.y / 5000), round(pe_.x / 5000), round(pe_.y / 5000)) in have:
                    continue
                tr = pcbnew.PCB_TRACK(b)
                tr.SetStart(ps_); tr.SetEnd(pe_)
                tr.SetWidth(pcbnew.FromMM(width)); tr.SetLayer(layers[lay]); tr.SetNet(ni); tr.SetLocked(True)
                b.Add(tr); nw += 1
        for v in find(netn, "via"):
            name = kilib.unq(v[1])
            pos = P(v[2], v[3])
            if any(abs(pos.x - k[0]) < 2000 and abs(pos.y - k[1]) < 2000 for k in keepv):
                continue
            via = pcbnew.PCB_VIA(b)
            via.SetPosition(pos)
            d = vsize.get(name, 0.6)
            via.SetWidth(pcbnew.FromMM(d))
            via.SetDrill(pcbnew.FromMM(0.4 if d >= 0.75 else 0.3))
            via.SetNet(ni); via.SetLocked(True)
            b.Add(via); nv += 1
    pcbnew.SaveBoard(bpath, b)
    print("Import: Segmente", nw, "Vias", nv, "vorher", len(old))
