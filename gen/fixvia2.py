"""Via (0.45/0.2) an Punkt x,y (Platinenkoordinaten) für Netz anlegen, ggf. mit kurzer Stichleitung; nur übernehmen, wenn DRC besser."""
import sys, math, re, os, tempfile, pcbnew
from pcbnew import FromMM, VECTOR2I
pcb, netname, x0, y0, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
layer = pcbnew.F_Cu if (len(sys.argv) > 6 and sys.argv[6] == "F") else pcbnew.B_Cu
b = pcbnew.LoadBoard(pcb)
net = b.FindNet(netname)
def drc():
    t = tempfile.mktemp(); pcbnew.WriteDRCReport(b, t, pcbnew.EDA_UNITS_MILLIMETRES, True); s = open(t).read(); os.remove(t)
    return (len(re.findall(r"\[(clearance|hole_clearance|shorting_items|tracks_crossing|copper_edge_clearance|hole_to_hole)\]", s)),
            len(re.findall(r"\[unconnected_items\]", s)))
base = drc(); print("vorher", base)
P = VECTOR2I(FromMM(x0), FromMM(y0))
for d in (0, 0.5, 0.7, 0.9, 1.1, 1.4):
    for k in range(1 if d == 0 else 16):
        a = k * math.pi / 8
        q = VECTOR2I(int(P.x + FromMM(d * math.cos(a))), int(P.y + FromMM(d * math.sin(a))))
        its = []
        if d:
            t = pcbnew.PCB_TRACK(b); t.SetStart(P); t.SetEnd(q); t.SetWidth(FromMM(0.15)); t.SetLayer(layer); t.SetNet(net); b.Add(t); its.append(t)
        v = pcbnew.PCB_VIA(b); v.SetPosition(q); v.SetWidth(FromMM(0.45)); v.SetDrill(FromMM(0.2)); v.SetNet(net); b.Add(v); its.append(v)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        c = drc()
        if c[0] <= base[0] and c[1] < base[1]:
            print("ok", d, k, c); b.Save(out); sys.exit(0)
        for i in its: b.Remove(i)
print("keine Lösung")
