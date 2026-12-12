#!/bin/sh
# Lädt die Herstellersymbole aller Mehrpin-Bauteile aus der JLC/EasyEDA-Bibliothek (für schematic.py)
# und die 3D-Modelle der LCSC-Footprints. Benötigt: pip install easyeda2kicad
cd "$(dirname "$0")"
mkdir -p ../lib/symbole
for c in $(python3 -c "from design import parts; print(' '.join(sorted({p['lcsc'] for p in parts.values() if p['lcsc'] and len(p['pins'])>2})))"); do
  easyeda2kicad --lcsc_id "$c" --symbol --output ../lib/symbole/lib --overwrite >/dev/null 2>&1 || echo "nicht gefunden: $c"
done
for c in $(python3 -c "from design import parts; print(' '.join(sorted({p['lcsc'] for p in parts.values() if p['lcsc']})))"); do
  easyeda2kicad --lcsc_id "$c" --3d --output ../lib/lcsc --overwrite >/dev/null 2>&1 || true
done
