import sys, re, os, tempfile, pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I
pcb, out, NET, RA, PAN, RB, PBN = sys.argv[1:8]
b = pcbnew.LoadBoard(pcb)
net = b.FindNet(NET)
PB = [p for p in b.FindFootprintByReference(RB).Pads() if p.GetNumber() == PBN][0].GetPosition()
PA = [p for p in b.FindFootprintByReference(RA).Pads() if p.GetNumber() == PAN][0].GetPosition()
def drc():
    t = tempfile.mktemp(); pcbnew.WriteDRCReport(b, t, pcbnew.EDA_UNITS_MILLIMETRES, False); s = open(t).read(); os.remove(t)
    return (len(re.findall(r"\[(clearance|hole_clearance|shorting_items|tracks_crossing|hole_to_hole)\]", s)), len(re.findall(r"\[unconnected_items\]", s)))
def T(p, q, L):
    t = pcbnew.PCB_TRACK(b); t.SetStart(p); t.SetEnd(q); t.SetWidth(FromMM(0.15)); t.SetLayer(L); t.SetNet(net); b.Add(t); return t
base = drc(); print("vorher", base)
I4 = pcbnew.In4_Cu
for d in [k / 10 for k in range(7, 45, 1)]:
    for dy in (0, -0.4, 0.4, -0.8, 0.8):
        vb = VECTOR2I(PB.x - FromMM(d), PB.y + FromMM(dy))
        its = []
        if dy:
            k = VECTOR2I(PB.x - FromMM(0.6), PB.y)
            its += [T(PB, k, pcbnew.B_Cu), T(k, VECTOR2I(k.x - abs(FromMM(dy)), vb.y), pcbnew.B_Cu), T(VECTOR2I(k.x - abs(FromMM(dy)), vb.y), vb, pcbnew.B_Cu)]
        else:
            its.append(T(PB, vb, pcbnew.B_Cu))
        v = pcbnew.PCB_VIA(b); v.SetPosition(vb); v.SetWidth(FromMM(0.45)); v.SetDrill(FromMM(0.2)); v.SetNet(net); b.Add(v); its.append(v)
        dx = abs(vb.y - PA.y)
        c = VECTOR2I(PA.x + dx, vb.y)
        its += [T(vb, c, I4), T(c, PA, I4)]
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        r = drc()
        if r[0] <= base[0] and r[1] < base[1]:
            print("ok", d, dy, r); b.Save(out); sys.exit(0)
        for i in its: b.Remove(i)
print("keine Lösung")
