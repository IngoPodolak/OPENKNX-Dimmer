"""Verlegte (nicht feste) Signalbahnen in einem Bereich entfernen, damit sie in anderer Reihenfolge neu verlegt werden."""
import sys, pcbnew
src, fixedref, out, x1, y1, x2, y2 = sys.argv[1:8]
x1, y1, x2, y2 = [float(v) for v in (x1, y1, x2, y2)]
PROTECT = {"GND", "+24V", "KNX-", "+3V3", "+5V", "+12V", "DRV_EN", "OC_RESET", "OC_REF", "V24L", "VIN-"}
def tkey(t):
    if t.GetClass() == "PCB_VIA":
        return ("v", round(t.GetPosition().x / 5000), round(t.GetPosition().y / 5000))
    a = (round(t.GetStart().x / 5000), round(t.GetStart().y / 5000)); c = (round(t.GetEnd().x / 5000), round(t.GetEnd().y / 5000))
    return ("t", t.GetLayer(), min(a, c), max(a, c))
FIXED = {tkey(t) for t in pcbnew.LoadBoard(fixedref).GetTracks()}
b = pcbnew.LoadBoard(src)
def inbox(p):
    return x1 <= pcbnew.ToMM(p.x) <= x2 and y1 <= pcbnew.ToMM(p.y) <= y2
n = 0; nets = set()
for t in list(b.GetTracks()):
    if tkey(t) in FIXED or t.GetNetname() in PROTECT:
        continue
    if inbox(t.GetStart()) or inbox(t.GetEnd()):
        b.Remove(t); n += 1; nets.add(t.GetNetname())
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
print("entfernt", n, "Stücke aus", len(nets), "Netzen")
