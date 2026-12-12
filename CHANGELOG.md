# Änderungen

## 2026-12-12 (Designrichtlinie 4. Fassung)
- Neuaufbau beider Platinen nach der 4. Fassung der OpenKNX-Designrichtlinie.
- Front = gemeinsame **Controllerfront** (`common/controllerfront/`): NanoBCU V2, RP2040 + 16 MB Flash, USB-C vorne mit BOOT/RESET, PROG-LED diskret, 14 RGB-Lichtpunkte (NETZ, HAND, Kanal 1–12), Taster je Kanal + HAND über 74HC165. Schiebeschalter entfallen.
- **Basis ohne Mikrocontroller**: TLC59711 (PWM 16 bit), ADS7953 (Strom, 24 V, 12 V, Temperatur), 74HC595, 2 × 74HC165 am SPI der Front über ISO6762/ISO7762 (8 mm, Frässchlitz), Wächter 74LVC1G123 sperrt die Gate-Treiber (UCC27523, invertierend).
- X1 2 × 7 nach `common/controllerfront/pinbelegung_X1.csv`, BASE_ID 4,7 kΩ.
- Klemmenlage: oben Abgänge, unten **KNX · Einspeisung + + − − · Sicherungen F1–F12 in einer Reihe** (Einzelclips Keystone 3557, Raster 5,4 mm), mit Kanalnummern.
- Sicherung in den Massezweig hinter den Shunt verlegt; Shunt → Sicherung in den Innenlagen (2 oz).
- Frontblende Variante 1 „Lichtpunkt“, Tasterstößel, Lichtleiter; Gehäuse schwarz, Schrift weiß.

## 2026-12-12
- Repository-Aufbau wie beim Schaltaktor: `docs/ gen/ lib/ leistung/ front/ fertigung/ gehaeuse/ firmware/`.
- Klemmenlage nach Richtlinie (2. Fassung): Abgänge oben, Einspeisung + KNX unten.

## 2026-12-11
- Erster Stand: Netzliste, Platzierung, Gehäuse mit Magnetkappe, Druckdateien.
