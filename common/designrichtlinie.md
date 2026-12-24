# OpenKNX-Designrichtlinie (gemeinsame Basis aller Geräte)

> Stand 12.12.2026, **4. Fassung**. Gilt gleichlautend in allen Geräte-Repositories (Schaltaktor, LED-Dimmer, Heizungsaktor, …).
> Neu gegenüber der 3. Fassung:
> - **Es gibt nur noch einen Controller: den RP2040 der Controllerfront.** Die Basis hat **keinen eigenen Mikrocontroller** mehr (spart Platz, zweite Firmware und das LINK-Protokoll).
> - Die Front steuert die Basis direkt über **SPI durch einen 6-Kanal-Isolator ISO7762** auf der Basis (4 Leitungen hin, 2 zurück, verstärkt, 8 mm + Frässchlitz).
> - Auf der Basis sitzen nur noch einfache Bausteine an diesem SPI: Ausgaberegister (74HC595/TPIC6B595/TLC5925), Messwandler (z. B. ADS131M08, MCP3204), Eingangskette (74HC165).
> - **Ausfallzustand in Hardware:** Ein Wächter (74LVC1G123) auf der Basis schaltet die Ausgaberegister ab, wenn die Front 200 ms lang keine Übernahme-Impulse schickt (Busausfall, Absturz). Was „ab“ je Gerät bedeutet, steht in der Geräte-README.
> - **Eine Frontplatine für alle Geräte (Festlegung 13.12.2026):** Alle drei Geräte haben 12 Kanäle, deshalb gibt es nur noch **eine** Controllerfront: 6 TE (ca. 101 mm), **4 Lagen**, X1 senkrecht an der linken Kante (Lage wie bei Schaltaktor und Dimmer), direkt gesteckt (kein Flachbandkabel). Im 12-TE-Gehäuse des Schaltaktors sitzt dieselbe Platine links über X1; Lichtpunkte, Taster und Beschriftung regelt das Gehäuse. Bauteile: USB-C Shou Han TYPE-C 16P LTH8.8 (C5187469), DS2484 + 1-Wire an X1.13, 33 Ω in der LED-Datenleitung, Bus und USB je über eine Schottky-Diode entkoppelt, Isolator auf der Basis einheitlich ISO7762**F** (Ausgänge ohne Versorgung low). Die HZA-Basis bekommt X1 an dieselbe Stelle.
> - **Ausnahme LED-Dimmer (13.12.2026):** Die Dimmer-Basis hat einen eigenen Controller (STM32G0B1) für PWM und Messung. Grund: flackerfreies Dimmen bis 0,1 % und zeitlich versetzte Kanäle sind mit einem PWM-Baustein am SPI nicht erreichbar. Die Regel „Basis ohne Mikrocontroller“ gilt weiter für Schaltaktor und Heizungsaktor. X1, Controllerfront und Isolator sind beim Dimmer unverändert; LATCH ist dort der Reset des Basis-Controllers, CS rahmt die Daten.
> - X1 (2 × 7) bekommt dafür eine neue Belegung, Pin 14 ist eine **Kennung der Basis** (Widerstand → ADC der Front).
>
> - **Gehäuse (Stand 14.12.2026):** ein gemeinsamer Generator für alle Geräte, gleiche Höhen, Klemmenblenden, Frontkappe als Wanne, Riegel ohne Werkzeug – siehe Abschnitt 3.1.
> - **Stapelabstand 24 mm (Festlegung 14.12.2026):** Der Abstand Basis → Controllerfront steigt von 22 auf 24 mm, die Frontfläche damit von 58,8 auf 60,8 mm; Basis (22 mm) und Schulter (44 mm) bleiben. Grund: Beim Schaltaktor liegt das KNX-Modul der Universal-Front über einem 15,7 mm hohen Relais; mit 22 mm blieben nur 6,3 mm, eine NanoBCU mit Stiftleiste braucht rund 8,3 mm. Die Stiftleiste X1 der Basis braucht dadurch Stiftenden 19–22 mm über der Platine.
> - **Stapelabstand je Gerät (Ergänzung 24.12.2026):** Der Schaltaktor hat 26 mm (Frontfläche 62,8 mm), weil das KNX-Modul dort genau über einem Relais liegt; dazu eine Isolierhaube über diesem Relais. Dimmer und Heizungsaktor bleiben bei 24 mm. Einstellbar mit `"stapel"` in `gehaeuse/gehaeuse.json`.
>
> Unverändert aus der 3. Fassung: Controllerfront mit NanoBCU, RP2040, USB-C vorne unter der Magnetkappe, RGB-Lichtpunkt je Kanal, Taster bei allen Geräten, KNX-Klemme unten auf der Basis, alle Anschlüsse unten (Eingänge) bzw. oben (Abgänge).

Jedes neue Gerät und jede Variante wird zuerst gegen diese Liste geprüft.
Abweichungen stehen begründet in der README des jeweiligen Geräts.

## 1. Optik

| Punkt | Festlegung |
|---|---|
| Lötstopplack | **schwarz** (beide Platinen, beide Seiten) |
| Bestückungsdruck | **weiß** |
| Gehäuse | 3D-Druck **schwarz**, Beschriftung **weiß** (Mehrfarbdruck, Schrift als eigener Körper bzw. 3MF), Material PC-FR (UL 94 V-0) für 230-V-Geräte, PETG/ASA für reine Kleinspannung, **kein PLA** |
| Schrift | Liberation Sans (Bold für Nummern/Titel) |
| Beschriftungsfeld | dunkelgrau, 0,5 mm vertieft, durchgehend unter den Kanälen |
| LED-Fenster | klar (transparentes Filament) |
| Frontkappe | magnetisch, mit Gerätename, Kanalnummern, „OpenKNX“ |
| Frontblende | links Servicefeld (KNX, PROG-LED, PROG, USB-C, BOOT, RESET), Mitte Kanalfeld, rechts Gerätespalte (NETZ, HAND), Typzeile unten |
| Kanalanzeige | **Variante 1 „Lichtpunkt“** (festgelegt 12.12.2026): **ein runder RGB-Lichtpunkt je Kanal** (adressierbare LED hinter klarem, rundem Fenster Ø 2,2 mm), Kanalnummer darüber, Bedienelement darunter, Beschriftungsfeld darunter. Der Zustand wird nur über die Farbe gezeigt. Vorlage: `common/controllerfront/vorschau/Frontoptik_01_lichtpunkt.png` |
| Geräte-LEDs | NETZ und HAND als runde RGB-Lichtpunkte (wie Kanäle) in derselben Kette, rechte Gerätespalte; PROG diskret rot im Servicefeld links |
| Bedienelement je Kanal | **Taster** unter dem Lichtpunkt, bei **allen** Geräten (auch beim Dimmer, keine Schiebeschalter mehr); dazu HAND-Taster, PROG, BOOT und RESET im Servicefeld |
| LED-Farben (Standard) | grün = ein; grün gedimmt = Dimmwert < 50 %; rot = Fehler (Sicherung/FI/Überstrom/Antrieb fehlt); rot blinkend = Grenzwert; gelb = Handbetrieb; blau = Info |

## 2. Anschlüsse und ihre Lage

Ansicht **von vorne im eingebauten Zustand**:

```
          OBEN  ── Abgänge zu den Reihenklemmen / Verbrauchern (WAGO-Hebelklemmen)
   ┌────────────────────────────────────────────────────────────┐
   │  K1   K2   K3   …                                     Kn   │   ← Grundplatine (Schulter oben)
   ├────────────────────────────────────────────────────────────┤
   │ KNX    1    2    3    …   Kanalnummern            n   NETZ │
   │ PROG●  ●    ●    ●    RGB-Lichtpunkt je Kanal     ●   ●    │   ← Frontplatine (Buckel)
   │ [P]   [T]  [T]  [T]   Taster                     [T]  HAND │      = Controllerfront
   │ USB-C                                                      │
   │ BOOT RST   ▭▭▭▭▭▭▭▭  Beschriftungsfeld                     │
   ├────────────────────────────────────────────────────────────┤
   │  KNX  ·  L L N N / + + − −  ·  Sicherungen F1…Fn  ·  Sens. │   ← Grundplatine (Schulter unten)
   └────────────────────────────────────────────────────────────┘
          UNTEN ── Eingänge von Sicherung (LS/FI, auch 24 V), Einspeisung, KNX
```

| Regel | Festlegung |
|---|---|
| Eingänge (von LS/FI) | **immer unten**, auch Kleinspannungs-Einspeisungen (z. B. 24 V für Stellantriebe) |
| Abgänge (zu Reihenklemmen/Verbraucher) | **immer oben** |
| Versorgung L + N | **unten** (wenn das Gerät eine hat), je **2 Klemmstellen** pro Leiter zum Durchbrücken |
| Lastspannungs-Einspeisung | ebenfalls doppelt: 24-V-Geräte **+ + − −**, Lastspannung z. B. **Ux Ux Nx Nx** |
| Klemmenschächte | oben und unten offen bis knapp über die Platine, damit die Hebel frei aufschwenken |
| Kanalsicherungen (wenn vorhanden) | **unten auf der Schulter neben den Eingangsklemmen**, stehend, von vorne ohne Abnehmen der Front oder Kappe wechselbar; Kanalnummer neben jeder Sicherung. Nicht mehr hinter der Frontkappe |
| KNX-Klemme | **immer unten**, auf der Grundplatine, auf der SELV-Insel |
| USB-C | **vorne im Servicefeld der Front**, durch eine Öffnung der Frontkappe zugänglich; BOOT und RESET daneben (versenkt) |
| Klemmen | WAGO-Hebelklemmen (Serie 2604 für 230 V/16–20 A, Serie 2601 bis 1,5 mm² für Signale/Kleinspannung) |
| KNX-Anschluss | Standard-Busklemme rot/schwarz, steckbar |

## 3. Mechanik

- Hutschiene (TH35), Breite in TE (1 TE = 17,5 mm), DIN 43880; Aufputz-Variante mit anderem Gehäuseunterteil.
- **Zwei Platinen übereinander:**
  - **Grundplatine (Basis):** Klemmen oben/unten, Versorgung, Leistungsteil, Messung, SELV-Insel mit KNX-Klemme und Isolator ISO7762, Ausgaberegister, Messwandler, Wächter – **kein Mikrocontroller**.
  - **Frontplatine (Controllerfront):** NanoBCU, RP2040 (einziger Controller des Geräts), Flash, USB-C, RGB-LEDs, Taster. Bei allen Geräten gleich, nur Breite (6 TE / 12 TE) und Kanalzahl ändern sich.
  - Verbindung über **X1: 2 × 7 Pins, Raster 2,54 mm**, einheitliche Belegung siehe [`common/controllerfront/`](../common/controllerfront/README.md#3-verbinder-x1-front--basis).

Alle Signale an X1 sind SELV (KNX-Seite). Netzspannung kommt nie auf die Frontplatine.

### 3.1 Gehäuse (gemeinsame Vorgabe, Stand 14.12.2026)

Gilt für alle Geräte der Familie. Alle Gehäuse erzeugt **ein** Generator, `common/werkzeuge/gehaeuse.py` (OpenSCAD), aus den KiCad-Platinen und einer kleinen Gerätedatei `gehaeuse/gehaeuse.json` (Breite in TE, Klemmengruppen, Titel). Nach dem ersten Prototyp sind Anpassungen nur am Gehäuse möglich.

| Maß (über der Hutschienen-Auflage) | mm |
|---|---|
| Unterkante Basisplatine | 22,0 |
| Stapelabstand Basis → Controllerfront | **24,0** (Unterkante Front 47,6); Schaltaktor **26,0** (Unterkante Front 49,6) |
| Oberkante Unterteil = Unterseite Klemmenblenden | 42,0 |
| Oberseite Klemmenblenden (Schulter) | 44,0 |
| Frontfläche | **60,8**; Schaltaktor **62,8** |

- **Farben:** Gehäuse schwarz, Schrift weiß, als zweite Farbe 0,6 mm tief eingelegt (bündig); Druckdateien als 3MF, Schrift und Akzente als Teile im selben Objekt (`common/werkzeuge/druck3mf.py`). Rot als Akzent: Gerätekürzel (z. B. „DIM-12“), PROG-Taste, RESET, KNX.
- **Teile:** Unterteil (Wanne mit Hutschienennut), Klemmenblende oben und unten, Frontkappe (Wanne über der Controllerfront), Tasten, Riegel. Blenden und Kappe rasten seitlich ins Unterteil ein; die Blenden halten die Basisplatine.
- **Klemmen:** Die Platine ist überall abgedeckt. Bei Hebelklemmen ist nur der vordere Teil mit den Hebeln offen, der hintere Teil der Klemme liegt unter der Blende; die Hebel lassen sich ganz öffnen. Sicherungen haben Platz für eine Sicherungszange.
- **KNX-Stecker:** Pole nebeneinander (rot = +, schwarz = −), Leitungen von außen wie bei den WAGO-Klemmen. Die Öffnung ist nur 0,3 mm größer als der Stecker und reicht durch die Außenwand, damit er samt Leitungen nach vorne abgezogen werden kann; innen 1,6 mm Luft über die ganze Breite zum Abhebeln.
- **Streifen zur Frontkappe:** Hebelklemmen und Sicherungen enden auf einer gemeinsamen Linie, der abgedeckte Streifen ist überall gleich breit. Passt ein Gruppentitel nicht hinein, steht er am Rand der Frontkappe.
- **Servicefeld:** RESET, PROG, USB und BOOT linksbündig in einer Spalte, gleiche Schriftgröße. NETZ und HAND jeweils über ihrer Leuchte. „KNX“ in der Reihe der Gruppentitel.
- **Beschriftung:** an den Klemmen auf der Blende, Gruppentitel (z. B. „AUSGÄNGE“, „NETZ“); bei Polpaaren (Ventil · N) Nummer und „N“ über den Polen. Auf der Kappe „OpenKNX <Kürzel>“ und eine Zeile mit den Eckdaten links; beim 12-TE-Gerät bleibt die rechte Hälfte frei.
- **Frontplatine:** wird von hinten in die Kappe geklickt (je Längsseite vier Halter, Lage in PCB-x: 22 / 45,2 / 70,5 / 90,8). Dort müssen auf beiden Seiten der Front 0,7 mm am Rand frei bleiben.
- **Lichtpunkte:** geschlossene, 0,6 mm eingelegte weiße Fenster mit Lichtschacht bis zur LED; PROG-LED rot.
- **USB-C:** Buchse 10,5 mm hoch, endet am Boden einer 1,2 mm tiefen Mulde (13,0 × 7,2 mm) in der Front. Die Mulde ist größer als das größte erlaubte Steckergehäuse (12,35 × 6,5 mm), damit jeder Stecker ganz einrastet.
- **Schrift:** überall fett, mindestens 1,6 mm hoch.
- **Tasten:** runde Stößel Ø 4,4 mm mit Kragen Ø 5,9 mm, in der Kappe geführt, ohne Federzungen, ausgelegt auf 1,5 mm hohe Taster; PROG rot. BOOT und RESET versenkt (Stift).
- **Hutschiene:** fester Haken oben, Riegel unten mit zwei Federarmen und Griff; zum Abnehmen den Riegel mit dem Finger nach unten ziehen, ohne Werkzeug (Vorbild Hager). Ab 150 mm Breite zwei Riegel.
- **Lüftung:** 1,6 mm breite Schlitze in der oberen und unteren Wand unterhalb der Basisplatine.
- **Druck ohne Stützen:** Kappe und Blenden mit der Sichtseite auf dem Bett, Unterteil mit dem Rücken, Tasten mit der Sichtseite auf dem Bett. Material PETG oder ASA, für 230-V-Geräte PC-FR (UL 94 V-0); kein PLA.

## 4. Elektronik-Basis

| Block | Festlegung |
|---|---|
| KNX | OpenKNX **NanoBCU V2** (NCN5130, VCC2 = 5 V) auf der Front |
| Front-Controller | RP2040 + 16 MB QSPI-Flash, **nur busversorgt**, USB-C direkt am RP2040 (UF2) |
| Handbetrieb | **nur mit Busspannung** (festgelegt 12.12.2026): ohne KNX-Bus sind Taster und Anzeige aus; der Wächter auf der Basis schaltet die Ausgänge in den Ausfallzustand des Geräts (z. B. bistabile Relais halten, Ventile stromlos). Keine zusätzliche Versorgung der Front aus der Basis |
| Anzeige | adressierbare RGB-LEDs (WS2812B-2020 o. ä.) in einer Kette; PROG-LED diskret |
| Bedienung | 74HC165 in Kette (bis 32 Eingänge) |
| Basis | **kein Controller** (4. Fassung): Ausgaberegister, Messwandler und Eingangskette am SPI der Front; Nulldurchgang, PWM und Messung macht der RP2040 der Front (Isolator-Laufzeit < 20 ns) |
| Verbindung Front ↔ Basis | **SPI über ISO7762** auf der Basis (SCK, MOSI, CS_ADC, LATCH hin · MISO, IRQ zurück), Wächter an LATCH |
| Netzspannung im Gerät | nur gekapseltes Netzteilmodul (z. B. Hi-Link) mit Feinsicherung träge und Varistor, **kein** Kondensatornetzteil |
| Trennung Netz ↔ KNX/SELV | verstärkte Isolierung: **ISO7762** (breites SOIC-16, 4/2 Kanäle) mit **8 mm** Luft-/Kriechstrecke plus Frässchlitz darunter; auch beim 24-V-Dimmer (KNX bleibt potentialfrei) |
| Firmware | OpenKNX-Stack, **eine** Firmware je Gerät (nur auf der Front), Updates über KNX (ETS) und USB-C |

## 5. Isolationsabstände (Layout)

| Zwischen | Mindestabstand |
|---|---|
| Netz (230 V) ↔ netzbezogene Kleinspannung | 3,0 mm (Basisisolierung) |
| Phase ↔ andere Phase (400 V), auch Netzteil-Einspeisung ↔ Lastspannung | 4,0 mm |
| offener Relaiskontakt (Eingang ↔ Ausgang) | 3,0 mm |
| Netzseite ↔ KNX/SELV-Insel | **8,0 mm** (verstärkt) + Frässchlitz |
| Prüfung | Hochspannungstest 2,5–4 kV zwischen Netz und KNX vor der ersten Inbetriebnahme |

## 6. Fertigung (JLCPCB)

- FR4, 1,6 mm, Kupfer außen 2 oz bei Laststrom-Platinen, sonst 1 oz.
- Lötstopp schwarz, Druck weiß, Oberfläche HASL bleifrei oder ENIG.
- Bestückung: SMD durch JLCPCB (Teile aus der LCSC-Basisbibliothek bevorzugen), THT (Klemmen, Relais, Stiftleisten, Module) selbst.
- Für jede Platine im Ordner `fertigung/`: Gerber, Bohrdaten, BOM und CPL im JLCPCB-Format.

## 7. Repository-Aufbau (Ziel, für alle Geräte gleich)

```
common/      gemeinsame Bausteine, in allen Repositories gleich (Controllerfront, diese Richtlinie)
docs/        Konzept, Sicherheit, Hardware, Varianten, Fertigung, Generator
gen/         Python-Generatoren: Bibliothek, Schaltpläne, Platzierung, Regeln, Routing-Helfer
lib/         Symbole und Footprints (KiCad)
leistung/    KiCad-Projekt Grundplatine (Basis)
(Front)      keine eigene Frontplatine: common/controllerfront/kicad (Universal-Front)
fertigung/   Ausgabe für JLCPCB (wird erzeugt)
gehaeuse/    3D-Druck-Dateien
firmware/    OpenKNX-Firmware (läuft nur auf der Front)
```

Sobald die Controllerfront als KiCad-Block existiert, wird `common/` in ein eigenes Repository ausgelagert und als Git-Submodul eingebunden.
