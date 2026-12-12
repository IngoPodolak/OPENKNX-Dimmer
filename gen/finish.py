"""SES importieren, Flächen füllen, DRC schreiben."""
import os
import sys, pcbnew
pre, ses, out, rep = sys.argv[1:5]
b = pcbnew.LoadBoard(pre)
for z in list(b.Zones()):
    if z.GetIsRuleArea() and not z.GetZoneName().startswith("KEEP"):
        b.Remove(z)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ses import import_ses
print("SES", import_ses(b, ses, dedupe=True))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.WriteDRCReport(b, rep, pcbnew.EDA_UNITS_MILLIMETRES, True)
b.Save(out)
