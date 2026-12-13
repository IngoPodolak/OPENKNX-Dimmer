"""Kleinste Kupferbreite jeder SF-Fläche auf In3 (nach Freistellung der Vias), waagerecht gemessen."""
import sys, pcbnew, collections, numpy as np
from PIL import Image, ImageDraw
b = pcbnew.LoadBoard(sys.argv[1]); S = 40
M = lambda v: pcbnew.ToMM(v) - 100
bb = b.GetBoardEdgesBoundingBox(); W = int(pcbnew.ToMM(bb.GetWidth()) * S) + 2; H = int(pcbnew.ToMM(bb.GetHeight()) * S) + 2
ims = {}
for z in b.Zones():
    if z.GetZoneName() != "SFLANE": continue
    n = z.GetNetname()
    im = ims.setdefault(n, Image.new("L", (W, H), 0)); d = ImageDraw.Draw(im)
    ps = z.GetFilledPolysList(pcbnew.In3_Cu)
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i); d.polygon([(M(o.CPoint(k).x) * S, M(o.CPoint(k).y) * S) for k in range(o.PointCount())], fill=255)
    for i in range(ps.OutlineCount()):
        for h in range(ps.HoleCount(i)):
            o = ps.Hole(i, h); d.polygon([(M(o.CPoint(k).x) * S, M(o.CPoint(k).y) * S) for k in range(o.PointCount())], fill=0)
for n in sorted(ims, key=lambda s: int(s[2:])):
    a = np.asarray(ims[n]) > 0
    rows = a.sum(axis=1) / S
    ys = np.nonzero(rows > 0)[0]
    y1, y2 = ys.min() + int(2.0 * S), ys.max() - int(2.0 * S)
    k = y1 + int(np.argmin(rows[y1:y2]))
    print(n, "kleinste Breite %.2f mm bei y=%.1f" % (rows[k], k / S))
