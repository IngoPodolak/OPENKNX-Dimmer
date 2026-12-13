#!/usr/bin/env python3
"""Macht aus basis.bin eine C-Kopfdatei, die in die Front-Firmware eingebunden wird."""
import sys
data = open(sys.argv[1], "rb").read()
if len(data) % 2:
    data += b"\xff"
with open(sys.argv[2], "w") as f:
    f.write("#pragma once\n// Erzeugt von bin2h.py aus der Basis-Firmware (firmware/base). Nicht von Hand ändern.\n#include <stdint.h>\n\n")
    f.write(f"static const uint32_t basisFirmwareSize = {len(data)};\n")
    f.write("static const uint8_t basisFirmware[] = {\n")
    for i in range(0, len(data), 16):
        f.write("    " + ", ".join(f"0x{b:02X}" for b in data[i:i + 16]) + ",\n")
    f.write("};\n")
print(len(data), "Bytes")
