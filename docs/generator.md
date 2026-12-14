# Generatoren (KiCad aus Python)

Netzliste, Platzierung, Lagen und Kupferflächen werden aus Python erzeugt. Die Verdrahtung macht Freerouting. Danach kann in KiCad normal von Hand weitergearbeitet werden.

## Voraussetzungen

- KiCad 7 (Python-Modul `pcbnew`, `kicad-cli`); Pfad zu den KiCad-Footprints ggf. in `KICAD7_FOOTPRINT_DIR`
- Python 3, `pip install easyeda2kicad` (Symbole und 3D-Modelle)
- [Freerouting](https://github.com/freerouting/freerouting) v1.9.0, Pfad in `FREEROUTING_JAR`, dazu `xvfb-run`
- CadQuery für das Gehäuse

## Reihenfolge

```bash
cd gen
./symbole_holen.sh                 # Herstellersymbole + 3D-Modelle nach lib/ (nicht im Repo)
python3 design.py                  # Netzliste prüfen (keine Einzelnetze)
python3 build_power.py             # Platzierung, Flächen, Sperrflächen -> out/power_pre.kicad_pcb
python3 build_front.py             # -> out/front_pre.kicad_pcb
python3 route.py out/power_pre.kicad_pcb out/power_routed.kicad_pcb 30
python3 route.py out/front_pre.kicad_pcb out/front_routed.kicad_pcb 60
python3 finish.py out/power_final_pre.kicad_pcb out/power_routed.ses out/power.kicad_pcb out/drc_power.txt
python3 finish.py out/front_final_pre.kicad_pcb out/front_routed.ses out/front.kicad_pcb out/drc_front.txt
python3 export_jlc.py out/power.kicad_pcb P leistung ../fertigung/leistung
python3 schematic.py               # Schaltplan-PDF + Regelprüfung -> out/
```

Die fertige Basis wird nach `leistung/` kopiert. Die Schritte `build_front`/`route … front` erzeugen nur noch die frühere Dimmer-Front und werden nicht mehr gebraucht: Die Frontplatine kommt aus `common/controllerfront/kicad` (Universal-Front).

## Gehäuse

Das Hutschienengehäuse erzeugt der gemeinsame Generator der Gerätefamilie (Beschreibung in [gehaeuse/README.md](../gehaeuse/README.md)):

```bash
python3 common/werkzeuge/gehaeuse.py gehaeuse/gehaeuse.json --rot --bilder
python3 common/werkzeuge/druck3mf.py gehaeuse DIM-12   # Druckdateien (3MF, Schrift integriert)
```

Die frühere Aufputz-Variante (CadQuery) liegt unverändert in `gehaeuse/aufputz/`.

## Dateien in gen/

| Datei | Inhalt |
|---|---|
| `design.py` | Netzliste: Bauteile mit Footprint, LCSC-Nummer, Pin → Netz; Flachbandbelegung |
| `place_power.py`, `place_front.py` | Platzierung |
| `build_power.py`, `build_front.py` | Lagenaufbau, Leiterbahnbreiten, Kupferflächen, Sperrflächen, KNX-Insel, Beschriftung |
| `pcbtool.py` | Bibliothek: Platzieren, Bahnen, Flächen, Fanout (geräteunabhängig) |
| `route.py`, `ses.py`, `finish.py` | DSN → Freerouting → SES → Flächen füllen → DRC |
| `export_jlc.py` | Gerber, Bohrdaten, BOM, CPL |
| `schematic.py`, `symtool.py` | Schaltplan-PDF und Regelprüfung gegen die Herstellersymbole |
| `check_overlap.py` | Bauteilüberschneidungen prüfen |
