# OpenKNX-Gerätefamilie – gemeinsame Designrichtlinien

Diese Regeln gelten für **alle** OpenKNX-Eigenbaugeräte dieser Familie, also LED-Dimmer, Schaltaktor, Heizungsaktor und künftige Geräte. Jedes Geräte-Repo verweist auf diese Datei. Ändert sich hier etwas, werden alle Geräte nachgezogen.

## 1. Optik

| Element | Festlegung |
| --- | --- |
| Gehäuse (Unterteil, Kappe) | schwarz |
| Frontblende | schwarz, Schrift weiß, mehrfarbig gedruckt (Bambu H2C, 3MF) |
| Beschriftungsfeld | dunkelgrau, 0,5 mm vertieft, durchgehend unter den Kanälen |
| LED-Fenster | klar (transparentes Filament) |
| Frontplatine | schwarze Lötstoppmaske (durch die Schlitze unauffällig) |
| Material | PETG/ASA für Kleinspannung; Geräte mit 230 V: PC-FR (UL 94 V-0), kein PLA |

## 2. Frontblende (von links nach rechts)

```
 KNX     1    2    3   …   n      24V / NETZ
 ●       ▣    ▣    ▣       ▣        ●            ← Prog-LED | Duo-LED je Kanal | Versorgungs-LED
 ◯       ▯    ▯    ▯       ▯        ●            ← Prog-Taste | Bedienelement je Kanal | HAND-LED
 PROG    ┌──── Beschriftungsfeld ────┐  HAND
 ▭ USB   └────────────────────────────┘
        GERÄTENAME · Spannung · Strom/Kanal
        Legende der LED-Farben und Bedienelemente
```

- **Linke Spalte (KNX):** Prog-LED (rot), Prog-Taste, USB-C stehend (Firmware von vorne aufspielbar).
- **Kanäle:** Nummer oben, darunter die Duo-LED rot/grün, darunter das Bedienelement (Schiebeschalter EIN/BUS/AUS oder Taster), darunter das Beschriftungsfeld.
- **Rechte Spalte (Gerät):** Versorgungs-LED (grün) und HAND-LED (rot + grün = orange).
- **Einheitliche LED-Farben:** grün = ein; rot = Fehler (Sicherung/FI/Überstrom); rot blinkend = Grenzwert/Sicherung; orange = Handbetrieb.

## 3. Klemmen und Anschlussseiten

| Regel | Festlegung |
| --- | --- |
| Klemmentyp | WAGO 2604 Hebelklemmen (bis 4 mm²), keine Schraubklemmen |
| **Unten** | Eingänge von der Absicherung (LS/FI), **Versorgungsspannung** und **KNX-Klemme**: immer auf derselben Seite |
| **Oben** | Abgänge zu den Reihenklemmen bzw. Verbrauchern |
| Durchbrücken | Versorgung je Pol mit 2 Klemmen (230-V-Geräte: L, L, N, N; 24-V-Geräte: +, +, −, −), um mehrere Aktoren zu verbinden |
| Klemmenschächte | oben und unten offen bis knapp über die Platine, damit die Hebel frei aufschwenken |

## 4. Mechanik

- Hutschiene als Standard (Raster 18 mm/TE), Aufputz-Variante optional mit geschlossener Klemmenabdeckung.
- Frontkappe magnetisch (Neodym 4 × 3 mm); die Frontplatine sitzt auf Abstandshülsen auf der Leistungsplatine, nicht in der Kappe.
- Zwei gestapelte Platinen: unten die Leistungsplatine mit Klemmen, oben die Frontplatine mit LEDs, Bedienelementen und USB-C. Verbunden über eine Flachbandleitung.

## 5. Elektronik-Basis

- KNX: NanoBCU (Ing-Dom), Firmware OpenKNX.
- Controller: RP2040 auf der Frontplatine; USB-C nur für Daten. Beim Flashen versorgt das Gerät sich selbst.
- KNX-Seite galvanisch getrennt (Digitalisolator, eigene Kupferinsel ohne Ebenen darunter).
- Fertigung: JLCPCB, voll bestückt. Bauteile möglichst aus dem LCSC-Lager, Footprints exakt aus der JLC/EasyEDA-Bibliothek.
- Leistungsbahnen: 2 oz Kupfer, freiliegend zum Verzinnen.
