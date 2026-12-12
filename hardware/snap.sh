#!/bin/bash
# snap.sh board.kicad_pcb out.png layers
pcb=$1; png=$2; layers=${3:-F.Cu,B.Cu,F.SilkS,B.SilkS,F.CrtYd,B.CrtYd,Edge.Cuts}
tmp=$(mktemp -d)
kicad-cli pcb export svg --layers "$layers" --exclude-drawing-sheet --page-size-mode 2 -o $tmp/b.svg "$pcb" >/dev/null 2>&1
rsvg-convert -b white -w ${4:-1600} $tmp/b.svg -o "$png"
rm -rf $tmp
