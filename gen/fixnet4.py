"""THT-Pad A -> Innenlage (L-Form über Höhe Y) -> Via nahe SMD-Pad B -> kurze Bahn auf B-Seite zum Pad. DRC-geprüft."""
import sys, re, os, math, tempfile, pcbnew
from pcbnew import FromMM, VECTOR2I
pcb, ra, pa, rb, pb_, out = sys.argv[1:7]
b = pcbnew.LoadBoard(pcb)
def pad(r, n):
    return [p for p in b.FindFootprintByReference(r).Pads() if p.GetNumber() == n][0]
A, B = pad(ra, pa), pad(rb, pb_)
net = A.GetNet()
LB = pcbnew.B_Cu if B.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
def drc():
    t = tempfile.mktemp(); pcbnew.WriteDRCReport(b, t, pcbnew.EDA_UNITS_MILLIMETRES, True); s = open(t).read(); os.remove(t)
    return (len(re.findall(r"\[(clearance|hole_clearance|shorting_items|tracks_crossing|hole_to_hole)\]", s)),
            len(re.findall(r"\[unconnected_items\]", s)))
def T(p, q, L):
    t = pcbnew.PCB_TRACK(b); t.SetStart(p); t.SetEnd(q); t.SetWidth(FromMM(0.15)); t.SetLayer(L); t.SetNet(net); b.Add(t); return t
def V(p):
    v = pcbnew.PCB_VIA(b); v.SetPosition(p); v.SetWidth(FromMM(0.45)); v.SetDrill(FromMM(0.2)); v.SetNet(net); b.Add(v); return v
base = drc(); print("vorher", base)
PA, PB = A.GetPosition(), B.GetPosition()
vias = []
for d in (0.8, 1.0, 1.3, 1.6, 2.0):
    for k in range(16):
        a = k * math.pi / 8
        vias.append(VECTOR2I(int(PB.x + FromMM(d * math.cos(a))), int(PB.y + FromMM(d * math.sin(a)))))
Ys = [FromMM(100 + y / 10) for y in range(10, 350, 6)]
vias = [v for v in vias if (v.x - PB.x) * (PA.x - PB.x) > 0][:24]
for vb in vias:
    for L in (pcbnew.In2_Cu, pcbnew.In3_Cu):
        for Y in Ys:
            its = [T(PB, vb, LB), V(vb)]
            c1, c2 = VECTOR2I(PA.x, Y), VECTOR2I(vb.x, Y)
            its += [T(PA, c1, L), T(c1, c2, L), T(c2, vb, L)]
            pcbnew.ZONE_FILLER(b).Fill(b.Zones())
            c = drc()
            if c[0] <= base[0] and c[1] < base[1]:
                print("ok", c); b.Save(out); sys.exit(0)
            for i in its: b.Remove(i)
print("keine Lösung")
