# Fertigung bei JLCPCB

> Die Fertigungsdaten folgen, sobald beide Platinen fehlerfrei geroutet sind. Diese Seite beschreibt die Einstellungen.

## Bestelloptionen

| Option | Basis | Controllerfront |
| --- | --- | --- |
| Lagen | 6 | 6 |
| Kupfer außen | 2 oz | 1 oz |
| Kupfer innen | 2 oz (Kanalbahnen) | Standard |
| Lötstopp | **schwarz** | **schwarz** |
| Oberfläche | ENIG oder HASL bleifrei | ENIG |
| Bestückung | beidseitig (Standard PCBA) | beidseitig |
| Menge | 5 (Prototyp) | 5 |

## Bestückung

- `export_jlc.py` erzeugt das Gerber-ZIP, die BOM (gruppiert nach LCSC-Nummer) und die Bestückungsliste (CPL).
- Nach dem Hochladen in der **3D-Vorschau von JLCPCB** die Drehung aller ICs, Dioden und Elkos prüfen.
- **WAGO 2604-1109** (9-polig) ist nicht im LCSC-Lager: über „Global Sourcing“ bestellen oder selbst einlöten.
- **NanoBCU V2** (VCC2 = 5 V) wird bei OpenKNX/Ing-Dom bestellt und auf der Unterseite der Front gesteckt bzw. eingelötet.
- **X1**: Stiftleiste 2 × 7 (Basis) und Buchsenleiste 2 × 7 (Front) selbst einlöten; Stapelabstand 22 mm, dazu 2 Abstandshülsen 20,4 mm (Druckteil) und M2.5 × 25.
- **Sicherungsclips**: 24 × Keystone 3557 (2 je Sicherung), THT, selbst einlöten oder über JLC mitbestellen. Ausrichtung der Clips vor dem Löten mit einer Sicherung prüfen. Sicherungen: Mini-Flachsicherung (ATM) 10 A, zum Wechseln einen Sicherungszieher nehmen.
- **ISO7762DWR**: falls nicht lieferbar, den pinkompatiblen ISO6762DWR nehmen (Standard in der BOM).

## Nacharbeit

- Freiliegende Leistungsbahnen (ohne Lötstopp) mit Lötzinn verstärken.
- Vor dem ersten Einschalten: Widerstand +24 V ↔ GND messen (kein Kurzschluss), Verpolschutz mit Labornetzteil und Strombegrenzung prüfen.
