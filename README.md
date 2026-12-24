<p align="center">
  <img src="gehaeuse/bilder/DIM-12_schraeg.png" alt="LED-Dimmer DIM-12" width="520">
</p>

<h1 align="center">OpenKNX LED-Dimmer DIM-12</h1>

<p align="center"><b>KNX-LED-Dimmer 12-fach · 12–24 V Konstantspannung · 10 A je Kanal · Strom- und Leistungsmessung · Hutschiene 6 TE</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/Status-Entwicklung-orange" alt="Status: Entwicklung">
  <img src="https://img.shields.io/badge/OpenKNX-RP2040%20%C2%B7%20NanoBCU-2ea44f" alt="OpenKNX">
  <img src="https://img.shields.io/badge/ETS-DIM--12--LED--Dimmer%200.6-informational" alt="ETS-Applikation">
  <img src="https://img.shields.io/badge/Hardware-CERN--OHL--S--2.0-blue" alt="Hardware-Lizenz">
  <img src="https://img.shields.io/badge/Software-GPL--3.0-blue" alt="Software-Lizenz">
</p>

---

## Beschreibung

Der **DIM-12** ist ein KNX-LED-Dimmer für 12- und 24-V-LED-Streifen (Konstantspannung) mit 12 Kanälen zu je 10 A in 6 TE. Ein eigener Controller auf der Basis erzeugt flackerfreies PWM bis 0,1 % und misst den Strom jedes Kanals, daraus mit der gemessenen Versorgungsspannung die Leistung; jeder Kanal hat seine eigene Sicherung. Die Kanäle lassen sich in der ETS frei zu Einzelkanälen, Tunable White, RGB, RGBW und RGBTW zusammenfassen, mit Human Centric Lighting über den OpenKNX-Lichtmanager.

- **12 Kanäle, je 10 A**, Low-Side-PWM 16 bit, 200–1200 Hz, Schaltzeitpunkte versetzt, Freilaufdiode je Kanal
- **Dimmen bis 0,1 %** ohne Flackern: ein Impuls je Periode aus dem Controller der Basis (STM32G0B1)
- **Strom- und Leistungsmessung je Kanal** (Leistung in W aus Strom × gemessener Versorgungsspannung), Gesamtleistung, Netzteilspannung, Überstromabschaltung in Hardware, Energiezähler, Betriebsstunden
- **Mini-Flachsicherung je Kanal**, von vorne ohne Abnehmen der Kappe wechselbar, mit Überwachung
- **Lichtfunktionen aus OpenKNX:** Einzelkanal, TW, RGB, RGBW, RGBTW, Zentralobjekte, Szenen (OFM-LedModule)
- **Human Centric Lighting** mit dem OpenKNX-Lichtmanager (OFM-LightManager): 3 Kurven aus Tabelle, Astro oder Außenfühler, Master/Slave über Gruppenadressen – auch zusammen mit DALI-Gateways
- **Logikmodul und Funktionsblöcke**, übersichtliche Objekte („TW 1: Esstisch Farbtemperatur“) mit festen Nummernblöcken
- **Ausfallzustand aus:** ohne gültige Daten der Front schaltet die Basis nach 1 s alle Kanäle ab; Verpolschutz und TVS am Eingang

Das Gerät gehört zu einer **OpenKNX-Gerätefamilie** mit gemeinsamer Technik und Optik: Alle Geräte nutzen dieselbe
[Controllerfront](common/controllerfront/README.md) (RP2040, NanoBCU V2, USB-C, RGB-Lichtpunkt und Taster je Kanal)
und folgen derselben [Designrichtlinie](common/designrichtlinie.md) (schwarzes Gehäuse mit weißer Schrift,
WAGO-Hebelklemmen, Abgänge oben, Einspeisung und KNX unten, gleicher Platinenstapel).

> [!WARNING]
> Entwicklungsstand: Noch kein Muster gebaut, Firmware für Front und Basis nur am Rechner geprüft. Kein zertifiziertes Gerät.

## Eckdaten

| Merkmal | Wert |
|---|---|
| Bauform | Hutschiene **6 TE** (oder Aufputz) · Basis 101 × 86 mm, 6 Lagen · Controllerfront 101 × 36 mm |
| Kanäle | 12 × Low-Side-PWM (60-V-MOSFET), gemeinsames + (12–24 V) |
| Strom | 10 A je Kanal (dauerhaft 7,5 A mit 10-A-Sicherung, 10 A mit 15-A-Sicherung), Netzteil 12 oder 24 V, höchstens 25 V |
| Vorläufige Grenze | bis zur Wärmemessung am Prototyp höchstens 20 A gesamt und 5 A je Kanal, Gehäuse aus ASA oder PC-FR ([Sicherheit](docs/sicherheit.md)) |
| Messung | je Kanal Strom (2 mΩ + INA381) und Leistung in W, Gesamtleistung, Einspeisespannung, Temperatur; Überstromabschaltung in Hardware |
| Diagnose | Sicherung je Kanal, kein Strom / Überstrom, Basis bereit, Treiberspannung |
| Anschlüsse | WAGO-Hebelklemmen · **oben:** Abgänge 1–12 · **unten:** KNX, Einspeisung + + − −, Sicherungen F1–F12 |
| Bedienung | je Kanal Taster und RGB-Lichtpunkt, NETZ und HAND, PROG, USB-C vorne |
| Elektronik | Front: RP2040, 16 MB Flash, NanoBCU V2 · Basis: STM32G0B1 für PWM und Messung (Firmware spielt die Front selbst auf) |
| Trennung Basis ↔ KNX | ISO6762F/ISO7762F (verstärkt, 8 mm am Isolator) mit Frässchlitz; kleinster Kupferabstand 24 V ↔ KNX 7,05 mm |
| Versorgung | 12–24 V DC mit Verpolschutz und TVS · Front aus dem KNX-Bus |
| Firmware-Update | USB-C an der Front (KNX über OpenKNX-Toolbox vorbereitet) |
| Gehäuse | 3D-Druck, gemeinsames Hutschienengehäuse der Familie (OpenSCAD): schwarz, Schrift weiß, Akzente rot, ohne Stützen druckbar – Druckdateien (3MF) vorhanden |

## Bilder

| Gerät | Basis (Oberseite) |
|:---:|:---:|
| <img src="gehaeuse/bilder/DIM-12_vorn.png" alt="Gerät" width="420"><br><img src="gehaeuse/bilder/DIM-12_explosion.png" alt="Explosionsdarstellung" width="420"> | <img src="docs/bilder/platine_basis_oben.png" alt="Basis oben" width="420"> |
| **Basis (Unterseite)** | **Controllerfront (Ober- und Unterseite)** |
| <img src="docs/bilder/platine_basis_unten.png" alt="Basis unten" width="420"> | <img src="common/controllerfront/bilder/platine_front_oben.png" alt="Front oben" width="420"><br><img src="common/controllerfront/bilder/platine_front_unten.png" alt="Front unten" width="420"> |

<sub>Gehäuse aus `common/werkzeuge/gehaeuse.py`, Platinenansichten aus `common/werkzeuge/platinenbild.py`, beide direkt aus den KiCad-Daten: Lötstopp schwarz, Druck weiß, ENIG – wie für die Fertigung vorgesehen.</sub>

## Dokumentation

| Dokument | Inhalt |
|---|---|
| [Konzept](docs/konzept.md) | Funktionen, Bedienung, Sicherungs- und Überstromerkennung, Ausfallzustand |
| [HCL](docs/hcl.md) | Human Centric Lighting: Kurven, Master/Slave, Zuordnung der Kanäle |
| [Firmware](firmware/README.md) | Front- und Basis-Firmware, Übersetzen, ETS-Applikation, **Objektnummern** |
| [Hardware](docs/hardware.md) | Blöcke, Klemmenlage, SPI-Kette, Lagenaufbau |
| [Sicherheit](docs/sicherheit.md) | Absicherung, Verpolschutz, KNX-Trennung, Prüfungen |
| [Fertigung](docs/fertigung.md) | JLCPCB-Bestellung, Bestückung, Inbetriebnahme |
| [Lieferbarkeit](docs/lieferbarkeit.md) | Bauteile, Ersatztypen |
| [Gehäuse](gehaeuse/README.md) | 3D-Druck-Gehäuse, Ansichten, Druckdateien; frühere Aufputz-Variante |
| [Varianten](docs/varianten.md) | weitere Geräte aus diesem Projekt ableiten |
| [Generator](docs/generator.md) | KiCad-Dateien aus Python-Skripten erzeugen |
| [Designrichtlinie](common/designrichtlinie.md) · [Controllerfront](common/controllerfront/README.md) | gemeinsame Regeln und Front der Familie |
| [Änderungen](CHANGELOG.md) | Versionsgeschichte |

## Firmware und ETS-Applikation

| | |
|---|---|
| Produkt in der ETS | **LED-Dimmer DIM-12** |
| Applikation | **DIM-12-LED-Dimmer**, Version 0.6 |
| Download | [`DIM-12-LED-Dimmer-0.6.4.zip`](firmware/release/DIM-12-LED-Dimmer-0.6.4.zip) (Firmware + ETS-Daten im OpenKNX-Format) · [`DIM-12-LED-Dimmer-0.6.4.uf2`](firmware/release/DIM-12-LED-Dimmer-0.6.4.uf2) (nur Firmware) |
| Grundlage | OpenKNX **OAM-LedDimmer-AB** 0.13.2 mit OFM-LedModule (neue Hardwarevariante für die Basis), dazu OFM-LightManager, Logikmodul, Funktionsblöcke und die eigenen Module Basis und HCL-Zuordnung |
| Objekte | „Art Nummer: Name Objekt“, z. B. „TW 1: Esstisch Helligkeit“ · feste Blöcke je Lichtkanal, Tabelle in [firmware/README.md](firmware/README.md#objektnummern-eigene-applikation-ab-04) |

So kommt das Gerät in Betrieb:

1. **knxprod erzeugen:** Paket entpacken, im Ordner `ETS-Applikation` das Skript `Build-knxprod.ps1` ausführen (Windows mit ETS 5/6 und [OpenKNX-Tools](https://github.com/OpenKNX/OpenKNXproducer/releases)), die entstandene `.knxprod` in der ETS importieren.
2. **Firmware aufspielen:** BOOT-Taste der Front halten, USB-C einstecken, die `.uf2` auf das Laufwerk `RPI-RP2` kopieren (oder `USB-Upload-Firmware.ps1`).
3. **In der ETS:** physikalische Adresse programmieren (PROG-Taste), parametrieren, Applikation programmieren.

Details, Aufbau der Quellen und eigenes Übersetzen: [firmware/README.md](firmware/README.md).

## Projektstand

| Teil | Stand |
|---|---|
| Basis (Leistungsteil) | vollständig verlegt, 0 offene Verbindungen, 0 Abstandsfehler, Fertigungsdaten in `fertigung/` |
| Controllerfront | gemeinsame Universal-Front, Fertigungsdaten in `common/controllerfront/kicad/front/` |
| Firmware / ETS | Front-Firmware und Applikation 0.5 übersetzt und geprüft, Basis-Firmware 1.0 mit Rechnertests; an Hardware nicht erprobt |
| Gehäuse | Druckdateien (3MF) vorhanden, Anpassung nach dem ersten Muster |
| Offen | Muster, Wärmetest, Dim2Warm und Sequenzen |

## Aufbau des Repositorys

```
common/       gemeinsame Bausteine der Familie: Controllerfront (KiCad, Fertigung), Designrichtlinie, Werkzeuge
docs/         Dokumentation (Deutsch) und Bilder
firmware/     OpenKNX-Firmware, ETS-Applikation, fertige Pakete in firmware/release/
leistung/     KiCad-Projekt der Basis (Leistungsteil) mit Schaltplan-PDF
fertigung/    Gerber, Bohrdaten, BOM und CPL für JLCPCB
gehaeuse/     3D-Druck-Gehäuse
gen/          Python-Generatoren für Schaltplan, Platine, Fertigung und Gehäuse
lib/          Symbole und Footprints des Projekts
```

`common/` ist in allen Repositories der Familie gleich. Die KiCad-Projekte lassen sich mit **KiCad 7 oder neuer** öffnen; alle Bibliotheken liegen relativ im Repository.

## Gerätefamilie

| Gerät | Kurzbeschreibung | Breite | Repository |
|---|---|---|---|
| Schaltaktor SA-12 | 12 × 16 A (gesamt 120 A), Leistungsmessung je Kanal, Antriebe, Drehstrom | 12 TE | [OPENKNX-Schaltaktor](../../../OPENKNX-Schaltaktor) |
| **LED-Dimmer DIM-12** | 12 × 10 A (gesamt 40 A), 12–24 V CV, Strom- und Leistungsmessung, HCL | 6 TE | dieses Repository |
| Heizungsaktor HZA-12 | 12 × Triac 24/230 V AC, Raumregelung, 1-Wire, Abgleich | 6 TE | [OPENKNX-Heizungsaktor](../../../OPENKNX-Heizungsaktor) |

## Vorbild und Dank

- Funktionsumfang angelehnt an den AB-SmartHouse LED-Dimmer 12-fach mit Strommessung und die OpenKNX-Firmware OAM-LedDimmer-AB
- [OpenKNX](https://github.com/OpenKNX): KNX-Stack, NanoBCU, OpenKNX-Module und [KiCad-Bibliothek](https://github.com/OpenKNX/OpenKNX-KiCad-Lib) – ohne diese Arbeit gäbe es diese Geräte nicht.

## Lizenz

Hardware: **CERN-OHL-S-2.0** · Software und Skripte: **GPL-3.0-or-later** · Einzelheiten in [LICENSE](LICENSE).
