# OpenKNX LED-Dimmer 12-fach 24 V mit Strommessung

KNX-LED-Dimmer auf OpenKNX-Basis für die Hutschiene (6 TE) oder Aufputz, für 24-V-LED-Streifen (Constant Voltage).

- **12 Kanäle**, je **10 A**, Low-Side-PWM (16 bit, 200–1200 Hz einstellbar, Kanäle zeitlich versetzt), 60-V-MOSFETs, Freilaufdiode je Kanal
- **Dimmen bis 0,1 %**: ein zusammenhängender Impuls je Periode aus einem eigenen Controller auf der Basis (STM32G0B1)
- **Strommessung je Kanal** (2 mΩ, INA381) mit Überstromabschaltung in Hardware
- **steckbare Mini-Flachsicherung je Kanal**, unten in einer Reihe neben der Einspeisung, ohne Abnehmen der Kappe wechselbar
- **Controllerfront** (gemeinsamer Baustein aller OpenKNX-Geräte): NanoBCU V2, RP2040, USB-C vorne, RGB-Lichtpunkt und Taster je Kanal, NETZ und HAND
- **Basis mit eigenem Controller** für PWM, Messung und Sicherungen, am SPI der Front, galvanisch getrennt (ISO6762F/ISO7762F, 8 mm, Frässchlitz). Die Front spielt seine Firmware selbst auf
- **Ausfallzustand aus**: Ohne gültige Daten der Front schaltet die Basis nach 1 s alle Kanäle ab; im Reset halten Widerstände alle Kanäle aus
- Verpolschutz und TVS am 24-V-Eingang
- WAGO-Hebelklemmen: **Abgänge oben**, unten **KNX · Einspeisung + + − − · Sicherungen F1…F12**

> **Status:** Entwicklung, noch kein Prototyp gebaut. Beide Platinen sind vollständig verlegt (0 offene Verbindungen, 0 Abstandsfehler), Fertigungsdaten liegen unter `fertigung/`. Firmware für Front und Basis übersetzt und ist am Rechner geprüft, **an Hardware ist nichts getestet**.
> Kein zertifiziertes Gerät.

![Hutschienengehäuse](gehaeuse/bilder/c1_hutschiene.png)

## Gemeinsame Basis

Alle OpenKNX-Geräte dieser Reihe (Schaltaktor, LED-Dimmer, Heizungsaktor …) folgen der
**[OpenKNX-Designrichtlinie](docs/openknx-designrichtlinie.md)** (4. Fassung).
Die Frontplatine ist der gemeinsame Baustein **[`common/controllerfront/`](common/controllerfront/README.md)**. Der Ordner `common/` ist in allen Geräte-Repositories gleich.

### Gerätespezifisch

| Punkt | Festlegung |
|---|---|
| Kennung der Basis (BASE_ID) | 4,7 kΩ |
| Basis-Controller | STM32G0B1RET6 am isolierten SPI: 12 × PWM (16 bit), 15 × ADC (Strom 1–12, 24 V, Temperatur, 12 V), Sicherung 1–12 |
| Ausfallzustand | alle Kanäle **aus** (ohne Rahmen der Front nach 1 s; im Reset durch Pull-ups und gesperrte Gate-Treiber) |
| Sicherung | im Massezweig hinter dem Shunt (siehe [docs/konzept.md](docs/konzept.md)) |

Abweichungen von der Richtlinie:

| Punkt | Richtlinie | LED-Dimmer | Grund |
|---|---|---|---|
| Controller auf der Basis | keiner | STM32G0B1 für PWM und Messung | flackerfreies Dimmen bis 0,1 % und versetzte Schaltzeitpunkte gehen nicht mit einem PWM-Baustein am SPI (siehe [docs/konzept.md](docs/konzept.md)). X1, Front und Isolator bleiben unverändert |
| Isolator | ISO7762F | ISO6762FDWR (pinkompatibel, verstärkt), ISO7762FDWR als Ersatz | Es muss der **F-Typ** sein (Ausgänge low ohne Front), siehe [docs/hardware.md](docs/hardware.md) |
| Front | eigene Dimmer-Front (`front/`) | **Universal-Front v1.0** aus `common/controllerfront/kicad/` | eine Frontplatine für alle Geräte; die frühere eigene Dimmer-Front wurde am 14.12.2026 aus dem Repo entfernt |
| Gehäusematerial | PC-FR bei 230 V | PETG/ASA | reine Kleinspannung (24 V) |
| Lagen Basis | – | 6 Lagen, innen 2 oz | Kanalströme in den Innenlagen (Shunt → Sicherung) |

## Dokumentation

| Dokument | Inhalt |
|---|---|
| [docs/openknx-designrichtlinie.md](docs/openknx-designrichtlinie.md) | gemeinsame Regeln für alle Geräte |
| [common/controllerfront/](common/controllerfront/README.md) | gemeinsame Controllerfront: X1, GPIO, Blockschaltbild, Frontoptik |
| [docs/konzept.md](docs/konzept.md) | Funktionen, Bedienung, Sicherungs- und Überstromerkennung, Ausfallzustand |
| [docs/hcl.md](docs/hcl.md) | Human Centric Lighting: 3 Kurven (Tabelle, Astro, Außenfühler), Master/Slave über Gruppenadressen, Zuordnung der Kanäle |
| [docs/hardware.md](docs/hardware.md) | Blöcke, Klemmenlage, SPI-Kette, Lagenaufbau |
| [docs/sicherheit.md](docs/sicherheit.md) | Absicherung, Verpolschutz, KNX-Trennung, Prüfungen |
| [docs/varianten.md](docs/varianten.md) | wie aus diesem Projekt weitere Varianten entstehen |
| [docs/fertigung.md](docs/fertigung.md) | JLCPCB-Bestellung, Bestückung, Inbetriebnahme |
| [docs/generator.md](docs/generator.md) | wie die KiCad-Dateien aus den Python-Skripten erzeugt werden |

## Aufbau des Repositorys

```
common/      gemeinsame Bausteine, in allen Repositories gleich (Controllerfront, Designrichtlinie)
docs/        Dokumentation (Deutsch)
gen/         Python-Generatoren (KiCad 7): Netzliste, Platzierung, Lagen, Routing-Helfer, Export, Schaltplan-PDF
lib/         Footprints exakt aus der JLC/EasyEDA-Bibliothek (lcsc.pretty)
leistung/    KiCad-Platine Basis (6 Lagen), Schaltplan-PDF, Regelprüfung
fertigung/   Gerber, Bohrdaten, BOM, CPL für JLCPCB (Basis; Front siehe common/controllerfront/kicad/front/fertigung)
gehaeuse/    3D-Druck-Gehäuse: Generator (CadQuery), Druckdateien, Bilder
firmware/    OpenKNX-Firmware (nur auf der Front), Hardwarevariante (folgt)
```

## Eckdaten

| Merkmal | Wert |
|---|---|
| Breite | 6 TE (Basis 101 × 86 mm, Controllerfront 101 × 36 mm, Stapelabstand 24 mm) |
| Kanäle | 12, Low-Side-PWM, gemeinsames +24 V (ein + je zwei Kanäle an den Abgängen) |
| Strom | 10 A je Kanal (dauerhaft 7,5 A mit 10-A-Sicherung, 10 A mit 15-A-Sicherung); Netzteil höchstens 25 V; Summe begrenzt durch Netzteil und Einspeiseklemmen (2 × 4 mm² je Pol) |
| Einspeisung | 24 V DC, Verpolschutz (N-MOSFET im Minuspfad), TVS SMBJ30A, 2 × 470 µF Hybrid-Polymer |
| KNX | NanoBCU V2 auf der Front, Front nur aus dem Bus versorgt |
| Firmware-Update | KNX (ETS/OpenKNX-Toolbox) oder USB-C vorne unter der Magnetkappe |

## Vorbild und Dank

- Funktionsumfang angelehnt an den AB-SmartHouse LED-Dimmer 12-fach mit Strommessung
- [OpenKNX](https://github.com/OpenKNX): Stack, NanoBCU, Firmware OAM-LedDimmer

## Lizenz

Hardware CERN-OHL-S-2.0, Skripte und Doku GPL-3.0, siehe [LICENSE.md](LICENSE.md).
