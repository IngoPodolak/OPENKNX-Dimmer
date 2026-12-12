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
| Einspeisung | WAGO 2604-1104 (+ + − −), TVS SMBJ30A, 2 × 470 µF Hybrid-Polymer | je Pol zwei Klemmen zum Durchbrücken |
| Verpolschutz | N-MOSFET BSC010N04LS im Minuspfad, Z-Diode 12 V | |
| Kanal (12×) | MOSFET BSC016N06NS (60 V) → Shunt 2 mΩ → Mini-Flachsicherung (ATM, 10 A für bis 7,5 A Dauerstrom, 15 A für 10 A Dauerstrom) in 2 Clips Keystone 3557 → GND | Freilaufdiode LMBR360FT1G je Kanal |
| Strommessung | INA381A3 je Kanal (Komparator 12 A) | |
| Gate-Treiber | UCC27523 × 6 (invertierend) an 12 V (L78L12) | IN ohne Ansteuerung high → Kanal aus |
| PWM | TLC59711, Ausgänge ziehen IN der Treiber auf Low = Kanal an | |
| Messung | ADS7953 + REF3025 (2,5 V) | |
| Register | 2 × 74HC165, 74LVC1G08 (Takt-Gate), 74LVC1G126 (MISO) | |
| Wächter | 74LVC1G123 → Freigabe aller Gate-Treiber | |
| Trennung | ISO6762DWR (pinkompatibel ISO7762), 8 mm, Frässchlitz | |
| KNX-/SELV-Insel | KNX-Busklemme, X1, Seite 1 des Isolators, BASE_ID 4,7 kΩ | links unten |
| Logikversorgung | TPS560430 (24 → 5 V), AMS1117-3.3 | |

## Controllerfront (101 × 36 mm, 6 Lagen)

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
