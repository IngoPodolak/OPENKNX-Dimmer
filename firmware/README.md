# Firmware

Es gibt **zwei** Programme, aufgespielt wird nur eines:

| | läuft auf | Aufgabe |
| --- | --- | --- |
| **Front-Firmware** (`.uf2`) | RP2040 der Controllerfront | KNX, alle Funktionen, Front. Grundlage ist die OpenKNX-Firmware **OAM-LedDimmer-AB 0.13.2** mit dem Modul **OFM-LedModule** (beide GPL-3.0); dieses Projekt ergänzt eine Hardwarevariante für die Basis |
| **Basis-Firmware** (`base/`) | STM32G0B1 auf der Basis | erzeugt die PWM (16 bit, Frequenz aus der ETS, versetzte Schaltzeitpunkte), misst Strom, Spannung, Temperatur, überwacht die Sicherungen |

Die Basis-Firmware steckt **in der Front-Firmware** und wird von der Front selbst auf die Basis gespielt: beim ersten Einschalten (Baustein ab Werk leer) und immer dann, wenn die Basis eine andere Fassung meldet. Dafür ist kein Programmiergerät nötig. Währenddessen blinkt der Lichtpunkt NETZ blau (Dauer ca. 2 s).

> **Stand 2026-12-13:** Beide Programme übersetzen fehlerfrei. Rahmenformat, PWM-Einteilung, Umrechnungen und der Ablauf des Aufspielens sind am Rechner geprüft (`test/`, das Aufspielen gegen ein Modell des ST-Startladers nach AN4286). **An echter Hardware ist noch nichts getestet** – es gibt noch keinen Prototyp. Für den Fall, dass das Aufspielen über die Front am Prototyp nicht auf Anhieb klappt, hat die Basis Prüfpunkte für ein ST-Link (SWDIO, SWCLK, NRST, GND, 3V3); die fertige Datei dafür ist `release/DIM-12-Basis-Firmware-1.0.bin` (Adresse 0x08000000).

## Was enthalten ist

| Datei | Inhalt |
| --- | --- |
| `setup.sh` | holt die OpenKNX-Quellen in genau den Ständen des Releases 0.13.2 nach `build/` (für die eigene Applikation dazu OFM-LightManager 0.5.3 und OGM-Common 1.9.1), spielt die Anpassungen ein und legt die eigene Applikation dazu (`./setup.sh ab` lässt die Applikation von AB-SmartHouse unverändert; `BUILD_BASE=1 ./setup.sh` baut auch die Basis-Firmware neu) |
| `base/` | Basis-Firmware für den STM32G0B1: `main.c` (ohne Betriebssystem, nur Registerzugriffe), `basis_protocol.h` (Rahmenformat, von beiden Programmen benutzt), `basis_firmware.h` (fertiges Abbild für die Front) |
| `patches/OFM-LedModule.patch` | neue Hardwarevariante `HWDimmerBaseMCU`, Schnittstellen dafür im LED-Modul |
| `patches/OAM-LedDimmer-AB.patch` | Platine `BOARD_OPENKNX_DIM_CV_REG_12CH` (Pins), Build-Umgebungen, Einbindung des Zusatzmoduls |
| `app/` | eigene Applikation **LedDimmerCV12**: XML, Zusatzmodule `DimmerBaseModule` (Basis) und `DimmerHclModule` (HCL-Zuordnung), `gen_hcl_zuordnung.py` (erzeugt `DimmerHcl.share.xml`) und die erzeugte `knxprod.h` |
| `test/test_baseboard.cpp` | Rechnertest: Rahmen und Prüfsumme, PWM-Einteilung für 100–2000 Hz, Umrechnungen, Tastenbits, Aufspielen der Basis-Firmware |
| `test/test_dimmer.cpp` | Probelauf des ganzen Dimmers auf dem Rechner: LED-Modul, Basis-Treiber und eigene Module mit den Standardwerten der ETS an einer nachgebildeten Grundplatine (alle Leuchtenarten, Fronttasten, Sicherung, Kurzschluss, 40-A-Grenze, Netzteilschutz, HCL, Zufallsbedienung) |
| `test/test_basis.cpp` | Probelauf der Basis-Firmware auf nachgebildeten Registern des STM32G0B1 |
| `app/DimmerPowerGuard.h`, `test/test_powerguard.cpp` | Netzteilschutz (Seite „Netzteilschutz“ der ETS) und sein Rechnertest zusammen mit der gemeinsamen Begrenzung auf 40 A |
| `release/` | Release-Paket `DIM-12-LED-Dimmer-0.6.5.zip` im OpenKNX-Format (Firmware, ETS-Daten, `Build-knxprod.ps1`), dieselbe Firmware einzeln als `.uf2`, die Firmware für Weg B und die Basis-Firmware `DIM-12-Basis-Firmware-1.0.bin` |

## ETS-Applikation (knxprod)

Es gibt zwei Wege, Firmware und knxprod müssen zusammenpassen:

| | Firmware | knxprod |
| --- | --- | --- |
| **A – eigene Applikation** (empfohlen) | `release/DIM-12-LED-Dimmer-0.6.5.uf2` | aus `release/DIM-12-LED-Dimmer-0.6.5.zip` erzeugen (siehe unten) |
| **B – Applikation von AB-SmartHouse** | `release/DIM-12-LED-Dimmer-AB-Applikation-0.13.2.uf2` | Release 0.13.2 von `OpenKNX/OAM-LedDimmer-AB` |

In beiden Fällen in der ETS als **Hardware-Variante „Const. Voltage, REG, 12-fach mit Strommessung“** wählen, dann sind Messung, Frontbedienung, Netzteilspannung und Temperatur sichtbar.

Beide enthalten alle Funktionen des OpenKNX-LED-Moduls: Einzelkanal, Tunable White, RGB, RGBW, RGB+TW, Schalten, relativ/absolut Dimmen, Farbtemperatur, RGB/HSV, Tag/Nacht, Treppenlicht, Sperren, Szenen, Zentralobjekte, Strom und Leistung je Leuchte und gesamt, Geräte-, Leuchtmittel- und Netzteilschutz, Netzteil-Relais, dazu Logikmodul, Funktionsblöcke, virtuelle Taster und Konfigurationstransfer.

**Gut zu wissen:**

- **Geräteschutz:** Er ist ab Werk eingeschaltet und steht auf **4 A je Leuchte** (Summe aller Farben). Darüber schaltet er die Leuchte ab. Der DIM-12 kann 10 A je Kanal; bei stärkeren Leuchten in der ETS unter „Messungen & Schutzfunktionen“ die Dauerlast anpassen.
- **RGBW:** Der Weiß-Ausgang übernimmt den Weißanteil der Farbe. **RGBTW:** Farbtemperaturen kommen nur aus Warm- und Kaltweiß, angenommen sind 2700 K und 6500 K (`LEDMODULE_RGBTW_KELVIN_WARM`/`_COLD`, die Applikation hat dafür keine Einstellung).
- Die Farbauswahl „Random Changing“ wählt beim Einschalten eine zufällige Farbe; der laufende Wechsel fehlt im OpenKNX-Modul noch.

**Weg A hat zusätzlich** den Bereich „Basis (Sicherungen, Strom, Energie)“:

| Objekt | Typ |
| --- | --- |
| Basis bereit (24 V vorhanden) | 1 Bit |
| Sammelalarm Sicherung, Sammelalarm kein Strom / Überstrom | 1 Bit |
| Überstromabschaltung zurücksetzen | 1 Bit, Eingang |
| Energie gesamt in Wh und kWh, Energiezähler zurücksetzen | 4 Byte / 1 Bit |
| Treiberspannung (12 V) | 4 Byte |
| je Kanal 1–12: Sicherung ausgelöst, kein Strom / Überstrom | 1 Bit |
| je Kanal 1–12: Strom (mit Mindeständerung und Zyklus) | 4 Byte, A |
| je Kanal 1–12: Betriebsstunden | 2 Byte, h |

Energiezähler und Betriebsstunden werden beim Busspannungsausfall und beim Neustart gespeichert.

**Ab 0.2 außerdem Human Centric Lighting:** 3 Lichtmanager (universelles OpenKNX-Modul OFM-LightManager) mit Stützpunkt-Tabellen, Astro, Außenfühler und Master/Slave über Gruppenadressen, dazu die Seite „HCL-Zuordnung“ für TW- und RGBTW-Kanäle. Beschreibung: [docs/hcl.md](../docs/hcl.md).

Die eigene Applikation läuft vorläufig unter der OpenKNX-Kennung 0xAF, Applikationsnummer 0x2C, Version 0.6 (ersetzt 0.5 bis 0.1); Produkt „LED-Dimmer DIM-12“, Applikation „DIM-12-LED-Dimmer“, Bestellnummer `DIM-12`. Ab 0.4 sind die Objektnummern neu geordnet (siehe unten); das Gerät danach in der ETS neu einfügen bzw. komplett programmieren. Ab 0.3 fehlen die Bereiche der Vorlage, für die der Dimmer keine Hardware hat (Binäreingänge, Schaltaktor-Relais, virtuelle Taster, Sensormodul); die Treiberspannung steht auf der Seite „Diagnose“. Ab 0.6 ist die Hardware-Variante fest eingestellt („Const. Voltage, REG, 12-fach mit Strommessung“, in der ETS nur lesbar): damit sind Strom- und Leistungsmessung je Kanal, Gesamtleistung, Netzteilspannung und Temperatur ohne weitere Einstellung verfügbar. Logik und Funktionsblöcke bleiben. Vor einer Veröffentlichung als OpenKNX-Gerät muss die Kennung mit dem OpenKNX-Projekt abgestimmt werden.

**knxprod erzeugen (Weg A):** Die XML-Dateien sind fertig geprüft (alle Prüfungen des OpenKNXproducer ohne Fehler). Das Schreiben der `knxprod` selbst geht nur auf einem Windows-PC, auf dem die **ETS installiert** ist: mit den [OpenKNX-Tools](https://github.com/OpenKNX/OpenKNXproducer/releases) `DIM-12-LED-Dimmer-0.6.5.zip` entpacken und im Ordner `ETS-Applikation` das Skript `Build-knxprod.ps1` ausführen. Das Ergebnis `LedDimmerCV12.knxprod` in die ETS importieren. Das Paket entsteht mit `common/werkzeuge/release_paket.py` (gleicher Aufbau bei allen Geräten der Familie).

**PWM-Frequenz:** Der Parameter „PWM-Frequenz“ (200–1200 Hz) wirkt. Für sehr tiefes Dimmen (0,1 %) sind 400 oder 600 Hz die bessere Wahl: je niedriger die Frequenz, desto länger ist der kürzeste Lichtimpuls und desto weniger verfälscht ihn die Leitung zum LED-Streifen. Bei 600 Hz ist der Impuls bei 0,1 % etwa 1,7 µs lang, bei 1200 Hz nur 0,8 µs. Wer Kameras im Raum hat, nimmt eher 1000–1200 Hz.

## Was die Hardwarevariante macht

| Thema | Umsetzung |
| --- | --- |
| PWM | 16 bit je Kanal, erzeugt von den Zeitgebern des Basis-Controllers (Takt 64 MHz, Schrittweite 16–78 ns). Sieben Zeitgeber laufen um je 1/7 Periode versetzt; die Kanäle eines Paares schalten gegenläufig (einer ein, wenn der andere aus). So schalten nie alle Kanäle im selben Moment, das Netzteil sieht keinen gemeinsamen Stromsprung |
| Übertragung | Die Front schickt alle 5 ms (bei Änderung sofort) einen Rahmen mit 48 Byte: Dimmwerte, Frequenz, Freigabe. Im selben Rahmen kommt der Status zurück: Messwerte, Sicherungen. Beide Richtungen mit Prüfsumme (CRC-16) |
| Sicherer Zustand | Nach Reset sind die PWM-Anschlüsse hochohmig und die Treiber gesperrt. Freigegeben wird erst durch gültige Rahmen. Bleiben die Rahmen 1 s aus (Front hängt oder fehlt), schaltet die Basis alle Kanäle aus. Der Controller der Basis hat einen eigenen Wächter (200 ms) |
| Start | Solange die Front nicht läuft, hält ihr Pull-down an LATCH den Basis-Controller im Reset. Beim Start legt die Front MOSI auf low, gibt den Reset frei, prüft die Firmware-Fassung der Basis, spielt sie bei Bedarf neu auf und gibt dann frei. Ohne ETS-Programmierung bleiben die Ausgänge aus. Ein Neustart der Front (z. B. ETS-Programmierung) startet auch die Basis neu, die Kanäle gehen dabei aus |
| Basis ohne 24 V | wird erkannt (keine Antwort), die Front versucht es alle 2 s erneut |
| Sicherung | Die Basis schaltet einen Kanal mit ausgelöster oder fehlender Sicherung selbst ab; die Front meldet ihn nach 3 gleichen Lesungen, Lichtpunkt rot |
| Strom | Der Basis-Controller misst alle 15 Eingänge fortlaufend und mittelt über 12,5 ms. Der Nullpunkt je Kanal wird bei ausgeschaltetem Kanal nachgeführt; Werte in A für die Schutzfunktionen des Moduls |
| Spannung, Temperatur | 24 V (Objekt Netzteilspannung), 12 V der Treiber, NTC der Basis (Objekt Temperatur) |
| Überstrom | Die Abschaltung der Basis ist verriegelt (reine Hardware, unabhängig von beiden Programmen). Zurückgesetzt wird beim Einschalten eines Kanals und, solange ein eingeschalteter Kanal keinen Strom führt, alle 10 s |
| Überstrom oder keine Last? | Führt ein eingeschalteter Kanal keinen Strom, prüft die Front einmal: Verriegelung für 80 ms lösen, betroffene Kanäle auf 1 %. Fließt dabei Strom, war es die Überstromabschaltung (Lichtpunkt blinkt schnell rot), sonst fehlt die Last (blinkt langsam rot). Auf dem Bus melden beide Fälle dasselbe Objekt „kein Strom / Überstrom“ |
| Front | Lichtpunkte: NETZ grün (rot blinkend ohne Basis/24 V, schnell rot blinkend bei falscher Grundplatine, blau beim Aufspielen der Basis-Firmware), HAND gelb, Kanal grün (gedimmt unter 50 %), gelb im Handbetrieb, rot bei Sicherung. Kanaltaste: Handbetrieb des Kanals ein/aus mit der Helligkeit aus der ETS. HAND-Taste: alle Kanäle zurück an den Bus |
| Konsole (USB) | `led base` zeigt Versorgung, Firmware der Basis, Sicherungen und Strom je Kanal, `led ocreset` setzt die Überstromabschaltung zurück, `led baseupdate` spielt die Basis-Firmware neu auf, `led test mode` schaltet jeden Kanal 2 s auf 25 % |

### Wie die Front die Basis programmiert

Die vorhandenen Leitungen reichen dafür: **LATCH** ist der Reset des Basis-Controllers (low = Reset), **MOSI** bestimmt beim Loslassen des Resets, ob der Controller sein Programm startet (low) oder den eingebauten Startlader von ST (high). Der Startlader spricht über dieselbe SPI-Schnittstelle. Ablauf: Reset mit MOSI high → Startlader antwortet → benötigte Seiten löschen → in Blöcken zu 256 Byte schreiben und jeden Block zurücklesen → Programm starten. Ein fabrikneuer Controller startet immer im Startlader; beim ersten Lauf stellt die Basis-Firmware den Baustein einmalig so ein, dass MOSI künftig wie beschrieben wirkt.

## Basis-Kennung (ab Zweig `pruefung-korrekturen`)

Vor allem anderen misst die Front die Kennung der Grundplatine an X1.14 (je Runde 16 Messungen, gewertet der Median; entschieden erst nach 3 gleichen Runden, `common/firmware/BasisKennung.h`, von `setup.sh` in den Bau-Ordner kopiert). Bis dahin bleibt LATCH low – der Basis-Controller steht im Reset, alle Kanäle sind aus – und über SPI läuft nichts. Erst bei einer Dimmer-Basis (4,7 kΩ → etwa 1,05 V) lässt die Front den Reset los und startet wie bisher. Bei Schaltaktor-Basis (0 V), Heizungsaktor-Basis (1,65 V), ohne Basis (3,3 V) oder bei einem Wert dazwischen bleibt alles gesperrt, auch der Handbetrieb: NETZ blinkt schnell rot (sofern die Frontanzeige in der ETS eingeschaltet ist), im Protokoll steht alle 60 s ein Fehler, `led base` in der Konsole zeigt die Kennung. Ergibt die Messung später dreimal in Folge 1,05 V, wird freigegeben. ETS-Objekte, Parameter und Speicher sind unverändert.

## Noch offen

- Funktionen, die MDT hat und das OpenKNX-LED-Modul nicht: **Dim2Warm, Sequenzen**. Das sind Erweiterungen der Kanal-Logik im LED-Modul, nicht der Hardware-Schicht. HCL ist ab 0.2 enthalten (siehe oben).
- knxprod auf einem PC mit ETS erzeugen und in der ETS prüfen (siehe oben).
- Prüfung der KNX-Busspannung am ADC-Eingang der Front (die Basis-Kennung wird ab Zweig `pruefung-korrekturen` geprüft, siehe „Basis-Kennung“).
- Eigenes Busobjekt für „Überstrom“ getrennt von „keine Last“ (die Front unterscheidet es bereits, siehe oben).
- Test an der Hardware: zuerst das Aufspielen der Basis-Firmware, dann Abgleich der Dimmkurve im untersten Bereich (Einschaltverzögerung der Treiber ausgleichen).

## Bauen

```
./setup.sh            # eigene Applikation; "./setup.sh ab" für die Applikation von AB-SmartHouse
cd build/OAM-LedDimmer-AB
pio run -e release_OpenKNX_DIM_CV_REG_12CH
```

Unter Windows: die Quellen mit den Skripten aus `restore/` von OAM-LedDimmer-AB holen und die beiden Patches mit `git apply` einspielen. Erstes Aufspielen: Magnetkappe abnehmen, BOOT halten, USB-C einstecken, die `.uf2` auf das Laufwerk kopieren. Die Front lässt sich so auch ohne Basis flashen.

## Tests auf dem Rechner

Nach `./setup.sh`, im Ordner `firmware/`; `param.bin` sind die Standardwerte der ETS aus dem Release-Paket (`data/LedDimmerCV12.xml`), `$G0` ist ein Klon von [cmsis_device_g0](https://github.com/STMicroelectronics/cmsis_device_g0):

```
python3 test/param_abbild.py LedDimmerCV12.xml param.bin
L=build/OFM-LedModule/src
g++ -std=c++17 -O2 -w -DBOARD_OPENKNX_DIM_CV_REG_12CH -Itest/mock_led -Iapp -I$L -I$L/HWDimmer -Ibuild/OAM-LedDimmer-AB/include test/test_dimmer.cpp app/DimmerBaseModule.cpp app/DimmerHclModule.cpp $L/*.cpp $L/Channels/*.cpp $L/HWDimmer/HWDimmer.cpp $L/HWDimmer/HWDimmerBaseMCU.cpp -o t && ./t param.bin
g++ -std=c++17 -fpermissive -w -DSTM32G0B1xx -Itest/mock_basis -I$G0/Include -Ibase test/test_basis.cpp -o t && ./t
```

## Objektnummern (eigene Applikation ab 0.4)

Jedes Objekt heißt nach Art, Nummer, Name und Bedeutung, z. B. „TW 1: Esstisch Farbtemperatur absolut“, „Einzelkanal 5: Flur Schalten“, „Ausgang 3: Strom“, „Lichtmanager 1: Wohnen Sperre“. Jeder Kanal hat einen festen Nummernblock:

| Nummern | Inhalt |
|---|---|
| 1–19 | Allgemein |
| 20–27 | LED zentral (Netzteil, Temperatur, Gesamtleistung …) |
| 30–37 | Basis zentral (Basis bereit, Sammelalarme, Treiberspannung, Energie) |
| 42–44 | Lichtmanager zentral (HCL-Sperre) |
| 100–899 | Einzelkanal n (1–16): 50 + 50·n, z. B. Einzelkanal 3 = 200–249 |
| 900–1299 | TW n (1–8): 850 + 50·n, z. B. TW 1 = 900–949; „HCL aktiv“ auf n40 (TW 1 = 940) |
| 1300–1549 | RGB n (1–5): 1250 + 50·n |
| 1600–1799 | RGBW n (1–4): 1550 + 50·n |
| 1800–1949 | RGBTW n (1–3): 1750 + 50·n; „HCL aktiv“ auf n40 |
| 2000–2149 | Zentral n (1–3): 1950 + 50·n |
| 2210–2329 | Ausgang n (1–12): 2200 + 10·n (Sicherung, kein Strom/Überstrom, Strom, Betriebsstunden) |
| 2400–2699 | Lichtmanager n (1–3): 2300 + 100·n |
| 3000–3296 | Logik |
| 3400–3499 | Funktionsblöcke |

Nicht belegte Nummern in den Blöcken sind Puffer für spätere Erweiterungen.

Der KNX-Bereich im Flash ist dafür 128 KB groß (`KNX_FLASH_OFFSET=0xDC000`).
