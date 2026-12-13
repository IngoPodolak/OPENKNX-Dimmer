"""Breite SF-Bahnen auf In3 in gefüllte Flächen umwandeln: Durchkontaktierungen anderer Netze werden dann
automatisch freigestellt (höchstens eine je Bahnquerschnitt, das stellt der Verleger sicher)."""
import sys, math, pcbnew
src, out = sys.argv[1:3]
b = pcbnew.LoadBoard(src)
MM = pcbnew.FromMM
n = 0; seen = set()
for t in list(b.GetTracks()):
    if t.GetClass() != "PCB_TRACK" or t.GetLayer() != pcbnew.In3_Cu:
        continue
    if not t.GetNetname().startswith("SF") or pcbnew.ToMM(t.GetWidth()) < 3.0:
        continue
    x1, y1, x2, y2 = [pcbnew.ToMM(v) for v in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)]
    r = pcbnew.ToMM(t.GetWidth()) / 2
    k_ = (t.GetNetname(), round(x1, 2), round(y1, 2), round(x2, 2), round(y2, 2))
    if k_ in seen or (k_[0], k_[3], k_[4], k_[1], k_[2]) in seen:
        b.Remove(t); continue
    seen.add(k_)
    a = math.atan2(y2 - y1, x2 - x1)
    pts = []
    for k in range(9):                       # Kappe am Ende
        w = a - math.pi / 2 + math.pi * k / 8
        pts.append((x2 + r * math.cos(w), y2 + r * math.sin(w)))
    for k in range(9):                       # Kappe am Anfang
        w = a + math.pi / 2 + math.pi * k / 8
        pts.append((x1 + r * math.cos(w), y1 + r * math.sin(w)))
    z = pcbnew.ZONE(b)
    z.SetLayer(pcbnew.In3_Cu); z.SetNet(t.GetNet())
    o = z.Outline(); o.NewOutline()
    for x, y in pts:
        o.Append(MM(float(x)), MM(float(y)))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetMinThickness(MM(0.25)); z.SetLocalClearance(MM(0.15))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    z.SetAssignedPriority(8); z.SetZoneName("SFLANE")
    b.Add(z); b.Remove(t); n += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
print("umgewandelt:", n)
