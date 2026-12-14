# Fertigung bei JLCPCB

> Die Fertigungsdaten der Basis liegen unter `fertigung/leistung/`, die der Universal-Front unter `common/controllerfront/kicad/front/fertigung/` (Stand der Prüfung: 0 offene Verbindungen, 0 Abstandsfehler). Vor der Bestellung die Hinweise unten und in der 3D-Vorschau von JLCPCB prüfen.

## Bestelloptionen

| Option | Basis | Controllerfront |
| --- | --- | --- |
| Lagen | 6 | 4 |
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
- **X1**: Stiftleiste 2 × 7 (Basis) und Buchsenleiste 2 × 7 (Front) selbst einlöten; Stapelabstand 24 mm, dazu 2 Abstandshülsen 24 mm (Druckteil `Abstandshuelse_24mm.stl`) und M2.5 × 30.
- **Sicherungsclips**: 24 × Keystone 3557 (2 je Sicherung), THT, selbst einlöten oder über JLC mitbestellen. Ausrichtung der Clips vor dem Löten mit einer Sicherung prüfen. Sicherungen: Mini-Flachsicherung (ATM) 10 A, zum Wechseln einen Sicherungszieher nehmen.
- **X1 auf der Basis:** Stiftleiste 2 × 7 mit **langen Stiften** selbst einlöten (Stiftende 19–22 mm über der Platine). Front und Basis haben 24 mm Abstand; eine gewöhnliche Stiftleiste (11,5 mm) erreicht die 8,5-mm-Buchse der Front nicht.
- **Isolator:** ISO6762**F**DWR (LCSC C5216396) steht in der BOM. Falls nicht lieferbar: ISO7762**F**DWR (C5216457). Nicht den Typ ohne F nehmen.
- **Drehwinkel Rückseite:** Seit 14.12.2026 sind die Winkel der Bauteile auf der Rückseite in der Bestückungsliste gespiegelt (180° − Winkel), wie JLCPCB es erwartet. Betroffen sind u. a. die Freilaufdioden DF1–DF12, der Verpolschutz QV1 und die Strommessverstärker UA1–UA12. In der Vorschau prüfen: Kathodenstrich der Dioden und Pin-1-Punkt der ICs müssen zum Bestückungsdruck passen.
- **STM32G0B1RET6** (LCSC C2829307, LQFP-64) ist ein „Extended“-Teil; Lagerbestand vor der Bestellung prüfen. In der Bestückungsliste ist seine Drehung um 270° korrigiert (KiCad-Footprint → JLC-Bibliothek); in der 3D-Vorschau muss Pin 1 (Punkt) **links unten** liegen, wenn die Abgangsklemmen oben sind.
- Der Controller wird **leer** bestückt. Die Front spielt seine Firmware beim ersten Einschalten selbst auf (siehe unten).

## Erstes Einschalten

1. Front-Firmware (`firmware/release/*.uf2`) über USB auf die Universal-Front (`common/controllerfront/kicad/`) spielen, Front aufstecken, KNX-Bus anschließen.
2. 24 V einschalten (Labornetzteil, Strombegrenzung 0,5 A). NETZ blinkt ca. 2 s blau (Basis-Firmware wird geschrieben), danach grün.
3. Bleibt NETZ rot: 24 V kurz aus- und wieder einschalten. Ein fabrikneuer Controller wartet nur nach dem Einschalten der Versorgung in seinem Startlader.
4. Hilft das nicht: `firmware/release/DIM-12-Basis-Firmware-1.0.bin` mit einem ST-Link über die Prüfpunkte TP1–TP5 (SWDIO, SWCLK, NRST, GND, 3V3) aufspielen.

## Nacharbeit

- Freiliegende Leistungsbahnen (ohne Lötstopp) mit Lötzinn verstärken.
- Vor dem ersten Einschalten: Widerstand +24 V ↔ GND messen (kein Kurzschluss), Verpolschutz mit Labornetzteil und Strombegrenzung prüfen.

## Hinweise zur Basis

- Kleinste Leiterbahn 0,2 mm, kleinster Abstand 0,15 mm, Via 0,45/0,2 mm. Das ist bei 2 oz die Fertigungsgrenze von JLCPCB (0,15/0,15 mm), also bei der Bestellung nichts Feineres zulassen und die Rückfrage der Arbeitsvorbereitung abwarten.
- Die Bahnen Shunt → Sicherung liegen als gefüllte Flächen (3,6 mm) auf In3. Signal-Vias sind dort freigestellt; die kleinste verbleibende Breite ist 2,2 mm (Kanal 8), sonst mindestens 2,4 mm (`gen/lanecheck.py`). Die Engstellen entstehen nur an einzelnen Vias und sind jeweils unter 1 mm lang; die Erwärmung bei 10 A ist am Prototyp zu messen.
- Selbst einzulöten: X1, WAGO-Klemmen (falls nicht über Global Sourcing), KNX-Stifte, 24 Sicherungsclips Keystone 3557, falls JLCPCB sie nicht bestückt.

