# OpenKNX-Controllerfront (gemeinsamer Baustein)

> Stand 13.12.2026, **Version 1.0: eine Universal-Front für alle Geräte** (Designrichtlinie 4. Fassung). KiCad-Daten in [`kicad/`](kicad/README.md).
> Dieser Ordner liegt **gleichlautend** in allen Geräte-Repositories (Schaltaktor, LED-Dimmer, Heizungsaktor).
> Änderungen immer in allen drei Repositories gleichzeitig machen.

| Oberseite (Bedienseite) | Unterseite (RP2040, NanoBCU, X1) |
|:---:|:---:|
| <img src="bilder/platine_front_oben.png" alt="Front oben" width="420"> | <img src="bilder/platine_front_unten.png" alt="Front unten" width="420"> |

Die Controllerfront ist die Frontplatine aller OpenKNX-Geräte dieser Familie. Sie ist ein **vollständiger, eigenständiger KNX-Controller**:
KNX-Ankopplung, Mikrocontroller, USB-C, Bedienung und Anzeige sitzen auf ihr.
Die Grundplatine („Basis“) enthält nur noch Klemmen, Versorgung, den Leistungsteil und einfache SPI-Bausteine – **keinen eigenen Mikrocontroller**. Der RP2040 der Front ist der einzige Controller des Geräts.

> **Ausnahme LED-Dimmer:** Seine Basis hat einen eigenen Controller (STM32G0B1) für PWM und Messung, weil flackerfreies Dimmen bis 0,1 % mit einem PWM-Baustein am SPI nicht erreichbar ist. An der Front ändert das nichts: gleiche Platine, gleicher X1. Nur die Bedeutung zweier Leitungen ist beim Dimmer anders (Abschnitt 6a).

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
| Taster | 12 Kanaltaster + HAND über 2 × **74HC165** (16 Eingänge, 3 frei auf +3,3 V); Taster XKB TS-1187A 5,1 × 5,1 mm, auch für PROG, BOOT, RESET |
| 1-Wire | **DS2484** (I²C 0x18) auf der Front, immer bestückt, an X1.13; kompatibel zum OpenKNX-OneWire-Modul; Sensorklemme sitzt auf der Basis |
| Verbindung zur Basis | **X1: 2 × 7 Pins, Raster 2,54 mm** (Buchsenleiste Front, Stiftleiste Basis) |

## 2a. Universal-Front: eine Platine für alle Geräte

- **Höchstens 12 Kanäle.** Jeder Kanal hat einen RGB-Lichtpunkt und einen Taster. Dazu kommen NETZ, HAND und PROG.
- **Geräte mit weniger Kanälen** bestücken die gleiche Platine. Die übrigen Lichtpunkte und Taster bleiben dunkel bzw. ohne Funktion oder werden in der Firmware **umbelegt** – die Lichtpunkte sind RGB und können z. B. Messwerte, Betriebsarten, Störungen oder Sammelmeldungen anzeigen (Farbe, Helligkeit, Blinken).
- **Das Gehäuse passt sich an**, nicht die Platine: Beschriftung, Tastenkappen und Lichtfenster je Gerät. Im 12-TE-Gehäuse (Schaltaktor) sitzt die 6-TE-Front links über X1.
- **Was die Basis braucht:** X1 an der festen Stelle (Abschnitt 8), Isolator ISO7762F, BASE_ID-Widerstand. Mehr legt die Front nicht fest.

## 2b. Bauteile und Lieferbarkeit (geprüft 22.12.2026 bei JLCPCB)

| Bauteil | Teil | LCSC | Ersatz |
|---|---|---|---|
| Controller | RP2040 | C2040 | – (rund 38 000 auf Lager) |
| Flash | W25Q128JVSIQ | C97521 | – |
| Quarz 12 MHz | X322512MSB4SI (20 pF Last → **2 × 33 pF**) | C9002 | ABM8-272-T3 (10 pF, dann 15 pF) |
| RGB-Lichtpunkt | Worldsemi WS2812B-2020-**V6** | C52917434 (rund 949 000 auf Lager) | XINGLIGHT XL-2020RGBC-WS2812B (C5349955). Der frühere Typ ohne „V6“ (C965555) hat keinen Bestand mehr. Gleiches Lötbild, gleiche Pinfolge 1 DO / 2 GND / 3 DI / 4 VDD, deutlich kleinerer Ruhestrom |
| Pegelwandler | SN74AHCT1G125DBVR | C7484 | – |
| Tasterregister | 74HC165D | C5613 | – |
| 1-Wire | DS2484R+T | C124886 | – (rund 3 700 auf Lager) |
| LDO 3,3 V | ME6211C33M5G-N | C82942 | AP2112K-3.3TRG1 (C51118), gleiche Pinfolge |
| USB-C stehend 10,5 mm | G-Switch GT-USB-7051A | C2843970 | – (andere Lötbilder; die frühere 8,8-mm-Buchse passt nicht mehr) |
| USB-Schutz | USBLC6-2SC6 | C7519 | – |
| Dioden | B5819W | C8598 | SS14 |
| Taster | XKB TS-1187A-B-A-B 5,1 × 5,1 mm | C318884 | – |
| X1 | Buchsenleiste 2 × 7, 2,54 mm, 8,5 mm | C38844 | jede 2×7-Buchse 2,54 mm. Auf der Basis dazu eine Stiftleiste mit **langen Stiften** (Stiftende 19–23 mm über der Platine bei 24 mm Stapelabstand; beim Schaltaktor mit 26 mm: 21–25 mm) – z. B. **PZ254V-22-14-A70-2600** (LCSC C56446369, 2 × 7, 26 mm lang: 3 mm Lötseite, Stiftende 23 mm über der Platine; bei 24 mm den oberen Kunststoffkörper vor dem Einlöten 1–2 mm nach unten schieben, bei 26 mm nicht). Eine gewöhnliche Stiftleiste erreicht die Buchse nicht |
| KNX | OpenKNX NanoBCU V2 (VCC2 5 V) | – | selbst bestücken (OpenKNX-Modul) mit einer **geraden** Stiftleiste 1 × 7: das Modul liegt parallel zur Front, etwa **6 mm** Abstand zwischen Front-Rückseite und Modul; die Stifte auf der Modulseite danach **bündig kürzen**. Lötbild ist unverändert `NanoBCU_Soldered` aus der OpenKNX-KiCad-Bibliothek. Stift **KNX** ins eckige Lötauge (Beschriftung KNX … Vcc2 steht auf der Rückseite), das Modul liegt im aufgedruckten Rahmen Richtung Unterkante der Front |

Vor jeder Bestellung den Bestand im JLCPCB-Bestückungsdialog noch einmal prüfen; die Ersatzteile passen ohne Platinenänderung.

### Strombudget (am Bus)

| Verbraucher | 5 V | Bemerkung |
|---|---|---|
| RP2040 + Flash (über LDO) | ca. 30 mA | bei 125 MHz, beide Kerne |
| 14 RGB-LEDs Ruhestrom | V6: unter 1 mA im Schlafzustand (früherer Typ: 10–14 mA) | 2 Geräte-LEDs + 12 Kanal-Lichtpunkte (Variante 1) |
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

> Hinweis (14.12.2026): **IRQ liegt auf GPIO 22** (vorher 14). GPIO 14 sitzt am RP2040 zwischen IN_DATA und LATCH und ließ sich auf der Universal-Front nicht herausführen; GPIO 22 liegt an der freien Seite. SWD (SWCLK/SWDIO), +3,3 V und GND haben Testpunkte auf der Rückseite.

| GPIO | Funktion | GPIO | Funktion |
|---|---|---|---|
| 0 | KNX_TX (UART0) → NanoBCU | 14 | Reserve (frei, siehe Hinweis) |
| 1 | KNX_RX (UART0) ← NanoBCU | 15 | LATCH → X1 (Übernahme + Wächter) |
| 2 | KNX_SAVE (Busspannungsausfall) | 16 | I2C0 SDA (DS2484) |
| 3 | Reserve | 17 | I2C0 SCL |
| 4 | SPI0 MISO ← X1 | 18–21 | Reserve |
| 5 | CS_ADC → X1 | **22** | **IRQ von X1** (low-aktiv) |
| 6 | SPI0 SCK → X1 | 23–25 | Reserve |
| 7 | SPI0 MOSI → X1 | 26 | ADC0: KNX-Busspannung (Teiler) |
| 8 | LED_DATA → 74AHCT1G125 → RGB-Kette | 27 | ADC1: +5 V-Überwachung |
| 9 | PROG_LED (diskret rot) | 28 | ADC2: BASE_ID (Kennung der Basis) |
| 10 | PROG_BTN | 29 | Reserve |
| 11 | IN_CLK (74HC165 CP) | USB | USB-C (UF2) |
| 12 | IN_LOAD (74HC165 /PL) | QSPI | 16-MB-Flash, BOOTSEL-Taster an QSPI_SS |
| 13 | IN_DATA (74HC165 QH) | RUN | RESET-Taster |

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

**Ausnahme Schaltaktor (BASE_ID 0 Ω) – unbedingt beachten:** Dort ist X1.10 **high-aktiv** (high = Messtakt an die 12 Messchips) und der Schiebetakt der Ausgaberegister ist nicht gesperrt. Nach jeder Messabfrage stehen beliebige Daten in den Registern. Die Firmware darf deshalb **keine LATCH-Flanke vor dem Schieben** geben (Schritt 1/2 oben entfällt) und muss vor jeder steigenden LATCH-Flanke alle Registerbytes neu schieben – sonst bekommen Relaisspulen ungewollte Impulse. Ablauf: `docs/hardware.md` im Schaltaktor-Repository.

**USB und KNX nie gleichzeitig ohne USB-Isolator anschließen** (Vorgabe von OpenKNX): Die Masse der Front ist KNX-Minus. Zum Aufspielen über USB den Busstecker abziehen.

**Firmware:** Es gibt nur die Front-Firmware. Update über ETS oder USB-C, die Basis braucht keins (Ausnahme Dimmer, siehe 6a).

## 6a. Abweichung beim LED-Dimmer

| Leitung | Schaltaktor, Heizungsaktor | LED-Dimmer |
|---|---|---|
| LATCH | Übernahme + Wächter | **Reset des Basis-Controllers** (low = Reset). Der Pull-down der Front hält die Basis im Reset, bis die Front-Firmware läuft |
| CS_ADC | Messwandler auswählen | rahmt die Datenrahmen (48 Byte hin und zurück) |
| SPI_MOSI | Daten | Daten; beim Freigeben des Resets zusätzlich: low = Programm starten, high = Startlader |
| IRQ | DRDY des Messwandlers | zurzeit nicht benutzt |

Die Front spielt die Firmware der Dimmer-Basis selbst auf (über den Startlader des STM32 an derselben SPI-Schnittstelle). Der Isolator muss beim Dimmer der **F-Typ** sein (Ausgänge low ohne Front).

## 7. Pflichten der Basis (alle Geräte)

| Punkt | Festlegung |
|---|---|
| KNX-Klemme | unten, steckbar, rot/schwarz, kurz zu X1 Pin 1/2 |
| SELV-Insel | KNX-Klemme, X1, Seite 1 des ISO7762, 1-Wire-Klemme, BASE_ID-Widerstand; **8 mm** Luft-/Kriechstrecke zur Netzseite plus Frässchlitz unter dem Isolator |
| Isolator | **ISO7762** (verstärkt, breites SOIC-16, 4 hin / 2 zurück), auch beim 24-V-Dimmer, damit KNX potentialfrei bleibt |
| Kein Mikrocontroller | Ausgaberegister (74HC595 / TPIC6B595 / TLC5925), Messwandler (SPI), Eingangskette (74HC165) direkt am isolierten SPI |
| Wächter | 74LVC1G123 an LATCH → /OE der Ausgaberegister; Ausfallzustand je Gerät festlegen und in der README nennen |
| Versorgung Basisseite | aus L+N (gekapseltes Netzteilmodul) bzw. aus 24 V; versorgt Seite 2 des Isolators und den Leistungsteil |

## 8. Mechanik (Universal-Front v1.1)

| Maß (Ansicht von vorne, Ursprung oben links der Platine) | Wert |
|---|---|
| Platine | **101 × 36 mm**, 1,6 mm, **4 Lagen** (In1 GND, In2 +3,3 V) |
| **X1 Mitte** (Buchse 2 × 7 auf der Rückseite) | **x = 4,05 / y = 26,67 mm**, senkrecht, Pin 1 oben links |
| Befestigung M2,5 | (2,05 / 3,05) und (99,35 / 13,55) |
| Lichtpunkte Kanal 1–12 | y = 6,45; x = 16,72 + (Kanal − 1) × 6,333 |
| Taster Kanal 1–12 | y = 13,65; gleiche x wie die Lichtpunkte |
| NETZ / HAND (Lichtpunkt) / HAND-Taster | x = 95,3; y = 6,45 / 19,25 / 25,85 |
| PROG-LED / PROG / RESET / USB-C / BOOT | (6,0 / 6,6) · (5,05 / 11,45) · (10,45 / 4,65) · (10,65 / 19,4) · (10,45 / 29,6) |

- Lage und Raster entsprechen der bisherigen Dimmer-Front; Dimmer-Gehäuse passt ohne Änderung an den Tasten.
- Schaltaktor (12 TE): die Front sitzt links, X1 trifft die Basis an derselben Stelle (Basis-X1 x = 3,77, Abweichung 0,28 mm, im Gehäuse ausgleichen; das KNX-Modul liegt dort über Relais K2; deshalb hat der Schaltaktor 26 mm Stapelabstand und eine Isolierhaube über K2, siehe dessen docs/hardware.md). Das Gehäuse verteilt Beschriftung über die volle Breite.
- Heizungsaktor: die Basis hat X1 seit v3.0 (14.12.2026) an derselben Stelle (direkt gesteckt, Flachbandkabel entfällt).
- **Frontoptik: Variante 1 „Lichtpunkt“**, Geräte-LED oben rechts heißt **NETZ**.

## 9. Umstellung der Geräte

| Gerät | Umstellung auf die Universal-Front |
|---|---|
| Schaltaktor | Front tauschen (bisher 206 × 45 mm); Basis bleibt; Gehäuse: Frontteil auf 6-TE-Platine links anpassen |
| LED-Dimmer | Front tauschen (bisher 6 Lagen, ohne 1-Wire); Basis bleibt (Isolator ISO6762F/ISO7762F – **erledigt 14.12.2026**); Gehäuse: Servicefeld anpassen (USB-C sitzt 3,8 mm tiefer); Firmware auf IRQ = GPIO 22 und Start über LATCH angepasst |
| Heizungsaktor | Front tauschen; **Basis: X1 an die gemeinsame Stelle**, Flachbandkabel entfällt; Isolator ISO7762F – **erledigt 14.12.2026 (Basis v3.0)** |

## 10. Vor der Bestellung prüfen

1. DS2484-Pinbelegung gegen das Datenblatt: **geprüft** (1 SLPZ, 2 SDA, 3 SCL, 4 GND, 5 IO, 6 VCC).
2. Bestand der Lichtpunkte WS2812B-2020-V6 (C52917434) bei JLCPCB; sonst XL-2020RGBC-WS2812B (C5349955) eintragen.
   Drehung und Lage aller Teile in der CPL sind gegen die JLCPCB-Bibliothek geprüft (`werkzeuge/cpl_pruefen.py`, läuft bei jedem Export mit).
3. LCSC-Nummer 33 pF/0402 (C1562) prüfen.
4. Erstes Muster: Busstrom messen (Ziel < 25 mA bei 15 % LED-Helligkeit).
5. Erstes Muster: Quarz. Der 12-MHz-Quarz (C9002) hat 20 pF Lastkapazität und ist mit 2 × 33 pF richtig beschaltet. Solche Quarze schwingen am RP2040 langsamer an als der von Raspberry Pi empfohlene Typ. Startet die Front nach dem Einschalten nicht zuverlässig, in der Firmware die Anlaufzeit verlängern (`PICO_XOSC_STARTUP_DELAY_MULTIPLIER=64` im RP2040-Kern).
6. Geprüft am 14.12.2026: NanoBCU-Anschluss 4 ist der Eingang (Rx) der BCU und liegt an GPIO 0 (TX des RP2040), Anschluss 5 (Tx) an GPIO 1. Tasten- und LED-Reihenfolge der Firmware von Dimmer und Heizungsaktor stimmen mit der Platine überein.
