# Firmware

Grundlage ist das OpenKNX-Projekt **OAM-LedDimmer-AB** (GPL-3.0). Für diese Hardware ist eine eigene Hardwarevariante nötig:

| Thema | Umsetzung |
| --- | --- |
| PWM | RP2040 GPIO0–11 → Treiber-IN der Kanäle 1–12 (über Flachbandleitung) |
| Strommessung | ADS7828 0x48/0x49 per I²C; 2 mΩ × Gain 100 → 0,2 V/A |
| Überstrom | INA381-Komparator schaltet hart ab; Rücksetzen über OC_RESET (TCA9555 0x21) |
| Sicherungserkennung | CHS-Eingänge (TCA9555 0x21) + Strom = 0 bei eingeschaltetem Kanal |
| Schalterstellung | EN-Rücklesen (TCA9555 0x20): Schalter auf AUS oder Überstrom → EN low |
| LEDs | AW9523B 0x58/0x59, Zuordnung siehe `hardware/design.py` |
| Summenstrom | Firmware begrenzt die Summe aller Kanäle (Netzteilgrenze als Parameter) |
| Phasenversatz | PWM der Kanäle zeitlich versetzt (schont Netzteil und Elkos) |

Erstes Aufspielen: USB-C an der Front, Gerät dabei mit 24 V versorgt. Ein leerer RP2040 meldet sich automatisch als Laufwerk; später sind BOOT- und RESET-Taste im Servicefeld unter der Frontkappe zugänglich.
