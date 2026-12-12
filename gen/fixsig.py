"""Signal Pad A <-> Pad B nachverlegen: je ein Stich-Via an SMD-Pads, dann Innenlage (L-Form oder Z-Form). DRC-geprüft."""
import sys, re, os, math, tempfile, pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I
pcb, ra, pa, rb, pb_, out = sys.argv[1:7]
b = pcbnew.LoadBoard(pcb)
def pad(r, n): return [p for p in b.FindFootprintByReference(r).Pads() if p.GetNumber() == n][0]
A, B = pad(ra, pa), pad(rb, pb_); net = A.GetNet()
def drc():
    t = tempfile.mktemp(); pcbnew.WriteDRCReport(b, t, pcbnew.EDA_UNITS_MILLIMETRES, False); s = open(t).read(); os.remove(t)
    return (len(re.findall(r"\[(clearance|hole_clearance|shorting_items|tracks_crossing|hole_to_hole)\]", s)), len(re.findall(r"\[unconnected_items\]", s)))
def T(p, q, L):
    t = pcbnew.PCB_TRACK(b); t.SetStart(p); t.SetEnd(q); t.SetWidth(FromMM(0.15)); t.SetLayer(L); t.SetNet(net); b.Add(t); return t
def V(p):
    v = pcbnew.PCB_VIA(b); v.SetPosition(p); v.SetWidth(FromMM(0.45)); v.SetDrill(FromMM(0.2)); v.SetNet(net); b.Add(v); return v
base = drc(); print("vorher", base)
def anchor(P, other):
    if P.GetAttribute() == pcbnew.PAD_ATTRIB_PTH: return P.GetPosition(), []
    L = pcbnew.B_Cu if P.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
    c = P.GetPosition(); o = other.GetPosition()
    ang0 = math.atan2(o.y - c.y, o.x - c.x)
    for d in (0.7, 0.9, 1.1, 1.4, 1.8, 2.2):
        for k in sorted(range(16), key=lambda k: abs(((k * math.pi / 8 - ang0 + math.pi) % (2 * math.pi)) - math.pi)):
            a = k * math.pi / 8
            q = VECTOR2I(int(c.x + FromMM(d * math.cos(a))), int(c.y + FromMM(d * math.sin(a))))
            its = [T(c, q, L), V(q)]
            if drc()[0] <= base[0]: return q, its
            for i in its: b.Remove(i)
    return None, []
va, ia = anchor(A, B); print("A", va is not None)
vb, ib = anchor(B, A); print("B", vb is not None)
if va is None or vb is None: print("keine Lösung"); sys.exit(1)
paths = [[va, VECTOR2I(va.x, vb.y), vb], [va, VECTOR2I(vb.x, va.y), vb], [va, vb]]
for Y in [FromMM(100 + y / 10) for y in range(10, 350, 5)]:
    paths.append([va, VECTOR2I(va.x, Y), VECTOR2I(vb.x, Y), vb])
for L in (pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu):
    for pts in paths:
        its = [T(p, q, L) for p, q in zip(pts, pts[1:]) if p != q]
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        r = drc()
        if r[0] <= base[0] and r[1] < base[1]:
            print("ok", b.GetLayerName(L), r); b.Save(out); sys.exit(0)
        for i in its: b.Remove(i)
print("keine Lösung")
