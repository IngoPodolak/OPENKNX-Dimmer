# Hardware

## Anschlusslage (Ansicht von vorne, eingebaut)

```
 OBEN    Abgänge (WAGO 2604-1109, 2 x 9):  +  1  2  +  3  4  +  5  6 | +  7  8  +  9 10  + 11 12
 FRONT   Servicefeld (KNX, PROG-LED, PROG; USB-C, BOOT, RESET unter der Kappe) | 12 x Lichtpunkt + Taster | NETZ, HAND
 UNTEN   KNX-Busklemme | Einspeisung + + - - | Sicherungen F1 … F12 in einer Reihe (Raster 5,4 mm, Kanalnummer darunter)
```

Alle Anschlüsse sitzen in der Basis (nahe Hutschiene). Die Sicherungen stehen und lassen sich von vorne ohne Abnehmen der Frontkappe wechseln.

## Basis (101 × 86 mm, 6 Lagen)

| Block | Bauteile | Hinweis |
|---|---|---|
| Einspeisung | WAGO 2604-1104 (+ + − −), TVS SMBJ30A, 2 × 470 µF Hybrid-Polymer | je Pol zwei Klemmen. Zusammen tragen sie höchstens 40 A, deshalb begrenzt die Front-Firmware den Summenstrom (siehe sicherheit.md) |
| Verpolschutz | N-MOSFET BSC010N04LS im Minuspfad, Z-Diode 12 V | |
| Kanal (12×) | MOSFET BSC016N06NS (60 V) → Shunt 2 mΩ → Mini-Flachsicherung (ATM, 10 A für bis 7,5 A Dauerstrom, 15 A für 10 A Dauerstrom) in 2 Clips Keystone 3557 → GND | Freilaufdiode LMBR360FT1G je Kanal |
| Strommessung | INA381A3 je Kanal (Komparator 12 A) | Vierleiter-Abgriff: beide Messleitungen (IN+ Pin 1, IN− Pin 10) beginnen mit eigener Durchkontaktierung im Lötfeld des Shunts nahe dessen Messpunkten, ohne Laststrom (`gen/abgriff_kelvin.py`). Gerechneter Fehler aus dem Kupfer unter 2 % (vorher ca. +10 %) |
| Gate-Treiber | UCC27523 × 6 (invertierend) an 12 V (L78L12) | IN ohne Ansteuerung high → Kanal aus. Bei 12-V-Versorgung liefert der L78L12 nur etwa 10 V; das reicht für die MOSFETs (für 10 V Gate-Spannung spezifiziert) |
| Basis-Controller | STM32G0B1RBT6 (LQFP-64, ebenso RCT6/RET6): 12 × PWM, 15 × ADC, 12 Sicherungseingänge, SPI zur Front | PWM-Ausgang low = Kanal an, Pull-up 10 kΩ je Leitung hält den Kanal im Reset aus |
| Pull-ups PWM | RPU1–8, RPU12: 10 kΩ nach +3,3 V. **RPU9–11: 10 kΩ nach GND** an einem Via der Leitung | Die drei Plätze in der Pull-up-Reihe waren auf der Platine nicht anschließbar. Aus bleibt der Kanal durch DRV_EN (R25, 680 Ω nach GND sperrt alle Treiber, solange der Controller nicht läuft); der Widerstand begrenzt die Spannung am hochohmigen Pin |
| Referenz | REF3025 (2,5 V) an VREF+ | |
| Sicherungserkennung | je Kanal 10 kΩ an +12 V, Teiler 100 kΩ / 47 kΩ, 100 nF | |
| Reset und Startlader | LATCH über Schottky-Diode an NRST, MOSI über 4,7 kΩ an BOOT0 | die Front programmiert den Controller selbst |
| Prüfpunkte | SWDIO, SWCLK, NRST, GND, 3V3 (TP1–TP5) | Reserve für ein ST-Link |
| Trennung | **ISO6762FDWR** (Ersatz ISO7762FDWR), 8 mm, Frässchlitz | F-Typ: Ausgänge low, solange die Front nicht versorgt ist. LATCH low hält den Basis-Controller dann im Reset, MOSI low wählt beim Start das Programm. Der Typ ohne F hat dieselben Anschlüsse, würde aber einen fabrikneuen Controller beim Einschalten der Front einmal zurücksetzen (danach hilft nur 24 V aus/ein) |
| KNX-/SELV-Insel | KNX-Busklemme (Pole nebeneinander, + rechts, Leitung von unten), X1, Seite 1 des Isolators, BASE_ID 4,7 kΩ | links unten |
| Logikversorgung | TPS560430 (24 → 5 V), AMS1117-3.3 | |

## Controllerfront (101 × 36 mm, 4 Lagen, Universal-Front)

Siehe [`common/controllerfront/README.md`](../common/controllerfront/README.md). Für den Dimmer: 12 Kanal-Lichtpunkte, 12 Kanaltaster, HAND-Taster, keine 1-Wire-Schnittstelle.

## X1 (2 × 7, Raster 2,54)

Belegung nach [`common/controllerfront/pinbelegung_X1.csv`](../common/controllerfront/pinbelegung_X1.csv). Pin 5 (+5V_F) und Pin 13 (1WIRE) sind auf der Dimmer-Basis nicht beschaltet.
Die Buchse sitzt auf der Unterseite der Front. In ihrem Footprint ist die Nummerierung gespiegelt; `gen/design.py` (`x1_rev`) ordnet die Kontakte so zu, dass jeder Kontakt über dem gleichnamigen Pin der Basis liegt.

## Lagenaufbau

| Lage | Basis | Front |
|---|---|---|
| F | Bauteile, Leistung (2 oz) | Lichtpunkte, Taster, USB-C |
| In1 | GND-Fläche (Insel: KNX−) | GND-Fläche |
| In2 | Bahnen Shunt → Sicherung (2 oz), Signale | Signale |
| In3 | Bahnen Shunt → Sicherung (2 oz), Signale | Signale |
| In4 | +24-V-Fläche | +3V3-Fläche |
| B | Bauteile, Leistung (2 oz) | RP2040, Flash, NanoBCU, Register |

Die Bahnen Shunt → Sicherung (SF1–SF12) liegen in In2 und In3 parallel (je 1,8 mm, 2 oz) und vor der Sicherungsreihe zusätzlich auf den Außenlagen. Sie laufen schräg und kreuzungsfrei vom MOSFET-Raster (7,2 mm) auf das Sicherungsraster (5,4 mm).

## Am Muster prüfen (Stand 14.12.2026)

- **3,3-V-Regler AMS1117:** Am Ausgang sitzen Keramikkondensatoren. Der Regler ist für Tantal ausgelegt; mit Keramik läuft er meist stabil, das ist aber nicht garantiert. Am Muster die 3,3 V mit dem Oszilloskop ansehen (Schwingen im Bereich 10 kHz … 1 MHz). Schwingt er, 1 Ω in Reihe zum 22-µF-Ausgangskondensator oder einen Tantal 22 µF bestücken.
- Bestand und Ersatztypen: [lieferbarkeit.md](lieferbarkeit.md).

## Betrieb mit 12 V

Das Gerät ist für 12- und 24-V-Streifen ausgelegt (Versorgung 12–24 V DC, höchstens 25 V). Bei 12 V am Muster prüfen:
- **Treiberspannung** (Seite „Diagnose“): erwartet etwa 10 V statt 12 V.
- **Sicherungserkennung:** Der Pull-up der Erkennung hängt an der Treiberspannung. Bei 10 V liegen am Eingang des Basis-Controllers 3,2 V (Kanal aus) bzw. etwa 2,4 V (Kanal an) – knapp über der Schaltschwelle von 2,3 V. Sicherung bei 12 V einmal ziehen und die Meldung prüfen.
