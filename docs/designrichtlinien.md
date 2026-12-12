# OpenKNX-Designrichtlinie (gemeinsame Basis aller Geräte)

> Stand 12.12.2026, 2. Fassung. Gilt gleichlautend in allen Geräte-Repositories (Schaltaktor, LED-Dimmer, Heizungsaktor, …).
> Neu gegenüber der 1. Fassung: **alle Anschlüsse – auch KNX und USB-C – sitzen unten auf der Grundplatine (nahe Hutschiene)**. Die Frontplatine trägt nur noch Anzeige und Bedienung und ist bei allen Geräten gleich aufgebaut.

Jedes neue Gerät und jede Variante wird zuerst gegen diese Liste geprüft.
Abweichungen stehen begründet in der README des jeweiligen Geräts.

## 1. Optik

| Punkt | Festlegung |
|---|---|
| Lötstopplack | **schwarz** (beide Platinen, beide Seiten) |
| Bestückungsdruck | **weiß** |
| Gehäuse | 3D-Druck **schwarz**, Beschriftung **weiß** (Mehrfarbdruck, z. B. Bambu H2C/AMS, Schrift als eigener Körper bzw. 3MF), Material PC-FR (UL 94 V-0) für 230-V-Geräte, PETG/ASA für reine Kleinspannung, **kein PLA** |
| Beschriftungsfeld | dunkelgrau, 0,5 mm vertieft, durchgehend unter den Kanälen |
| LED-Fenster | klar (transparentes Filament) |
| Frontkappe | magnetisch, mit Gerätename, Kanalnummern, „OpenKNX“ |
| Frontblende | Kanalnummern oben, LEDs darunter, Taster darunter, Typzeile unten; LED-Fenster klar |
| Kanal-LEDs | je Kanal zwei einzelne 0603-LEDs: **grün** = Ausgang ein, **rot** = Fehler (z. B. Sicherung ausgelöst, Überlast, Antrieb fehlt) |
| Geräte-LEDs | grün NETZ, gelb HAND, rot PROG |
| Bedienelement je Kanal | Taster direkt unter den LEDs (geräteabhängig auch Schiebeschalter EIN/BUS/AUS), dazu PROG (Front) und BOOT (unten bei USB-C) |
| LED-Farben | grün = ein; rot = Fehler (Sicherung/FI/Überstrom); rot blinkend = Grenzwert; gelb/orange = Handbetrieb |

## 2. Anschlüsse und ihre Lage

Ansicht **von vorne im eingebauten Zustand**:

```
          OBEN  ── Abgänge zu den Reihenklemmen / Verbrauchern (WAGO-Hebelklemmen)
   ┌────────────────────────────────────────────────────────────┐
   │  K1   K2   K3   …                                     Kn   │   ← Grundplatine (Schulter oben)
   ├────────────────────────────────────────────────────────────┤
   │  1    2    3    …   Kanalnummern                      n    │
   │  ●●   ●●   ●●   LEDs grün/rot                         ●●   │   ← Frontplatine (Buckel)
   │  [T]  [T]  [T]  Taster                                [T]  │
   │  NETZ HAND PROG [PROG]                                     │
   ├────────────────────────────────────────────────────────────┤
   │  L L N N  ·  Ux Ux Nx Nx  ·  KNX  USB-C BOOT  ·  Sensoren  │   ← Grundplatine (Schulter unten)
   └────────────────────────────────────────────────────────────┘
          UNTEN ── Eingänge von Sicherung (LS/FI, auch 24 V), Einspeisung, KNX, USB-C
```

| Regel | Festlegung |
|---|---|
| Eingänge (von LS/FI) | **immer unten** – auch Kleinspannungs-Einspeisungen (z. B. 24 V für Stellantriebe) |
| Abgänge (zu Reihenklemmen/Verbraucher) | **immer oben** |
| Versorgung L + N | **unten** (wenn das Gerät eine hat), je **2 Klemmstellen** pro Leiter zum Durchbrücken auf das nächste Gerät |
| Lastspannungs-Einspeisung | ebenfalls doppelt zum Durchbrücken: 24-V-Geräte **+ + − −**, Lastspannung z. B. **Ux Ux Nx Nx** |
| Klemmenschächte | oben und unten offen bis knapp über die Platine, damit die Hebel frei aufschwenken |
| KNX-Klemme | **immer unten**, auf der Grundplatine |
| USB-C | **direkt neben der KNX-Klemme**, stehend, von vorne erreichbar; BOOT-Taster daneben |
| Lage | alle Anschlüsse auf der **Grundplatine** (Hutschienen-Ebene), nichts auf dem Buckel; links/rechts innerhalb der Unterseite frei |
| Klemmen | WAGO-Hebelklemmen (Serie 2604 für 230 V/16–20 A, Serie 2601 bis 1,5 mm² für Signale/Kleinspannung) |
| KNX-Anschluss | Standard-Busklemme rot/schwarz, steckbar |

## 3. Mechanik

- Hutschiene (TH35), Breite in TE (1 TE = 17,5 mm), DIN 43880; Aufputz-Variante mit anderem Gehäuseunterteil.
- **Zwei Platinen übereinander:**
  - **Grundplatine:** Klemmen oben/unten, Leistungsteil, Messung, Netzteil, **NanoBCU, RP2040, USB-C, KNX-Klemme**.
  - **Frontplatine:** nur LEDs, Taster und Schieberegister – bei allen Geräten gleich aufgebaut, nur Kanalzahl und Raster ändern sich.
  - Verbindung über **1×8-Stiftleiste / Flachbandkabel, Raster 2,54 mm**, einheitliche Belegung:

| Pin | Signal | Pin | Signal |
|---|---|---|---|
| 1 | +3V3 | 5 | LED_LATCH (74HC595 RCLK) |
| 2 | GND | 6 | BTN_LOAD (74HC165 /PL) |
| 3 | CLK (gemeinsamer Takt) | 7 | BTN_DATA (74HC165 QH) |
| 4 | LED_DATA (74HC595 SER) | 8 | GND |

Alle Signale der Frontplatine sind SELV (KNX-Seite). Netzspannung kommt nie auf die Frontplatine.

## 4. Elektronik-Basis

| Block | Festlegung |
|---|---|
| KNX | OpenKNX **NanoBCU** auf der Grundplatine, nahe der KNX-Klemme |
| Controller | RP2040 + QSPI-Flash auf der Grundplatine (SELV-Bereich), USB-C direkt am RP2040 (UF2-Bootloader, BOOT-Taster) |
| LED-/Tasteransteuerung | Frontplatine: 74HC595 (LEDs) / 74HC165 (Taster) in Kette |
| Netzspannung im Gerät | nur gekapseltes Netzteilmodul (z. B. Hi-Link) mit Feinsicherung träge und Varistor – **kein** Kondensatornetzteil |
| Trennung Netz ↔ KNX/SELV | verstärkte Isolierung: Optokoppler/Isolator mit **8 mm** Luft-/Kriechstrecke plus Frässchlitz darunter |
| Firmware | OpenKNX-Stack, Updates über KNX (ETS) und USB-C |

## 5. Isolationsabstände (Layout)

| Zwischen | Mindestabstand |
|---|---|
| Netz (230 V) ↔ netzbezogene Kleinspannung | 3,0 mm (Basisisolierung) |
| Phase ↔ andere Phase (400 V), auch Netzteil-Einspeisung ↔ Lastspannung | 4,0 mm |
| offener Relaiskontakt (Eingang ↔ Ausgang) | 3,0 mm |
| Netzseite ↔ KNX/SELV | **8,0 mm** (verstärkt) + Frässchlitz |
| Prüfung | Hochspannungstest 2,5–4 kV zwischen Netz und KNX vor der ersten Inbetriebnahme |

## 6. Fertigung (JLCPCB)

- FR4, 1,6 mm, Kupfer außen 2 oz bei Laststrom-Platinen, sonst 1 oz.
- Lötstopp schwarz, Druck weiß, Oberfläche HASL bleifrei oder ENIG.
- Bestückung: SMD durch JLCPCB (Teile aus der LCSC-Basisbibliothek bevorzugen), THT (Klemmen, Relais, Stiftleisten, Module) selbst.
- Für jede Platine im Ordner `fertigung/`: Gerber, Bohrdaten, BOM und CPL im JLCPCB-Format.

## 7. Repository-Aufbau (für alle Geräte gleich)

```
docs/        Konzept, Sicherheit, Hardware, Varianten, Fertigung, Generator, diese Richtlinie
gen/         Python-Generatoren: Bibliothek, Schaltpläne, Platzierung, Regeln, Routing-Helfer
lib/         Symbole und Footprints (KiCad)
leistung/    KiCad-Projekt Grundplatine (Leistung + KNX/MCU)
front/       KiCad-Projekt Frontplatine (LEDs, Taster)
fertigung/   Ausgabe für JLCPCB (wird erzeugt)
gehaeuse/    3D-Druck-Dateien
firmware/    OpenKNX-Firmware
```
