# Firmware

Es gibt **eine** Firmware, sie läuft nur auf dem RP2040 der Controllerfront. Grundlage ist die OpenKNX-Firmware **OAM-LedDimmer-AB 0.13.2** mit dem Modul **OFM-LedModule** (beide GPL-3.0). Dieses Projekt ergänzt dort eine Hardwarevariante für die Basis ohne Mikrocontroller.

> **Stand 2026-12-13:** Die Firmware übersetzt fehlerfrei, die Schnittstelle zur Basis ist am Rechner gegen Modelle der Bausteine geprüft (`test/`). **An echter Hardware ist noch nichts getestet** – es gibt noch keinen Prototyp.

## Was enthalten ist

| Datei | Inhalt |
| --- | --- |
| `setup.sh` | holt die OpenKNX-Quellen in genau den Ständen des Releases 0.13.2 nach `build/`, spielt die Anpassungen ein und legt die eigene Applikation dazu (`./setup.sh ab` lässt die Applikation von AB-SmartHouse unverändert) |
| `patches/OFM-LedModule.patch` | neue Hardwarevariante `HWDimmerTLC59711`, Schnittstellen dafür im LED-Modul |
| `patches/OAM-LedDimmer-AB.patch` | Platine `BOARD_OPENKNX_DIM_CV_REG_12CH_TLC` (Pins), Build-Umgebungen, Einbindung des Zusatzmoduls |
| `app/` | eigene Applikation **LedDimmerTLC**: XML, Zusatzmodul `DimmerBaseModule` und die erzeugte `knxprod.h` |
| `test/test_baseboard.cpp` | Rechnertest: Rahmen des TLC59711, Reihenfolge der Sicherungs- und Tastenbits, ADS7953-Ablauf, Umrechnungen |
| `release/` | fertig gebaute Firmware (ungetestet, siehe oben) und der Bausatz für die knxprod |

## ETS-Applikation (knxprod)

Es gibt zwei Wege, Firmware und knxprod müssen zusammenpassen:

| | Firmware | knxprod |
| --- | --- | --- |
| **A – eigene Applikation** (empfohlen) | `release/firmware-OKNX-DIM-12CH_eigene-Applikation-0.1.uf2` | aus `release/knxprod-bausatz.zip` erzeugen (siehe unten) |
| **B – Applikation von AB-SmartHouse** | `release/firmware-OKNX-DIM-12CH_AB-Applikation-0.13.2.uf2` | Release 0.13.2 von `OpenKNX/OAM-LedDimmer-AB` |

In beiden Fällen in der ETS als **Hardware-Variante „Const. Voltage, REG, 12-fach mit Strommessung“** wählen, dann sind Messung, Frontbedienung, Netzteilspannung und Temperatur sichtbar.

Beide enthalten alle Funktionen des OpenKNX-LED-Moduls: Einzelkanal, Tunable White, RGB, RGBW, RGB+TW, Schalten, relativ/absolut Dimmen, Farbtemperatur, RGB/HSV, Tag/Nacht, Treppenlicht, Sperren, Szenen, Zentralobjekte, Strom und Leistung je Leuchte und gesamt, Geräte-, Leuchtmittel- und Netzteilschutz, Netzteil-Relais, dazu Logikmodul, Funktionsblöcke, virtuelle Taster und Konfigurationstransfer.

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

Die eigene Applikation läuft vorläufig unter der OpenKNX-Kennung 0xAF, Applikationsnummer 0x2C, Version 0.1. Vor einer Veröffentlichung als OpenKNX-Gerät muss die Kennung mit dem OpenKNX-Projekt abgestimmt werden.

**knxprod erzeugen (Weg A):** Die XML-Dateien sind fertig geprüft (alle Prüfungen des OpenKNXproducer ohne Fehler). Das Schreiben der `knxprod` selbst geht nur auf einem Windows-PC, auf dem die **ETS installiert** ist: `knxprod-bausatz.zip` entpacken, `OpenKNXproducer-x64.exe` aus dem Release von `OpenKNX/OpenKNXproducer` (Ordner `tools\Windows`) dazulegen, `knxprod-erzeugen.bat` starten. Das Ergebnis `LedDimmerTLC.knxprod` in die ETS importieren. Dieser letzte Schritt ist noch nicht ausprobiert.

**Ohne Wirkung bei dieser Hardware:** der Parameter „PWM-Frequenz“. Der TLC59711 arbeitet fest mit ca. 152 Hz Grundperiode, verteilt auf 128 Teilimpulse (wirksam ca. 19,5 kHz).

## Was die Hardwarevariante macht

| Thema | Umsetzung |
| --- | --- |
| PWM | 16 bit je Kanal, alle 20 ms (bei Änderung sofort) ein vollständiger 224-Bit-Rahmen. Der PWM-Zähler wird dabei nicht neu gestartet |
| Wächter | Jeder Rahmen erzeugt eine LATCH-Flanke. Bleibt die Firmware stehen, sperrt die Basis nach ca. 220 ms alle Treiber |
| Start | Erst ein Rahmen mit Null ohne LATCH, dann der Regelbetrieb. Ohne ETS-Programmierung bleiben die Ausgänge aus |
| Basis ohne 24 V | wird erkannt (Antwort der Eingangskette). Kommt die Basis zurück, werden PWM-Werte und ADC-Einstellung neu geschrieben |
| Sicherung | Kanal mit ausgelöster oder fehlender Sicherung wird nicht angesteuert (3 gleiche Lesungen), Lichtpunkt rot |
| Strom | ADS7953, 3 Wandlungen je 5 ms, Nullpunkt je Kanal wird bei ausgeschaltetem Kanal nachgeführt; Werte in A für die Schutzfunktionen des Moduls |
| Spannung, Temperatur | 24 V (Objekt Netzteilspannung), 12 V der Treiber (nur Konsole), NTC der Basis (Objekt Temperatur) |
| Überstrom | Die Abschaltung der Basis ist verriegelt. Zurückgesetzt wird beim Einschalten eines Kanals und, solange ein eingeschalteter Kanal keinen Strom führt, alle 10 s. Die Firmware kann eine Überstromabschaltung nicht von „keine Last“ unterscheiden: beides zeigt der Lichtpunkt rot blinkend |
| Front | Lichtpunkte: NETZ grün (rot blinkend ohne Basis/24 V), HAND gelb, Kanal grün (gedimmt unter 50 %), gelb im Handbetrieb, rot bei Sicherung. Kanaltaste: Handbetrieb des Kanals ein/aus mit der Helligkeit aus der ETS. HAND-Taste: alle Kanäle zurück an den Bus |
| Konsole (USB) | `led base` zeigt Versorgung, Sicherungen und Strom je Kanal, `led ocreset` setzt die Überstromabschaltung zurück, `led test mode` schaltet jeden Kanal 2 s auf 25 % |

## Noch offen

- Funktionen, die MDT hat und das OpenKNX-LED-Modul nicht: **Dim2Warm, HCL, Sequenzen**. Das sind Erweiterungen der Kanal-Logik im LED-Modul, nicht der Hardware-Schicht.
- knxprod auf einem PC mit ETS erzeugen und in der ETS prüfen (siehe oben).
- Prüfung der Basis-Kennung (BASE_ID) und der KNX-Busspannung an den ADC-Eingängen der Front.
- Test an der Hardware, danach Abgleich der Dimmkurve im untersten Bereich.

## Bauen

```
./setup.sh            # eigene Applikation; "./setup.sh ab" für die Applikation von AB-SmartHouse
cd build/OAM-LedDimmer-AB
pio run -e release_OpenKNX_DIM_CV_REG_12CH_TLC
```

Unter Windows: die Quellen mit den Skripten aus `restore/` von OAM-LedDimmer-AB holen und die beiden Patches mit `git apply` einspielen. Erstes Aufspielen: Magnetkappe abnehmen, BOOT halten, USB-C einstecken, die `.uf2` auf das Laufwerk kopieren. Die Front lässt sich so auch ohne Basis flashen.
