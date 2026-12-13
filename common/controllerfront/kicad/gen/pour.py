"""GND-Flaechen einfuegen: pour.py <board> NET:x0,y0,x1,y1 [...]"""
import sys, pcbnew
bp = sys.argv[1]
b = pcbnew.LoadBoard(bp)
b.SynchronizeNetsAndNetClasses(True)
have = [z for z in b.Zones() if z.GetZoneName().startswith("POUR_")]
for spec in ([] if have else sys.argv[2:]):
    net, box = spec.split(":")
    x0, y0, x1, y1 = map(float, box.split(","))
    lays = (pcbnew.In2_Cu,) if net == "+3V3" else (pcbnew.F_Cu, pcbnew.B_Cu)
    for lay in lays:
        z = pcbnew.ZONE(b)
        z.SetLayer(lay)
        z.SetNet(b.FindNet(net))
        z.SetZoneName("POUR_" + net)
        ol = z.Outline(); ol.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            ol.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
        z.SetLocalClearance(pcbnew.FromMM(0.25))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetThermalReliefGap(pcbnew.FromMM(0.3))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetAssignedPriority(0)
        b.Add(z)
for z in b.Zones(): z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
b.BuildConnectivity()
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(bp, b)
print("Flaechen:", len([z for z in b.Zones() if z.GetZoneName().startswith("POUR_")]))
# Inseln ohne Anbindung selbst entfernen (Filler im Skriptbetrieb laesst sie stehen)
b = pcbnew.LoadBoard(bp)
anchors = {}
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        anchors.setdefault(t.GetNetname(), []).append((t.GetPosition(), None))
    else:
        anchors.setdefault(t.GetNetname(), []).append((t.GetStart(), t.GetLayer())); anchors[t.GetNetname()].append((t.GetEnd(), t.GetLayer()))
for fp in b.GetFootprints():
    for p in fp.Pads():
        anchors.setdefault(p.GetNetname(), []).append((p.GetPosition(), None if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else p.GetLayer()))
removed = 0
for z in b.Zones():
    if not z.GetZoneName().startswith("POUR_"): continue
    for lay in z.GetLayerSet().Seq():
        fp = z.GetFilledPolysList(lay)
        keep = pcbnew.SHAPE_POLY_SET()
        for i in range(fp.OutlineCount()):
            one = pcbnew.SHAPE_POLY_SET(); one.AddOutline(fp.Outline(i))
            for h in range(fp.HoleCount(i)): one.AddHole(fp.Hole(i, h))
            if any((l is None or l == lay) and one.Contains(pcbnew.VECTOR2I(pt.x, pt.y)) for pt, l in anchors.get(z.GetNetname(), [])):
                keep.AddOutline(fp.Outline(i))
                for h in range(fp.HoleCount(i)): keep.AddHole(fp.Hole(i, h), keep.OutlineCount() - 1)
            else:
                removed += 1
        z.SetFilledPolysList(lay, keep)
pcbnew.SaveBoard(bp, b)
print("Inseln entfernt:", removed)
