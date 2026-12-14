#!/usr/bin/env python3
"""Objekte der OpenKNX-Lichtmodule übersichtlich benennen und in feste Blöcke legen (nur eigene Applikation).

- Text "TW 1: Esstisch Helligkeit" statt "Esstisch: Helligkeit" bzw. "LED-TW 1: Helligkeit"
  (Art, Kanalnummer, Name, Objekt), Spalte Funktion "TW 1".
- Unsichtbares Reserve-Objekt am Blockende: Lichtkanäle 50 Objekte je Kanal, Lichtmanager 100.
  Die Nummern selbst stehen in LedDimmerCV12.xml (KoOffset).
Aufruf (setup.sh):  python3 led_objekte.py <build-Ordner>
"""
import re
import sys
from pathlib import Path

build = Path(sys.argv[1])
MARK = "<!-- led_objekte.py -->"
FILES = [
    (build / "OFM-LedModule/src/Single.templ.xml", "LED-EK", "Einzelkanal", 49),
    (build / "OFM-LedModule/src/TW.templ.xml", "LED-TW", "TW", 49),
    (build / "OFM-LedModule/src/RGB.templ.xml", "LED-RGB", "RGB", 49),
    (build / "OFM-LedModule/src/RGBW.templ.xml", "LED-RGBW", "RGBW", 49),
    (build / "OFM-LedModule/src/RGBTW.templ.xml", "LED-RGBTW", "RGBTW", 49),
    (build / "OFM-LedModule/src/CentralObject.templ.xml", "LED-Zentral", "Zentral", 49),
    (build / "OFM-LightManager/src/LightManagerModule.templ.xml", "LM", "Lichtmanager", 99),
]
for path, old, new, last in FILES:
    s = path.read_text(encoding="utf-8")
    if MARK in s:
        continue
    txt = re.compile(r'\bText="\{\{0:' + re.escape(old) + r' %C%\}\}:\s*([^"]*)"')
    n = 0
    def ref(m):
        global n
        el = m.group(0)
        t = txt.search(el)
        if not t:
            return el
        n += 1
        el = re.sub(r'\s+FunctionText="[^"]*"', "", el)
        return txt.sub(f'Text="{new} %C%: {{{{0:}}}} {t.group(1).strip()}" FunctionText="{new} %C%"', el)
    s = re.sub(r"<ComObjectRef\s[^>]*>", ref, s)
    assert n > 0, (path, n)
    i = s.index("<ComObjectTable>") + len("<ComObjectTable>")
    s = (s[:i] + f'\n{MARK}<ComObject Id="%AID%_O-%TT%%CC%999" Name="Ch%C%Reserve" Text="Reserve" Number="%K{last}%" FunctionText="Reserve" '
         'ObjectSize="1 Bit" ReadFlag="Disabled" WriteFlag="Disabled" CommunicationFlag="Disabled" TransmitFlag="Disabled" '
         'UpdateFlag="Disabled" ReadOnInitFlag="Disabled" DatapointType="DPST-1-1" />' + s[i:])
    path.write_text(s, encoding="utf-8")
    print(f"ok  {path.name}: {n} Objekte benannt, Block {last + 1}")
