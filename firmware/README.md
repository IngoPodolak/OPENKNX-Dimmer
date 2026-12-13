# Firmware

Es gibt **eine** Firmware, sie läuft nur auf dem RP2040 der Controllerfront. Grundlage ist die OpenKNX-Firmware **OAM-LedDimmer-AB 0.13.2** mit dem Modul **OFM-LedModule** (beide GPL-3.0). Dieses Projekt ergänzt dort eine Hardwarevariante für die Basis ohne Mikrocontroller.

> **Stand 2026-12-13:** Die Firmware übersetzt fehlerfrei, die Schnittstelle zur Basis ist am Rechner gegen Modelle der Bausteine geprüft (`test/`). **An echter Hardware ist noch nichts getestet** – es gibt noch keinen Prototyp.

## Was enthalten ist

| Datei | Inhalt |
| --- | --- |
| `setup.sh` | holt die OpenKNX-Quellen in genau den Ständen des Releases 0.13.2 nach `build/` und spielt die Anpassungen ein |
| `patches/OFM-LedModule.patch` | neue Hardwarevariante `HWDimmerTLC59711`, Schnittstellen dafür im LED-Modul |
| `patches/OAM-LedDimmer-AB.patch` | Platine `BOARD_OPENKNX_DIM_CV_REG_12CH_TLC` (Pins) und Build-Umgebungen |
| `test/test_baseboard.cpp` | Rechnertest: Rahmen des TLC59711, Reihenfolge der Sicherungs- und Tastenbits, ADS7953-Ablauf, Umrechnungen |
| `release/*.uf2` | fertig gebaute Firmware (ungetestet, siehe oben) |

## ETS-Applikation (knxprod)

Die Firmware verwendet **unverändert die Applikation von OAM-LedDimmer-AB 0.13** (OpenKNX-ID 0xA6, Applikation 7, Version 0.13). Die passende `knxprod` liegt im Release 0.13.2 von `OpenKNX/OAM-LedDimmer-AB`. In der ETS als **Hardware-Variante die 12-Kanal-REG-Variante mit Strommessung** wählen, dann sind Messung, Frontbedienung, Netzteilspannung und Temperatur sichtbar.

Damit stehen alle Funktionen des OpenKNX-LED-Moduls zur Verfügung: Einzelkanal, Tunable White, RGB, RGBW, RGB+TW, Schalten, relativ/absolut Dimmen, Farbtemperatur, RGB/HSV, Tag/Nacht, Treppenlicht, Sperren, Szenen, Zentralobjekte, Strom und Leistung je Leuchte und gesamt, Geräte-, Leuchtmittel- und Netzteilschutz, Netzteil-Relais, dazu Logikmodul, Funktionsblöcke, virtuelle Taster und Konfigurationstransfer.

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

- **Eigene Applikation mit Zusatzobjekten** (Sicherungsalarm je Kanal, Meldung „kein Strom/Überstrom“, Treiberspannung, Energiezähler, Betriebsstunden) und Funktionen, die MDT hat und das OpenKNX-Modul nicht: **Dim2Warm, HCL, Sequenzen**. Dafür müssen die XML-Dateien erweitert und mit dem OpenKNXproducer neu erzeugt werden (`knxprod.h` und `knxprod`).
- Prüfung der Basis-Kennung (BASE_ID) und der KNX-Busspannung an den ADC-Eingängen der Front.
- Test an der Hardware, danach Abgleich der Dimmkurve im untersten Bereich.

## Bauen

```
./setup.sh
cd build/OAM-LedDimmer-AB
pio run -e release_OpenKNX_DIM_CV_REG_12CH_TLC
```

Unter Windows: die Quellen mit den Skripten aus `restore/` von OAM-LedDimmer-AB holen und die beiden Patches mit `git apply` einspielen. Erstes Aufspielen: Magnetkappe abnehmen, BOOT halten, USB-C einstecken, die `.uf2` auf das Laufwerk kopieren. Die Front lässt sich so auch ohne Basis flashen.
