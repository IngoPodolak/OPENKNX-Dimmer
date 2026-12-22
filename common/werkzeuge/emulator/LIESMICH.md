# Probelauf der fertigen Firmware im Emulator

Startet die uf2-Datei eines Geräts unverändert in [rp2040js](https://github.com/wokwi/rp2040js). Nachgebildet sind NCN5130 (UART, Bestätigungen), Tasten der Front (74HC165), Schieberegister und Relais bzw. Triacs nach der Netzliste der Platine, BL0942 (UART 9600, drei Phasen, CF1), MCP3202, Wächter und das Rahmenprotokoll der Dimmer-Basis. Analoge Schaltungsteile, Störungen und Erwärmung prüft das nicht.

## Einrichten

```
npm init -y && npm i rp2040js@1.4.4 tsx uf2
# bootrom.ts aus rp2040js/demo/ hierher kopieren
# Fehler im Emulator (Endlosschleife bei Zeitgebern): in node_modules/rp2040js/dist/cjs/utils/timer32.js
#   this.clockAlarm.schedule(nanosToAlarm)  ->  this.clockAlarm.schedule(Math.max(nanosToAlarm, 2000))
python3 netz.py <Ordner mit den drei Repos>
python3 ets.py Schaltaktor12.xml param.bin sa.json "133:0xC0:0x40,13650:0xF0:0,13651:0xF0:0" "100=801,101=901"
```

## Aufruf

`KIND=<sa|dim|hza> npx tsx emulator.ts <uf2> <Sekunden> <Kennung in V: 0 | 1.055 | 1.65> "<Befehle>"`

1. Programmieren: `ETS=sa.json FLASHOUT=sa.flash KIND=sa npx tsx emulator.ts firmware.uf2 60 0 ""`
2. Bedienen: `FLASHIN=sa.flash KIND=sa npx tsx emulator.ts firmware.uf2 25 0 "~8000,@801=1,+K3:200,sa12 netz"`

| Befehl | Wirkung |
|---|---|
| `@801=1` | 1-Bit-Telegramm an Gruppenadresse 0x0801 |
| `#A04=80` | 1-Byte-Telegramm |
| `+K3:200`, `+HAND:1500` | Taste so viele ms drücken |
| `~8000` | warten |
| `!` | Pegel des Dimmers ausgeben |
| sonst | Befehl an die USB-Konsole |
