"""Zonen fuellen und Vorschau-PNG erzeugen: render.py <board> <png> [layers]"""
import sys, subprocess, os
import pcbnew

bpath, png = sys.argv[1], sys.argv[2]
layers = sys.argv[3] if len(sys.argv) > 3 else "F.Cu,B.Cu,F.SilkS,Edge.Cuts,F.Fab"
b = pcbnew.LoadBoard(bpath)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(bpath, b)
svg = png[:-4] + ".svg"
subprocess.run(["kicad-cli", "pcb", "export", "svg", "--page-size-mode", "2", "--exclude-drawing-sheet",
                "-l", layers, "-o", svg, bpath], check=True, capture_output=True)
subprocess.run(["rsvg-convert", "-w", "2000", "-b", "white", "-o", png, svg], check=True)
os.remove(svg)
print("ok", png)
