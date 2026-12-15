#!/usr/bin/env python3
"""Objekte der OpenKNX-Lichtmodule übersichtlich benennen und in feste Blöcke legen (nur eigene Applikation).

- Text "TW 1: Esstisch Helligkeit" statt "Esstisch: Helligkeit" bzw. "LED-TW 1: Helligkeit"
  (Art, Kanalnummer, Name, Objekt), Spalte Funktion "TW 1".
- Unsichtbares Reserve-Objekt am Blockende: Lichtkanäle 50 Objekte je Kanal, Lichtmanager 100.
  Die Nummern selbst stehen in LedDimmerCV12.xml (KoOffset).
- Mess- und Schutzobjekte der Kanäle (Leistung, Strom, Geräte-/Leuchtmittelschutz) genauso benannt.
- Hardware-Variante fest auf „Const. Voltage, REG, 12-fach mit Strommessung“ (in der ETS nur lesbar),
  damit Messungen, 12 Kanäle, Netzteilspannung und Temperatur ohne Einstellung zur Verfügung stehen.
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


# Mess- und Schutzobjekte (gemeinsamer Teil aller Kanalarten): "TW 1: Esstisch Leistung"
NAMEN = {"EK": "Einzelkanal", "TW": "TW", "RGB": "RGB", "RGBW": "RGBW", "RGBTW": "RGBTW"}
part = build / "OFM-LedModule/src/MeasureAndProtection.part.xml"
s = part.read_text(encoding="utf-8")
if MARK not in s:
    n = len(re.findall(r'Text="\{\{0:LED-%NAME% %C%\}\}:\s*', s))
    s = re.sub(r'Text="\{\{0:LED-%NAME% %C%\}\}:\s*([^"]*)"', r'Text="%NAME% %C%: {{0:}} \1"', s)
    s = re.sub(r'FunctionText="LED-%NAME% %C%: [^"]*"', 'FunctionText="%NAME% %C%"', s)
    part.write_text(s + "\n" + MARK + "\n", encoding="utf-8")
    print(f"ok  {part.name}: {n} Objekte benannt")
for kurz, lang in NAMEN.items():
    t = build / f"OFM-LedModule/src/{'Single' if kurz == 'EK' else kurz}.templ.xml"
    s = t.read_text(encoding="utf-8")
    s2 = re.sub(r'<op:param name="%NAME%" values?="' + kurz + '" />', f'<op:param name="%NAME%" value="{lang}" />', s)
    if s2 != s:
        t.write_text(s2, encoding="utf-8")

# Hardware-Variante fest: 6 = Const. Voltage, REG, 12-fach mit Strommessung
share = build / "OFM-LedModule/src/LedModule.share.xml"
s = share.read_text(encoding="utf-8")
if MARK not in s:
    s = re.sub(r'(<Parameter Id="%AID%_UP-%TT%00001" Name="HardwareVariant"[^>]*Value=")0(")', r"\g<1>6\2", s)
    s = s.replace('<ParameterRef Id="%AID%_UP-%TT%00001_R-%TT%0000101" RefId="%AID%_UP-%TT%00001" />',
                  '<ParameterRef Id="%AID%_UP-%TT%00001_R-%TT%0000101" RefId="%AID%_UP-%TT%00001" Access="Read" />')
    assert 'Value="6"' in s and 'Access="Read" />' in s
    share.write_text(s + "\n" + MARK + "\n", encoding="utf-8")
    print("ok  LedModule.share.xml: Hardware-Variante fest 12-fach mit Strommessung")
