# Gehäuse

Erzeugt mit CadQuery (`case.py`). Die Druckdateien liegen in `druckdateien/`.

Aufbau nach der gemeinsamen Gehäusevorgabe der Designrichtlinie (Abschnitt 3.1): Basis 22 mm, Schulter 44 mm, Stapelabstand 24 mm, Frontfläche 60,8 mm (seit 14.12.2026; vorher 22 / 58,8), Klemmenblenden, runde Tastenkappen. Nach dem ersten Prototyp sind Anpassungen am Gehäuse möglich.

![Hutschiene](bilder/c1_hutschiene.png)
![Klemmen oben](bilder/c7_hutschiene_oben.png)

| Datei | Material | Hinweis |
| --- | --- | --- |
| `Hutschiene_Unterteil.stl` | PETG/ASA schwarz | Klemmenschächte oben/unten (Abgänge oben; KNX, Sicherungen und Einspeisung unten), Auflage für die Klemmenblenden, Magnetblöcke |
| `Klemmenblende_oben_*`, `Klemmenblende_unten_*` (STL + `…_Mehrfarbig.3mf`) | schwarz / weiß | flach drucken, Schrift oben. Decken die Basis ab – sichtbar sind nur WAGO-Klemmen, KNX-Stecker (mit Griffmulde) und Sicherungen; Beschriftung an den Klemmen. Werden innen vom Kragen der Frontkappe gehalten |
| `Hutschiene_Frontkappe.stl` | PETG/ASA schwarz | Front nach unten drucken |
| `Hutschiene_Rastschieber.stl` | PETG/ASA | Hutschienenverriegelung |
| `Frontblende_Mehrfarbig.3mf` | schwarz / weiß / klar / dunkelgrau | Bambu H2C: als ein Objekt mit 4 Teilen laden, Sichtseite auf dem Druckbett |
| `Frontblende_*.stl` | – | Einzelteile derselben Blende |
| `Abstandshuelse_24mm.stl` | PETG | 2 Stück drucken (M2.5 × 30 + Mutter) |
| `Tasterstoessel.stl` | PETG | 14 Stück drucken: 12 Kanäle, HAND, PROG – runde Tastenkappe Ø 4,4 mm mit Kragen |
| `Aufputz_*.stl` | PETG/ASA, Tülle TPU | Aufputz-Variante, Deckel verschraubt |

Zubehör: 6 Neodym-Scheibenmagnete 4 × 3 mm (je 3 in Unterteil und Kappe, Polung beachten), 2 Schrauben M2.5 × 30 mit Mutter.

Die klaren Lichtpunkte der Frontblende sind gleich als Lichtleiter bis kurz über die RGB-LEDs verlängert.
