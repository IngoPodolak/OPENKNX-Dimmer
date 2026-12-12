"""Pads unterschiedlicher Netze, die näher als 0,2 mm beieinander liegen (gleiche Kupferlage)."""
import sys, pcbnew
from pcbnew import ToMM
b = pcbnew.LoadBoard(sys.argv[1])
pads = []
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox()
        ls = [l for l in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(l)]
        pads.append((f.GetReference(), p.GetNumber(), p.GetNetname(), ls,
                     ToMM(bb.GetX()), ToMM(bb.GetY()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())))
n = 0
for i in range(len(pads)):
    a = pads[i]
    for c in pads[i + 1:]:
        if a[0] == c[0] or (a[2] and a[2] == c[2]) or not set(a[3]) & set(c[3]):
            continue
        dx = max(c[4] - a[6], a[4] - c[6], 0)
        dy = max(c[5] - a[7], a[5] - c[7], 0)
        if max(dx, dy) < 0.2:
            n += 1
            print(f"{a[0]}.{a[1]} [{a[2]}] <-> {c[0]}.{c[1]} [{c[2]}]  Abstand {max(dx, dy):.2f}")
print("total", n)
