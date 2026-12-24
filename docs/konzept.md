# Konzept LED-Dimmer 12-fach

## Funktion

- 12 Kanäle Low-Side-PWM für 12- oder 24-V-LED-Streifen (Constant Voltage), gemeinsames + (12–24 V).
- Kanäle frei gruppierbar: einfarbig, CCT, RGB, RGBW, RGBCCT. An den Abgängen gibt es ein + je zwei Kanäle.
- PWM erzeugt ein **eigener Controller auf der Basis** (STM32G0B1): 16 bit, Frequenz aus der ETS (200–1200 Hz), ein zusammenhängender Impuls je Periode. Das ist die Voraussetzung für flackerfreies Dimmen bis 0,1 %: der kürzeste Impuls ist dann 0,8–5 µs lang und kommt auch über einige Meter Leitung am Streifen an.
- Die Kanäle schalten **zeitlich versetzt** (sieben Zeitgeber, je 1/7 Periode auseinander, die zwei Kanäle eines Zeitgebers gegenläufig). Das Netzteil sieht keinen gemeinsamen Stromsprung, die Kanäle stören sich nicht gegenseitig.
- Summenstrombegrenzung in der Firmware der Front (fest 40 A, ab 0.6.1).

## Zwei Controller, getrennt durch den Isolator

Die Controllerfront (RP2040) macht KNX, alle Funktionen und die Bedienung. Die Basis hat einen eigenen Controller nur für das, was zeitkritisch ist oder direkt am Leistungsteil hängt:

| | Front (RP2040) | Basis (STM32G0B1) |
|---|---|---|
| KNX, ETS, Szenen, Kurven, Schutzfunktionen | ja | – |
| PWM erzeugen | – | 12 Zeitgeberkanäle, Takt 64 MHz |
| Strom, Versorgungsspannung (12–24 V), Treiberspannung, Temperatur messen | rechnet in A/V/°C um | 15 ADC-Eingänge, Mittelwert über 12,5 ms |
| Sicherungen | meldet | liest 12 Eingänge, schaltet den Kanal ab |
| Überstromabschaltung | setzt zurück | reine Hardware (INA381), Controller gibt nur den Rücksetzimpuls |

**Warum nicht direkt vom RP2040?** Die PWM-Leitungen müssten dann einzeln über die Trennung (12 statt 6 Isolatorkanäle) und durch den Steckverbinder X1, der bei allen drei Geräten gleich bleiben soll. Mit dem Controller auf der Basis bleibt es bei SPI.

**Warum nicht ein PWM-Baustein (TLC59711, erste Fassung)?** Er zerlegt jede Periode in 128 Teilimpulse. Bei 10 % Helligkeit sind die Teilimpulse so kurz, dass über 5 m Leitung nach der Simulation nur etwa ein Fünftel des Stroms ankommt, bei 0,1 % praktisch nichts. Außerdem schaltet er alle Kanäle im selben Moment.

Die Verbindung ist SPI über X1 und den Isolator ISO6762F/ISO7762F:

| Leitung | Bedeutung |
|---|---|
| SCK, MOSI, MISO, CS | ein Rahmen mit 48 Byte in beide Richtungen, alle 5 ms: hin Dimmwerte, Frequenz, Freigabe; zurück Messwerte, Sicherungen. Beide mit Prüfsumme |
| LATCH | Reset des Basis-Controllers (low = Reset) |
| MOSI beim Loslassen des Resets | high = eingebauter Startlader. Darüber spielt die Front die Firmware der Basis auf, ohne Programmiergerät |

Diese Lösung weicht von der gemeinsamen Richtlinie ab („Basis ohne Mikrocontroller“). Die Abweichung gilt nur für den Dimmer; Steckverbinder, Front und Isolator sind unverändert.

## Ausfallzustand

- Nach Reset sind die PWM-Anschlüsse des Basis-Controllers hochohmig, Pull-ups halten die Kanäle **aus**, ein Pull-down sperrt alle Gate-Treiber.
- Freigegeben wird erst durch gültige Rahmen der Front. Bleiben sie 1 s aus (Busausfall, Absturz, Front abgezogen), schaltet die Basis **alle Kanäle aus**.
- Der Basis-Controller hat einen eigenen Wächter (200 ms). Hängt sein Programm, startet er neu und bleibt aus, bis die Front wieder freigibt.

## Bedienung (Front)

| Element | Funktion |
|---|---|
| Taster je Kanal | kurz: ein/aus, lang: dimmen (Firmware) |
| HAND-Taster | Handbetrieb ein/aus; HAND-Lichtpunkt gelb |
| PROG | KNX-Programmiermodus, PROG-LED rot |
| USB-C, BOOT, RESET | unter der Magnetkappe, Firmware über USB (UF2) |

Handbetrieb gibt es nur mit Busspannung (Richtlinie). Die Front wird ausschließlich aus dem Bus versorgt.

## Überstrom und Sicherung

- **Überstrom:** Der Komparator des INA381 zieht EN des Treibers sofort auf Low, ohne Firmware. Die Abschaltung ist **verriegelt** (OC_RESET liegt über einen Pull-up auf High), auch ohne Firmware. Zurücksetzen: der Basis-Controller legt OC_RESET kurz auf Low, danach wieder High.
- **Sicherung:** Sie sitzt im **Massezweig hinter dem Shunt** (CH → MOSFET → Shunt → Sicherung → GND). Bei einem Kurzschluss der Last (Abgang an +24 V) schützt sie genauso wie vor dem MOSFET. Ihre zweite Seite ist GND, deshalb liegen alle Sicherungen unten in einer Reihe neben der Einspeisung, ohne lange Rückleitungen.
- **Erkennung, unabhängig vom Kanalzustand:** Ein Pull-up (10 kΩ an +12 V) liegt am Knoten zwischen Shunt und Sicherung. Sicherung in Ordnung → der Knoten liegt über die Sicherung auf GND (Eingang low). Sicherung ausgelöst oder nicht gesteckt → der Knoten steigt auf 12 V (Kanal aus) bzw. ca. 9 V (Kanal an, der MOSFET sperrt dann von selbst). Ein Teiler 100 kΩ / 47 kΩ macht daraus 2,8–3,6 V am Eingang des Basis-Controllers. Der schaltet den Kanal ab und meldet es der Front.
- **Strommessung:** 2 mΩ × Verstärkung 100 → 0,2 V/A, ADC des Basis-Controllers mit Referenz 2,5 V (REF3025) → bis 12,5 A. Vor dem Wandler sitzt je Kanal ein Tiefpass (10 kΩ / 1 µF, 10 ms): gemessen wird der **Mittelwert** über die PWM. Die Front rechnet daraus die **Leistung je Kanal = Mittelwert × gemessene Versorgungsspannung** (12 oder 24 V, keine Einstellung nötig) und sendet sie in W („Einzelkanal 1: Name Leistung“), dazu Gesamtleistung, Gesamtstrom und Netzteilspannung. Der Überstromvergleicher sieht das ungefilterte Signal.

## Anzeige

| Lichtpunkt | Bedeutung (Standard, in der ETS änderbar) |
|---|---|
| Kanal grün | ein |
| Kanal grün gedimmt | Dimmwert < 50 % |
| Kanal rot | Sicherung ausgelöst oder fehlt |
| Kanal rot, schnell blinkend | Überstromabschaltung (Überlast oder Kurzschluss) |
| Kanal rot, langsam blinkend | eingeschaltet, aber kein Strom (keine Last) |
| Kanal gelb | Handbetrieb |
| NETZ grün | Versorgung (ab 9 V) vorhanden und Basis antwortet |
| NETZ rot blinkend | Basis antwortet nicht oder Versorgung unter 9 V |
| NETZ rot, schnell blinkend | falsche Grundplatine (Kennung an X1.14 passt nicht): Basis bleibt im Reset, alle Kanäle aus |
| NETZ blau blinkend | Firmware der Basis wird aufgespielt (ca. 2 s) |
| HAND | Handbetrieb aktiv |
| PROG (rot, diskret) | Programmiermodus |
