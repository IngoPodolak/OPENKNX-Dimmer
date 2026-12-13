# KiCad-Daten der Universal-Controllerfront v1.0

> Stand 13.12.2026: **Schaltplan und Platzierung fertig, Verdrahtung in Arbeit** (rund 30 offene Verbindungen im RP2040-Bereich).
> Noch **nicht bestellen**.

Eine Platine für alle Geräte der Familie (Schaltaktor, LED-Dimmer, Heizungsaktor und künftige Geräte), bis 12 Kanäle.
Maße, Lage von X1 und Bauteilliste mit Ersatzteilen: [`../README.md`](../README.md), Abschnitte 2a, 2b und 8.

| Datei | Inhalt |
|---|---|
| `front/front.kicad_sch` (+ PDF) | Schaltplan (2 Blätter: Controller/KNX/USB/X1 sowie Lichtpunkte/Taster) |
| `front/front.kicad_pcb` | Platine 101 × 36 mm, 4 Lagen (In1 GND, In2 +3,3 V) |
| `front/ansicht_vorne_hinten.png` | Bestückung Vorder- und Rückseite |
| `lib/` | eigene Symbole (NanoBCU2, DS2484, TS1187A) und Lötbilder (NanoBCU, USB-C 8,8 mm, Taster 5,1 mm) |
| `gen/` | Generator |

## Erzeugen

Voraussetzungen: KiCad 7 (`pcbnew`-Python, `kicad-cli`), Freerouting 1.9, `xvfb-run`, `rsvg-convert`.

```bash
cd common/controllerfront/kicad
python3 gen/lib.py                  # Symbole
python3 gen/design.py front         # Schaltplan
python3 gen/pcb.py front            # Platzierung
gen/route.sh front                  # Fanout an GND/+3V3, Freerouting, GND-Flächen außen
python3 gen/drcpairs.py front/front.kicad_pcb    # DRC-Zusammenfassung
python3 gen/fab.py front            # Gerber, BOM, CPL (erst nach fertiger Verdrahtung)
```

## Offen

1. Verdrahtung fertigstellen (0 offene Verbindungen, 0 Abstandsfehler).
2. Fertigungsdaten (Gerber, BOM, CPL) erzeugen.
3. Gehäuse anpassen: Dimmer nur Servicefeld (USB-C, BOOT, PROG-LED), Schaltaktor Frontteil für 6-TE-Platine links, Heizungsaktor Front und Basis-X1.
