# Varianten ableiten

Alles wird aus Python erzeugt. Eine Variante ist eine Kopie dieses Repos (oder ein Unterordner) mit geänderten Parametern. Die Werkzeuge bleiben gleich.

## Was liegt wo

| Datei | Inhalt | typische Änderung für Varianten |
| --- | --- | --- |
| `gen/design.py` | Netzliste: alle Bauteile mit Footprint, LCSC-Nummer und Pin → Netz | Kanalzahl, Bauteile, Strom (Shunt, MOSFET, Sicherung) |
| `gen/place_power.py` | Platzierung Basis (`XQ` = MOSFET-Raster, `FCX`/`FRY` = Sicherungsfeld, KNX-Insel) | Platinengröße, Klemmenlage |
| `gen/build_power.py` | Leistungskupfer, Bahnen Shunt → Sicherung, Ebenen, KNX-Insel + Frässchlitz | Strombelastbarkeit |
| `gen/place_front.py` | Platzierung Controllerfront (Servicefeld, Kanalfeld, Gerätespalte) | Kanalzahl, Breite |
| `gen/build_front.py` | Lagenaufbau Front | – |
| `gen/pcbtool.py` | Bibliothek: Platzieren, Bahnen, Flächen, Fanout | gemeinsam für alle Geräte |
| `gen/route.py`, `ses.py`, `finish.py` | Autorouter-Ablauf (DSN → Freerouting → SES → DRC) | gemeinsam |
| `gen/export_jlc.py` | Gerber, Bohrdaten, BOM, CPL für JLCPCB | gemeinsam |
| `gen/schematic.py` | Schaltplan-PDF + Regelprüfung gegen Herstellersymbole | gemeinsam |
| `common/werkzeuge/gehaeuse.py` + `gehaeuse/gehaeuse.json` | Gehäuse (Breite in TE, Klemmengruppen, Beschriftung) | gemeinsam, Gerätedaten in `gehaeuse.json` |

## Beispiele

**6 Kanäle in 4 TE:** in `design.py` die Kanalschleife auf 6 setzen, in `place_power.py` `W` und `XS` anpassen, in `gehaeuse/gehaeuse.json` `te` anpassen. Dann Generator, Routing und Export erneut laufen lassen.

**12 TE / 24 Kanäle:** Controllerfront in 210 mm Breite (`W` in `place_front.py`), Basis-Controller im größeren Gehäuse (LQFP-100) für 24 PWM-Kanäle und 24 Strommesseingänge, Rahmen des Protokolls entsprechend länger.

**12-V-Version:** TVS auf SMBJ15A, Gate-Treiber direkt aus 12 V, L78L12 entfällt.

## Gemeinsame Basis für weitere OpenKNX-Geräte

`pcbtool.py`, `ses.py`, `route.py`, `finish.py`, `export_jlc.py`, `schematic.py` sind geräteunabhängig; das Gehäuse kommt für alle Geräte aus `common/werkzeuge/gehaeuse.py`. Neue Geräte (Schaltaktor, Heizungsaktor) übernehmen sie unverändert und halten sich an [openknx-designrichtlinie.md](../common/designrichtlinie.md).
