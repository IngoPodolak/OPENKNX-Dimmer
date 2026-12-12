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
| TLC59711 | PWM Kanal 1–12 | direkt an MOSI, Takt nur bei CS_ADC = high, übernimmt nach einer Taktpause |
| 2 × 74HC165 | Eingänge: Sicherung 1–12 | über MISO, nur bei CS_ADC = high |
| ADS7953 | Messwandler: Strom 1–12 (gemittelt), 24 V, Temperatur, 12 V; **GPIO0 = OC_RESET** | CS_ADC = low |
| 74LVC1G123 | Wächter an LATCH | – |

Ein Zyklus läuft wie in `common/controllerfront/README.md` (Abschnitt 6) beschrieben: LATCH low (Eingänge übernehmen) → LATCH high, **immer genau 224 Takte** (TLC59711, gleichzeitig 16 Bit Eingänge zurück; kürzere Rahmen würden den TLC59711 verschieben) → nächste LATCH-Flanke triggert den Wächter nach → Messwandler mit CS_ADC low.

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

- **Überstrom:** Der Komparator des INA381 zieht EN des Treibers sofort auf Low, ohne Firmware. Die Abschaltung ist **verriegelt** (OC_RESET liegt über einen Pull-up auf High), auch ohne Firmware. Zurücksetzen: GPIO0 des ADS7953 als Ausgang kurz auf Low, danach wieder High.
- **Sicherung:** Sie sitzt im **Massezweig hinter dem Shunt** (CH → MOSFET → Shunt → Sicherung → GND). Bei einem Kurzschluss der Last (Abgang an +24 V) schützt sie genauso wie vor dem MOSFET. Ihre zweite Seite ist GND, deshalb liegen alle Sicherungen unten in einer Reihe neben der Einspeisung, ohne lange Rückleitungen.
- **Erkennung, unabhängig vom Kanalzustand:** Ein Pull-up (10 kΩ an +5 V) liegt am Knoten zwischen Shunt und Sicherung. Sicherung in Ordnung → der Knoten liegt über die Sicherung auf GND (Eingang low). Sicherung ausgelöst oder nicht gesteckt → der Knoten steigt auf ca. 5 V (Kanal aus) bzw. 24 V (Kanal an), über 100 kΩ meldet das die Eingangskette (74HC165, high). Die Firmware schaltet einen Kanal mit ausgelöster Sicherung sofort ab (der Messverstärker INA381 verträgt höchstens 26 V am Eingang, daher Netzteil auf höchstens 25 V einstellen).
- **Strommessung:** 2 mΩ × Verstärkung 100 → 0,2 V/A, ADS7953 mit Referenz 2,5 V → bis 12,5 A. Vor dem Wandler sitzt je Kanal ein Tiefpass (10 kΩ / 1 µF, 10 ms): gemessen wird der **Mittelwert** über die PWM, Leistung = Mittelwert × 24 V. Der Überstromvergleicher sieht das ungefilterte Signal.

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
