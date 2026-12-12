"""Einzelnen Pad per kurzer Leitung + Via an eine Innenlagenfläche anbinden (Nacharbeit nach dem Autorouter)."""
import sys, math, pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I
pcb, ref, padnum, out = sys.argv[1:5]
b = pcbnew.LoadBoard(pcb)
f = b.FindFootprintByReference(ref)
pad = [p for p in f.Pads() if p.GetNumber() == padnum][0]
net = pad.GetNet()
P = pad.GetPosition()
L = pcbnew.B_Cu if pad.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
def count_clear():
    import tempfile, os
    t = tempfile.mktemp(suffix=".txt")
    pcbnew.WriteDRCReport(b, t, pcbnew.EDA_UNITS_MILLIMETRES, True)
    s = open(t).read(); os.remove(t)
    import re
    return len(re.findall(r"\[(clearance|hole_clearance|shorting_items|tracks_crossing|copper_edge_clearance)\]", s)), \
           len(re.findall(r"\[unconnected_items\]", s))
base = count_clear()
print("vorher", base)
for d in (0.9, 1.2, 1.6, 2.0):
    for k in range(16):
        a = k * math.pi / 8
        x, y = P.x + FromMM(d * math.cos(a)), P.y + FromMM(d * math.sin(a))
        tr = pcbnew.PCB_TRACK(b); tr.SetStart(P); tr.SetEnd(VECTOR2I(int(x), int(y))); tr.SetWidth(FromMM(0.2)); tr.SetLayer(L); tr.SetNet(net); b.Add(tr)
        v = pcbnew.PCB_VIA(b); v.SetPosition(VECTOR2I(int(x), int(y))); v.SetWidth(FromMM(0.55)); v.SetDrill(FromMM(0.3)); v.SetNet(net); b.Add(v)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        c = count_clear()
        if c[0] <= base[0] and c[1] < base[1]:
            print("ok", round(d, 1), k, c)
            b.Save(out)
            sys.exit(0)
        b.Remove(tr); b.Remove(v)
print("keine Lösung")
