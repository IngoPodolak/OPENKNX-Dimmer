# Konzept LED-Dimmer 12-fach

## Funktion

- 12 Kanäle Low-Side-PWM für 24-V-LED-Streifen (Constant Voltage), gemeinsames +24 V.
- Kanäle frei gruppierbar: einfarbig, CCT, RGB, RGBW, RGBCCT. An den Abgängen gibt es ein + je zwei Kanäle.
- PWM erzeugt der **TLC59711** auf der Basis (16 bit, Enhanced-Spectrum-PWM, eigener Takt). Die Front schreibt nur neue Werte, der Baustein hält sie.
- Summenstrombegrenzung und Phasenlage in der Firmware (Netzteilgrenze als Parameter).

## Ein Controller, Basis am SPI

Es gibt nur einen Controller: den RP2040 der Controllerfront. Über X1 und den Isolator ISO6762/ISO7762 bedient er auf der Basis:

| Baustein | Aufgabe | SPI |
|---|---|---|
| 74HC595 | Ausgaberegister: OC_RESET, Reserve | Kette mit dem TLC59711, Takt nur bei CS_ADC = high |
| TLC59711 | PWM Kanal 1–12 | hinter dem 74HC595 in der Kette, übernimmt nach einer Taktpause |
| 2 × 74HC165 | Eingänge: Sicherung 1–12 | über MISO, nur bei CS_ADC = high |
| ADS7953 | Messwandler: Strom 1–12, 24 V, Temperatur, 12 V | CS_ADC = low |
| 74LVC1G123 | Wächter an LATCH | – |

Ein Zyklus läuft wie in `common/controllerfront/README.md` (Abschnitt 6) beschrieben: LATCH low (Eingänge übernehmen) → LATCH high, 232 Takte (224 Bit TLC59711 + 8 Bit 74HC595, gleichzeitig 16 Bit Eingänge zurück) → LATCH-Flanke (Register übernehmen, Wächter nachtriggern) → Messwandler mit CS_ADC low.

## Ausfallzustand

Der Wächter (74LVC1G123, ca. 220 ms) gibt die Gate-Treiber nur frei, solange LATCH-Impulse kommen. Bei Busausfall, Absturz oder abgezogener Front gehen **alle Kanäle aus**. Nach dem Einschalten bleiben sie aus, bis die Front den ersten gültigen Zyklus geschickt hat.

## Bedienung (Front)

| Element | Funktion |
|---|---|
| Taster je Kanal | kurz: ein/aus, lang: dimmen (Firmware) |
| HAND-Taster | Handbetrieb ein/aus; HAND-Lichtpunkt gelb |
| PROG | KNX-Programmiermodus, PROG-LED rot |
| USB-C, BOOT, RESET | unter der Magnetkappe, Firmware über USB (UF2) |

Handbetrieb gibt es nur mit Busspannung (Richtlinie). Die Front wird ausschließlich aus dem Bus versorgt.

## Überstrom und Sicherung

- **Überstrom:** Der Komparator des INA381 zieht EN des Treibers sofort auf Low, ohne Firmware. Zurücksetzen über OC_RESET (74HC595).
- **Sicherung:** Sie sitzt im **Massezweig hinter dem Shunt** (CH → MOSFET → Shunt → Sicherung → GND). Bei einem Kurzschluss der Last (Abgang an +24 V) schützt sie genauso wie vor dem MOSFET. Ihre zweite Seite ist GND, deshalb liegen alle Sicherungen unten in einer Reihe neben der Einspeisung, ohne lange Rückleitungen.
- **Erkennung:** Ist die Sicherung ausgelöst und der Kanal eingeschaltet, steigt die Spannung zwischen Shunt und Sicherung auf ca. 24 V. Ein Teiler meldet das an die Eingangskette (74HC165). Dazu misst der Strom 0 A.
- **Strommessung:** 2 mΩ × Verstärkung 100 → 0,2 V/A, ADS7953 mit Referenz 2,5 V → bis 12,5 A.

## Anzeige

| Lichtpunkt | Bedeutung (Standard, in der ETS änderbar) |
|---|---|
| Kanal grün | ein |
| Kanal grün gedimmt | Dimmwert < 50 % |
| Kanal rot | Überstrom oder Sicherung |
| Kanal rot blinkend | Grenzwert (z. B. Summenstrom) |
| Kanal gelb | Handbetrieb |
| NETZ | 24 V vorhanden und Basis antwortet |
| HAND | Handbetrieb aktiv |
| PROG (rot, diskret) | Programmiermodus |
