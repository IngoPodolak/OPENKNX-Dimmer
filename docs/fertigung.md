# Fertigung bei JLCPCB

> Die Fertigungsdaten folgen, sobald beide Platinen fehlerfrei geroutet sind. Diese Seite beschreibt die Einstellungen.

## Bestelloptionen

| Option | Leistungsplatine | Frontplatine |
| --- | --- | --- |
| Lagen | 6 | 6 |
| Kupfer außen | 2 oz | 1 oz |
| Lötstopp | grün (oder schwarz) | **schwarz** |
| Oberfläche | ENIG oder HASL bleifrei | ENIG |
| Bestückung | beidseitig (Standard PCBA) | beidseitig |
| Menge | 5 (Prototyp) | 5 |

## Bestückung

- `export_jlc.py` erzeugt das Gerber-ZIP, die BOM (gruppiert nach LCSC-Nummer) und die Bestückungsliste (CPL).
- Nach dem Hochladen in der **3D-Vorschau von JLCPCB** die Drehung aller ICs, Dioden und Elkos prüfen.
- **WAGO 2604-1109** (9-polig) ist nicht im LCSC-Lager: über „Global Sourcing“ bestellen oder selbst einlöten.
- **NanoBCU** wird bei Ing-Dom bestellt und selbst eingelötet (stehend, 7-polig).

## Nacharbeit

- Freiliegende Leistungsbahnen (ohne Lötstopp) mit Lötzinn verstärken.
- Vor dem ersten Einschalten: Widerstand +24 V ↔ GND messen (kein Kurzschluss), Verpolschutz mit Labornetzteil und Strombegrenzung prüfen.
