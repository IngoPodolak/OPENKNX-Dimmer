# OpenKNX-Controllerfront (gemeinsamer Baustein)

> Stand 12.12.2026, Version 0.2 (Designrichtlinie 4. Fassung: einziger Controller des Geräts, Basis ohne Mikrocontroller).
> Dieser Ordner liegt **gleichlautend** in allen Geräte-Repositories (Schaltaktor, LED-Dimmer, Heizungsaktor).
> Änderungen immer in allen drei Repositories gleichzeitig machen.

Die Controllerfront ist die Frontplatine aller OpenKNX-Geräte dieser Familie. Sie ist ein **vollständiger, eigenständiger KNX-Controller**:
KNX-Ankopplung, Mikrocontroller, USB-C, Bedienung und Anzeige sitzen auf ihr.
Die Grundplatine („Basis“) enthält nur noch Klemmen, Versorgung, den Leistungsteil und einfache SPI-Bausteine – **keinen eigenen Mikrocontroller**. Der RP2040 der Front ist der einzige Controller des Geräts.

![Blockschaltbild](blockschaltbild.svg)

Dateien in diesem Ordner: `blockschaltbild.svg` (+ `.png`), `pinbelegung_X1.csv`, `gpio_front.csv`, `vorschau/` (10 Vorschaubilder der Frontoptik + Skript `front_vorschau.py`).

## 1. Warum so

| Vorteil | Erklärung |
|---|---|
| Ein Design für alle Geräte | Nur Breite (6 TE / 12 TE) und Anzahl der LEDs/Taster ändern sich. Der Controller-Kern ist überall gleich. |
| Einzeln prüfbar | Die Front lässt sich allein über USB-C flashen und am KNX testen, ohne Netzspannung. |
| Front sieht nie Netzspannung | Die galvanische Trennung sitzt auf der **Basis**. Am Verbinder X1 liegen nur KNX-/SELV-Signale. |
| Logik am Bus versorgt | Fällt die Versorgung der Basis aus (L+N bzw. 24 V), bleibt das Gerät in der ETS erreichbar und meldet „Versorgung fehlt“ bzw. „Vorsicherung ausgelöst“ auf den Bus. |
| Nur ein Controller | Kein zweiter RP2040, kein Flash/Quarz auf der Basis, keine zweite Firmware, kein LINK-Protokoll – spart Platz (z. B. Heizungsaktor 12 Kanäle in 6 TE) und Aufwand. |
| Handbetrieb nur mit Bus | Bewusst so festgelegt: Die Front wird **nur** aus dem Bus versorgt, ohne Busspannung gibt es keinen Handbetrieb. Bei Busausfall schaltet ein **Wächter auf der Basis** die Ausgaberegister in den Ausfallzustand des Geräts (Hardware, siehe Abschnitt 7). Vor dem Abschalten der Busspannung (KNX_SAVE) kann die Front noch einen letzten Zustand ausgeben. |
| Echtzeit auf der Front | Schalten im Nulldurchgang, PWM und Messung macht der RP2040 der Front über SPI durch den Isolator (Laufzeit < 20 ns, SPI bis ca. 10 MHz). Kanal-PWM mit hoher Frequenz (Dimmer) übernimmt ein PWM-Baustein auf der Basis, der seinen Wert hält. |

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

Alle Signale sind **KNX-/SELV-seitig**. Die Trennung zum Leistungsteil (Isolator **ISO7762**, 4 hin / 2 zurück, 8 mm, Frässchlitz) sitzt auf der Basis direkt neben X1.

| Pin | Signal | Richtung | Pin | Signal | Richtung |
|---|---|---|---|---|---|
| 1 | KNX+ | Basis → Front | 2 | KNX− | Basis → Front |
| 3 | GND (KNX-Seite) | – | 4 | GND (KNX-Seite) | – |
| 5 | +5V_F (max. 50 mA) | Front → Basis | 6 | +3V3_F (max. 20 mA) | Front → Basis |
| 7 | SPI_SCK | Front → Basis | 8 | SPI_MOSI | Front → Basis |
| 9 | SPI_MISO | Basis → Front | 10 | CS_ADC (low = Messwandler) | Front → Basis |
| 11 | LATCH (Übernahme + Wächter) | Front → Basis | 12 | IRQ (low-aktiv) | Basis → Front |
| 13 | 1WIRE (zur Sensorklemme) | ↔ | 14 | BASE_ID (Widerstand auf der Basis) | Basis → Front |

- **KNX+ / KNX−:** Die KNX-Klemme bleibt unten auf der Basis (Designrichtlinie). Die Busleitung geht über X1 zur NanoBCU.
- **+3V3_F:** versorgt Seite 1 des Isolators auf der Basis. Seite 2 versorgt die Basis selbst.
- **SPI_SCK, SPI_MOSI, CS_ADC, LATCH, SPI_MISO, IRQ:** genau die sechs Kanäle des **ISO7762** (4 hin, 2 zurück).
- **1WIRE, BASE_ID:** nur auf der SELV-Insel der Basis, nie über die Trennung führen. BASE_ID: Widerstand nach GND auf der Basis, Pull-up 10 kΩ auf der Front → die Firmware erkennt, welche Basis steckt (z. B. 0 Ω Schaltaktor, 4,7 kΩ Dimmer, 10 kΩ Heizungsaktor, offen = keine Basis).

## 4. RP2040 der Front – GPIO-Belegung

| GPIO | Funktion | GPIO | Funktion |
|---|---|---|---|
| 0 | KNX_TX (UART0) → NanoBCU | 14 | IRQ von X1 |
| 1 | KNX_RX (UART0) ← NanoBCU | 15 | LATCH → X1 (Übernahme + Wächter) |
| 2 | KNX_SAVE (Busspannungsausfall) | 16 | I2C0 SDA (DS2484) |
| 3 | Reserve (Testpad) | 17 | I2C0 SCL |
| 4 | SPI0 MISO ← X1 | 18–22 | Reserve (Testpads) |
| 5 | CS_ADC → X1 | 23–25 | Reserve |
| 6 | SPI0 SCK → X1 | 26 | ADC0: KNX-Busspannung (Teiler) |
| 7 | SPI0 MOSI → X1 | 27 | ADC1: +5 V-Überwachung |
| 8 | LED_DATA → 74AHCT1G125 → RGB-Kette | 28 | ADC2: BASE_ID (Kennung der Basis) |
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

## 6. Ansteuerung der Basis (SPI über Isolator)

Ein Zyklus (typ. alle 10 ms, bei Nulldurchgangsschaltung synchron zur Netzfrequenz):

1. **LATCH low** → die Eingangskette (74HC165) der Basis übernimmt ihre Eingänge (Sicherungen, Spannung vorhanden …).
2. **LATCH high**, dann n × 8 Takte auf SPI_SCK: MOSI schiebt die neuen Ausgangswerte in die Ausgaberegister, gleichzeitig kommen die Eingänge über MISO zurück (74HC165 → Puffer, nur aktiv solange CS_ADC high ist).
3. **LATCH low → high**: steigende Flanke übernimmt die Ausgänge und **triggert den Wächter**.
4. Messwandler: **CS_ADC low**, SPI-Transfer, Daten über MISO; DRDY des Wandlers kommt über IRQ.

**Wächter:** 74LVC1G123 (retriggerbares Monoflop, ca. 200 ms) an LATCH. Bleiben die Impulse aus (Busausfall, Absturz, Front abgezogen), geht /OE der Ausgaberegister auf high → Ausfallzustand. Nach dem Einschalten bleiben die Ausgänge aus, bis die Front den ersten gültigen Zyklus geschickt hat.

**Firmware:** Es gibt nur die Front-Firmware. Update über ETS oder USB-C, die Basis braucht keins.

## 7. Pflichten der Basis (alle Geräte)

| Punkt | Festlegung |
|---|---|
| KNX-Klemme | unten, steckbar, rot/schwarz, kurz zu X1 Pin 1/2 |
| SELV-Insel | KNX-Klemme, X1, Seite 1 des ISO7762, 1-Wire-Klemme, BASE_ID-Widerstand; **8 mm** Luft-/Kriechstrecke zur Netzseite plus Frässchlitz unter dem Isolator |
| Isolator | **ISO7762** (verstärkt, breites SOIC-16, 4 hin / 2 zurück), auch beim 24-V-Dimmer, damit KNX potentialfrei bleibt |
| Kein Mikrocontroller | Ausgaberegister (74HC595 / TPIC6B595 / TLC5925), Messwandler (SPI), Eingangskette (74HC165) direkt am isolierten SPI |
| Wächter | 74LVC1G123 an LATCH → /OE der Ausgaberegister; Ausfallzustand je Gerät festlegen und in der README nennen |
| Versorgung Basisseite | aus L+N (gekapseltes Netzteilmodul) bzw. aus 24 V; versorgt Seite 2 des Isolators und den Leistungsteil |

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
| Schaltaktor | Front mit KNX-RP2040 und NanoBCU, Isolator auf der Front, Mess-Controller auf der Basis, LEDs über 74HC595 | Mess-Controller entfällt, ADS131M08 + Relais-Register direkt am isolierten SPI (ISO7762 auf der Basis), X1 neu, LEDs auf RGB-Kette |
| LED-Dimmer | RP2040, NanoBCU, USB-C auf der Basis (2. Fassung der Richtlinie), Front nur Anzeige | RP2040/NanoBCU/USB-C auf die Front, eigener Controller (STM32G0B1) für PWM und Messung auf der Basis am isolierten SPI, ISO7762 – **Ausnahme** von „Basis ohne Mikrocontroller“ (flackerfreies Dimmen bis 0,1 %); LATCH = Reset des Basis-Controllers, MOSI wählt beim Start dessen Startlader |
| Heizungsaktor | XIAO RP2040 auf der Front, WS2812B-2020, 16-poliges Flachband | Controllerfront, X1 2×7, TLC5925 + MCP3204 am isolierten SPI, Ux/Nx und KNX nach unten, Netzteil auf der Platinenunterseite (v1.1) |

## 10. Vor der Umsetzung prüfen

1. NanoBCU V2, Variante VCC2 = 5 V: maximal entnehmbarer Strom an VCC2 laut OpenKNX-Wiki.
2. WS2812B-2020 bzw. Alternative: Ruhestrom, Verfügbarkeit bei JLCPCB und Lichtausbeute durch das Ø-2,2-mm-Fenster.
3. ISO7762: Kanalrichtung (4 hin, 2 zurück) gegen die Belegung in Abschnitt 3, Verfügbarkeit bei JLCPCB/LCSC.
4. Wächterzeit (74LVC1G123, R/C) je Gerät festlegen.
5. Bauhöhe USB-C stehend unter der Magnetkappe.
