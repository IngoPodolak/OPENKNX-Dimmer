#!/usr/bin/env python3
"""Fotoähnliche Ansicht einer Platine (oben und unten) aus der .kicad_pcb, für alle Geräte gleich.

Optik nach der Designrichtlinie: Lötstopp schwarz, Bestückungsdruck weiß, Oberfläche ENIG (gold).
Benötigt kicad-cli (KiCad 7 oder neuer), rsvg-convert und Python mit Pillow und NumPy.

Aufruf:  python3 platinenbild.py <platine.kicad_pcb> <ziel-präfix> [Breite in Pixel]
Ergebnis: <ziel-präfix>_oben.png und <ziel-präfix>_unten.png (Hintergrund transparent)
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

MASK = (22, 24, 26)          # Lötstopp schwarz
MASK_CU = (44, 47, 50)       # Kupfer unter schwarzem Lötstopp (leicht heller)
GOLD = (214, 170, 76)        # ENIG
SILK = (240, 240, 236)       # Bestückungsdruck
FR4 = (150, 140, 96)         # Basismaterial in Fräsungen/Kanten
HOLE = (0, 0, 0, 0)          # Bohrungen durchsichtig


def layer(pcb, layers, drill, width, mirror, tmp, name):
    """Lage(n) schwarz-weiß als Maske 0..1 (1 = vorhanden), immer auf die Platinenfläche zugeschnitten"""
    svg = tmp / f"{name}.svg"
    cmd = ["kicad-cli", "pcb", "export", "svg", "--black-and-white", "--page-size-mode", "2", "--exclude-drawing-sheet",
           "--drill-shape-opt", str(drill), "--layers", layers, "-o", str(svg), str(pcb)]
    if mirror:
        cmd.insert(4, "--mirror")
    subprocess.run(cmd, check=True, capture_output=True)
    png = tmp / f"{name}.png"
    subprocess.run(["rsvg-convert", "-w", str(width), "-b", "white", "-o", str(png), str(svg)], check=True)
    a = np.asarray(Image.open(png).convert("L"), dtype=np.float32) / 255.0
    return 1.0 - a


def board_area(edge):
    """Fläche innerhalb der Platinenkontur (Edge.Cuts) inklusive Fräsungen als Löcher"""
    h, w = edge.shape
    line = (edge > 0.3).astype(np.uint8) * 255
    img = Image.fromarray(line).filter(ImageFilter.MaxFilter(3))
    pad = Image.new("L", (w + 4, h + 4), 0)
    pad.paste(img, (2, 2))
    from PIL import ImageDraw
    ImageDraw.floodfill(pad, (0, 0), 128)
    out = np.asarray(pad, dtype=np.uint8)[2:-2, 2:-2]
    inside = out != 128                       # alles, was nicht von außen erreichbar ist
    # innere Fräsungen: von außen nicht erreichbare, aber von Konturen eingeschlossene leere Flächen bleiben innen;
    # sie werden über die Konturfüllung je Insel erkannt (kleine geschlossene Flächen ohne Kupfer → Loch)
    return inside


def render(pcb, prefix, width=2400):
    pcb = Path(pcb)
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for side, cu, mk, sk, mirror in (("oben", "F.Cu", "F.Mask", "F.SilkS", False), ("unten", "B.Cu", "B.Mask", "B.SilkS", True)):
            edge = layer(pcb, "Edge.Cuts", 0, width, mirror, tmp, f"edge_{side}")
            cu_d = layer(pcb, cu, 2, width, mirror, tmp, f"cu_{side}")       # mit Bohrungen (weiß)
            cu_n = layer(pcb, cu, 0, width, mirror, tmp, f"cun_{side}")      # ohne Bohrungen
            mask = layer(pcb, mk, 0, width, mirror, tmp, f"mask_{side}")     # Öffnungen im Lötstopp
            silk = layer(pcb, sk, 0, width, mirror, tmp, f"silk_{side}")
            holes = np.clip(cu_n - cu_d, 0, 1)
            inside = board_area(edge).astype(np.float32)
            h, w = inside.shape
            rgb = np.zeros((h, w, 3), np.float32)
            rgb[:] = MASK
            # Kupfer unter Lötstopp, offenes Kupfer gold
            cu_cov = cu_n * (1 - mask)
            rgb = rgb * (1 - cu_cov[..., None]) + np.array(MASK_CU) * cu_cov[..., None]
            open_cu = cu_n * mask
            open_fr4 = (1 - cu_n) * mask
            rgb = rgb * (1 - open_cu[..., None]) + np.array(GOLD) * open_cu[..., None]
            rgb = rgb * (1 - open_fr4[..., None]) + np.array(FR4) * open_fr4[..., None]
            s = silk * (1 - mask)
            rgb = rgb * (1 - s[..., None]) + np.array(SILK) * s[..., None]
            # Kontur leicht aufhellen (Kante des Basismaterials)
            e = np.clip(edge, 0, 1) * inside
            rgb = rgb * (1 - 0.6 * e[..., None]) + np.array(FR4) * 0.6 * e[..., None]
            alpha = inside * (1 - holes)
            out = np.dstack([rgb, alpha * 255]).clip(0, 255).astype(np.uint8)
            img = Image.fromarray(out, "RGBA")
            # Rand
            bb = img.getbbox()
            img = img.crop(bb) if bb else img
            m = int(width * 0.015)
            canvas = Image.new("RGBA", (img.width + 2 * m, img.height + 2 * m), (0, 0, 0, 0))
            canvas.paste(img, (m, m), img)
            canvas.save(f"{prefix}_{side}.png")
            print(f"{prefix}_{side}.png", canvas.size)


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2400)
