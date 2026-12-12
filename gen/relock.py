"""Gesperrte Vorverlegungen aus dem Route-Board nach dem SES-Import wieder einsetzen."""
import sys, pcbnew
src, dst = sys.argv[1:3]
a = pcbnew.LoadBoard(src); b = pcbnew.LoadBoard(dst)
have = {(t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetLayer()) for t in b.GetTracks()}
n = 0
for t in a.GetTracks():
    if t.IsLocked() and t.GetClass() == "PCB_TRACK" and (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetLayer()) not in have:
        c = pcbnew.PCB_TRACK(b); c.SetStart(t.GetStart()); c.SetEnd(t.GetEnd()); c.SetWidth(t.GetWidth()); c.SetLayer(t.GetLayer())
        c.SetNet(b.FindNet(t.GetNetname())); c.SetLocked(True); b.Add(c); n += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(dst); print("wieder eingesetzt", n)
