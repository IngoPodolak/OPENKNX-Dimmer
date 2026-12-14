# Human Centric Lighting (HCL)

Ab Applikation **0.2** hat der Dimmer HCL. Die Kurven rechnet der universelle Lichtmanager von OpenKNX, **OFM-LightManager** (Zweig `v1dev`, Stand 0.5.3). Hue-Gateway, DALI-Gateway und NeoPixel nutzen dasselbe Modul. Es hängt also nicht am LED-Dimmer: Die Werte gehen auf Wunsch auf den Bus, und jedes KNX-Gerät kann ihnen folgen, das Farbtemperatur (DPT 7.600) und Helligkeit (DPT 5.001) annimmt, zum Beispiel ein DALI-Gateway mit DT8-Leuchten oder ein Dimmer eines anderen Herstellers.

Im Dimmer gibt es **3 Lichtmanager**, also 3 unabhängige HCL-Kurven.

## Aufbau in der ETS

| Bereich | Inhalt |
| --- | --- |
| **Lichtmanager → Kanalauswahl** | Lichtmanager 1–3 einzeln aktivieren |
| **Lichtmanager n** | die Kurve: Profile, Stützpunkte, Astro, Außenfühler, externe Eingänge, Sperren, Ausgabe auf den Bus |
| **HCL-Zuordnung** | je TW-Kanal 1–8 und RGBTW-Kanal 1–3: welcher Lichtmanager, Wirkung, Verhalten bei manueller Bedienung |

### Kurve als Tabelle (wie MDT oder Gira)

Je Lichtmanager gibt es 4 Profile mit je bis zu 10 Stützpunkten: Uhrzeit, Helligkeit (0,01-%-Schritte) und Farbtemperatur (1000–20000 K). Zwischen den Punkten wird linear gerechnet oder angepasst an die Wahrnehmung (Farbtemperatur gleichmäßig in Mired, Helligkeit logarithmisch). Ein Profil gilt für ausgewählte Wochentage, Urlaub, Feiertag, Sommer oder Winter. Ein Stützpunkt kann statt an einer festen Uhrzeit auch am Sonnenaufgang, Sonnenuntergang, an der Dämmerung oder am Sonnenhöchststand hängen (mit Versatz und „nicht vor / nicht nach“). Die Kurve wandert so übers Jahr mit.

Voraussetzung: Das Gerät bekommt Uhrzeit und Datum über den Bus (Allgemein → Zeit), für Astro-Punkte auch den Standort.

### Außenfühler

- **Helligkeit nach Tageslicht:** Ein Lux-Wert (DPT 9.004) dimmt die Kurve abhängig vom Tageslicht. Alternativ regelt er auf eine konstante Helligkeit (Konstantlicht, P-Regler mit Totband).
- **Externe Eingänge:** Farbtemperatur in K (7.600) oder als Prozentwert, Helligkeit in % (5.001) oder in Lux. Sie können die Kurve **ersetzen** („Override“) oder nur **einspringen**, wenn die Kurve keinen Wert hat („Fallback“). Je Stützpunkt lässt sich festlegen, ob und wie stark der externe Wert eingemischt wird. So kann zum Beispiel ein Farbtemperatur-Sensor im Freien die Kurve führen.

## Master / Slave über Gruppenadressen

**Master** (ein Gerät rechnet die Kurve):
1. Lichtmanager aktivieren, Kurve einstellen.
2. Ausgabe auf **„Intern & Extern“** stellen: Die Werte gehen an die eigenen Kanäle und auf den Bus.
3. Die Objekte **Status Soll-Farbtemperatur** (7.600) und **Status Soll-Helligkeit** (5.001) mit je einer Gruppenadresse verbinden. Alternativ das kombinierte Objekt (DPT 249.600, Helligkeit + Farbtemperatur + Übergangszeit).

**Slaves:**
- **Dieser Dimmer als Slave:** Lichtmanager aktivieren. Die Eingänge **Externe Farbtemperatur (K)** und **Externe Helligkeit (%)** auf **„Override“** stellen und mit den Gruppenadressen des Masters verbinden. Mit einer Wartezeit („Fallback-Timeout“) fällt der Slave auf seine eigene Tabelle zurück, wenn vom Master nichts mehr kommt. Kurve als Rückfallebene also gleich mit eintragen.
- **Andere Geräte** (DALI-Gateway, fremde Dimmer): deren Farbtemperatur- und Helligkeitsobjekte einfach an dieselben Gruppenadressen hängen.

Für 3 Kurven das Ganze dreimal, mit je eigenen Gruppenadressen.

## HCL-Zuordnung der Kanäle

| Einstellung | Wirkung |
| --- | --- |
| Lichtmanager | 0 = kein HCL, 1–3 = folgt diesem Lichtmanager |
| Wirkung | **nur Farbtemperatur** oder **Farbtemperatur + Helligkeit**. Die Helligkeit wird nur gesetzt, solange der Kanal an ist; HCL schaltet keinen Kanal ein |
| Bei manueller Bedienung | **HCL läuft weiter**, **pausiert bis Ausschalten** (Standard) oder **pausiert bis KO „HCL aktiv“ = 1** |

Als manuelle Bedienung zählen ein Telegramm auf Farbtemperatur (absolut/relativ) oder Szene, bei RGBTW auch auf RGB/HSV, bei „Farbtemperatur + Helligkeit“ zusätzlich auf Helligkeit (absolut/relativ). Schalten zählt nicht. Beim Einschalten übernimmt der Kanal sofort die aktuelle Farbtemperatur der Kurve, ohne sichtbaren Übergang.

Je Zeile gibt es ein Objekt **„HCL aktiv“** (DPT 1.003, lesen/schreiben/senden): 0 = pausieren, 1 = HCL wieder an. Es sendet bei jedem Wechsel, auch wenn eine manuelle Bedienung HCL pausiert.

Ist ein Lichtmanager gesperrt (Sperr-Objekte des Lichtmanagers), bleiben die zugeordneten Kanäle auf ihrem letzten Wert stehen.

## Firmware

| Teil | Stand |
| --- | --- |
| OFM-LightManager 0.5.3 | unverändert eingebunden (`setup.sh` holt ihn auf Stand `d8fb37e`, derselbe wie in OAM-NeoPixel). Dafür ist OGM-Common von 1.8.1 auf 1.9.1 angehoben (Kanalauswahl) |
| `DimmerHclModule` (`firmware/app/`) | liest je Sekunde die Werte der Lichtmanager (über die Schnittstelle des Moduls: aktueller Wert nach Rampe, Tageslicht-Ausgleich und externen Eingängen) und setzt sie an den TW-/RGBTW-Kanälen des LED-Moduls. Pause und Rückkehr wie oben. Konsole: `hcl` zeigt Zuordnung und aktuelle Werte |
| Rampen | Die Kurve ändert sich in kleinen Schritten; jeder Schritt wird mit der Dimmzeit des Kanals gefahren. Wer sichtbare Sprünge vermeiden will, stellt im Lichtmanager eine Slew-Rate ein |

Am Rechner gebaut und gegen die ETS-Applikation geprüft (alle Prüfungen des OpenKNXproducer ohne Fehler); **an der Hardware noch nicht getestet**.

Nicht abgedeckt: HCL für Einzelkanäle (nur Helligkeit) und Dim2Warm. Beides wäre eine Erweiterung der Zuordnung bzw. des LED-Moduls.
