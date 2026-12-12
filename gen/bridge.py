"""Verbindet Inseln eines Netzes: kurze gerade Bahn (F/B/In2/In3) zwischen Via/Pad der Insel und Via/Pad der Hauptfläche, DRC-geprüft."""
import sys, re, os, math, tempfile, pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I
pcb, netname, x, y, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
b = pcbnew.LoadBoard(pcb); net = b.FindNet(netname)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
def drc():
    t = tempfile.mktemp(); pcbnew.WriteDRCReport(b, t, pcbnew.EDA_UNITS_MILLIMETRES, False); s = open(t).read(); os.remove(t)
    return (len(re.findall(r"\[(clearance|hole_clearance|shorting_items|tracks_crossing|hole_to_hole)\]", s)), len(re.findall(r"\[unconnected_items\]", s)))
base = drc(); print("vorher", base)
P = VECTOR2I(FromMM(x), FromMM(y))
cands = [t.GetPosition() for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == netname]
cands += [p.GetPosition() for p in b.GetPads() if p.GetNetname() == netname]
cands = sorted([c for c in cands if c != P], key=lambda c: (c.x - P.x) ** 2 + (c.y - P.y) ** 2)[:25]
for c in cands:
    for L in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu):
        for mid in (None, VECTOR2I(P.x, c.y), VECTOR2I(c.x, P.y)):
            pts = [P, c] if mid is None else [P, mid, c]
            its = []
            for a, q in zip(pts, pts[1:]):
                t = pcbnew.PCB_TRACK(b); t.SetStart(a); t.SetEnd(q); t.SetWidth(FromMM(0.2)); t.SetLayer(L); t.SetNet(net); b.Add(t); its.append(t)
            pcbnew.ZONE_FILLER(b).Fill(b.Zones())
            r = drc()
            if r[0] <= base[0] and r[1] < base[1]:
                print("ok", b.GetLayerName(L), round(ToMM(c.x), 2), round(ToMM(c.y), 2), r); b.Save(out); sys.exit(0)
            for t in its: b.Remove(t)
print("keine Lösung")
