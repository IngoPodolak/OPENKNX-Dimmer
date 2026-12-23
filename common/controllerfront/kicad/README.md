# KiCad-Daten der Universal-Controllerfront v1.1

> Stand 14.12.2026: **Schaltplan, Platzierung und Verdrahtung fertig.** DRC: 0 offene Verbindungen, 0 Abstandsfehler
> (nur ein Hinweis „starved thermal“ am Schirmbein der USB-C-Buchse, unkritisch). Fertigungsdaten liegen in `front/fertigung/`.
> Vor der Bestellung bitte einmal in KiCad öffnen und Sichtprüfung machen (Lage USB-C/Taster gegen das Gehäuse).

Eine Platine für alle Geräte der Familie (Schaltaktor, LED-Dimmer, Heizungsaktor und künftige Geräte), bis 12 Kanäle.
Maße, Lage von X1 und Bauteilliste mit Ersatzteilen: [`../README.md`](../README.md), Abschnitte 2a, 2b und 8.

| Datei | Inhalt |
|---|---|
| `front/front.kicad_sch` (+ PDF) | Schaltplan (2 Blätter: Controller/KNX/USB/X1 sowie Lichtpunkte/Taster) |
| `front/front.kicad_pcb` | Platine 101 × 36 mm, 4 Lagen (In1 durchgehend GND, In2 Signale + 3,3-V-Fläche) |
| `front/fertigung/` | `front_gerber.zip` (Gerber + Bohrdaten), `front_BOM_JLCPCB.csv`, `front_CPL_JLCPCB.csv` |
| `front/ansicht_vorne_hinten.png` | Bestückung Vorder- und Rückseite |
| `lib/` | eigene Symbole (NanoBCU2, DS2484, TS1187A) und Lötbilder (NanoBCU, USB-C 10,5 mm, Taster 5,1 mm) |
| `gen/` | Generator |

## Erzeugen

Voraussetzungen: KiCad 7 (`pcbnew`-Python, `kicad-cli`), Freerouting 1.9, `xvfb-run`, `rsvg-convert`.

```bash
cd common/controllerfront/kicad
python3 gen/lib.py                  # Symbole
python3 gen/design.py front         # Schaltplan
python3 gen/pcb.py front            # Platzierung
FRMT=0 gen/route.sh front           # Fanout GND, Freerouting (FRMT=0: ohne Nachoptimierung), Flächen
python3 gen/ripup.py front/front.kicad_pcb 0 0 0 0 NETZ   # bei Restverbindungen: Netz löschen, route.sh erneut
python3 gen/drcpairs.py front/front.kicad_pcb    # DRC-Zusammenfassung
python3 gen/fab.py front            # Gerber, BOM, CPL (erst nach fertiger Verdrahtung)
```

## Bestellung bei JLCPCB

- Gerber: `front_gerber.zip`, 4 Lagen, 1,6 mm, Lagenaufbau JLC04161H-7628 (Standard), Leiterbahn/Abstand min. 0,127 mm, Vias 0,6/0,3 mm – alles im kostenlosen Standardbereich.
- Bestückung: „Assembly“ beidseitig, BOM + CPL hochladen. NanoBCU (M1) und X1-Buchse (J1) sind als **„selbst löten“** markiert und stehen nicht in der CPL.
- Die CPL enthält die Drehwinkel für JLCPCB (`gen/fab.py`: Unterseite gespiegelt, Korrektur **je LCSC-Nummer** aus dem Vergleich mit den JLC-Lötbildern – nicht je Bauform, siehe Kommentar dort). Im Bestückungs-Vorschauschritt trotzdem Pin 1 von RP2040, Flash, 74HC165 und den SOT-23-Bausteinen, die Dioden, die Lichtpunkte und die **USB-C-Buchse** prüfen; an einer echten Bestellung ist das noch nicht bestätigt.

## Regeln (Stand dieser Version)

- Leiterbahn 0,127 mm / Abstand 0,127 mm für Signale, 0,3 mm für +5 V, KNX+ und 5V_BCU. VBUS (nur beim Flashen belastet) ist 0,3 mm, wo Platz ist, sonst 0,2 bzw. 0,127 mm.
- IRQ liegt auf **GPIO 22** (nicht 14), siehe `../README.md` Abschnitt 4.
- SWD-Testpunkte (SWCLK, SWDIO) direkt neben dem RP2040, +3,3 V und GND als weitere Testpunkte.

## Offen

1. Gehäuse anpassen: Dimmer nur Servicefeld (USB-C, BOOT, PROG-LED), Schaltaktor Frontteil für 6-TE-Platine links, Heizungsaktor Front und Basis-X1.
