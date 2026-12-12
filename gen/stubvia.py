"""Kurzstich + Via an SMD-Pad setzen (ohne Verbindungsziel), nur wenn kein neuer Abstandsfehler."""
import sys, math, re, os, tempfile, pcbnew
from pcbnew import FromMM, VECTOR2I
pcb, ref, num, out = sys.argv[1:5]
dirs = [float(a) for a in sys.argv[5].split(",")] if len(sys.argv) > 5 else list(range(0, 360, 23))
b = pcbnew.LoadBoard(pcb)
P = [p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == num][0]
net = P.GetNet(); L = pcbnew.B_Cu if P.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
def drc():
    t = tempfile.mktemp(); pcbnew.WriteDRCReport(b, t, pcbnew.EDA_UNITS_MILLIMETRES, False); s = open(t).read(); os.remove(t)
    return len(re.findall(r"\[(clearance|hole_clearance|shorting_items|tracks_crossing|hole_to_hole)\]", s))
base = drc()
c0 = P.GetPosition()
for d in (0.7, 0.9, 1.1, 1.4, 1.8):
    for a in dirs:
        q = VECTOR2I(int(c0.x + FromMM(d * math.cos(math.radians(a)))), int(c0.y + FromMM(d * math.sin(math.radians(a)))))
        t = pcbnew.PCB_TRACK(b); t.SetStart(c0); t.SetEnd(q); t.SetWidth(FromMM(0.15)); t.SetLayer(L); t.SetNet(net); b.Add(t)
        v = pcbnew.PCB_VIA(b); v.SetPosition(q); v.SetWidth(FromMM(0.45)); v.SetDrill(FromMM(0.2)); v.SetNet(net); b.Add(v)
        if drc() <= base:
            print("ok", d, a); b.Save(out); sys.exit(0)
        b.Remove(t); b.Remove(v)
print("keine Lösung")
