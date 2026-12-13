"""Ansicht Vorder- und Rueckseite als PNG: view.py <board> <png>"""
import sys, subprocess, os
b, png = sys.argv[1], sys.argv[2]
for side, layers, extra in (("F", "F.Cu,F.SilkS,F.Fab,F.CrtYd,Edge.Cuts", []), ("B", "B.Cu,B.SilkS,B.Fab,B.CrtYd,Edge.Cuts", ["--mirror"])):
    svg = "/tmp/_v%s.svg" % side
    subprocess.run(["kicad-cli", "pcb", "export", "svg", "--page-size-mode", "2", "--exclude-drawing-sheet", "-l", layers, *extra, "-o", svg, b], check=True, capture_output=True)
    subprocess.run(["rsvg-convert", "-w", "1800", "-b", "white", "-o", "/tmp/_v%s.png" % side, svg], check=True)
subprocess.run(["convert", "/tmp/_vF.png", "/tmp/_vB.png", "-append", png], check=True)
print("ok", png)
