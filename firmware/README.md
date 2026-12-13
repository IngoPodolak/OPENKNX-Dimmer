# Firmware

Es gibt **eine** Firmware, sie läuft nur auf dem RP2040 der Controllerfront. Grundlage ist das OpenKNX-Projekt **OAM-LedDimmer** (GPL-3.0) mit einer eigenen Hardwarevariante.

| Thema | Umsetzung |
| --- | --- |
| KNX | NanoBCU V2 an UART0 (GPIO0/1), KNX_SAVE an GPIO2 |
| Basis erkennen | BASE_ID an ADC2: 4,7 kΩ = LED-Dimmer-Basis |
| SPI zur Basis | SPI0 (GPIO4/6/7), CS_ADC GPIO5, LATCH GPIO15, IRQ GPIO14 – siehe `common/controllerfront/gpio_front.csv` |
| PWM | TLC59711 (224 Bit, Befehl 0x25) direkt an MOSI, Takt nur bei CS_ADC = high, **immer volle 224-Bit-Rahmen senden**; Ausgang an = IN low am invertierenden Treiber, daher Wert = Dimmwert |
| Überstrom | OC_RESET = GPIO0 des ADS7953: beim Start als Ausgang **high** setzen (verriegelt), zum Löschen kurz low. Ohne Firmware hält ein Pull-up die Verriegelung |
| Eingänge | 2 × 74HC165: Bit 0..11 = Sicherung Kanal 1..12 (high bei ausgelöster oder fehlender Sicherung, unabhängig vom Kanalzustand; Kanal dann sofort abschalten) |
| Messung | ADS7953 (CS_ADC low): Kanal 0..11 = Strom 1..12 (0,2 V/A, Referenz 2,5 V, über 10 ms gemittelt; Nullpunkt je Kanal bei abgeschaltetem Kanal abgleichen), 12 = 24 V (× 11), 13 = NTC (10 k an 2,5 V), 14 = 12 V (× 5,55) |
| Wächter | spätestens alle 100 ms einen LATCH-Zyklus schicken, sonst schaltet die Basis alle Kanäle ab |
| Anzeige | WS2812B-Kette an GPIO8: 0 = NETZ, 1 = HAND, 2..13 = Kanal 1..12; PROG-LED GPIO9 |
| Taster | 74HC165-Kette an GPIO11..13: Bit 0 = HAND, Bit 1..12 = Kanal 1..12 |
| Summenstrom | Firmware begrenzt die Summe aller Kanäle (Netzteilgrenze als Parameter) |

Erstes Aufspielen: Magnetkappe abnehmen, BOOT halten, USB-C einstecken → der RP2040 meldet sich als Laufwerk (UF2). Die Front lässt sich so auch ohne Basis flashen.

## Stand der Prüfung (2026-12-13)

- Grundlage ist `OFM-LedModule` (Klasse `HWDimmer` mit den Varianten RP2040-PWM, PCA9685, WS2812) wie in `OAM-LedDimmer-AB`. Für dieses Gerät fehlt eine eigene Variante **TLC59711 über SPI**; die Strommessung dort ist fest auf INA238 (I²C) ausgelegt und muss für **ADS7953** ergänzt werden. Die fertige Firmware von AB-SmartHouse läuft also nicht unverändert.
- Der TLC59711 arbeitet mit festem Takt (ca. 152 Hz Grundperiode, in 128 Teilimpulse verteilt, wirksam ca. 19,5 kHz). Der ETS-Parameter „PWM-Frequenz" hat bei dieser Hardware keine Wirkung.
- Reihenfolge beim Start: zuerst Helligkeiten schreiben, dann LATCH-Impulse (Wächter) beginnen. Nach Ausfall der 24 V den TLC59711 neu beschreiben. Überstrom ist verriegelt: OC_RESET (GPIO0 des ADS7953) kurz auf Low.

