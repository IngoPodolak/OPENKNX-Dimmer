# OpenKNX-Controllerfront (gemeinsamer Baustein)

> Stand 12.12.2026, Version 0.1 (Konzept, noch nicht gezeichnet).
> Dieser Ordner liegt **gleichlautend** in allen Geräte-Repositories (Schaltaktor, LED-Dimmer, Heizungsaktor).
> Änderungen immer in allen drei Repositories gleichzeitig machen.

Die Controllerfront ist die Frontplatine aller OpenKNX-Geräte dieser Familie. Sie ist ein **vollständiger, eigenständiger KNX-Controller**:
KNX-Ankopplung, Mikrocontroller, USB-C, Bedienung und Anzeige sitzen auf ihr.
Die Grundplatine („Basis“) enthält nur noch Klemmen, Versorgung und den Leistungsteil des jeweiligen Geräts.

![Blockschaltbild](blockschaltbild.svg)

Dateien in diesem Ordner: `blockschaltbild.svg` (+ `.png`), `pinbelegung_X1.csv`, `gpio_front.csv`, `vorschau/` (10 Vorschaubilder der Frontoptik + Skript `front_vorschau.py`).

## 1. Warum so

| Vorteil | Erklärung |
|---|---|
| Ein Design für alle Geräte | Nur Breite (6 TE / 12 TE) und Anzahl der LEDs/Taster ändern sich. Der Controller-Kern ist überall gleich. |
| Einzeln prüfbar | Die Front lässt sich allein über USB-C flashen und am KNX testen, ohne Netzspannung. |
| Front sieht nie Netzspannung | Die galvanische Trennung sitzt auf der **Basis**. Am Verbinder X1 liegen nur KNX-/SELV-Signale. |
| Logik am Bus versorgt | Fällt die Versorgung der Basis aus (L+N bzw. 24 V), bleibt das Gerät in der ETS erreichbar und meldet „Versorgung fehlt“ bzw. „Vorsicherung ausgelöst“ auf den Bus. |
| Handbetrieb nur mit Bus | Bewusst so festgelegt: Die Front wird **nur** aus dem Bus versorgt, ohne Busspannung gibt es keinen Handbetrieb. Das hält den Aufbau einfach (kein zweiter, isolierter Wandler). Der Basis-Controller bestimmt bei Busausfall den Zustand der Ausgänge (Parameter „Verhalten bei Busspannungsausfall“, Lebenszeichen über LINK). |
| Echtzeit bleibt auf der Basis | Schalten im Nulldurchgang, PWM und Messung macht der Basis-Controller. Die Front schickt nur Befehle. |

## 2. Aufbau

| Block | Festlegung |
|---|---|
| KNX | OpenKNX **NanoBCU V2, NCN5130, Variante VCC2 = 5 V**, steckbar auf der Unterseite der Front |
| Versorgung | **nur aus dem KNX-Bus** über die NanoBCU (bis 40 mA Busstrom). 5 V für die LEDs, LDO 5 V → 3,3 V (z. B. ME6211C33) für RP2040 und Logik |
| Controller | **RP2040** (einzeln, kein XIAO-Modul) + **16 MB QSPI-Flash** (W25Q128JV) + 12-MHz-Quarz, wie OpenKNX REG1 |
| USB-C | direkt am RP2040 (UF2), Buchse **stehend in der Front, unter der Magnetkappe**, daneben BOOT und RESET |
| Anzeige | **adressierbare RGB-LEDs** (WS2812B-2020 o. ä., 5 V) in einer Kette, Pegelwandler 74AHCT1G125 (3,3 V → 5 V) |
| PROG-LED | **diskrete rote LED** direkt am GPIO (muss auch bei hängender LED-Kette/Firmware gehen) |
| Taster | Schieberegister **74HC165** in Kette (2 Stück = 16 Eingänge bei 12 Kanälen, erweiterbar bis 4): Kanaltaster und HAND |
| 1-Wire | optional **DS2484** (I²C 0x18) auf der Front, kompatibel zum OpenKNX-OneWire-Modul; Sensorklemme sitzt auf der Basis |
| Verbindung zur Basis | **X1: 2 × 7 Pins, Raster 2,54 mm** (Buchsenleiste Front, Stiftleiste Basis) |

### Strombudget (am Bus)

| Verbraucher | 5 V | Bemerkung |
|---|---|---|
| RP2040 + Flash (über LDO) | ca. 30 mA | bei 125 MHz, beide Kerne |
| 14 RGB-LEDs Ruhestrom | ca. 10–14 mA | 2 Geräte-LEDs + 12 Kanal-Lichtpunkte (Variante 1) |
| 14 RGB-LEDs leuchtend | ca. 20–30 mA | Firmware begrenzt die Helligkeit (Standard 15 %, nachts dimmbar) |
| 74HC165, DS2484, Isolator-Seite 1 | < 5 mA | |
| **Summe** | **ca. 65–80 mA** | entspricht ca. 0,4 W → ca. 15–20 mA Busstrom (mit Wandlerverlusten) |

Die Firmware begrenzt die Summe der LED-Helligkeit, damit 40 mA Busstrom nie überschritten werden.

## 3. Verbinder X1 (Front ↔ Basis)

Alle Signale sind **KNX-/SELV-seitig**. Die Trennung zum Leistungsteil (Isolator ISO7741, 8 mm, Frässchlitz) sitzt auf der Basis direkt neben X1.

| Pin | Signal | Richtung | Pin | Signal | Richtung |
|---|---|---|---|---|---|
| 1 | KNX+ | Basis → Front | 2 | KNX− | Basis → Front |
| 3 | GND (KNX-Seite) | – | 4 | GND (KNX-Seite) | – |
| 5 | +5V_F (max. 50 mA) | Front → Basis | 6 | +3V3_F (max. 20 mA) | Front → Basis |
| 7 | LINK_TX | Front → Basis | 8 | LINK_RX | Basis → Front |
| 9 | BASE_RUN (low = Reset) | Front → Basis | 10 | BASE_BOOT (high = Bootloader) | Front → Basis |
| 11 | I2C_SDA | ↔ | 12 | I2C_SCL | Front → Basis |
| 13 | 1WIRE (zur Sensorklemme) | ↔ | 14 | IRQ (open drain, low-aktiv) | Basis → Front |

- **KNX+ / KNX−:** Die KNX-Klemme bleibt unten auf der Basis (Designrichtlinie). Die Busleitung geht über X1 zur NanoBCU.
- **+3V3_F:** versorgt Seite 1 des Isolators auf der Basis. Seite 2 versorgt die Basis selbst.
- **LINK_TX/RX, BASE_RUN, BASE_BOOT:** genau die vier Kanäle eines **ISO7741** (3 hin, 1 zurück).
- **I2C, 1WIRE, IRQ:** nur für SELV-Peripherie auf der Basis-Insel (z. B. Temperatursensor, DS2484, Erweiterungen). Nie über die Trennung führen.

## 4. RP2040 der Front – GPIO-Belegung

| GPIO | Funktion | GPIO | Funktion |
|---|---|---|---|
| 0 | KNX_TX (UART0) → NanoBCU | 14 | IRQ von X1 |
| 1 | KNX_RX (UART0) ← NanoBCU | 15 | Reserve (Testpad) |
| 2 | KNX_SAVE (Busspannungsausfall) | 16 | I2C0 SDA |
| 3 | Reserve (Testpad) | 17 | I2C0 SCL |
| 4 | LINK_TX (UART1) | 18–22 | Reserve (Testpads) |
| 5 | LINK_RX (UART1) | 23–25 | Reserve |
| 6 | BASE_RUN | 26 | ADC0: KNX-Busspannung (Teiler) |
| 7 | BASE_BOOT | 27 | ADC1: +5 V-Überwachung |
| 8 | LED_DATA → 74AHCT1G125 → RGB-Kette | 28 | ADC2: NTC Fronttemperatur (optional) |
| 9 | PROG_LED (diskret rot) | 29 | Reserve |
| 10 | PROG_BTN | USB | USB-C (UF2) |
| 11 | IN_CLK (74HC165 CP) | QSPI | 16-MB-Flash, BOOTSEL-Taster an QSPI_SS |
| 12 | IN_LOAD (74HC165 /PL) | RUN | RESET-Taster |
| 13 | IN_DATA (74HC165 QH) | | |

## 5. Reihenfolge in den Ketten

**RGB-LED-Kette (LED_DATA):**

| Index | LED |
|---|---|
| 0 | NETZ (Basis versorgt und Verbindung zur Basis aktiv) |
| 1 | HAND |
| 2 … n+1 | Kanal 1 … n (ein Lichtpunkt je Kanal) |

**Eingangskette (74HC165):** Bit 0 = HAND-Taster, Bit 1 … n = Kanaltaster 1 … n. Alle Geräte haben Taster, keine Schiebeschalter.

**Farbschema (Firmware-Standard, in der ETS änderbar):** grün = ein · grün gedimmt = Dimmwert < 50 % · aus = dunkel · rot = Fehler (Sicherung, FI, Überstrom, Antrieb fehlt) · rot blinkend = Grenzwert · gelb = Handbetrieb · blau = Info (z. B. Messwert-Meldung).

## 6. Verbindung zum Basis-Controller (LINK)

- UART 921 600 Baud, 8N1, Rahmen mit COBS-Kodierung und CRC-16.
- Die Front schickt Befehle (Kanal ein/aus, Dimmwert, Stellgröße, Parameter).
- Die Basis schickt Zustände, Messwerte und Fehler sowie **alle 100 ms ein Lebenszeichen**.
- Bleibt das Lebenszeichen 500 ms aus: NETZ-LED aus, KNX-Meldung „Versorgung Basis fehlt“.
- **Firmware der Basis:** Die Front setzt BASE_BOOT + BASE_RUN und überträgt die Basis-Firmware über LINK (UART-Bootloader im Flash der Basis). So genügt ein Update über ETS oder USB-C für das ganze Gerät.
- Erstes Flashen der Basis ab Werk: USB-Testpads bzw. SWD-Testpads auf der Basis.

## 7. Pflichten der Basis (alle Geräte)

| Punkt | Festlegung |
|---|---|
| KNX-Klemme | unten, steckbar, rot/schwarz, kurz zu X1 Pin 1/2 |
| SELV-Insel | KNX-Klemme, X1, Seite 1 des ISO7741, 1-Wire-Klemme; **8 mm** Luft-/Kriechstrecke zur Netzseite plus Frässchlitz unter dem Isolator |
| Isolator | **ISO7741** (verstärkt, breites SOIC-16), auch beim 24-V-Dimmer, damit KNX potentialfrei bleibt, wenn das 24-V-Netzteil Minus auf PE hat |
| Basis-Controller | RP2040 + Flash, eigene Versorgung aus L+N (gekapseltes Netzteilmodul) bzw. aus 24 V |
| Aufgaben Basis | Relais/Triacs/MOSFETs schalten, Nulldurchgang, PWM, Strom-/Spannungsmessung, Sicherungsüberwachung |

## 8. Mechanik

- Controller-Kern (Servicefeld) links: KNX-Schriftzug, PROG-LED, PROG-Taster, USB-C, BOOT, RESET. Breite ca. 13,5 mm, bei allen Geräten gleich.
- Gerätespalte rechts: NETZ- und HAND-LED, ca. 11,5 mm.
- Dazwischen das Kanalfeld, Raster je Gerät (z. B. 6 TE: 12 Kanäle).
- Zwei Breiten: **6 TE (105 mm)** und **12 TE (210 mm)**. Der Kern ist in KiCad ein wiederverwendbarer Block (hierarchisches Blatt + gleiche Platzierung).
- **Frontoptik: Variante 1 „Lichtpunkt“** (festgelegt 12.12.2026): je Kanal ein runder RGB-Lichtpunkt hinter klarem Fenster Ø 2,2 mm, Nummer darüber, Bedienelement darunter. Vorlage: `vorschau/Frontoptik_01_lichtpunkt.png`. Die übrigen Vorschaubilder bleiben nur als Referenz.
- Die Geräte-LED oben rechts heißt **NETZ** (in den Vorschaubildern noch „BUS“ beschriftet).

## 9. Umstellung der Geräte

| Gerät | Heute | Umstellung |
|---|---|---|
| Schaltaktor | Front mit KNX-RP2040 und NanoBCU, Isolator auf der Front, LEDs über 74HC595 | Isolator auf die Basis verlegen, X1 neu (2×7 statt 1×8 auf Netzpotential), LEDs auf RGB-Kette |
| LED-Dimmer | RP2040, NanoBCU, USB-C auf der Basis (2. Fassung der Richtlinie), Front nur Anzeige | RP2040/NanoBCU/USB-C auf die Front, Basis-Controller bleibt für PWM und Messung, ISO7741 statt ISO7731F an der NanoBCU |
| Heizungsaktor | XIAO RP2040 auf der Front, WS2812B-2020, 16-poliges Flachband | XIAO durch RP2040 + 16 MB Flash ersetzen, X1 2×7, Basis-Controller für Triacs, Ux/Nx nach unten (v1.1) |

## 10. Vor der Umsetzung prüfen

1. NanoBCU V2, Variante VCC2 = 5 V: maximal entnehmbarer Strom an VCC2 laut OpenKNX-Wiki.
2. WS2812B-2020 bzw. Alternative: Ruhestrom, Verfügbarkeit bei JLCPCB und Lichtausbeute durch das Ø-2,2-mm-Fenster.
3. ISO7741: Kanalrichtung (3 hin, 1 zurück) gegen die Belegung in Abschnitt 3.
4. UART-Bootloader für den Basis-RP2040 (zweite Stufe im Flash) auswählen.
5. Bauhöhe USB-C stehend unter der Magnetkappe.
