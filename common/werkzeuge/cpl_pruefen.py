#!/usr/bin/env python3
"""Bestückungsliste (CPL) für JLCPCB gegen die Bauteil-Bibliothek von JLCPCB/EasyEDA prüfen und berichtigen.

  python3 cpl_pruefen.py <platine.kicad_pcb> <BOM.csv> <CPL.csv> [--nur-pruefen]

JLCPCB dreht jedes Teil nach der Nulllage SEINER Bibliothek, nicht nach der von KiCad. Statt einer Tabelle mit
Erfahrungswerten holt das Skript zu jeder LCSC-Nummer die Anschlussflächen aus der EasyEDA-Bibliothek, legt sie in den
vier möglichen Drehungen auf die Pads der Platine (Pad-Nummer auf Pad-Nummer) und schreibt Drehung und Mittelpunkt
der passenden Lage in die CPL. Unterseite: Drehung von unten gesehen, also 180 Grad minus KiCad-Winkel.
Gleichzeitig ist das eine Kontrolle, ob das bestellte Teil überhaupt auf die Pads passt.
Einmal geholte Daten liegen in jlc_pads.json, danach geht es ohne Netz. Rückgabe 1, wenn ein Teil nicht passt.
"""
import csv, json, math, os, re, subprocess, sys, time
import pcbnew

HIER = os.path.dirname(os.path.abspath(__file__))
SPEICHER = os.path.join(HIER, 'jlc_pads.json')
GLEICH = {'C1849466': 'C1849464'}   # ohne eigenen Eintrag in der Bibliothek: gleiches Gehäuse, gleiche Baureihe (INA381)
daten = json.load(open(SPEICHER)) if os.path.exists(SPEICHER) else {}


def bibliothek(c):
    """[Bauform, [[Pad, x, y, Breite, Höhe], ...]] in mm, y nach oben, Ursprung = Bezugspunkt des Teils"""
    c = GLEICH.get(c, c)
    if c not in daten:
        r, pol = {}, {}
        for _ in range(3):
            t = subprocess.run(['curl', '-sS', '-m', '20', f'https://easyeda.com/api/products/{c}/components?version=6.4.19.5'],
                               capture_output=True).stdout
            try:
                e = json.loads(t)['result']
                r = e['packageDetail']
                # Dioden und LEDs: die Bibliothek zählt teils 1 = Anode, unsere Footprints immer 1 = Kathode
                for s in e['dataStr']['shape']:
                    if s.startswith('P~'):
                        q = s.split('^^')
                        pol[q[4].split('~')[4]] = q[3].split('~')[4].upper()
                break
            except Exception:
                time.sleep(1)
        if not r:
            return None
        h, pads = r['dataStr']['head'], []
        for s in r['dataStr']['shape']:
            q = s.split('~')
            if q[0] == 'PAD':
                pads.append([q[8], round((float(q[2]) - float(h['x'])) * .254, 3), round((float(h['y']) - float(q[3])) * .254, 3),
                             round(float(q[4]) * .254, 3), round(float(q[5]) * .254, 3)])
        if len(pol) == 2 and set(pol.values()) in ({'A', 'K'}, {'A', 'C'}, {'+', '-'}) and 'CAP' not in r['title']:
            for p in pads:
                p[0] = '2' if pol.get(p[0]) in ('A', '+') else '1'
        daten[c] = [r['title'], pads]
    return daten[c]


def zahl(v):
    return float(re.sub(r'[^0-9.eE-]', '', v))


def lage(pads, w, unten):
    c, s = math.cos(math.radians(w)), math.sin(math.radians(w))
    return [(n, (-1 if unten else 1) * (c * x - s * y), s * x + c * y) for n, x, y, *_ in pads]


def passen(fp, pads, unten):
    """beste Drehung: (Restfehler mm, Winkel, dx, dy, Zahl der verglichenen Pads); dx/dy gegen den Footprint-Ursprung"""
    o = fp.GetPosition()
    mein = {}
    for p in fp.Pads():
        q = p.GetPosition()
        mein.setdefault(p.GetNumber(), []).append(((q.x - o.x) / 1e6, -(q.y - o.y) / 1e6))
    erg = []
    basis = fp.GetOrientationDegrees()
    for z in (0, 90, 180, 270):
        w = ((180 - basis) if unten else basis) + z
        P = [t for t in lage(pads, w, unten) if t[0] in mein]
        if not P:
            return None
        ein = [t for t in P if len(mein[t[0]]) == 1 and sum(u[0] == t[0] for u in P) == 1] or P
        dx = dy = 0
        for _ in range(4):       # Verschiebung mitteln, mehrfach belegte Pad-Nummern über den nächsten Partner
            D = []
            for n, x, y in (ein if _ == 0 else P):
                a, b = min(mein[n], key=lambda m: math.hypot(m[0] - x - dx, m[1] - y - dy))
                D.append((a - x, b - y))
            dx, dy = sum(d[0] for d in D) / len(D), sum(d[1] for d in D) / len(D)
        rest = max(math.hypot(d[0] - dx, d[1] - dy) for d in D)
        erg.append((rest, w % 360, dx, dy, len(P)))
    # gleichwertige Lagen gibt es bei echten Pad-Nummern nicht; bei Gleichstand gewinnt die erste (ohne Zusatzdrehung)
    return min(erg, key=lambda e: (round(e[0], 2)))


def main():
    pcb, bom, cpl = [a for a in sys.argv[1:] if not a.startswith('--')]
    b = pcbnew.LoadBoard(pcb)
    nr = {}
    for r in csv.DictReader(open(bom, encoding='utf-8-sig')):
        k = next(x for x in r if 'LCSC' in x)
        for d in re.split(r'[ ,]+', r['Designator']):
            nr[d] = r[k].strip()
    f = open(cpl, encoding='utf-8-sig')
    leser = csv.DictReader(f)
    kopf, zeilen = leser.fieldnames, list(leser)
    f.close()
    fehler, geaendert, ohne = [], [], []
    for r in zeilen:
        d = r['Designator']
        fp, teil = b.FindFootprintByReference(d), bibliothek(nr.get(d, '')) if nr.get(d) else None
        if not teil:
            ohne.append(d)
            continue
        unten = r['Layer'].lower().startswith('b')
        e = passen(fp, teil[1], unten)
        if not e or e[0] > 0.45:
            fehler.append(f'{d} ({nr[d]}, {teil[0]}) passt nicht auf {fp.GetFPIDAsString()}: Abweichung {e[0] if e else "?"}')
            continue
        o = fp.GetPosition()
        x, y = o.x / 1e6 + (e[2] if math.hypot(e[2], e[3]) > .1 else 0), -o.y / 1e6 + (e[3] if math.hypot(e[2], e[3]) > .1 else 0)
        x0, y0, w0 = zahl(r['Mid X']), zahl(r['Mid Y']), zahl(r['Rotation'])
        # Bezug (Platinenursprung) der Datei bleibt erhalten: main.bezug = Datei minus KiCad
        dw = abs((w0 - e[1] + 180) % 360 - 180)
        if dw > 1 or math.hypot(x - x0, y - y0) > .1:
            geaendert.append(f'{d}: {w0:.0f} -> {e[1]:.0f} Grad' + (f', Lage {x - x0:+.2f}/{y - y0:+.2f} mm' if math.hypot(x - x0, y - y0) > .1 else ''))
        einheit = 'mm' if 'mm' in r['Mid X'] else ''
        r['Mid X'], r['Mid Y'], r['Rotation'] = f'{x:.3f}{einheit}', f'{y:.3f}{einheit}', f'{e[1]:.0f}'
    json.dump(dict(sorted(daten.items())), open(SPEICHER, 'w'), ensure_ascii=False, separators=(',', ':'))
    if '--nur-pruefen' not in sys.argv:
        with open(cpl, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, kopf)
            w.writeheader()
            w.writerows(zeilen)
    print(f'{os.path.basename(cpl)}: {len(zeilen)} Teile, berichtigt {len(geaendert)}, passt nicht {len(fehler)}, ohne Bibliotheksdaten {len(ohne)}: {" ".join(ohne)}')
    for t in geaendert + fehler:
        print('  ', t)
    return 1 if fehler else 0


if __name__ == '__main__':
    sys.exit(main())
