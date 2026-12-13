"""Handkorrekturen: hand.py ein aus  Befehle…   (Koordinaten in Platinen-mm ohne den 100-mm-Versatz)
  t:NETZ:LAGE:x1,y1,x2,y2[,...]   Bahnzug      v:NETZ:x,y   Via      r:NETZ:LAGE:x,y   Bahnstück mit Endpunkt dort entfernen (LAGE=V für Via)"""
import sys, pcbnew, tempfile, re
src, out = sys.argv[1:3]
b = pcbnew.LoadBoard(src); MM = lambda v: pcbnew.FromMM(float(v) + 100.0)
LN = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu, "I2": pcbnew.In2_Cu}
for op in sys.argv[3:]:
    k, *a = op.split(":")
    net = b.FindNet(a[0]); assert net, a[0]
    if k == "t":
        c = [float(v) for v in a[2].split(",")]
        for i in range(0, len(c) - 2, 2):
            t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(c[i]), MM(c[i + 1]))); t.SetEnd(pcbnew.VECTOR2I(MM(c[i + 2]), MM(c[i + 3])))
            t.SetWidth(pcbnew.FromMM(0.2)); t.SetLayer(LN[a[1]]); t.SetNet(net); b.Add(t)
    elif k == "v":
        x, y = a[1].split(",")
        v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); v.SetWidth(pcbnew.FromMM(0.45)); v.SetDrill(pcbnew.FromMM(0.2)); v.SetNet(net); b.Add(v)
    elif k == "r":
        x, y = [float(v) for v in a[2].split(",")]; n = 0; kill = []
        for t in list(b.GetTracks()):
            if t.GetNetname() != a[0]:
                continue
            isv = t.GetClass() == "PCB_VIA"
            if isv != (a[1] == "V") or (not isv and t.GetLayer() != LN[a[1]]):
                continue
            pts = [(t.GetPosition().x, t.GetPosition().y)] if isv else [(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)]
            if any(abs(pcbnew.ToMM(qx) - 100 - x) < 0.03 and abs(pcbnew.ToMM(qy) - 100 - y) < 0.03 for qx, qy in pts):
                kill.append(t)
        for t in kill:
            b.Remove(t); n += 1
        _tmp = tempfile.mktemp(suffix=".kicad_pcb"); b.Save(_tmp); b = pcbnew.LoadBoard(_tmp)   # sonst liefert GetTracks() danach unbrauchbare Objekte
        print("entfernt", n, op)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
t = tempfile.mktemp(); pcbnew.WriteDRCReport(b, t, pcbnew.EDA_UNITS_MILLIMETRES, True); s = open(t).read()
bad = [blk for blk in s.split("\n[")[1:] if blk.startswith(("clearance", "hole_clearance", "shorting_items", "tracks_crossing", "hole_to_hole", "copper_edge", "items_not"))]
un = [blk for blk in s.split("\n[")[1:] if blk.startswith("unconnected")]
print("Abstandsfehler", len(bad), "offen", len(un))
for blk in bad[:6]:
    print("  !", " | ".join(l.strip()[:80] for l in blk.split("\n")[:4] if "Rule" not in l))
for blk in un:
    print("  o", " | ".join(l.strip()[:70] for l in blk.split("\n")[2:4]))
