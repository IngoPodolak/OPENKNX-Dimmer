# OPENKNX-Dimmer – 12-fach LED-Dimmer 24 V mit Strommessung

Offener Nachbau eines KNX-LED-Dimmers (Constant Voltage, 12 Kanäle à 10 A) auf Basis von [OpenKNX](https://github.com/OpenKNX) mit NanoBCU. Vorbild ist der AB-SmartHouse-Dimmer. Hardware, Gehäuse und Druckdateien sind hier offen und **per Skript erzeugt**, damit sich Varianten mit wenig Aufwand ableiten lassen.

![Hutschienengehäuse](gehaeuse/bilder/c1_hutschiene.png)

Das Gerät gehört zur **OpenKNX-Gerätefamilie** mit einheitlicher Optik und Anschlusslogik, siehe [docs/designrichtlinien.md](docs/designrichtlinien.md).

> **Umstellung auf die gemeinsame Controllerfront (Designrichtlinie 4. Fassung, 12.12.2026):** NanoBCU, RP2040, USB-C und adressierbare RGB-LEDs wandern auf die Frontplatine, die Trennung (ISO7762) auf die Basis, die Basis hat keinen eigenen Controller mehr. Konzept, Blockschaltbild und Pinbelegung: [`common/controllerfront/`](common/controllerfront/README.md). Die KiCad-Daten dieses Geräts sind noch auf dem alten Stand und werden nachgezogen.

## Merkmale

- 12 Kanäle Low-Side-PWM, 10 A je Kanal, MOSFETs 60 V, Freilaufdiode je Kanal
- Strommessung je Kanal (2 mΩ, INA381) mit Hardware-Überstromabschaltung
- steckbare Mini-Flachsicherung je Kanal, **unten bei den Eingangsklemmen von vorne wechselbar** (ohne Abnehmen der Front), Erkennung einer ausgelösten Sicherung
- Taster je Kanal (wie Schaltaktor und Heizungsaktor), HAND-Taster für Handbetrieb
- RGB-Lichtpunkt je Kanal (Designrichtlinie Variante 1), NETZ- und HAND-LED
- Verpolschutz am 24-V-Eingang, KNX galvanisch getrennt
- USB-C an der Front zum Aufspielen der Firmware
- WAGO-Hebelklemmen, Versorgung doppelt zum Durchbrücken
- Gehäuse für Hutschiene (6 TE) oder Aufputz, 3D-gedruckt, Frontblende mehrfarbig

## Projektstand

| Teil | Stand |
| --- | --- |
| Netzliste / Bauteilauswahl | fertig (`hardware/design.py`), Regelprüfung ohne Fehler |
| Gehäuse + Druckdateien | fertig für den aktuellen Platinenstand |
| Leistungsplatine | Platzierung fertig, Routing in Arbeit |
| Frontplatine | Platzierung fertig, Routing in Arbeit |
| Anpassung an Designrichtlinie „Abgänge oben, Versorgung + KNX unten“ | offen: Klemmenseiten werden getauscht |
| Fertigungsdaten JLCPCB (Gerber, BOM, CPL) | folgen, sobald beide Platinen fehlerfrei geroutet sind |
| Firmware (OpenKNX-Hardwarevariante) | offen, siehe [firmware/README.md](firmware/README.md) |

## Ordner

| Ordner | Inhalt |
| --- | --- |
| `hardware/` | Platinen-Generator in Python (KiCad 7 pcbnew), Netzliste, Platzierung, Routing-Ablauf, Export JLCPCB |
| `hardware/lib/lcsc.pretty` | Footprints exakt aus der JLC/EasyEDA-Bibliothek |
| `hardware/kicad/` | aktuelle KiCad-Dateien (Zwischenstand) |
| `gehaeuse/` | Gehäuse-Generator (CadQuery), Renderer, `druckdateien/` mit STL und 3MF |
| `docs/` | Designrichtlinien, Aufbau, Varianten, Fertigung, Schaltplan-PDF |
| `firmware/` | Hinweise zur OpenKNX-Hardwarekonfiguration |

## Schnellstart

```sh
# Voraussetzungen: KiCad 7, Python 3 mit pcbnew, Java + Freerouting 1.9, CadQuery
cd hardware
./symbole_holen.sh              # Herstellersymbole + 3D-Modelle (easyeda2kicad)
python3 build_power.py          # Leistungsplatine platzieren, Ebenen, Export für den Autorouter
python3 build_front.py          # Frontplatine
FREEROUTING_JAR=/pfad/freerouting-1.9.0.jar python3 route.py out/power_pre.kicad_pcb out/power_routed.kicad_pcb 30
python3 finish.py out/power_final_pre.kicad_pcb out/power_routed.ses out/power.kicad_pcb out/drc_power.txt
python3 export_jlc.py out/power.kicad_pcb P leistung out/jlc
python3 schematic.py            # Schaltplan-PDF + Regelprüfung

cd ../gehaeuse
python3 export_case.py          # STL/STEP/3MF nach druckdateien/
python3 render_case.py din      # Ansichten nach bilder/
```

Details: [docs/aufbau.md](docs/aufbau.md) · [docs/varianten.md](docs/varianten.md) · [docs/fertigung.md](docs/fertigung.md) · [docs/gehaeuse.md](docs/gehaeuse.md)

## Lizenz

Hardware CERN-OHL-S-2.0, Skripte und Doku GPL-3.0, siehe [LICENSE.md](LICENSE.md). Kein zertifiziertes Gerät.
