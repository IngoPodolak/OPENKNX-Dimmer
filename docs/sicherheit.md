# Sicherheit

Das Gerät arbeitet ausschließlich mit Schutzkleinspannung (12 oder 24 V DC SELV, höchstens 25 V) und KNX (SELV). Es enthält keine 230-V-Teile. Das Netzteil muss SELV-zertifiziert sein (z. B. Mean Well HLG-…-12 oder HLG-…-24).

## Absicherung

| Stelle | Schutz |
|---|---|
| Einspeisung | Absicherung vor dem Gerät (Netzteil mit Strombegrenzung bzw. LS), Leitungsquerschnitt passend. **Wichtig:** Die Kanalsicherungen sitzen im Minuszweig. Ein Schluss der gemeinsamen Plus-Leitung eines Abgangs gegen Minus fließt an ihnen vorbei und wird nur durch diese Absicherung vor dem Gerät begrenzt – sie muss zum kleinsten Leitungsquerschnitt der Abgänge passen. Netzteil auf höchstens 25 V einstellen. |
| je Kanal | Mini-Flachsicherung (steckbar, unten; eine 10-A-Sicherung trägt dauerhaft ca. 7,5 A), Überstromabschaltung bei 12 A in Hardware, verriegelt auch ohne Firmware |
| Summenstrom | Die Einspeiseklemmen tragen zusammen 40 A, 12 Kanäle × 10 A wären 120 A. Ab Firmware 0.6.1 dimmt die Front alle Kanäle gemeinsam herunter, sobald der gemessene Summenstrom 40 A übersteigt, und regelt langsam wieder hoch. Das ist eine Funktion der Firmware und ersetzt nicht die Absicherung vor dem Gerät |
| Netzteil | Seite „Netzteilschutz“ in der ETS: Dauerleistung und Überlast des Netzteils eintragen (ab Firmware 0.6.2). Ist die „Schutzabschaltung“ an, dimmt die Front bei Überlast alle Kanäle bis zur Dauerleistung herunter |
| Befestigung | Schrauben/Hülsen zwischen Basis und Front aus Kunststoff; um die Bohrungen ist das Kupfer freigestellt |
| Verpolung | N-MOSFET im Minuspfad |
| Überspannung | TVS SMBJ30A, MOSFETs 60 V |
| induktive Last | Freilaufdiode LMBR360FT1G je Kanal |
| Ausfall der Steuerung | Front fehlt oder hängt: Basis schaltet nach 1 s alle Kanäle aus. Basis-Controller im Reset oder ohne Programm: Pull-ups halten alle Kanäle aus, die Gate-Treiber sind gesperrt. Eigener Wächter im Basis-Controller (200 ms) |

## KNX-Trennung

Die Front ist KNX-seitig und wird nur aus dem Bus versorgt. Die Trennung zur 24-V-Seite sitzt auf der Basis: Isolator ISO6762F/ISO7762F (verstärkt), 8 mm Luft- und Kriechstrecke, Frässchlitz unter dem Isolator. Kleinster Kupferabstand zwischen 24-V-Seite und KNX auf der Basis: **7,05 mm** (KNX-Klemme J2, Pin KNX+, zur +24-V-Fläche auf In4; nachgemessen aus der Platine).

## Bis zur Wärmemessung am Prototyp

Die Erwärmung ist noch nicht am Muster gemessen. Bis dahin:

- höchstens **20 A gesamt** und **5 A je Kanal** belasten,
- Gehäuse aus **ASA oder PC-FR** drucken (nicht PLA oder PETG).

## Prüfungen vor der ersten Inbetriebnahme

1. Widerstand +24 V ↔ GND messen (kein Kurzschluss).
2. Isolationsprüfung KNX ↔ 24 V (z. B. 2,5 kV).
3. Mit Labornetzteil und Strombegrenzung (0,5 A) einschalten, Verpolschutz prüfen.
4. Ohne Front: alle Kanäle müssen aus bleiben. Front im Betrieb abziehen: alle Kanäle müssen nach 1 s ausgehen.
5. Jeden Kanal mit Kleinlast testen, danach die Überstromabschaltung mit einer Last über 12 A.
6. Wärmetest bei Volllast, Temperatur über den NTC beobachten.

Kein zertifiziertes Gerät.
