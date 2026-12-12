import sys, re, os, tempfile, pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I
pcb = sys.argv[1]
b = pcbnew.LoadBoard(pcb)
NET, RA, PAN = (sys.argv[2:5] if len(sys.argv) > 4 else ("KNX_RX", "M101", "5"))
net = b.FindNet(NET)
v = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == NET][0]
P = [p for p in b.FindFootprintByReference(RA).Pads() if p.GetNumber() == PAN][0].GetPosition()
V = v.GetPosition()
def drc():
    t = tempfile.mktemp(); pcbnew.WriteDRCReport(b, t, pcbnew.EDA_UNITS_MILLIMETRES, False); s = open(t).read(); os.remove(t)
    return len(re.findall(r"\[(clearance|hole_clearance|shorting_items|tracks_crossing)\]", s))
base = drc()
for L in (pcbnew.In3_Cu, pcbnew.In2_Cu):
    for dy in [k / 10 for k in range(-30, 45, 2)]:
        Y = V.y + FromMM(dy)
        dx = abs(Y - P.y)
        pts = [V, VECTOR2I(V.x - FromMM(0.5), Y) if dy else V, VECTOR2I(P.x + dx, Y), P]
        its = []
        for a, c in zip(pts, pts[1:]):
            if a == c: continue
            t = pcbnew.PCB_TRACK(b); t.SetStart(a); t.SetEnd(c); t.SetWidth(FromMM(0.15)); t.SetLayer(L); t.SetNet(net); t.SetLocked(True); b.Add(t); its.append(t)
        if drc() <= base:
            v.SetLocked(True)
            for t in b.GetTracks():
                if t.GetNetname() == NET: t.SetLocked(True)
            print("ok", b.GetLayerName(L), dy); b.Save(pcb); sys.exit(0)
        for t in its: b.Remove(t)
print("keine Lösung")
