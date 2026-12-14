# Lieferbarkeit der Bauteile

> Stand 14.12.2026. Die Zahlen stammen von den LCSC-Produktseiten; die abgerufenen Seiten waren teils einige Tage bis Wochen alt.
> **Vor der Bestellung im JLCPCB-Bestückungsassistenten den Bestand ansehen** – fehlt ein Teil, dort „Pre-order“/„Global Sourcing“ wählen oder den Ersatztyp aus der Tabelle eintragen.

| Bauteil | LCSC | Bestand zuletzt | Ersatz / Hinweis |
|---|---|---|---|
| Isolator ISO6762FDWR | C5216396 | **17** (24.11.) | Chipanalog **CA-IS3762LW** (C528660, ca. 1.200, gleiche Pinbelegung, Ruhepegel low) oder TI ISO7762FDWR (C5216457, ca. 67). Nie den Typ ohne F/L nehmen |
| Controller STM32G0B1RET6 | C2829307 | **16** (11.12.) | Kein pinkompatibler Ersatz mit gleicher Firmware. Bei fehlendem Bestand „Pre-order“ |
| WAGO 2604-1109 | – | nicht im LCSC-Lager | über „Global Sourcing“ oder selbst einlöten |

Die übrigen Teile (MOSFETs, Gate-Treiber, INA381, Regler) wurden am 14.12.2026 nicht einzeln nachgesehen; ihre LCSC-Nummern stehen in `fertigung/leistung/Leistungsplatine_BOM.csv`.
