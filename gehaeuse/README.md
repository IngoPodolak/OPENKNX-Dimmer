# Gehäuse DIM-12

Hutschienengehäuse 6 TE (105 mm breit, 90 mm hoch, 60,8 mm tief), schwarz mit weißer Schrift und roten Akzenten. Es folgt der gemeinsamen Vorgabe der Gerätefamilie ([Designrichtlinie, Abschnitt 3.1](../common/designrichtlinie.md)) und wird mit demselben Generator erzeugt wie die Gehäuse der anderen Geräte.

<p align="center">
<img src="bilder/DIM-12_vorn.png" alt="Frontansicht" width="560"><br>
<img src="bilder/DIM-12_schraeg.png" alt="Ansicht schräg" width="400"> <img src="bilder/DIM-12_explosion.png" alt="Explosionsdarstellung" width="400">
</p>

Oben die Abgänge, unten die Eingänge (Netz, KNX und weitere Klemmen). Die Platine ist überall abgedeckt; frei sind nur die Hebel der Klemmen, der KNX-Stecker und die Bedienelemente.

## Aufbau

| Teil | Aufgabe |
|---|---|
| Unterteil | Wanne mit Hutschienennut (TH35), fester Haken oben, Auflageleisten für die Basisplatine |
| Riegel | unten in der Führung des Unterteils; zwei Federarme drücken ihn auf die Schiene. Zum Abnehmen am Griff mit dem Finger nach unten ziehen, ohne Werkzeug |
| Klemmenblende oben/unten | rastet seitlich ein, hält die Basis und deckt sie ab. Offen nur über den Hebeln der Klemmen (hinterer Teil der Klemme bleibt bedeckt) und über dem KNX-Stecker |
| Frontkappe | Wanne über der Controllerfront, rastet seitlich ein. Die Frontplatine wird von hinten in die Kappe geklickt (8 Halter), Tastendruck geht so in die Kappe statt auf X1. Lichtpunkte sind geschlossene weiße Fenster mit Lichtschacht, dazu ein rotes Fenster für die PROG-LED; Öffnung für den USB-C-Stecker, BOOT und RESET |
| Tasten | runde Stößel mit Kragen, in der Kappe geführt, drücken direkt auf die Taster der Front; PROG rot |

- **KNX-Stecker:** Pole nebeneinander (rot +, schwarz −), die Leitungen werden wie bei den WAGO-Klemmen von außen eingesteckt. Die Öffnung ist nur 0,3 mm größer als der Stecker und reicht durch die Außenwand, damit der Stecker samt eingesteckter Leitungen nach vorne abgezogen werden kann. Zum Lösen innen an der Öffnung (über die ganze Breite 1,6 mm Luft) mit einem kleinen Schraubendreher anheben.
- Sicherungen F1–F12 liegen in einer gemeinsamen Öffnung; die Zange greift sie an den breiten Seiten. Die Öffnung endet auf derselben Linie wie die Klemmen.
- Ausgänge: „+“ ist der gemeinsame Pluspol (12–24 V) je Dreiergruppe.
- Montage: Basis ins Unterteil legen, Klemmenblenden einrasten, Tasten in die Kappe legen, Frontplatine in die Kappe klicken, Kappe mit der Platine auf X1 stecken und aufrasten. Vorher die Stifte der NanoBCU bündig kürzen. Riegel vorher von unten einschieben.

## Druck

Ohne Stützmaterial. Die einzige lange Brücke ist die Decke der Hutschienennut im Unterteil (35 mm); hängt sie in der Mitte etwas durch, stört das nicht, weil die Schiene nur außen anliegt.

- **Material:** PETG oder ASA, bei 230-V-Geräten besser PC-FR (UL 94 V-0). Kein PLA.
- **Lage:** Kappe und Blenden mit der Sichtseite auf dem Bett (die Dateien liegen schon richtig), Unterteil mit dem Rücken, Riegel flach. Tasten ebenfalls mit der Sichtseite auf dem Bett, mit 3 mm Rand (Brim), weil sie klein und hoch sind. Für die glatte Front eine glatte oder leicht strukturierte Druckplatte nehmen, die Oberfläche der Platte bildet sich ab.
- **Schrift:** 0,6 mm tief eingelegt (3 Schichten à 0,2 mm) und in derselben Datei enthalten: jede 3MF-Datei ist **ein** Objekt aus Grundkörper (Filament 1, schwarz), Schrift (Filament 2, weiß) und Akzenten (Filament 3, rot) – in Bambu Studio und OrcaSlicer schon zugeordnet, nur die Filamente 1–3 entsprechend belegen. Ohne Mehrfarbdrucker alle Teile schwarz drucken und die Vertiefungen mit weißem Lackstift füllen.
- **Düse:** 0,4 mm geht (Wandgenerator „Arachne“); die kleinste Schrift (1,6 mm) wird mit 0,2 mm sauberer.
- Schicht 0,2 mm, 3 Wände, 20 % Füllung; Riegel und Rastarme mit 100 % Füllung. Druckdateien als 3MF (für Bambu Studio, PrusaSlicer, OrcaSlicer, Cura).

| Datei | Teil | Teile | Größe in mm |
|---|---|---|---|
| `druck/DIM-12_blende_oben.3mf` | Klemmenblende oben mit Schrift (Sichtseite aufs Bett) | 2 | 105 × 27 × 20,2 |
| `druck/DIM-12_blende_unten.3mf` | Klemmenblende unten mit Schrift (Sichtseite aufs Bett) | 3 | 105 × 22 × 20,2 |
| `druck/DIM-12_kappe.3mf` | Frontkappe mit Schrift weiß und Akzenten rot (Front aufs Bett) | 3 | 105 × 41 × 27,8 |
| `druck/DIM-12_riegel.3mf` | Riegel für die Hutschiene (flach) | 1 | 20 × 37 × 6,7 |
| `druck/DIM-12_tasten.3mf` | Kanaltasten und HAND schwarz, PROG rot (Sichtseite aufs Bett, Brim) | 2 | 96 × 20 × 10,4 |
| `druck/DIM-12_unterteil.3mf` | Unterteil (Rücken aufs Bett) | 1 | 105 × 90 × 42,0 |

**Rechnerisch geprüft (22.12.2026):** alle Teile sind geschlossene Körper, keine Überschneidung zwischen Unterteil, Blenden, Kappe, Tasten, Platinen und Klemmen, keine Überhänge über 45° außer kurzen Brücken und den Rastnasen (0,9 mm). **Nicht erprobt:** Kraft der Rastarme, Halter und Riegel. Nach dem ersten Muster ggf. Maße in `common/werkzeuge/gehaeuse.py` anpassen.

**Lüftung:** 1,6 mm breite Schlitze oben und unten, unterhalb der Basisplatine und von vorne nicht sichtbar. Abschalten mit `"lueftung": false` in `gehaeuse.json`.

## Dateien und Erzeugung

| Datei | Inhalt |
|---|---|
| `gehaeuse.json` | Gerätedaten: Breite, Klemmengruppen und Beschriftung, Titelzeile |
| `DIM-12_Gehaeuse.scad` | zusammengebaute Ansicht |
| `DIM-12_Gehaeuse_Explosion.scad` | Explosionsdarstellung |
| `DIM-12_Gehaeuse_Druck.scad` | alle Druckteile, Auswahl mit `-D 'teil="kappe"'` |
| `druck/` | fertige Druckdateien (3MF, Schrift integriert) |
| `bilder/` | Ansichten |
| `aufputz/` | frühere Aufputz-Variante (CadQuery) mit STL; passt zum bisherigen Gehäuse, Anpassung an das neue Gehäuse offen |

```
python3 common/werkzeuge/gehaeuse.py gehaeuse/gehaeuse.json --rot --bilder
python3 common/werkzeuge/druck3mf.py gehaeuse DIM-12
```

Benötigt KiCad 7 (pcbnew für Python) und OpenSCAD 2021 oder neuer, für die Bilder zusätzlich `xvfb-run` und Pillow. Lagen von Klemmen, Sicherungen, Leuchten und Tastern kommen direkt aus den Platinen; nach einer Änderung der Platine das Gehäuse neu erzeugen.
