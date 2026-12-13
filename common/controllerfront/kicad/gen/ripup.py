"""ripup.py <board> x0 y0 x1 y1 [nets...]: entfernt Leiterbahnen/Vias (ausser GND-Fanout) im Fenster bzw. der genannten Netze"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); x0, y0, x1, y1 = map(float, sys.argv[2:6]); nets = set(sys.argv[6:])
inside = lambda p: x0 <= pcbnew.ToMM(p.x) <= x1 and y0 <= pcbnew.ToMM(p.y) <= y1
rm = [t for t in b.GetTracks() if t.GetNetname() != "GND" and (t.GetNetname() in nets or inside(t.GetStart()) or inside(t.GetEnd()))]
for t in rm: b.Remove(t)
for z in list(b.Zones()):
    if z.GetZoneName().startswith("POUR"): b.Remove(z)
b.Save(sys.argv[1]); print("entfernt", len(rm))
