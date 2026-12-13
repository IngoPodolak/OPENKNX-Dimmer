"""Wert einzelner Bauteile in einer Platine setzen: setval.py platine REF_PREFIX wert"""
import sys, re, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); n = 0
for fp in b.GetFootprints():
    if re.fullmatch(sys.argv[2] + r"\d+", fp.GetReference()):
        fp.SetValue(sys.argv[3]); n += 1
b.Save(sys.argv[1]); print(n, "geändert")
