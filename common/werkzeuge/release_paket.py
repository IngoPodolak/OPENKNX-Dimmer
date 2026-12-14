#!/usr/bin/env python3
"""Release-Paket im OpenKNX-Format, für alle Geräte der Familie gleich.

Ergebnis in <ziel>/:
  <KÜRZEL>-<Gerät>-<Version>.zip   Paket wie bei OpenKNX-Releases (Firmware, ETS-Daten, Skripte, Liesmich)
  <KÜRZEL>-<Gerät>-<Version>.uf2   dieselbe Firmware einzeln (zum Kopieren auf das Laufwerk RPI-RP2)

Aufbau des Pakets:
  Liesmich.txt
  Firmware/<KÜRZEL>/firmware-<KÜRZEL>.uf2, USB-Upload-Firmware.ps1
  ETS-Applikation/Build-knxprod.ps1
  data/<App>.xml, <App>.baggages/, content.xml, Upload-Firmware-Generic-RP2040.ps1, dependencies.txt

Aufruf:
  python3 release_paket.py --kuerzel SA-12 --geraet Schaltaktor --version 1.0.0 --uf2 firmware.uf2 \
      --xml Schaltaktor12.debug.xml --app Schaltaktor12 --baggages Schaltaktor12.baggages \
      --ogm <Pfad zu OGM-Common> [--deps dependencies.txt] --ziel firmware/release
"""
import argparse
import shutil
import tempfile
import zipfile
from pathlib import Path

LIESMICH = """{geraet} {kuerzel} - KNX-Firmware und ETS-Applikation (OpenKNX), Version {version}
{strich}

Das Paket besteht aus zwei Teilen: der Firmware fuer das Geraet und den Daten, aus denen auf
einem Windows-Rechner mit installierter ETS (5 oder 6) die Produktdatenbank (knxprod) entsteht.

Vorher einmalig: die OpenKNX-Tools installieren (mindestens Version 4.3.11)
    https://github.com/OpenKNX/OpenKNXproducer/releases
    Zip entpacken, Rechtsklick auf Install-OpenKNX-Tools.ps1 -> "Mit PowerShell ausfuehren".

1. Produktdatenbank erzeugen
    - Ordner ETS-Applikation oeffnen
    - Rechtsklick auf Build-knxprod.ps1 -> "Mit PowerShell ausfuehren"
    - Es entsteht {app}.knxprod. Diese Datei in der ETS im Katalog importieren.
      Produkt in der ETS: "{produkt}", Applikation "{appname}".

2. Firmware auf das Geraet laden (USB-C an der Front)
    - Ordner Firmware\\{kuerzel} oeffnen
    - Geraet per USB anschliessen (nur ein OpenKNX-Geraet gleichzeitig)
    - Rechtsklick auf USB-Upload-Firmware.ps1 -> "Mit PowerShell ausfuehren"
    Ohne Skript geht es auch: beim Einstecken die BOOT-Taste halten, dann erscheint das Laufwerk
    RPI-RP2; die Datei firmware-{kuerzel}.uf2 darauf kopieren.

3. In der ETS wie gewohnt: physikalische Adresse programmieren (PROG-Taste), parametrieren,
   Applikation programmieren.

Meldet PowerShell, dass Skripte nicht ausgefuehrt werden duerfen: PowerShell oeffnen und
    PowerShell.exe -ExecutionPolicy Bypass -File .\\Build-knxprod.ps1
aufrufen (entsprechend fuer das Upload-Skript).

Entwicklungsstand: an der Hardware noch nicht erprobt. Kein zertifiziertes Geraet.
"""


def main():
    a = argparse.ArgumentParser()
    for k in ("kuerzel", "geraet", "version", "uf2", "xml", "app", "baggages", "ogm", "ziel"):
        a.add_argument(f"--{k}", required=True)
    a.add_argument("--deps")
    o = a.parse_args()
    name = f"{o.kuerzel}-{o.geraet.replace(' ', '-')}-{o.version}"
    ziel = Path(o.ziel)
    ziel.mkdir(parents=True, exist_ok=True)
    fw = f"firmware-{o.kuerzel}.uf2"
    wieder = Path(o.ogm) / "scripts/setup/reusable"
    with tempfile.TemporaryDirectory() as t:
        r = Path(t)
        (r / "Firmware" / o.kuerzel).mkdir(parents=True)
        (r / "ETS-Applikation").mkdir()
        (r / "data").mkdir()
        shutil.copy(o.uf2, r / "Firmware" / o.kuerzel / fw)
        (r / "Firmware" / o.kuerzel / "USB-Upload-Firmware.ps1").write_text(f"../../data/Upload-Firmware-Generic-RP2040.ps1 {fw}\n")
        shutil.copy(wieder / "Build-knxprod.ps1", r / "ETS-Applikation")
        shutil.copy(wieder / "data" / "Upload-Firmware-Generic-RP2040.ps1", r / "data")
        shutil.copy(o.xml, r / "data" / f"{o.app}.xml")
        shutil.copytree(o.baggages, r / "data" / f"{o.app}.baggages")
        if o.deps:
            shutil.copy(o.deps, r / "data" / "dependencies.txt")
        (r / "data" / "content.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n<Content>\n'
            f'    <ETSapp Name="{o.app}" XmlFile="{o.app}.xml" />\n    <Products>\n'
            f'         <Product Name="{o.kuerzel}" Firmware="../Firmware/{o.kuerzel}/{fw}" Processor="RP2040" />\n'
            '    </Products>\n</Content>\n', encoding="utf-8")
        produkt = f"{o.geraet} {o.kuerzel}"
        txt = LIESMICH.format(geraet=o.geraet, kuerzel=o.kuerzel, version=o.version, app=o.app, produkt=produkt,
                              appname=f"{o.kuerzel}-{o.geraet.replace(' ', '-')}", strich="=" * 80)
        (r / "Liesmich.txt").write_text(txt.replace("\n", "\r\n"), encoding="utf-8")
        zp = ziel / f"{name}.zip"
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(r.rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(r))
    shutil.copy(o.uf2, ziel / f"{name}.uf2")
    print("fertig:", zp, ziel / f"{name}.uf2")


if __name__ == "__main__":
    main()
