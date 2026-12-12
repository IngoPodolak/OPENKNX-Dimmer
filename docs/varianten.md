# Varianten ableiten

Alles wird aus Python erzeugt. Eine Variante ist eine Kopie dieses Repos (oder ein Unterordner) mit geänderten Parametern. Die Werkzeuge bleiben gleich.

## Was liegt wo

| Datei | Inhalt | typische Änderung für Varianten |
| --- | --- | --- |
| `hardware/design.py` | Netzliste: alle Bauteile mit Footprint, LCSC-Nummer und Pin → Netz | Kanalzahl, Bauteile, Strom (Shunt, MOSFET, Sicherung) |
| `hardware/place_power.py` | Platzierung Leistungsplatine (`XS` = Kanalraster) | Platinengröße, Klemmenlage |
| `hardware/build_power.py` | Leiterbahnbreiten, Kupferflächen, Sperrflächen, KNX-Insel | Strombelastbarkeit |
| `hardware/place_front.py` | Platzierung Frontplatine | Bedienelemente (Schalter ↔ Taster) |
| `hardware/build_front.py` | Lagenaufbau Front | – |
| `hardware/pcbtool.py` | Bibliothek: Platzieren, Bahnen, Flächen, Fanout | gemeinsam für alle Geräte |
| `hardware/route.py`, `ses.py`, `finish.py` | Autorouter-Ablauf (DSN → Freerouting → SES → DRC) | gemeinsam |
| `hardware/export_jlc.py` | Gerber, Bohrdaten, BOM, CPL für JLCPCB | gemeinsam |
| `hardware/schematic.py` | Schaltplan-PDF + Regelprüfung gegen Herstellersymbole | gemeinsam |
| `gehaeuse/case.py` | Gehäuse (Breite in TE, Frontblende, Klemmenlage) | Breite, Frontlayout |
| `gehaeuse/export_case.py` | Druckdateien | – |

## Beispiele

**6 Kanäle in 4 TE:** in `design.py` die Kanalschleife auf 6 setzen, in `place_power.py` `W` und `XS` anpassen, in `case.py` `DW` (Breite) und `CHX` anpassen. Dann Generator, Routing und Export erneut laufen lassen.

**Taster statt Schiebeschalter:** In `design.py` statt `S{i}` einen Taster je Kanal an einen freien Eingang (z. B. zusätzlicher TCA9555) legen. In `case.py` den Schlitz durch eine quadratische Öffnung mit Tastenkappe ersetzen (siehe `preview_style.py`, Option `op="button"`).

**12-V-Version:** TVS auf SMBJ15A, Gate-Treiber direkt aus 12 V, L78L12 entfällt.

## Gemeinsame Basis für weitere OpenKNX-Geräte

`pcbtool.py`, `ses.py`, `route.py`, `finish.py`, `export_jlc.py`, `schematic.py` sowie die Frontblenden-Logik in `gehaeuse/case.py` sind geräteunabhängig. Neue Geräte (Schaltaktor, Heizungsaktor) übernehmen sie unverändert und halten sich an [designrichtlinien.md](designrichtlinien.md).
