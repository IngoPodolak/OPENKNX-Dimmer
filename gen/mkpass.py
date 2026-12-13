"""Zwischenstand für einen weiteren Verlege-Durchlauf: Route-Board + SES, doppelte Vias (< 0,05 mm) entfernen."""
import sys, os, pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ses import import_ses
pre, ses, out = sys.argv[1:4]
b = pcbnew.LoadBoard(pre)
print("SES", import_ses(b, ses, dedupe=True))
seen = {}; rm = []
for t in list(b.GetTracks()):
    if t.GetClass() == "PCB_VIA":
        k = (t.GetPosition().x // 100000, t.GetPosition().y // 100000)
        hit = False
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                o = seen.get((k[0] + dx, k[1] + dy))
                if o is not None and abs(o.GetPosition().x - t.GetPosition().x) < 50000 and abs(o.GetPosition().y - t.GetPosition().y) < 50000:
                    hit = True
        if hit: rm.append(t)
        else: seen[k] = t
    else:
        a = (t.GetStart().x // 2000, t.GetStart().y // 2000); c = (t.GetEnd().x // 2000, t.GetEnd().y // 2000)
        k = ("t", t.GetLayer(), min(a, c), max(a, c))
        if k in seen: rm.append(t)
        else: seen[k] = t
for v in rm:
    b.Remove(v)
print("doppelte Vias/Bahnen entfernt", len(rm))
b.Save(out)
