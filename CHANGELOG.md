# Änderungen

## 2026-12-24 (Korrektur 1 nach unabhängiger Prüfung, Zweig test/korrektur-1)
- **R25 (DRV_EN nach GND) 680 Ω statt 470 Ω** (C25130): Die Treiber-Freigabe liegt jetzt auch im ungünstigen Fall über 2,3 V (vorher ca. 2,4 V, nach einer Überstrommeldung ca. 2,2 V), im Reset sicher unter 0,95 V. PA8 wird mit ca. 3,3–3,8 mA statt 4,5–5,3 mA belastet.
- **Strommessung: echter Vierleiter-Abgriff** an allen 12 Shunts. Beide Messleitungen beginnen mit eigener Durchkontaktierung im Lötfeld nahe den Messpunkten des Shunts, ohne Laststrom (`gen/abgriff_kelvin.py`). Der SF-Abgriff hing vorher an einer Last-Via: Messwert ca. 10 % zu hoch, Abschaltung schon bei ca. 11 A. Gerechnet aus dem Kupfer jetzt höchstens 1,8 % Fehler. Lastbahnen und die 6 Last-Vias je Shunt unverändert; bei CH2–4, 6, 7 hängt RB (Sicherungserkennung) jetzt am Abgriff statt an der Last-Via. Firmware unverändert.
- **Gehäuse:** erster Halter der Frontkappe von x = 22 auf 12 mm (`gehaeuse.json`), 1,1 mm Luft zur NanoBCU statt Berührung. `druck/DIM-12_kappe.3mf` neu.
- **KNX-Klemme beschriftet:** „−“ links, „+“ rechts (J2 Pin 1 = KNX+ liegt rechts), Titel „KNX“ auf dem Kappenrand. Dafür kann `common/werkzeuge/gehaeuse.py` jetzt Pole der KNX-Klemme beschriften, wenn `gehaeuse.json` unter `namen` Namen für KNX+/KNX− einträgt; ohne diesen Eintrag ist die Ausgabe unverändert (Schaltaktor und Heizungsaktor bleiben gleich). Neu: `druck/DIM-12_blende_unten.3mf`, `druck/DIM-12_kappe.3mf`, Bilder. **Der Ordner `common` muss noch in die Repos Schaltaktor und Heizungsaktor übernommen werden.**
- **Doku:** kleinster Kupferabstand 24 V ↔ KNX 7,05 mm (nicht 8 mm; 8 mm gilt am Isolator); vorläufige Grenze bis zur Wärmemessung 20 A gesamt / 5 A je Kanal, Gehäuse ASA oder PC-FR; Frontplatine mit „Panel by JLCPCB“ bestellen.
- Neue Stückliste, Gerber und Schaltplan-PDF (zeigt jetzt auch den Basis-Controller STM32G0B1RBT6). Bestückungsliste unverändert.

## 2026-12-24 (Prüfung: Korrekturen, Test-Zweig `pruefung-korrekturen`)
- **Firmware: falsche Grundplatine sperrt alles.** Bisher prüfte die Front die Kennung an X1.14 gar nicht und ließ den Reset der Basis sofort los. Jetzt bleibt LATCH low (Basis im Reset, alle Kanäle aus, kein SPI), bis 3 gleiche Messrunden (je 16 Messungen, Median) eine Dimmer-Basis zeigen (`common/firmware/BasisKennung.h`). Bei falscher Kennung blinkt NETZ schnell rot und das Protokoll meldet den Fehler. Neuer Abschnitt 0 in `test/test_dimmer.cpp`. ETS-Objekte, Parameter und Speicher unverändert. Die UF2-Datei ist noch nicht neu übersetzt.
- **Fertigung** (`docs/fertigung.md`): 6 Lagen nur mit ENIG (kein HASL), 1,6 mm, Kupfer außen und innen 2 oz, kleinste Via-Bohrung 0,2 mm; Netzteil beim ersten Einschalten nie über 25 V; neuer Abschnitt Wärmetest (Kanal 4 zuerst).
- **Schaltplan-PDF:** Deckblatt nennt jetzt die verbauten Teile (STM32G0B1RBT6, INA381, UCC27523, ISO6762F, Universal-Front …) statt der alten (ADS7828, TCA9555, UCC27524, ISO7731F, STM32G0B1RET6); nur noch Seiten der Grundplatine. ERC-Bericht neu.
- **Anleitung NanoBCU:** gerade Stiftleiste, etwa 6 mm Abstand, Stifte bündig kürzen (vorher stand „gewinkelt“).
- `common/` aktualisiert (Stapelabstand je Gerät, Isolierhaube im Gehäusewerkzeug, gemeinsame Kennungsprüfung); das Gehäuse des Dimmers ändert sich dadurch nicht.

## 2026-12-23 (Universal-Front v1.1: USB-C bündig)
- **USB-C-Buchse 10,5 mm hoch** (G-Switch GT-USB-7051A, C2843970) statt 8,8 mm: Die alte lag 2,8 mm tief, Kabel mit dickem Steckergehäuse kamen nicht ganz hinein. Jetzt endet die Buchse am Boden einer 1,2 mm tiefen Mulde in der Frontkappe (13,0 × 7,2 mm, größer als jedes genormte Steckergehäuse). Die Frontplatine gilt weiter für alle drei Geräte; die 8,8-mm-Buchse passt nicht mehr darauf.
- **Neue Bestelldateien** für die Frontplatine (Gerber und Stückliste). Schaltung und Firmware unverändert.
- **Gehäuse:** Frontkappe neu (`druck/DIM-12_kappe.3mf`), weiter ohne Stützen druckbar.

## 2026-12-23 (Gehäuse)
- **Gehäuse, Unterteil:** Die Auflageleiste ist dort ausgespart, wo Lötstellen oder Bauteile unter der Platine liegen; vorher hätte die Platine auf Lötstellen aufgelegen. Nur `druck/DIM-12_unterteil.3mf` neu.
- Platine, Bestelldateien und Firmware unverändert.

## 2026-12-23 (Basis-Controller lieferbar)
- **Basis-Controller jetzt STM32G0B1RBT6 (C5143679)** statt STM32G0B1RCT6: davon hat JLCPCB nur noch 1 Stück. Anschlüsse und Programm sind gleich, Platine und Gerber unverändert. **Stückliste (BOM) neu herunterladen.** Im Schaltplan-PDF steht noch der alte Typ.
- Neues Prüfwerkzeug `common/werkzeuge/kollision.py`.

## 2026-12-22 (Firmware 0.6.4, Probelauf der fertigen Firmware)
- **KNX-Stack: Endlosschleife behoben.** Sendete ein Objekt ohne Gruppenadresse, dessen Nummer kleiner ist als die des ersten verknüpften Objekts, blieb das Gerät hängen und startete alle 16 s neu. Der Fehler steckt in den veröffentlichten Ständen von OpenKNX/knx und ist dort erst in einem Entwicklungszweig behoben (`knx.patch`). Solche Objekte senden außerdem nicht mehr an 0/0/0.
- **Fehlalarm „Überstrom“ beim Einschalten:** Beim Einschalten ohne Rampe (z. B. Handbetrieb) startete die Prüfung auf fehlende Last oft sofort statt nach 1,5 s. Der Kanal lief 80 ms mit 1 % und meldete kurz Überstrom; behoben, neuer Test.
- Auch die Firmware für die Applikation von AB-SmartHouse ist mit der Korrektur im KNX-Stack neu gebaut.
- Geprüft mit der fertigen uf2 in einem RP2040-Emulator an einer Grundplatine nach der Netzliste der Platine: Start, KNX-Anmeldung, PROG-Taste, Programmierung über den Bus, Schalten und Dimmen, Rahmen zur Grundplatine, Fronttasten. Nicht am Gerät erprobt.
- ETS-Applikation und Platinen unverändert.

## 2026-12-22 (Prüfung vor der Bestellung)
- **Falsches Bauteil berichtigt:** C2 (100 nF) liegt an der 24-V-Versorgung, bestellt worden wäre ein 16-V-Typ. Alle 100 nF der Basis sind jetzt 50-V-Typen (C307331). Leiterbild unverändert.
- **Front, USB-C-Buchse:** Das Langloch 0,72 × 0,52 mm für den Führungszapfen lag unter der Fertigungsgrenze von JLCPCB (nicht metallisierte Langlöcher ab 1,0 mm). Jetzt zwei runde Löcher 0,6 und 0,75 mm; Leiterbahnen unverändert.
- Angabe zur kleinsten Breite der Strombahnen auf In3 berichtigt.

## 2026-12-22 (Firmware 0.6.3, Probelauf auf dem Rechner)
Der Code des OpenKNX-LED-Moduls, des Basis-Treibers, der eigenen Module und der Basis-Firmware lief erstmals vollständig in einer Nachbildung (`firmware/test/test_dimmer.cpp`, `test_basis.cpp`). Dabei gefunden und behoben; ETS-Applikation unverändert 0.6, nicht am Gerät erprobt:
- **RGBW: Weiß wurde nie angesteuert.** Jetzt übernimmt der Weiß-Ausgang den gemeinsamen Weißanteil von Rot, Grün und Blau. Grün der Leuchten 2–4 lag auf dem falschen Ausgang, Szenen kamen aus dem Speicher der RGB-Leuchte.
- **RGBTW: Warm- und Kaltweiß bekamen die Werte von Rot und Grün.** Jetzt mischt eine Farbtemperatur (auch von HCL) nur Warm- und Kaltweiß, 2700–6500 K; bei Farben übernimmt Kaltweiß den Weißanteil.
- **Kurzschlusserkennung:** Die Prüfung setzte ihr eigenes Ergebnis zurück und schaltete einen kurzgeschlossenen Kanal alle 1,7 s statt alle 10 s wieder ein; die Anzeige „Überstrom“ erschien nur kurz.
- **Geräte- und Leuchtmittelschutz:** Die Abschaltung startete sich in jedem Durchlauf neu, die Leuchte ging nur zufällig verzögert aus. Die eingestellte Überlast in % wirkt jetzt auch bei kleinen Strömen.
- **Tunable White, „Boost“** schaltete beide Ausgänge aus statt auf voll.
- **Leistung je Leuchte** war um den Faktor 1000 zu klein; Strom und Leistung zählen bei RGBW und RGBTW jetzt alle Ausgänge.
- **„Sperren Status“** wurde bei keiner Leuchtenart gesendet.
- **Startverhalten „letzter Wert“:** Ein zweites AUS löschte den Wert, danach blieb die Leuchte beim Einschalten dunkel.
- **Farbe Tag/Nacht „Custom“ und „Farbtemperatur“** waren ohne Wirkung. RGB-Status bei den fest hinterlegten Farben berichtigt.
- Zentralobjekt „Schalten sofort“ wirkt bei Tunable White ohne Übergang. HCL bei RGBTW: gilt auch bei „Schalten sofort“ und nach Tag/Nacht.
- Firmware für die Applikation von AB-SmartHouse (Weg B) mit denselben Korrekturen neu gebaut, dort jetzt auch mit der Begrenzung auf 40 A.

## 2026-12-22 (Firmware 0.6.2, zweite Prüfung)
- **Seite „Netzteilschutz“ der ETS wirkt jetzt.** Parameter und Objekte stammen aus dem OpenKNX-Modul, dort gibt es noch keinen Code dazu. Über der Dauerleistung kommt der Alarm „Dauerlast“, nach der Überlastdauer oder sofort (1 s) über „Max. Überlast“ der Alarm „Maximallast“. Mit „Schutzabschaltung“ werden alle Kanäle gemeinsam bis zur Dauerleistung heruntergedimmt, nicht ausgeschaltet.
- ETS-Applikation unverändert 0.6. Beschriftung der Front: „gesamt 40 A“.

## 2026-12-22 (Firmware 0.6.1, Bestückung, Gehäuse)
- **Summenstrom auf 40 A begrenzt:** Übersteigt der gemessene Strom aller Kanäle 40 A, dimmt die Front alle gemeinsam herunter. Die Begrenzung war dokumentiert, aber nicht umgesetzt; die Einspeiseklemmen tragen nicht mehr. ETS-Applikation unverändert 0.6. Nicht am Gerät erprobt.
- **Bestückungsliste:** Isolator U20 und Strommessverstärker UA1–UA12 standen um 90° verdreht darin; berichtigt.
- Lieferbare Typen: STM32G0B1RCT6 (C3034735), SMBJ30A (C113998). Sicherungsclips Keystone 3557 selbst kaufen und einlöten.
- Leiterbild der Grundplatine unverändert.
- **Gehäuse (gemeinsamer Generator):**
  - Die Rastarme der Frontkappe hingen lose im Modell und wären beim Druck abgefallen; jetzt fest mit der Kappe verbunden und so versetzt, dass sie neben der Buchse X1 Federweg haben.
  - Die Frontplatine wird in der Kappe gehalten (vorher nur von X1; am rechten Rand hätte sie bei Tastendruck nachgegeben).
  - Rundum 0,35 mm Luft für die Basisplatine (vorher 0). Tasten 0,5 mm länger, passend zu den 1,5 mm hohen Tastern.
  - Lichtpunkte als geschlossene weiße Fenster mit Lichtschacht statt offener Löcher, neues Fenster für die PROG-LED, größere USB-C-Öffnung.
  - Tasten mit der Sichtseite aufs Bett, Auflageleisten angeschrägt, Lüftungsschlitze unten und oben, Schrift durchgehend fett.
- **Gemeinsame Controllerfront:** Lichtpunkte WS2812B-2020-V6 (C52917434) statt des nicht mehr lagernden Typs. Leiterbild unverändert, Front in allen drei Repositories identisch.
- **Neues Werkzeug `common/werkzeuge/cpl_pruefen.py`:** gleicht Drehung und Lage aller Teile mit der Bauteil-Bibliothek von JLCPCB ab und meldet Teile, die nicht auf ihr Lötbild passen.

## 2026-12-15 (Applikation 0.6: Leistung, 12–24 V)
- **Hardware-Variante fest** auf „Const. Voltage, REG, 12-fach mit Strommessung“ (in der ETS nur lesbar). Bisher stand sie ab Werk auf „UP, 6-fach“; dann blendete die ETS die Messungen aus und zeigte nur 6 Kanäle.
- **Leistung je Kanal in W** (OFM-LedModule, Seite „Messungen & Schutzfunktionen“): Strom × gemessene Versorgungsspannung, dazu Gesamtleistung, Gesamtstrom und Netzteilspannung. Die Spannung misst die Basis, eine Einstellung 12/24 V ist nicht nötig.
- Mess- und Schutzobjekte benannt wie die übrigen Objekte: „Einzelkanal 1: Flur Leistung“, „TW 2: Esstisch Strom“.
- **12–24 V:** NETZ-Leuchte grün ab 9 V Versorgung (bisher 18 V), Texte „Basis bereit (Versorgung vorhanden)“, Hinweis zur Treiberspannung bei 12 V; README und Doku auf 12–24 V, Prüfpunkte für 12 V in `docs/hardware.md`.
- Release `firmware/release/DIM-12-LED-Dimmer-0.6.0.zip` und `.uf2` (ersetzt 0.5). Nicht am Gerät erprobt.

## 2026-12-14 (Gehäuse, KNX-Klemme gedreht)
- Druckdateien als 3MF in `gehaeuse/druck/` (je Teil eine Datei, Schrift und Akzente als Teile im selben Objekt, Farben vorbelegt) statt einzelner STL; neues Werkzeug `common/werkzeuge/druck3mf.py`.
- „KNX“ in der Reihe der Gruppentitel, „HAND“ über der Leuchte in der Flucht von „NETZ“.
- Gehäuse: KNX-Öffnung innen über die ganze Breite offen (statt Schlitz) und auf derselben Linie wie die übrigen Klemmen; „KNX“ steht auf der Höhe der anderen Klemmenbeschriftungen.
- Gehäuse überarbeitet: KNX-Öffnung reicht durch die Außenwand (Leitungen von außen, Stecker samt Leitungen nach vorne abziehbar); Hebelklemmen und Sicherungen enden auf einer Linie, der Streifen zur Frontkappe ist gleich breit; RESET, PROG, USB und BOOT linksbündig in einer Spalte.
- **Gehäuse neu (gemeinsam für alle Geräte):** `common/werkzeuge/gehaeuse.py` erzeugt aus den KiCad-Platinen und `gehaeuse/gehaeuse.json` das Hutschienengehäuse – Unterteil, Klemmenblenden oben/unten, Frontkappe als Wanne, Tasten, Riegel. Schwarz mit weißer Schrift (0,6 mm eingelegt), Kürzel, PROG, RESET und KNX rot. Platine überall abgedeckt, offen nur über den Hebeln der Klemmen und dem KNX-Stecker; Riegel ohne Werkzeug lösbar. Druck ohne Stützen, Druckdateien in `gehaeuse/druck/`, Ansichten in `gehaeuse/bilder/`, Beschreibung in `gehaeuse/README.md`.
- **KNX-Klemme um 90° gedreht:** Pole jetzt nebeneinander wie beim Original-Stecker (rot + rechts, schwarz − links, Leitung von unten). Fertigungsdaten und Platinenbilder neu, DRC ohne neue elektrische Fehler.
- Designrichtlinie, Abschnitt 3.1 (Gehäuse), auf den neuen Stand gebracht.
- Bisheriges Gehäuse (CadQuery) entfernt; die Aufputz-Variante liegt unverändert in `gehaeuse/aufputz/`.

## 2026-12-14 (Repository aufgeräumt, Applikation 0.5)
- **README neu** im gemeinsamen Aufbau der Familie: Beschreibung, Eckdaten, Bilder, Dokumentation, Firmware und ETS-Applikation, Projektstand, Aufbau, Gerätefamilie.
- **Einheitliche Benennung:** ETS-Produkt „LED-Dimmer DIM-12“, Applikation „DIM-12-LED-Dimmer“, Bestellnummer `DIM-12`; Release als `firmware/release/DIM-12-LED-Dimmer-0.5.0.zip` (OpenKNX-Format) und `.uf2`, dazu `DIM-12-LED-Dimmer-AB-Applikation-0.13.2.uf2` und `DIM-12-Basis-Firmware-1.0.bin`. Der knxprod-Bausatz entfällt.
- Applikation **0.5** (ersetzt 0.4 bis 0.1): nur neue Namen, Funktionen wie 0.4.
- **Bilder:** Platinenansichten Basis oben/unten und Controllerfront aus den KiCad-Daten (`common/werkzeuge/platinenbild.py`).
- Designrichtlinie nur noch in `common/designrichtlinie.md`, Lizenzdatei `LICENSE` (statt `LICENSE.md`) wie in den anderen Repositories.

## 2026-12-14 (Applikation 0.4)
- **Objektnamen** nach Art, Nummer, Name und Bedeutung: „TW 1: Esstisch Helligkeit“, „Einzelkanal 5: Flur Schalten“, „RGBW 2: Theke Farbe“, „Ausgang 3: Strom“, „Lichtmanager 1: Wohnen Sperre“; Spalte Funktion entsprechend („TW 1“). `app/led_objekte.py` passt die Vorlagen von OFM-LedModule und OFM-LightManager beim `setup.sh` an (nur eigene Applikation).
- **Objektnummern neu geordnet** mit festen Blöcken und Puffer (Tabelle in `firmware/README.md`): Einzelkanal ab 100, TW ab 900, RGB ab 1300, RGBW ab 1600, RGBTW ab 1800, Zentral ab 2000, Ausgänge ab 2210, Lichtmanager ab 2400, Logik 3000, Funktionsblöcke 3400. „HCL aktiv“ liegt im Block des TW-/RGBTW-Kanals.
- KNX-Bereich im Flash 128 KB (`0xDC000`), ETS-Daten ~70 KB. Gerät nach dem Aufspielen komplett aus der ETS programmieren.
- `release/…eigene-Applikation-0.4.uf2`, knxprod-Bausatz neu. Nicht am Gerät erprobt.

## 2026-12-14 (Applikation 0.3)
- Bereiche ohne passende Hardware entfernt: **Binäreingänge, Schaltaktor-Relais, virtuelle Taster, Sensormodul** (aus der Vorlage OAM-LedDimmer-AB). Logikmodul und Funktionsblöcke bleiben. Die Firmware baut diese Module nicht mehr mit (`lib_ignore`, nur bei der eigenen Applikation; `./setup.sh ab` unverändert).
- „Treiberspannung senden (12 V)“ steht jetzt auf der neuen Seite **Diagnose**.
- Applikation 0.3 (ersetzt 0.2, 0.1); Objektnummern der übrigen Module unverändert. `release/…eigene-Applikation-0.3.uf2` und knxprod-Bausatz neu. Nicht am Gerät erprobt.

## 2026-12-14 (Human Centric Lighting, Applikation 0.2)
- **HCL** mit dem universellen Lichtmanager von OpenKNX (**OFM-LightManager** 0.5.3, Zweig v1dev, Stand `d8fb37e`; im OpenKNX-Umfeld entwickelt, auch von Hue-Gateway, DALI-Gateway und NeoPixel genutzt). 3 Lichtmanager = 3 Kurven: Stützpunkt-Tabellen (4 Profile × 10 Punkte, Wochentag/Urlaub/Feiertag/Sommer/Winter), Astro-Punkte, Tageslicht-Ausgleich und Konstantlicht mit Lux-Fühler, externe Eingänge für Farbtemperatur und Helligkeit. Master/Slave über Gruppenadressen, auch zu DALI-Gateways und Fremdgeräten. Beschreibung: `docs/hcl.md`.
- Neue Seite **HCL-Zuordnung** (`app/DimmerHcl.share.xml`, erzeugt von `app/gen_hcl_zuordnung.py`): je TW-Kanal 1–8 und RGBTW-Kanal 1–3 Lichtmanager, Wirkung (Farbtemperatur oder Farbtemperatur + Helligkeit), Pause bei manueller Bedienung; je Zeile KO „HCL aktiv“. Firmware dazu: `app/DimmerHclModule.*`, Konsolenbefehl `hcl`.
- Applikation **0.2** (ersetzt 0.1), KOs bis 1500. OGM-Common für die eigene Applikation von 1.8.1 auf **1.9.1** angehoben (Kanalauswahl, vom Lichtmanager benötigt).
- `release/`: Firmware `…eigene-Applikation-0.2.uf2` (ersetzt 0.1) und neuer knxprod-Bausatz. An der Hardware noch nicht getestet.
- `setup.sh`: holt OFM-LightManager und OGM-Common 1.9.1, legt Verweise `LEDModule.*.xml` für Linux an (Groß-/Kleinschreibung).

## 2026-12-14 (Stapelabstand 24 mm)
- **Stapelabstand Basis → Controllerfront von 22 auf 24 mm** (gemeinsame Festlegung für alle drei Geräte, Anlass ist der Schaltaktor: KNX-Modul der Universal-Front über einem Relais). Frontfläche 60,8 statt 58,8 mm; Basis und Schulter unverändert.
- Gehäuse: `gehaeuse/case.py` mit Parameter `STACK`; Druckdateien (Unterteil, Frontkappe, Frontblende, Tasterstößel, Aufputz) und Ansichten neu erzeugt. Abstandshülse jetzt `Abstandshuelse_24mm.stl`, Schrauben M2.5 × 30 statt × 25.
- Stiftleiste X1: Stiftenden 19–22 mm über der Platine (vorher 17–20). Die Platinen ändern sich nicht.

## 2026-12-14 (gemeinsame Front: Stand aus allen drei Repositories zusammengeführt)
`common/controllerfront/` ist in Dimmer, Schaltaktor und Heizungsaktor wieder gleich und enthält beides:
- Hinweise zur langen Stiftleiste für X1 und zum Einbau der NanoBCU.
- **Drehwinkel der Bestückungsliste je LCSC-Nummer** statt je Bauform (`kicad/gen/fab.py`, Begründung im Kommentar): RP2040 und Lichtpunkte ohne Korrektur, U6 180°, übrige SOT-23/SOIC 270°, Rückseite gespiegelt. An einer echten Bestellung nicht bestätigt – in der JLCPCB-Vorschau prüfen.
- Abschnitt 6a: Abweichungen des LED-Dimmers (Basis mit eigenem Controller, LATCH = Reset, Isolator F-Typ).
- VBUS-Leiterbahnen der Front verbreitert, wo Platz ist (DRC 0 offen, 0 Abstandsfehler).
- **Basis, X1:** Stückliste und Anleitung nennen jetzt eine Stiftleiste mit langen Stiften (bisher 11,5 mm – zu kurz für 22 mm Abstand).

## 2026-12-14 (gemeinsamer Front-Ordner, aus dem Heizungsaktor-Repository übernommen)
- Bestückungsdatei der Front (`front_CPL_JLCPCB.csv`): Drehwinkel für JLCPCB umgerechnet (Korrektur je Bauform, Unterseite gespiegelt, `gen/fab.py`); bisher standen die KiCad-Winkel unverändert darin. Gerber-Daten unverändert.
- Front-Beschreibung: Stiftleiste mit langen Stiften für X1 (Stapelabstand 22 mm) und Einbaulage der NanoBCU ergänzt (Lötbild unverändert `NanoBCU_Soldered` der OpenKNX-KiCad-Bibliothek).

## 2026-12-14 (gemeinsame Front-Beschreibung)
- `common/controllerfront/README.md` aus dem Schaltaktor-Repository übernommen: Hinweis zum abweichenden Ablauf beim Schaltaktor (X1.10 high-aktiv, keine LATCH-Flanke vor dem Schieben) und berichtigte Lage von X1 an dessen Basis. Für dieses Gerät ändert sich nichts.

## 2026-12-14 (Universal-Front geprüft, Dimmer angepasst)
Die neue Universal-Controllerfront v1.0 (`common/controllerfront/kicad/`) wurde gegen die Dimmer-Basis und die Firmware geprüft.
- **Passt:** X1 trifft alle 14 Stifte der Basis mit dem richtigen Signal (Versatz 27,95 mm, wie bei der alten Front); Platine = Schaltplan (119 Bauteile, 0 Abweichungen); DRC 0 offen, 0 Abstandsfehler; Lichtpunkte, Befestigung und NanoBCU liegen wie bisher; GPIO-Belegung passt zur Firmware.
- **Isolator jetzt F-Typ** (ISO6762FDWR, Ersatz ISO7762FDWR): Ausgänge low ohne Front. Gleiche Anschlüsse, nur andere Bestellnummer.
- **Firmware:** Start der Basis an den Pull-down der Front an LATCH angepasst (MOSI low, dann Reset frei); IRQ-Pin 22 statt 14.
- **Front, Bestückungsliste:** Drehwinkel für JLCPCB ergänzt (`gen/fab.py`): Rückseite gespiegelt, Korrektur für U1, U2, U4, U5, U7, U8 (270°) und U6 (180°). Vorher wären diese ICs verdreht bestückt worden.
- **Basis, Bestückungsliste:** dieselbe Spiegelung für die Rückseite (Dioden DF1–12, QV1, UA1–12 u. a. waren um 180° falsch angegeben).
- **Front:** VBUS-Leiterbahnen verbreitert, wo Platz ist; Beschreibung um die Abweichungen des Dimmers ergänzt (Abschnitt 6a).
- Die Drehwinkel sind aus den Lötbildern der JLC-Bibliothek abgeleitet und an einer echten Bestellung noch nicht bestätigt: in der JLCPCB-Vorschau prüfen.

## 2026-12-13 (Basis mit eigenem Controller)
Grund: LED sollen flackerfrei bis 0,1 % dimmen, und die Kanäle sollen sich nicht gegenseitig stören. Der PWM-Baustein TLC59711 zerlegt jede Periode in 128 Teilimpulse (100 ns Raster) und schaltet alle Kanäle gleichzeitig; über einige Meter Leitung kommt bei kleinen Dimmwerten kaum Strom an (Simulation).
- **Basis:** STM32G0B1RET6 ersetzt TLC59711, ADS7953, 2 × 74HC165, 74LVC1G08, 74LVC1G126 und 74LVC1G123. PWM aus den Zeitgebern (16 bit, 200–1200 Hz aus der ETS, sieben Zeitgeber um je 1/7 Periode versetzt), Messung über den ADC des Controllers, Sicherungen an 12 Eingängen.
- **Sicherungserkennung:** Pull-up 10 kΩ jetzt an +12 V, Teiler 100 kΩ / 47 kΩ zum Controller (die +5-V-Logik der Register gibt es nicht mehr).
- **Programmieren ohne Gerät:** LATCH ist der Reset des Basis-Controllers, MOSI wählt beim Start den Startlader. Die Front trägt die Basis-Firmware in sich und spielt sie selbst auf. Prüfpunkte für ein ST-Link als Reserve.
- **Kanäle 9–11:** Widerstand der PWM-Leitung nach GND statt nach +3,3 V (siehe `docs/hardware.md`).
- **Platine neu verlegt:** 0 offene Verbindungen, 0 Abstandsfehler, alle 285 Bauteile der Platine stimmen Pad für Pad mit der Netzliste überein. Fertigungsdaten, Schaltplan-PDF und ERC-Bericht neu.
- **Firmware:** `firmware/base/` (Basis), Hardwarevariante `HWDimmerBaseMCU` (Front), Applikation heißt jetzt **LedDimmerCV12**. Die Front unterscheidet „Überstrom“ von „keine Last“.
- Abweichung von der Richtlinie („Basis ohne Mikrocontroller“) ist in `README.md` und in der Richtlinie vermerkt; X1, Controllerfront und Isolator sind unverändert.
- Offen: Test an Hardware (nichts ist bisher gemessen), knxprod auf einem PC mit ETS erzeugen, Gehäusefenster der linken Abgangsklemme neu drucken.

## 2026-12-13 (eigene ETS-Applikation)
- Applikation **LedDimmerTLC** (`firmware/app/`): Applikation des OpenKNX-LED-Dimmers plus Bereich „Basis“ mit Sicherungsalarm und „kein Strom/Überstrom“ je Kanal und als Sammelalarm, Strom je Kanal, Energiezähler (Wh/kWh), Betriebsstunden je Kanal, Treiberspannung, Rücksetzen der Überstromabschaltung. Mit dem OpenKNXproducer 4.3.12 geprüft, `knxprod.h` erzeugt, Firmware damit gebaut.
- Die `knxprod` selbst lässt sich nur auf einem PC mit ETS schreiben: Bausatz unter `firmware/release/knxprod-bausatz.zip`.

## 2026-12-13 (Firmware, erste Fassung)
- Hardwarevariante `HWDimmerTLC59711` für OFM-LedModule (TLC59711, ADS7953, Sicherungserkennung, Wächter, Front mit Lichtpunkten und Tasten) als Patches gegen OAM-LedDimmer-AB 0.13.2; übersetzt, Schnittstelle am Rechner getestet, an Hardware ungetestet.
- Verwendet die ETS-Applikation von OAM-LedDimmer-AB 0.13 unverändert. Eigene Applikation mit Zusatzobjekten und Dim2Warm/HCL/Sequenzen steht noch aus.

## 2026-12-13 (Schaltplanprüfung gegen Datenblätter)
Alle Pinbelegungen gegen die Herstellersymbole geprüft (ADS7953, TLC59711, ISO6762, INA381, UCC27523, 74LVC1G123, TPS560430, L78L12, REF3025, MOSFETs, Dioden, Taster, X1 Basis ↔ Front). Korrekturen:
- **Freilaufdioden DF1–DF12 waren verpolt** (Kathode an CH): jetzt Kathode an +24 V. Auf der Platine um 180° gedreht, Kupfer unverändert.
- **PROG-LED (Front) war verpolt**: gedreht.
- **Einschaltblitz verhindert**: Pull-down R25 (470 Ω) an DRV_EN, RE 2,2 kΩ. Ohne +3,3 V war der Wächterausgang hochohmig, die Treiber wären über ihren internen Pull-up freigegeben gewesen, solange +12 V schon anliegt. Schützt zugleich den ALERT-Ausgang des INA381 (höchstens 5,5 V).
- PWM-Leitungen schneller: Pull-up 1 kΩ, Senkenstrom des TLC59711 5 mA (R23 10 kΩ). Wichtig, weil der TLC59711 seine PWM in 128 Teilimpulse je Periode aufteilt (kürzester Impuls 100 ns).
- C24 1 µF (VREG des TLC59711), C30 10 µF (Referenz des ADS7953).

## 2026-12-13 (Basis fertig verlegt)
- **Basisplatine vollständig verlegt**: 0 offene Verbindungen, 0 Abstandsfehler (KiCad-DRC, 0,15 mm). Fertigungsdaten unter `fertigung/leistung/`.
- Bahnen Shunt → Sicherung nur noch auf In3 (3,6 mm, 2 oz) und als gefüllte Flächen, damit In2 im Logikbereich frei bleibt und Signal-Vias freigestellt werden; kleinste Restbreite 2,6 mm.
- Restverbindungen mit eigenem Verleger (`gen/maze.py`, Wellenausbreitung mit Verdrängen) und wenigen Handkorrekturen am Messwandler (`gen/hand.py`); Hilfen `lanes2zones.py`, `lanecheck.py`, `viaspot.py`, `regrip.py`.
- Schaltplan-PDF und ERC-Bericht neu erzeugt.
- Offen: Gehäusefenster der linken Abgangsklemme (3,6 mm) neu drucken, Firmware-Hardwareschicht.

## 2026-12-12 (Schaltungsprüfung Basis)
- **Sicherungserkennung** unabhängig vom Kanalzustand und von der Helligkeit: Pull-up 10 kΩ (+5 V) am Knoten Shunt/Sicherung statt Teiler nach Masse.
- **Leistungsmessung**: Tiefpass 10 kΩ / 1 µF je Kanal vor dem ADS7953 (Mittelwert über die PWM).
- **Überstromabschaltung** verriegelt ab dem Einschalten (Pull-up an OC_RESET). OC_RESET kommt jetzt vom GPIO0 des ADS7953, der **74HC595 entfällt**, der TLC59711 hängt direkt an MOSI.
- EN-Widerstand der Gate-Treiber 4,7 kΩ statt 10 kΩ.
- Freilaufdioden LMBR360FT1G (SOD-123FL) statt SS54.
- Layout Basis: Kleinteile je Kanal im Band neben den Shunt-Vias, Stützkondensatoren zwischen den Sicherungsbahnen, Pufferkondensatoren gedreht, Kupfer um die Befestigungsbohrungen freigestellt.
- **Kanalzelle fest verdrahtet** (Generator): Gate-Widerstände auf der Oberseite direkt am Gate, Gate-Ableitwiderstand jetzt Gate–Source, INA381-Anschlüsse laufen unter dem Gehäuse heraus, Sammelleitungen (+12 V, DRV_EN, OC_RESET, OC_REF, +3,3 V, +5 V) auf In2 mit Abgriffen je Kanal, Steigleitungen für PWM und Strommesssignal auf der Oberseite.
- Pull-ups der PWM-Leitungen sitzen beim TLC59711 (Unterseite), Mittelwertfilter beim Messwandler; Messwandler um 180° gedreht.
- Linke Abgangsklemme 3,6 mm nach rechts gerückt (liegt jetzt über ihren Kanälen), Gehäuse-Skript angepasst. Mindestabstand Basis 0,15 mm.
- Handbedienung ohne Bus geprüft und verworfen: beim 230-V-Schaltaktor bräuchte die Versorgung der Front aus der Basis ein verstärkt isoliertes Netzteil. Es bleibt bei „Front nur busversorgt“ (Richtlinie).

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
