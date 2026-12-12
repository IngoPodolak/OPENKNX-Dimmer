# Aufbau LED-Dimmer 12x (24 V, Constant Voltage)

## Eckdaten

| Merkmal | Wert |
| --- | --- |
| Kanäle | 12, Low-Side-PWM, gemeinsames +24 V (Common Anode) |
| Strom | 10 A je Kanal; Summe begrenzt durch die Eingangsklemmen (2 × 4 mm² je Pol) bzw. das Netzteil |
| Netzteil | z. B. Mean Well HLG-320H-24 / HLG-600H-24 |
| Lasten | einfarbig, CCT, RGB, RGBW, RGBCCT (Kanäle frei gruppierbar) |
| Bauform | 6 TE Hutschiene, optional Aufputz |
| Platinen | Leistungsplatine 101 × 86 mm (6 Lagen, 2 oz außen); Frontplatine 101 × 30 mm (6 Lagen) |

## Blöcke Leistungsplatine

| Block | Bauteile | Hinweis |
| --- | --- | --- |
| Einspeisung | WAGO 2604-1104, TVS SMBJ30A, 2 × 470 µF Hybrid-Polymer (EEH-ZS1V471P) | |
| Verpolschutz | N-MOSFET BSC010N04LS im Minuspfad, Z-Diode 12 V | ca. 0,6 W bei 25 A |
| Kanal (12×) | Sicherung Mini-Flachsicherung 10 A (Keystone 3568) → MOSFET BSC016N06NS (60 V, 1,6 mΩ) → Shunt 2 mΩ | Freilaufdiode SS54 je Kanal |
| Strommessung | INA381A3 (Gain 100) je Kanal, ADS7828 × 2 | Komparator schaltet bei 12 A den Treiber sofort ab |
| Gate-Treiber | UCC27524 × 6 an 12 V (L78L12) | |
| Sicherungsüberwachung | Teiler 100k/100k + CD4050 → TCA9555 | Firmware: Last vorhanden + kein Strom = Sicherung |
| Versorgung Logik | TPS560430 (24 → 5 V), AMS1117-3.3 | |
| KNX | NanoBCU stehend, ISO7731F | Kupferinsel ohne Ebenen |

## Blöcke Frontplatine

| Block | Bauteile |
| --- | --- |
| Controller | RP2040, W25Q128 (16 MB), 12-MHz-Quarz |
| USB | USB-C stehend (SHOU HAN TYPE-C 16PLT-H6.5), nur Daten |
| LEDs | 2 × AW9523B → 12 Duo-LEDs, 24V-LED, HAND-LED (rot+grün) |
| Bedienung | 12 × Schiebeschalter EIN/BUS/AUS (MSS23D19G20), Prog-Taste, BOOTSEL (innen) |

Die Schiebeschalter wirken direkt in Hardware: **EIN** zieht den Treibereingang IN auf High, **AUS** zieht EN auf Low, **BUS** lässt beides dem Controller.

## I²C-Adressen

| Baustein | Adresse | Aufgabe |
| --- | --- | --- |
| TCA9555 (U4) | 0x20 | EN-Rücklesen |
| TCA9555 (U5) | 0x21 | Sicherungs-Rückmeldung (CHS), OC_RESET |
| ADS7828 (U6) | 0x48 | Strom Kanal 1–8 |
| ADS7828 (U7) | 0x49 | Strom Kanal 9–12, 24-V-Messung, Temperatur (NTC) |
| AW9523B (U104) | 0x58 | LEDs Kanal 1–8 |
| AW9523B (U105) | 0x59 | LEDs Kanal 9–12, 24V, HAND |

Die Zuordnung LED → AW9523-Pin steht in `hardware/design.py` (Funktion `aw`, nach Lage optimiert). Die Firmware übernimmt sie aus dieser Tabelle.

## Flachbandleitung Leistung ↔ Front (2 × 16, Raster 2,54)

| Pin | Signal | Pin | Signal |
| --- | --- | --- | --- |
| 1 | +3V3 | 2 | GND |
| 3 | SDA | 4 | SCL |
| 5 | EXP_INT | 6 | MCU_TX (→ NanoBCU über Isolator) |
| 7 | MCU_RX | 8 | BCU_SAVE |
| 9 … 32 | IN1, EN1, IN2, EN2 … IN12, EN12 | | |

## Schaltplan

`docs/Schaltplan_LED-Dimmer_12x.pdf`: eine Seite je Bauteil mit Pins und Netzen, Pinnamen aus den Herstellersymbolen. `docs/ERC_Bericht.txt` enthält die automatische Regelprüfung.
