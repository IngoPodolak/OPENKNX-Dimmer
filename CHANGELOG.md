# Änderungen

## 2026-12-12 (Designrichtlinie 4. Fassung)
- Nur noch ein Controller je Gerät: der RP2040 der Controllerfront. Die Basis hat keinen Mikrocontroller mehr.
- Front steuert die Basis über SPI durch einen ISO7762 (4 hin / 2 zurück) auf der Basis; Ausgaberegister, Messwandler und Eingangskette direkt am SPI.
- Wächter (74LVC1G123) auf der Basis: ohne Übernahme-Impulse der Front gehen die Ausgänge in den Ausfallzustand.
- X1 (2 × 7) neu belegt, Pin 14 = Kennung der Basis (BASE_ID).

