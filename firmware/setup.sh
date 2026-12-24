#!/usr/bin/env bash
# Holt die OpenKNX-Quellen in den Ordner build/ und spielt die Anpassungen für diese Hardware ein.
# Aufruf im Ordner firmware/:   ./setup.sh        eigene Applikation (LedDimmerCV12, mit Zusatzobjekten der Basis)
#                               ./setup.sh ab     unveränderte Applikation von OAM-LedDimmer-AB 0.13
# Danach:  cd build/OAM-LedDimmer-AB && pio run -e release_OpenKNX_DIM_CV_REG_12CH
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
BUILD="$HERE/build"
OAM_TAG="0.13.2"                 # OAM-LedDimmer-AB, Applikation 0.13 (passt zur knxprod dieses Releases)
mkdir -p "$BUILD"
cd "$BUILD"

if [ ! -d OAM-LedDimmer-AB/.git ]; then
  git clone --branch "$OAM_TAG" https://github.com/OpenKNX/OAM-LedDimmer-AB.git
fi

# Abhängigkeiten in genau den Ständen, mit denen das Release gebaut wurde (dependencies.txt)
tail -n +2 OAM-LedDimmer-AB/dependencies.txt | tr -d '\r' | while read -r hash branch path url; do
  [ -z "${hash:-}" ] && continue
  name="$(basename "$path")"
  if [ ! -d "$name/.git" ]; then
    git clone --branch "$branch" "$url" "$name"
  fi
  git -C "$name" checkout -q "$hash"
  mkdir -p OAM-LedDimmer-AB/lib
  rm -rf "OAM-LedDimmer-AB/lib/$name"
  ln -s "../../$name" "OAM-LedDimmer-AB/lib/$name"
  echo "ok  $name @ $hash"
done

# KNX-Stack: Endlosschleife und Neustartschleife, wenn das erste Objekt ohne Gruppenadresse sendet (in OpenKNX ab September 2026 behoben, noch nicht im Release)
grep -q "half-open" knx/src/knx/association_table_object.cpp || git -C knx apply "$HERE/patches/knx.patch"

# Human Centric Lighting: universeller Lichtmanager von OpenKNX (OFM-LightManager, Zweig v1dev).
# Er braucht die Kanalauswahl aus OGM-Common 1.9 (Release-Zweig v1, 1.9.1).
LMG_REV="d8fb37e"                # OFM-LightManager 0.5.3, derselbe Stand wie in OAM-NeoPixel
OGM_REV="66bc4af"                # OGM-Common 1.9.1
if [ "${1:-}" != "ab" ]; then
  [ -d OFM-LightManager/.git ] || git clone --branch v1dev https://github.com/OpenKNX/OFM-LightManager.git
  git -C OFM-LightManager fetch -q origin v1dev || true
  git -C OFM-LightManager checkout -q "$LMG_REV"
  ln -sfn ../../OFM-LightManager OAM-LedDimmer-AB/lib/OFM-LightManager
  git -C OGM-Common fetch -q origin v1 || true
  git -C OGM-Common checkout -q "$OGM_REV"
  echo "ok  OFM-LightManager @ $LMG_REV, OGM-Common @ $OGM_REV"
fi
# Groß-/Kleinschreibung: die Applikation bindet LEDModule.*.xml ein, die Dateien heißen LedModule.*.xml
ln -sf LedModule.share.xml OFM-LedModule/src/LEDModule.share.xml
ln -sf LedModule.templ.xml OFM-LedModule/src/LEDModule.templ.xml

# Anpassungen für diese Hardware (Basis mit eigenem Controller)
if ! grep -q BOARD_OPENKNX_DIM_CV_REG_12CH OAM-LedDimmer-AB/include/hardware.h; then
  git -C OAM-LedDimmer-AB apply "$HERE/patches/OAM-LedDimmer-AB.patch"
fi
if [ ! -f OFM-LedModule/src/HWDimmer/HWDimmerBaseMCU.cpp ]; then
  git -C OFM-LedModule apply "$HERE/patches/OFM-LedModule.patch"
fi

# Basis-Firmware: mit arm-none-eabi-gcc neu bauen, sonst die mitgelieferte Fassung (base/basis_firmware.h) nehmen.
# Die Front trägt sie in sich und spielt sie selbst auf die Basis.
if [ "${BUILD_BASE:-0}" = "1" ] && command -v arm-none-eabi-gcc >/dev/null; then
  [ -d cmsis_device_g0/.git ] || git clone --depth 1 https://github.com/STMicroelectronics/cmsis_device_g0.git
  [ -d cmsis_core/.git ] || git clone --depth 1 https://github.com/STMicroelectronics/cmsis_core.git
  make -C "$HERE/base" CMSIS_DEVICE="$BUILD/cmsis_device_g0" CMSIS_CORE="$BUILD/cmsis_core" OUT="$BUILD/base"
  python3 "$HERE/base/bin2h.py" "$BUILD/base/basis.bin" "$HERE/base/basis_firmware.h"
  echo "ok  Basis-Firmware neu gebaut"
fi
cp "$HERE/base/basis_protocol.h" OFM-LedModule/src/HWDimmer/BasisProtocol.h
cp "$HERE/base/basis_firmware.h" OFM-LedModule/src/HWDimmer/BasisFirmware.h
cp "$HERE/../common/firmware/BasisKennung.h" OFM-LedModule/src/HWDimmer/BasisKennung.h   # Prüfung der Basis-Kennung (für alle Geräte gleich)

# Eigene Applikation: XML, erzeugte knxprod.h und das Zusatzmodul in den Bau-Ordner legen
if [ "${1:-}" != "ab" ]; then
  cp "$HERE"/app/*.xml "$HERE"/app/DimmerBaseModule.h "$HERE"/app/DimmerBaseModule.cpp "$HERE"/app/DimmerPowerGuard.h "$HERE"/app/DimmerHclModule.h "$HERE"/app/DimmerHclModule.cpp OAM-LedDimmer-AB/src/
  cp "$HERE/app/knxprod.h" OAM-LedDimmer-AB/include/knxprod.h
  sed -i "s/^#define MAIN_FirmwareRevision .*/#define MAIN_FirmwareRevision 5/" OAM-LedDimmer-AB/include/knxprod.h # dritte Stelle der Version
  echo "ok  eigene Applikation LedDimmerCV12"
  # Objekte der Lichtmodule benennen ("TW 1: Esstisch Helligkeit") und in feste Blöcke legen
  python3 "$HERE/app/led_objekte.py" "$BUILD"
  # Module ohne passende Hardware (Binäreingänge, virtuelle Taster, Sensoren) nicht mitbauen
  grep -q "^  OFM-BinaryInput$" OAM-LedDimmer-AB/platformio.custom.ini || \
    sed -i 's/^  BL0942$/  BL0942\n  OFM-BinaryInput\n  OFM-VirtualButton\n  OFM-SensorModule\n  OGM-SensorDevices/' OAM-LedDimmer-AB/platformio.custom.ini
else
  git -C OAM-LedDimmer-AB checkout -q -- include/knxprod.h
  git -C OFM-LedModule checkout -q -- src/Single.templ.xml src/TW.templ.xml src/RGB.templ.xml src/RGBW.templ.xml src/RGBTW.templ.xml src/CentralObject.templ.xml src/MeasureAndProtection.part.xml src/LedModule.share.xml
  rm -f OAM-LedDimmer-AB/src/DimmerBaseModule.h OAM-LedDimmer-AB/src/DimmerBaseModule.cpp OAM-LedDimmer-AB/src/DimmerHclModule.* OAM-LedDimmer-AB/src/DimmerPowerGuard.h
  sed -i '/^  OFM-BinaryInput$/d; /^  OFM-VirtualButton$/d; /^  OFM-SensorModule$/d; /^  OGM-SensorDevices$/d' OAM-LedDimmer-AB/platformio.custom.ini
  echo "ok  Applikation von OAM-LedDimmer-AB"
fi

# Rechnertest der Schnittstelle zur Basis (ohne Hardware)
if command -v g++ >/dev/null; then
  g++ -std=c++17 -Wall -I OFM-LedModule/src/HWDimmer "$HERE/test/test_baseboard.cpp" -o test_baseboard && ./test_baseboard
fi

echo
echo "Fertig. Bauen mit:"
echo "  cd build/OAM-LedDimmer-AB && pio run -e release_OpenKNX_DIM_CV_REG_12CH"
