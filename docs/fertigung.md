# Fertigung bei JLCPCB

> Die Fertigungsdaten der Basis liegen unter `fertigung/leistung/`, die der Universal-Front unter `common/controllerfront/kicad/front/fertigung/` (Stand der Prüfung: 0 offene Verbindungen, 0 Abstandsfehler). Vor der Bestellung die Hinweise unten und in der 3D-Vorschau von JLCPCB prüfen.

## Bestelloptionen

| Option | Basis | Controllerfront |
| --- | --- | --- |
| Lagen | 6 | 4 |
| Kupfer außen | 2 oz | 1 oz |
| Kupfer innen | 2 oz (Kanalbahnen) | Standard |
| Dicke | 1,6 mm | 1,6 mm |
| Kleinste Via-Bohrung | 0,2 mm | siehe Front-README |
| Lötstopp | **schwarz** | **schwarz** |
| Oberfläche | **ENIG** (bei 6 Lagen kein HASL) | ENIG |
| Bestückung | beidseitig (Standard PCBA) | beidseitig |
| Menge | 5 (Prototyp) | 5 |

> **Grundplatine: von Hand einstellen – 6 Lagen, Kupfer 2 oz außen UND 2 oz innen.** JLCPCB stellt bei mehr als 2 Lagen für die Innenlagen **0,5 oz** vor; das muss im Bestelldialog ausdrücklich auf 2 oz geändert werden („Inner Copper Weight“). Ob JLCPCB 6 Lagen mit 2 oz innen anbietet, zeigt erst der Bestelldialog. Ohne 2 oz innen die Platine **nicht** bestellen: Die Kanalbahnen auf In3 brauchen das Kupfer.

## Bestückung

- `export_jlc.py` erzeugt das Gerber-ZIP, die BOM (gruppiert nach LCSC-Nummer) und die Bestückungsliste (CPL).
- Nach dem Hochladen in der **3D-Vorschau von JLCPCB** die Drehung aller ICs, Dioden und Elkos prüfen.
- **WAGO 2604-1109** (9-polig) ist nicht im LCSC-Lager: über „Global Sourcing“ bestellen oder selbst einlöten.
- **NanoBCU nur in der 5-V-Ausführung** (VCC2 = 5 V, auf dem Modul **R4 = 33 kΩ**). Vor dem Einlöten das Modul an den KNX-Bus legen und **Pin 7 (Vcc2) gegen GND messen: 5 V**. Zeigt er etwa 3,3 V, ist es die falsche Ausführung – nicht einlöten.
- **KNX-Stecker:** Das Stiftmaß des Busklemmen-Steckers ist noch **nicht am Datenblatt gegen die Bohrung geprüft** (Lötbild: Bohrung 1,1 mm). Vor der Bestellung mit einem echten Stecker vergleichen.
- **J3/J4 (WAGO 2604-1109):** Die Stifte liegen nur **0,40 mm** neben den Dioden DF1–DF12. Vorsichtig und mit wenig Lot löten, danach auf Brücken zu den Dioden prüfen.
- **NanoBCU V2** (VCC2 = 5 V) wird bei OpenKNX/Ing-Dom bestellt und mit einer **geraden** Stiftleiste auf der Unterseite der Front eingelötet: Modul parallel zur Front, etwa 6 mm Abstand, Stifte auf der Modulseite bündig kürzen.
- **X1**: Stiftleiste 2 × 7 (Basis) und Buchsenleiste 2 × 7 (Front) selbst einlöten; Stapelabstand 24 mm, die Front wird in der Frontkappe gehalten.
- **Sicherungsclips**: 24 × Keystone 3557 (2 je Sicherung), THT, selbst einlöten (bei JLCPCB zurzeit nicht lagernd). Ausrichtung der Clips vor dem Löten mit einer Sicherung prüfen. Sicherungen: Mini-Flachsicherung (ATM) 10 A, zum Wechseln einen Sicherungszieher nehmen.
- **X1 auf der Basis:** Stiftleiste 2 × 7 mit **langen Stiften** selbst einlöten (Stiftende 19–23 mm über der Platine). Front und Basis haben 24 mm Abstand; eine gewöhnliche Stiftleiste (11,5 mm) erreicht die 8,5-mm-Buchse der Front nicht.
- **Isolator:** ISO6762**F**DWR (LCSC C5216396) steht in der BOM. Falls nicht lieferbar: ISO7762**F**DWR (C5216457). Nicht den Typ ohne F nehmen.
- **Drehung und Lage:** Seit 22.12.2026 kommen sie aus der Bauteil-Bibliothek von JLCPCB (`common/werkzeuge/cpl_pruefen.py`, läuft bei `export_jlc.py` mit). Vorher standen der Isolator U20 und die Strommessverstärker UA1–UA12 um 90° verdreht in der Liste. Beim Bestellen trotzdem **„Confirm Parts Placement“** wählen und die Vorschau ansehen.
- **STM32G0B1RBT6** (LCSC C5143679, LQFP-64): In der 3D-Vorschau muss Pin 1 (Punkt) **links unten** liegen, wenn die Abgangsklemmen oben sind.
- Der Controller wird **leer** bestückt. Die Front spielt seine Firmware beim ersten Einschalten selbst auf (siehe unten).

## Erstes Einschalten

> **ETS:** Der Schaltstatus („Status Ein/Aus senden“) ist ab Werk **ausgeschaltet**. Wer Rückmeldungen braucht (z. B. für Taster-LEDs oder eine Visualisierung), schaltet ihn je Licht in der ETS ein.


1. Front-Firmware (`firmware/release/*.uf2`) über USB auf die Universal-Front (`common/controllerfront/kicad/`) spielen, Front aufstecken, KNX-Bus anschließen.
2. 24 V einschalten (Labornetzteil, Strombegrenzung 0,5 A; **Netzteil nie über 25 V** – auch kein 28-V-Netzteil, die Eingangsschutzdiode SMBJ30A leitet ab etwa 33 V). NETZ blinkt ca. 2 s blau (Basis-Firmware wird geschrieben), danach grün.
3. Bleibt NETZ rot: 24 V kurz aus- und wieder einschalten. Ein fabrikneuer Controller wartet nur nach dem Einschalten der Versorgung in seinem Startlader.
4. Hilft das nicht: `firmware/release/DIM-12-Basis-Firmware-1.0.bin` mit einem ST-Link über die Prüfpunkte TP1–TP5 (SWDIO, SWCLK, NRST, GND, 3V3) aufspielen.

## Wärmetest

- Beim ersten Belastungstest **Kanal 4 zuerst messen** (Wärmebild oder Thermoelement auf der Platine über der Bahn Shunt → Sicherung): Dort ist die engste Stelle der Kanalbahn auf In3, der breiteste zusammenhängende Steg misst nur 0,67 mm (siehe „Hinweise zur Basis“).
- Danach Kanal 5 und 6 (1,1 und 1,2 mm), dann die übrigen.

## Nacharbeit

- Freiliegende Leistungsbahnen (ohne Lötstopp) mit Lötzinn verstärken.
- Vor dem ersten Einschalten: Widerstand +24 V ↔ GND messen (kein Kurzschluss), Verpolschutz mit Labornetzteil und Strombegrenzung prüfen.

## Hinweise zur Basis

- Kleinste Leiterbahn 0,2 mm, kleinster Abstand 0,15 mm, Via 0,45/0,2 mm. Das ist bei 2 oz die Fertigungsgrenze von JLCPCB (0,15/0,15 mm), also bei der Bestellung nichts Feineres zulassen und die Rückfrage der Arbeitsvorbereitung abwarten.
- Die Bahnen Shunt → Sicherung liegen als gefüllte Flächen (3,6 mm) auf In3. Signal-Vias sind dort freigestellt. In Summe bleiben mindestens 2,2 mm Kupfer (Kanal 8), wo Vias dicht nebeneinander liegen aber teils auf mehrere schmale Stege verteilt: Der breiteste zusammenhängende Steg misst bei Kanal 4 0,67 mm, bei Kanal 5 1,1 mm, bei Kanal 6 1,2 mm, sonst mindestens 1,4 mm. Die Stellen sind nur 1–2 mm lang, die rechnerische Zusatzerwärmung liegt bei etwa 1 K; am Prototyp bei 10 A nachmessen.
- Alle 100-nF-Kondensatoren der Basis sind 50-V-Typen (C307331). C2 liegt direkt an der 24-V-Versorgung; hier kein 16-V-Teil einsetzen, auch nicht als Ersatzvorschlag von JLCPCB.
- Selbst einzulöten: X1, WAGO-Klemmen (falls nicht über Global Sourcing), KNX-Stifte, 24 Sicherungsclips Keystone 3557, falls JLCPCB sie nicht bestückt.

