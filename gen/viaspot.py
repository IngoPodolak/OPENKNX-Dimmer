"""Freie Via-Plätze suchen: viaspot.py platine x1 y1 x2 y2 [netz]  -> Liste möglicher Mittelpunkte (Raster 0,05)"""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); x1, y1, x2, y2 = [float(v) for v in sys.argv[2:6]]; net = sys.argv[6] if len(sys.argv) > 6 else "GND"
M = lambda v: pcbnew.ToMM(v) - 100
R = 0.225; C = 0.155
def dseg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)
obs = []
for t in b.GetTracks():
    if t.GetNetname() == net: continue
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition(); obs.append((M(p.x), M(p.y), M(p.x), M(p.y), pcbnew.ToMM(t.GetWidth()) / 2 + 0.05))
    else:
        if pcbnew.ToMM(t.GetWidth()) > 3 and t.GetLayer() == pcbnew.In3_Cu: continue
        obs.append((M(t.GetStart().x), M(t.GetStart().y), M(t.GetEnd().x), M(t.GetEnd().y), pcbnew.ToMM(t.GetWidth()) / 2))
rects = []
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() == net: continue
        r = p.GetBoundingBox(); rects.append((M(r.GetX()), M(r.GetY()), M(r.GetRight()), M(r.GetBottom())))
obs = [o for o in obs if min(o[0], o[2]) < x2 + 2 and max(o[0], o[2]) > x1 - 2 and min(o[1], o[3]) < y2 + 2 and max(o[1], o[3]) > y1 - 2]
res = []
y = y1
while y <= y2 + 1e-6:
    x = x1
    while x <= x2 + 1e-6:
        ok = all(dseg(x, y, *o[:4]) >= o[4] + R + C for o in obs) and all(math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3])) >= R + C for r in rects)
        if ok: res.append((round(x, 2), round(y, 2)))
        x += 0.05
    y += 0.05
print(len(res)); print(res[:400])
