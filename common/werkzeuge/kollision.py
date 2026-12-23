#!/usr/bin/env python3
"""Prüft, ob Bauteile übereinander liegen – die Regelprüfung von KiCad meldet das nur zwischen vielen harmlosen Hinweisen.

  python3 kollision.py <platine.kicad_pcb>

Gemeldet wird jede Lötstelle, deren Mitte im Umriss eines anderen Bauteils liegt: auf derselben Seite, bei bedrahteten
Teilen auch auf der Gegenseite (Pin unter einem SMD-Teil lässt sich nicht löten). Rückgabe 1 bei Treffern.
Umriss = Fab-Lage; fehlt sie, der Bestückungsdruck (dann kann der Punkt für Pin 1 einen Fehlalarm auslösen).
"""
import itertools
import os
import sys

import pcbnew

THT = (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)


def umriss(fp):
    unten = fp.IsFlipped()
    for lage, name in (((pcbnew.B_Fab if unten else pcbnew.F_Fab), 'Fab'), ((pcbnew.B_SilkS if unten else pcbnew.F_SilkS), 'Druck')):
        r = [g.GetBoundingBox() for g in fp.GraphicalItems() if g.GetLayer() == lage and hasattr(g, 'ShowShape')]
        if r:
            return (min(b.GetLeft() for b in r), min(b.GetTop() for b in r), max(b.GetRight() for b in r), max(b.GetBottom() for b in r)), name
    return None, ''


def main():
    b = pcbnew.LoadBoard(sys.argv[1])
    teile = [(f, *umriss(f)) for f in b.GetFootprints()]
    n = 0
    for p, q in itertools.combinations(teile, 2):
        for (a, _, _), (c, u, art) in ((p, q), (q, p)):
            if not u:
                continue
            gegen = a.IsFlipped() != c.IsFlipped()
            t = []
            for pad in a.Pads():
                if gegen and pad.GetAttribute() not in THT:
                    continue
                m, d = pad.GetPosition(), pad.GetDrillSize().x / 2
                if u[0] - d < m.x < u[2] + d and u[1] - d < m.y < u[3] + d:
                    t.append(pad.GetNumber())
            if t:
                n += 1
                print(f'{a.GetReference()} ({a.GetValue()}) Pad {",".join(t)} liegt unter {c.GetReference()} ({c.GetValue()}), '
                      f'{"Gegenseite" if gegen else "gleiche Seite"}, Umriss aus {art}')
    print(f'{os.path.basename(sys.argv[1])}: {len(teile)} Bauteile, {n} Treffer')
    return 1 if n else 0


if __name__ == '__main__':
    r = main()
    sys.stdout.flush()
    os._exit(r)
