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
| Frontkappe | Wanne über der Controllerfront, rastet seitlich ein; Lichtfenster, Tasten, USB-C, BOOT und RESET |
| Tasten | runde Stößel mit Kragen, in der Kappe geführt, drücken direkt auf die Taster der Front; PROG rot |

- **KNX-Stecker:** Pole nebeneinander (rot +, schwarz −), die Leitungen werden wie bei den WAGO-Klemmen von außen eingesteckt. Die Öffnung ist nur 0,3 mm größer als der Stecker und reicht durch die Außenwand, damit der Stecker samt eingesteckter Leitungen nach vorne abgezogen werden kann. Zum Lösen innen an der Öffnung (über die ganze Breite 1,6 mm Luft) mit einem kleinen Schraubendreher anheben.
- Sicherungen F1–F12 liegen in einer gemeinsamen Öffnung; die Zange greift sie an den breiten Seiten. Die Öffnung endet auf derselben Linie wie die Klemmen, der Streifen zur Frontkappe ist überall gleich breit.
- Ausgänge: „+“ ist der gemeinsame Pluspol (12–24 V) je Dreiergruppe.
- Montage: Basis ins Unterteil legen, Klemmenblenden einrasten, Front auf X1 stecken, Tasten in die Kappe legen, Kappe aufrasten. Riegel vorher von unten einschieben.

## Druck

Ohne Stützmaterial; nur kurze Brücken (Hutschienennut, Riegelführung).

- **Material:** PETG oder ASA, bei 230-V-Geräten besser PC-FR (UL 94 V-0). Kein PLA.
- **Lage:** Kappe und Blenden mit der Sichtseite auf dem Bett (die STL liegen schon richtig), Unterteil mit dem Rücken, Riegel flach, Tasten stehend.
- **Schrift:** 0,6 mm tief eingelegt (3 Schichten à 0,2 mm). Für den Mehrfarbdruck Grundteil und Schriftteile als **ein** Objekt mit mehreren Teilen laden (Positionen passen zueinander), Teilen die Farben zuweisen. Ohne Mehrfarbdrucker die Schriftteile weglassen und die Vertiefungen mit weißem Lackstift füllen.
- Schicht 0,2 mm, 3 Wände, 20 % Füllung; Riegel und Rastarme mit 100 % Füllung.

| Datei | Teil | Größe in mm |
|---|---|---|
| `stl/DIM-12_blende_oben.stl` | Klemmenblende oben schwarz (Sichtseite aufs Bett) | 105 × 27 × 20,2 |
| `stl/DIM-12_blende_oben_weiss.stl` | Schrift weiß oben | 90 × 10 × 0,6 |
| `stl/DIM-12_blende_unten.stl` | Klemmenblende unten schwarz (Sichtseite aufs Bett) | 105 × 22 × 20,2 |
| `stl/DIM-12_blende_unten_rot.stl` | „KNX“ rot | 6 × 2 × 0,6 |
| `stl/DIM-12_blende_unten_weiss.stl` | Schrift weiß unten | 82 × 2 × 0,6 |
| `stl/DIM-12_kappe.stl` | Frontkappe schwarz (Front aufs Bett) | 105 × 41 × 27,8 |
| `stl/DIM-12_kappe_rot.stl` | Akzente rot der Frontkappe (Kürzel, RESET) | 54 × 24 × 0,6 |
| `stl/DIM-12_kappe_weiss.stl` | Schrift weiß der Frontkappe | 96 × 36 × 0,6 |
| `stl/DIM-12_riegel.stl` | Riegel für die Hutschiene | 20 × 37 × 6,7 |
| `stl/DIM-12_taste_prog_rot.stl` | PROG-Taste rot (stehend) | 6 × 6 × 9,9 |
| `stl/DIM-12_tasten.stl` | 12 Kanaltasten und HAND, einzeln (stehend) | 84 × 18 × 9,9 |
| `stl/DIM-12_unterteil.stl` | Unterteil (Rücken aufs Bett) | 105 × 90 × 42,0 |

**Vor dem ersten Druck prüfen:** Die Länge der Tasten geht davon aus, dass die Oberkante der Taster 2,0 mm über der Frontplatine liegt; bei anderen Tastern ändert sich der Druckpunkt. Rastarme und Riegel sind noch nicht erprobt – nach dem ersten Muster ggf. Maße in `common/werkzeuge/gehaeuse.py` anpassen.

## Dateien und Erzeugung

| Datei | Inhalt |
|---|---|
| `gehaeuse.json` | Gerätedaten: Breite, Klemmengruppen und Beschriftung, Titelzeile |
| `DIM-12_Gehaeuse.scad` | zusammengebaute Ansicht |
| `DIM-12_Gehaeuse_Explosion.scad` | Explosionsdarstellung |
| `DIM-12_Gehaeuse_Druck.scad` | alle Druckteile, Auswahl mit `-D 'teil="kappe"'` |
| `stl/` | fertige Druckdateien |
| `bilder/` | Ansichten |
| `aufputz/` | frühere Aufputz-Variante (CadQuery) mit STL; passt zum bisherigen Gehäuse, Anpassung an das neue Gehäuse offen |

```
python3 common/werkzeuge/gehaeuse.py gehaeuse/gehaeuse.json --rot --bilder
openscad -D 'teil="kappe"' -o gehaeuse/stl/DIM-12_kappe.stl gehaeuse/DIM-12_Gehaeuse_Druck.scad
```

Benötigt KiCad 7 (pcbnew für Python) und OpenSCAD 2021 oder neuer, für die Bilder zusätzlich `xvfb-run` und Pillow. Lagen von Klemmen, Sicherungen, Leuchten und Tastern kommen direkt aus den Platinen; nach einer Änderung der Platine das Gehäuse neu erzeugen.
