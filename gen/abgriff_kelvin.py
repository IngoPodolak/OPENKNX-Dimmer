"""Messabgriffe der Strommessung (INA381 UA1-UA12) an die Messpunkte der Shunts RS1-RS12 legen.

Laut Datenblatt HoLLR2512 gilt der Nennwert zwischen zwei Messpunkten im Abstand A = 5,25 mm, also je 2,625 mm
von der Mitte des Widerstands. Bisher:
  - SF-Seite (UA Pin 10): Abgriff an einer der 6 Durchkontaktierungen im Lötfeld, die den Laststrom nach In3 führen.
    Der Spannungsabfall in deren Hülse wurde mitgemessen (rund +10 %).
  - SH-Seite (UA Pin 1): eigene Durchkontaktierung 0,3 mm neben dem Lötfeld; bei CH1, CH3, CH8 zusätzlich über eine
    zweite Durchkontaktierung und eine Bahn auf F.Cu mit dem Lötfeld und RGP verbunden (Schleife).
Neu, je Kanal:
  - SF: eigene Durchkontaktierung 0,45/0,2 mm im Lötfeld, so nah am Messpunkt wie die anderen Lagen es zulassen (TAPS), auf In3 durch eine
    Sperrfläche von der SF-Bahn getrennt (führt keinen Laststrom). Die 6 Last-Vias bleiben unverändert.
  - SH: Durchkontaktierung vom Rand der Kupferfläche (cx - 0,3 | 30,45) nahe an den Messpunkt (TAPS) im
    Lötfeld versetzt, Leitung auf B.Cu verlängert. Bei CH1/3/8 die Verbindung zur zweiten Durchkontaktierung getrennt.
  - Schleifen über die zweite SH-Durchkontaktierung (CH1-4, 6, 8, 10-12, über B.Cu oder In3) getrennt; was danach ins
    Leere führt (Leitungsreste, die zweite Via, ihr Stich zu RGP), wird entfernt. RGP bleibt über die Kupferfläche angeschlossen.
  - CH2-4, 6, 7: Via und Leitung berühren das SF-Pad von RB; dessen Stich zur Last-Via wird entfernt (RB hängt am Abgriff).
Nur einmal auf den Stand vor der Korrektur anwenden (die Positionen sind fest eingetragen).
Aufruf: python3 abgriff_kelvin.py <platine.kicad_pcb>   (ändert die Datei; vorher und nachher DRC laufen lassen)
"""
import sys, math
import pcbnew

O = 100.0
VIA_D, VIA_DRILL = 0.45, 0.2
KEEP = 0.425                                   # halbe Kantenlänge der Sperrfläche auf In3 (Via-Radius + 0,2 mm)
# Plätze der neuen Abgriff-Vias je Kanal: (SH x, y), (SF x, y). Ziel sind die Messpunkte y = 29,375 und 34,625
# (Shunt-Mitte 32,0 -+ 2,625). Ermittelt als nächster Platz, an dem eine Via 0,45/0,2 auf allen Lagen die Abstände
# einhält (0,15 mm Kupfer, 0,25 mm Loch). Auf In2 liegen bei y 34,0 (+12V) und 34,78 (PW12/ISN5) Leitungen; wo beide
# unter dem Lötfeld verlaufen (CH2-4, 6, 7), passt die Via erst ab y 35,25. SF-Via bei x = cx + 1,475 sitzt senkrecht
# unter dem Knick der bestehenden Leitung zu UA Pin 10.
TAPS = {
    1: ((16.2, 29.225), (17.975, 34.2)),
    2: ((23.427, 29.225), (25.202, 35.3)),
    3: ((30.655, 29.225), (32.43, 35.25)),
    4: ((37.882, 29.225), (39.657, 35.25)),
    5: ((45.109, 29.225), (46.209, 34.625)),
    6: ((52.336, 29.225), (54.111, 35.25)),
    7: ((59.564, 29.225), (61.339, 35.25)),
    8: ((66.791, 29.225), (67.891, 34.625)),
    9: ((74.018, 29.025), (75.118, 34.625)),
    10: ((81.245, 29.225), (82.345, 34.625)),
    11: ((88.473, 29.225), (89.573, 34.625)),
    12: ((95.7, 29.375), (96.8, 34.625)),
}


def P(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x + O), pcbnew.FromMM(y + O))


def xy(v):
    return round(pcbnew.ToMM(v.x) - O, 3), round(pcbnew.ToMM(v.y) - O, 3)


def near(a, b, tol=0.01):
    return math.dist(a, b) < tol


def track(b, net, layer, a, e, w=0.2):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(P(*a)); t.SetEnd(P(*e)); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(layer); t.SetNet(net)
    b.Add(t)


def via(b, net, x, y):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(P(x, y)); v.SetWidth(pcbnew.FromMM(VIA_D)); v.SetDrill(pcbnew.FromMM(VIA_DRILL))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(net)
    b.Add(v)


def keepout_in3(b, x, y, name):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowCopperPour(True)
    z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.In3_Cu); z.SetLayerSet(ls)
    ol = z.Outline(); ol.NewOutline()
    for dx, dy in ((-KEEP, -KEEP), (KEEP, -KEEP), (KEEP, KEEP), (-KEEP, KEEP)):
        ol.Append(pcbnew.FromMM(x + dx + O), pcbnew.FromMM(y + dy + O))
    z.SetZoneName(name)
    b.Add(z)



STARTS = {}


def reste(path):
    """Zweiter Durchgang auf der frisch geladenen Platine: entfernt ab der Stelle der alten Via und den Enden der
    getrennten Schleife schrittweise alles, was nur noch an einem Ende hängt (Leitungen mit freiem Ende, Vias mit
    Anschluss auf höchstens einer Lage). Angeschlossen ist ein Ende an einem Pad, einer gefüllten Fläche desselben
    Netzes, einer Via oder einer weiteren Leitung. Erst wird alles bestimmt, dann entfernt (pcbnew verträgt kein
    erneutes Abfragen der Leitungen nach Remove)."""
    b = pcbnew.LoadBoard(path)
    LAY = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu)
    alle = list(b.GetTracks())
    weg, count = set(), {}
    for net, starts in STARTS.items():
        pads = [p for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname() == net]
        zones = [z for z in b.Zones() if z.GetNetname() == net and not z.GetIsRuleArea()]
        items = [(i, t) for i, t in enumerate(alle) if t.GetNetname() == net]
        def hits(pt, layer, me):
            P_ = P(*pt)
            if any(p.IsOnLayer(layer) and p.HitTest(P_) for p in pads):
                return True
            if any(z.IsOnLayer(layer) and z.HitTestFilledArea(layer, P_) for z in zones):
                return True
            for i, t in items:
                if i == me or i in weg:
                    continue
                if t.GetClass() == "PCB_VIA":
                    if near(xy(t.GetPosition()), pt, 0.05):
                        return True
                elif t.GetLayer() == layer and (near(xy(t.GetStart()), pt) or near(xy(t.GetEnd()), pt)):
                    return True
            return False
        frontier = set(starts)
        n0 = len(weg)
        changed = True
        while changed:
            changed = False
            for i, t in items:
                if i in weg:
                    continue
                if t.GetClass() == "PCB_VIA":
                    pos = xy(t.GetPosition())
                    if any(near(pos, f, 0.05) for f in frontier) and sum(hits(pos, L, i) for L in LAY) <= 1:
                        frontier.add(pos); weg.add(i); changed = True
                else:
                    a, e = xy(t.GetStart()), xy(t.GetEnd())
                    for free, other in ((a, e), (e, a)):
                        if any(near(free, f, 0.05) for f in frontier) and not hits(free, t.GetLayer(), i):
                            frontier.add(other); weg.add(i); changed = True
                            break
        count[net] = len(weg) - n0
    for i in sorted(weg):
        b.Remove(alle[i])
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(path)
    return count


WEG = []


def kill(t):
    WEG.append(t)

def main(path):
    b = pcbnew.LoadBoard(path)
    log = []
    for ch in range(1, 13):
        cx = round(pcbnew.ToMM(b.FindFootprintByReference(f"RS{ch}").GetPosition().x) - O, 3)
        sh, sf = b.FindNet(f"SH{ch}"), b.FindNet(f"SF{ch}")
        tr = list(b.GetTracks())
        (sh_x, sh_y), new_sf = TAPS[ch]
        # ---- SF: bisher B.Cu  UA Pin 10 -> (cx+1,475 | 33,4) -> (cx+0,8 | 33,85) -> Last-Via (cx+0,8 | 35,4)
        k1, k2, lv = (round(cx + 1.475, 3), 33.4), (round(cx + 0.8, 3), 33.85), (round(cx + 0.8, 3), 35.4)
        isB = lambda t: t.GetClass() == "PCB_TRACK" and t.GetNetname() == f"SF{ch}" and t.GetLayer() == pcbnew.B_Cu
        diag = [t for t in tr if isB(t) and {xy(t.GetStart()), xy(t.GetEnd())} == {k1, k2}]
        vert = [t for t in tr if isB(t) and {xy(t.GetStart()), xy(t.GetEnd())} == {k2, lv}]
        assert diag and vert, (ch, "SF-Abgriffleitung nicht wie erwartet", len(diag), len(vert))   # Stücke liegen teils doppelt
        seg = vert
        if near(new_sf, (k2[0], new_sf[1])):            # Via unter der bisherigen Leitung: senkrechtes Stück kürzen
            for t in vert:
                if near(xy(t.GetEnd()), lv): t.SetEnd(P(*new_sf))
                else: t.SetStart(P(*new_sf))
        else:                                            # Via unter dem Knick: Schräge und Senkrechte ersetzen
            assert near(new_sf, (k1[0], new_sf[1])), (ch, new_sf)
            for t in diag + vert: kill(t)
            track(b, sf, pcbnew.B_Cu, k1, new_sf)
            # Hier berühren neue Via und Leitung das SF-Pad von RB (10 kOhm nach +12 V, Sicherungserkennung).
            # Dessen Stich zur Last-Via (cx+0,8 | 35,4) würde den Abgriff wieder mit dem Laststrom verbinden:
            # Stich entfernen, RB hängt dann am Abgriff (höchstens 1,2 mA, Fehler < 0,01 %). RT bleibt an der Last-Via.
        if new_sf[1] >= 35.0:      # nur dort, wo Via/Leitung am RB-Pad (y 34,48 ... 35,12) liegen (CH2-4, 6, 7)
            box = (cx + 0.75, cx + 1.85, 34.75, 35.45)
            inb = lambda q: box[0] <= q[0] <= box[1] and box[2] <= q[1] <= box[3]
            rb = [t for t in tr if isB(t) and inb(xy(t.GetStart())) and inb(xy(t.GetEnd()))]
            assert 2 <= len(rb) <= 8, (ch, "RB-Stich nicht wie erwartet", len(rb))
            for t in rb: kill(t)
        via(b, sf, *new_sf)
        keepout_in3(b, *new_sf, f"ABGRIFF_SF{ch}")
        # ---- SH: Via an den Messpunkt versetzen
        x_sh = round(cx - 0.3, 3)
        old_sh, new_sh = (x_sh, 30.45), (sh_x, sh_y)
        v_old = [t for t in tr if t.GetClass() == "PCB_VIA" and t.GetNetname() == f"SH{ch}" and near(xy(t.GetPosition()), old_sh)]
        assert len(v_old) == 1, (ch, "SH-Abgriff-Via nicht gefunden")
        kill(v_old[0])
        track(b, sh, pcbnew.B_Cu, old_sh, new_sh)
        via(b, sh, *new_sh)
        # ---- SH: Schleife über die zweite Durchkontaktierung trennen (nur B.Cu-Verbindung zwischen beiden Vias)
        cut = []
        for t in tr:
            if t.GetClass() != "PCB_TRACK" or t.GetNetname() != f"SH{ch}" or t.GetLayer() != pcbnew.B_Cu:
                continue
            a, e = xy(t.GetStart()), xy(t.GetEnd())
            ch1 = ch == 1 and {a, e} in ({(16.2, 31.925), (16.321, 31.925)}, {(16.321, 31.925), (16.521, 32.125)})
            ch38 = ch in (3, 8) and (old_sh in (a, e) and (a[1] < 30.4 or e[1] < 30.4) or (a[1] == e[1] and abs(a[1] - 29.14) < 0.01))
            if ch1 or ch38:
                cut.append(t)
        enden = [old_sh] + [xy(v) for t in cut for v in (t.GetStart(), t.GetEnd())]
        for t in cut:
            kill(t)
        # ---- Reste: was über die alte Via oder die getrennte Schleife lief und jetzt ins Leere führt
        #      (In3-Leitung zur zweiten Via, die zweite Via 0,6 mm selbst und ihr kurzer Stich auf F.Cu)
        STARTS[f"SH{ch}"] = enden
        log.append(f"CH{ch}: SF-Via {new_sf}, SH-Via {old_sh} -> {new_sh}, Schleife getrennt: {len(cut)} Bahnstücke")
    # Erst am Ende entfernen: pcbnew (SWIG) verliert sonst nach mehreren Remove die Typinformation neuer Objekte
    seen = set()
    for t in WEG:
        u = t.m_Uuid.AsString()
        if u not in seen:
            seen.add(u); b.Remove(t)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(path)
    print("\n".join(log))
    print("Reste entfernt (Leitungen/Vias je Netz):", reste(path))


if __name__ == "__main__":
    main(sys.argv[1])
