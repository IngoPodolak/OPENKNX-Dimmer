#!/usr/bin/env python3
"""Gemeinsames Hutschienengehäuse der OpenKNX-Gerätefamilie (OpenSCAD), für alle Geräte gleich aufgebaut.

Aufbau (von der Hutschiene nach vorne, z):
  Unterteil      0 … 42 mm   Wanne mit Hutschienennut, festem Haken oben und Riegel unten (mit dem Finger
                             nach unten ziehen, ohne Werkzeug – nach dem Vorbild Hager); Auflageleisten für die Basis
  Klemmenblenden 42 … 44 mm  oben und unten, rasten seitlich ein und halten die Basis; offen nur über den Hebeln,
                             dem KNX-Stecker (von vorne steckbar, Schlitz zum Abhebeln) und den Sicherungen
  Frontkappe     42 … 60,8 mm Wanne über der Controllerfront, rastet seitlich ein. Die Frontplatine wird von hinten in
                             die Kappe geklickt (Anschlag vorne, Rastnasen hinten): Tastendruck geht in die Kappe.
                             Lichtpunkte sind weiß eingelegte, geschlossene Fenster mit Lichtschacht bis zur LED
Druck: Kappe, Blenden und Tasten mit der Sichtseite auf dem Bett, Unterteil mit dem Rücken, Schrift und Lichtfenster
0,6 mm eingelegt als zweite Farbe (weiß, Akzente rot). Kanten 45° gefast, alles ohne Stützen.

Koordinaten: x nach rechts, y nach oben (0 = Unterkante), z nach vorne. Lagen der Klemmen, Sicherungen und
der Frontbauteile kommen direkt aus den KiCad-Platinen.

Je Gerät in gehaeuse.json einstellbar:
  "stapel"        Stapelabstand Basis -> Front in mm (Vorgabe 24). Mehr Abstand hebt Frontkappe und Frontfläche um
                  denselben Betrag an (Frontfläche = 60,8 + stapel - 24); Basis und Schulter bleiben.
  "isolierhaube"  Isolierhaube über einem Bauteil der Basis (z. B. Relais unter dem KNX-Modul): Deckel plus Schürzen,
                  wird auf das Bauteil gesteckt. {"ref": "K2", "koerper": [x0, y0, x1, y1] (Platinenmaß), "hoehe": mm,
                  "schuerze": mm, "seiten": ["links", "oben", "unten", "rechts"], "wand": mm, "deckel": mm, "luft": mm}
                  "oben" = zur Oberkante des Gehäuses (kleines y der Platine).

Aufruf:  python3 gehaeuse.py <gehaeuse.json> [--rot] [--bilder]
  --rot     Gerätekürzel, PROG, RESET und KNX in Rot (zweite Akzentfarbe)
  --bilder  zusätzlich Ansichten nach gehaeuse/bilder/ (Front, schräg, Explosion)
Ergebnis in <repo>/gehaeuse/: <Kürzel>_Gehaeuse.scad (Ansicht), _Explosion.scad, _Druck.scad (Druckteile, Auswahl mit -D teil=…)
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
FRONT_PCB = HERE.parent / "controllerfront/kicad/front/front.kicad_pcb"

H = 90.0          # Höhe (DIN 43880)
ZB = 22.0         # Unterkante Basis
PT = 1.6          # Platinendicke
STACK = 24.0      # Stapelabstand Basis -> Front
ZS = 44.0         # Klemmenblende (Schulter)
ZF = 60.8         # Frontfläche
WALL = 2.0
KW = 1.6          # Wand und Frontfläche der Kappe
USB_H = 10.5     # Höhe der USB-C-Buchse über der Platine (G-Switch GT-USB-7051A, C2843970)
TAST_H = 1.5      # Höhe der Taster über der Platine (XKB TS-1187A-B-A-B, C318884)
FP0 = ZB + PT + STACK     # Rückseite der Frontplatine
FP1 = FP0 + PT            # Vorderseite der Frontplatine
FONT = "Inter:style=Bold"   # überall fett: die Striche müssen mit 0,4-mm-Düse druckbar sein
FONTB = "Inter:style=Bold"

C_BODY = [0.11, 0.115, 0.12]
C_CAP = [0.085, 0.09, 0.095]
C_KEY = [0.16, 0.165, 0.17]
C_TXT = [0.96, 0.96, 0.94]
C_RED = [0.83, 0.12, 0.13]
C_ORANGE = [0.96, 0.55, 0.12]
C_GREY = [0.62, 0.64, 0.66]
C_WIN = [0.80, 0.82, 0.83]


def tief(f, ox, oy):
    """Was unter die Platine ragt: Lötstellen bedrahteter Teile und Bauteile der Unterseite, als Rechtecke in Platinenmaßen"""
    r = []
    for p in f.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH or f.IsFlipped():
            q = p.GetBoundingBox()
            r.append((q.GetX() / 1e6 - ox, q.GetY() / 1e6 - oy, q.GetRight() / 1e6 - ox, q.GetBottom() / 1e6 - oy))
    return r


def load(path):
    b = pcbnew.LoadBoard(str(path))
    bb = b.GetBoardEdgesBoundingBox()
    ox, oy = bb.GetX() / 1e6, bb.GetY() / 1e6
    fps = {}
    for f in b.GetFootprints():
        c = f.GetCourtyard(pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu).BBox()
        fps[f.GetReference()] = {
            "fp": str(f.GetFPID().GetLibItemName()),
            "pos": (f.GetPosition().x / 1e6 - ox, f.GetPosition().y / 1e6 - oy),
            "bb": (c.GetX() / 1e6 - ox, c.GetY() / 1e6 - oy, c.GetRight() / 1e6 - ox, c.GetBottom() / 1e6 - oy),
            "tief": tief(f, ox, oy),
            "pads": [(p.GetNumber(), p.GetPosition().x / 1e6 - ox, p.GetPosition().y / 1e6 - oy, p.GetNetname()) for p in f.Pads()],
        }
    return fps, bb.GetWidth() / 1e6, bb.GetHeight() / 1e6


def n(v):
    return f"{v:.3f}"


INLAY = 0.6   # Schrift als zweite Farbe: 0,6 mm tief eingelegt (3 Schichten à 0,2 mm), bündig mit der Oberfläche


def txt(s, size, x, y, z, halign="center", valign="center", font=FONT, col=C_TXT, rot=0):
    s = s.replace('"', '\\"')
    return (f'color([{col[0]},{col[1]},{col[2]}]) translate([{n(x)},{n(y)},{n(z - INLAY)}]) rotate([0,0,{rot}]) '
            f'linear_extrude({INLAY + 0.02}) text("{s}", size={size}, font="{font}", halign="{halign}", valign="{valign}");')


def box(x0, y0, z0, x1, y1, z1, col=None):
    s = f"translate([{n(x0)},{n(y0)},{n(z0)}]) cube([{n(x1 - x0)},{n(y1 - y0)},{n(z1 - z0)}]);"
    return f"color([{col[0]},{col[1]},{col[2]}]) {s}" if col else s


def chamfer_box(x0, y0, z0, x1, y1, z1, c, col):
    """Quader mit 45°-Fase an den vorderen Kanten (druckbar mit der Vorderseite auf dem Bett)"""
    return (f"color([{col[0]},{col[1]},{col[2]}]) hull() {{ "
            f"translate([{n(x0)},{n(y0)},{n(z0)}]) cube([{n(x1 - x0)},{n(y1 - y0)},{n(z1 - z0 - c)}]); "
            f"translate([{n(x0 + c)},{n(y0 + c)},{n(z0)}]) cube([{n(x1 - x0 - 2 * c)},{n(y1 - y0 - 2 * c)},{n(z1 - z0)}]); }}")


def main():
    global STACK, ZF, FP0, FP1
    cfg_path = Path(sys.argv[1]).resolve()
    rot = "--rot" in sys.argv
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    # Stapelabstand je Gerät: Frontplatine, Kappe und Frontfläche wandern mit, Basis und Schulter bleiben
    STACK = float(cfg.get("stapel", 24.0))
    ZF = 60.8 + (STACK - 24.0)
    FP0 = ZB + PT + STACK
    FP1 = FP0 + PT
    repo = cfg_path.parent.parent
    base, bw, bh = load(repo / cfg["platine"])
    front, fw, fh = load(FRONT_PCB)
    W = cfg["te"] * 17.5
    XO, YO = (W - bw) / 2, (H - bh) / 2
    hx = lambda bx: XO + bx
    hy = lambda by: H - YO - by
    # Front über die Steckverbindung X1 ausrichten (Pin 1 auf Pin 1)
    bp = [p for p in base[cfg["x1"]]["pads"] if p[0] == "1"][0]
    fp = [p for p in front["J1"]["pads"] if p[0] == "1"][0]
    fox, foy = bp[1] - fp[1], bp[2] - fp[2]
    fx = lambda x: hx(fox + x)
    fy = lambda y: hy(foy + y)
    cap_y0, cap_y1 = fy(fh) - 2.5, fy(0) + 2.5

    body, cuts, parts, labels, cap_extra = [], [], [], [], []
    # ---------------------------------------------------------------- Klemmen
    rows = {"oben": [], "unten": []}
    for g in cfg["klemmen"]:
        for ref in g["refs"]:
            f = base[ref]
            xs = sorted({round(p[1], 2) for p in f["pads"]})
            for x in xs:
                pads = [p for p in f["pads"] if abs(p[1] - x) < 0.05]
                net = pads[0][3]
                lab = g["namen"].get(net, net)
                for k, v in g.get("regex", {}).items():
                    import re
                    m = re.fullmatch(k, net)
                    if m:
                        lab = v.format(*[int(t) if t.isdigit() else t for t in m.groups()])
                rows[g["seite"]].append({"x": x, "bb": f["bb"], "lab": lab, "typ": g["typ"], "pitch": g["raster"],
                                         "rot": g.get("rot", False), "gid": id(g), "paare": g.get("paare", False),
                                         "ref": ref, "net": net, "seitlich": g.get("seitlich", False), "polname": net in g["namen"], "padsy": [p[2] for p in pads]})
    # Gruppentitel
    titles = [(g["seite"], g["titel"], [hx(x) for x in sorted({round(p[1], 2) for r in g["refs"] for p in base[r]["pads"]})], g.get("rot", False), g.get("titel_links"))
              for g in cfg["klemmen"] if g.get("titel")]

    # ---------------------------------------------------------------- Sicherungen
    # eine durchgehende Öffnung über alle Sicherungen; die Zange greift die Flachsicherung an den breiten Seiten,
    # an den Enden reicht 1 mm Luft. Die Innenkante wird unten mit den Klemmen auf eine Linie gelegt.
    fus = []
    for sd in cfg.get("sicherungen", []):
        fa, fb = base[sd["refs"][0]], base[sd["refs"][1]]
        x = hx((fa["pos"][0] + fb["pos"][0]) / 2)
        y0, y1 = sorted((hy(fa["bb"][1]) + 0.6, hy(fb["bb"][3]) - 0.6))
        if y1 > cap_y0 - 0.5:
            continue  # liegt unter der Frontkappe
        fus.append((x, y0, y1, sd))
    fuse_inner = min(max(f[2] for f in fus) + 1.0, cap_y0 - 3.0) if fus else None

    # Klemmen: ganze Klemme frei (Hebel bedienbar, Stecker von vorne steckbar), nur die Platine ist abgedeckt.
    # Öffnung je Klemme = Umriss + 0,3 mm; die Außenwand ist an der Klemme offen (Kabeleinführung).
    CLR = 0.3
    HGT = {"2604": 15.5, "2601": 12.5, "knx": 17.0}
    LEV = {"2604": 8.5, "2601": 6.5}
    strip = {}   # Lage der Beschriftungszeile je Seite
    # Gemeinsame Innenkante je Seite: Hebelklemmen (und unten die Sicherungen) enden auf einer Linie,
    # damit der abgedeckte Streifen zur Frontkappe überall gleich breit ist
    line = {}
    for side, poles in rows.items():
        ed = []
        for p in poles:
            b = p["bb"]
            y0, y1 = sorted((hy(b[1]), hy(b[3])))
            if p["typ"] == "knx":   # KNX: Stecker plus 1,6 mm Luft zum Abhebeln
                ed.append(y0 - CLR - 1.6 if side == "oben" else y1 + CLR + 1.6)
                continue
            ed.append(y1 - (LEV[p["typ"]] + 1.6) if side == "oben" else y0 + (LEV[p["typ"]] + 1.6))
        if side == "unten" and fuse_inner is not None:
            ed.append(fuse_inner)
        if ed:
            line[side] = min(ed) if side == "oben" else max(ed)
    for side, poles in rows.items():
        for ref in dict.fromkeys(p["ref"] for p in poles):
            pp = [p for p in poles if p["ref"] == ref]
            b = pp[0]["bb"]
            x0, x1 = hx(b[0]) - CLR, hx(b[2]) + CLR
            y0, y1 = sorted((hy(b[1]), hy(b[3])))
            y0, y1 = y0 - CLR, y1 + CLR
            typ = pp[0]["typ"]
            zt = ZB + PT + HGT[typ]
            # Öffnung: KNX-Stecker ganz (von vorne steckbar), Hebelklemmen nur der vordere Teil mit den Hebeln;
            # der hintere Teil der Klemme bleibt unter der Blende
            # KNX: Leitungen kommen von außen (wie bei den WAGO-Klemmen) und der Stecker wird samt Leitungen nach
            # vorne abgezogen – die Öffnung reicht deshalb bis durch die Außenwand
            if typ == "knx":
                # innen 1,6 mm über die ganze Breite weiter offen: dort setzt der Schraubendreher zum Abhebeln an
                oy0, oy1 = (line["oben"], H + 1) if side == "oben" else (-1, line["unten"])
            elif side == "oben":
                oy0, oy1 = line["oben"], H + 1
            else:
                oy0, oy1 = -1, line["unten"]
            cuts.append(box(x0, oy0, ZB + PT, x1, oy1, ZS + 1))
            if typ == "knx":
                # Pole nebeneinander wie im Original (WAGO 243): Plus rot, Minus schwarz, Leitung von außen
                xm = (x0 + x1) / 2
                plus = [hx(q["x"]) for q in pp if "+" in q["net"] or q["net"].upper().endswith("_P")]
                red_right = (plus[0] > xm) if plus else True
                cr, ck = [0.85, 0.1, 0.1], [0.08, 0.08, 0.08]
                parts.append(box(x0 + 0.5, y0 + 0.5, ZB + PT, xm - 0.15, y1 - 0.5, zt, ck if red_right else cr))
                parts.append(box(xm + 0.15, y0 + 0.5, ZB + PT, x1 - 0.5, y1 - 0.5, zt, cr if red_right else ck))
                # Leitereinführungen an der Außenseite
                ye = y1 - 0.6 if side == "oben" else y0 + 0.6
                for xc in ((x0 + xm) / 2, (xm + x1) / 2):
                    parts.append(box(xc - 1.2, ye - 0.2, ZB + PT + 3.0, xc + 1.2, ye + 0.2, ZB + PT + 5.4, [0.6, 0.6, 0.6]))
            else:
                parts.append(box(x0 + CLR + 0.1, y0 + CLR + 0.1, ZB + PT, x1 - CLR - 0.1, y1 - CLR - 0.1, zt, [0.80, 0.81, 0.82]))
                for p in pp:
                    x = hx(p["x"])
                    w = min(p["pitch"], x1 - x0 - 2 * CLR) - 1.2
                    if side == "oben":
                        ly0, ly1 = y1 - CLR - 0.6 - LEV[typ], y1 - CLR - 0.6
                    else:
                        ly0, ly1 = y0 + CLR + 0.6, y0 + CLR + 0.6 + LEV[typ]
                    parts.append(box(x - w / 2, ly0, zt - 0.5, x + w / 2, ly1, zt + 1.6, C_ORANGE))
                    # Kabeleinführung (dunkel) an der Außenseite
                    ye = y1 - CLR - 0.1 if side == "oben" else y0 + CLR + 0.1
                    parts.append(box(x - 1.4, ye - 0.2, ZB + PT + 2.5, x + 1.4, ye + 0.2, ZB + PT + 6.0, [0.15, 0.15, 0.15]))
            for p in pp:
                x = hx(p["x"])
                p["edge"] = oy0 if side == "oben" else oy1
                p["x0"], p["x1"] = x0, x1
                if p["seitlich"]:   # Beschriftung links neben der Klemme (viel Abstand zwischen den Klemmen)
                    p["lx"], p["ly"], p["ha"] = x0 - 1.2, (y0 + y1) / 2, "right"
                else:
                    p["lx"], p["ly"], p["ha"] = x, (p["edge"] - 1.7 if side == "oben" else p["edge"] + 1.7), "center"
                    if typ != "knx" or p["polname"]:
                        strip[side] = p["ly"]
                if not p["paare"] and (typ != "knx" or p["polname"]):
                    labels.append(txt(p["lab"], 2.2 if len(p["lab"]) <= 3 else 2.0, p["lx"], p["ly"], ZS, halign=p["ha"],
                                      font=FONTB, col=C_RED if (rot and p["rot"]) else C_TXT))
        # Polpaare (z. B. Ventil + N): eine Nummer mittig, darüber ein Steg über beide Pole
        for gid in {p["gid"] for p in poles if p["paare"]}:
            pp = sorted([p for p in poles if p["gid"] == gid], key=lambda p: p["x"])
            for a, b in zip(pp[0::2], pp[1::2]):
                ly = a["ly"] - (0.4 if side == "oben" else -0.4)
                # Kanalnummer über dem Ventil-Pol, „N“ über dem Neutralleiter-Pol
                labels.append(txt(a["lab"], 2.1 if len(a["lab"]) < 2 else 1.9, hx(a["x"]), ly, ZS, font=FONTB))
                labels.append(txt(b["lab"], 1.8, hx(b["x"]), ly, ZS))
                yb = ly + (1.6 if side == "oben" else -1.6)
                labels.append(box(hx(a["x"]) - 1.0, yb - 0.21, ZS - INLAY, hx(b["x"]) + 1.0, yb + 0.21, ZS + 0.02, C_TXT))
    # Sicherungsöffnung und Beschriftung (Innenkante auf der gemeinsamen Linie)
    if fus:
        fx0 = min(f[0] for f in fus) - 3.4
        fx1 = max(f[0] for f in fus) + 3.4
        fy0 = min(f[1] for f in fus) - 1.0
        fy1 = line.get("unten", fuse_inner)
        cuts.append(box(fx0, fy0, 30.0, fx1, fy1, ZS + 1))
        for x, y0, y1, sd in fus:
            parts.append(box(x - 1.9, y0 + 0.5, 30.0, x + 1.9, y1 - 0.5, 40.8, sd.get("farbe", [0.85, 0.15, 0.15])))
            parts.append(box(x - 1.9, y1 - 2.6, 40.8, x + 1.9, y1 - 0.5, 41.6, [0.9, 0.2, 0.2]))
            labels.append(txt(sd["text"], 2.0 if len(sd["text"]) < 3 else 1.9, x, fy1 + 1.7, ZS))
    title_y = {}
    # KNX-Titel zuletzt: auf die Höhe der übrigen Gruppentitel derselben Seite
    titles.sort(key=lambda t: any(p["typ"] == "knx" for p in rows[t[0]] if hx(p["x"]) in t[2]))
    for side, t, xs, red, links in titles:
        poles = rows[side]
        pol = [p for p in poles if hx(p["x"]) in xs]
        col = C_RED if (rot and red) else C_TXT
        if links is not None:   # Titel links neben der Polreihe
            labels.append(txt(t, 2.0, links, pol[0]["ly"], ZS, halign="left", font=FONTB, col=col))
            continue
        edge = pol[0]["edge"]
        sgn = -1 if side == "oben" else 1          # Richtung von der Klemme zur Frontkappe
        capedge = cap_y1 if side == "oben" else cap_y0
        x0, x1 = min(xs), max(xs)
        if pol[0]["typ"] == "knx" and not pol[0]["polname"]:   # keine Polbeschriftung: Titel direkt an die Klemme
            # auf derselben Höhe wie die Polbeschriftung der anderen Klemmen
            labels.append(txt(t, 2.2, (x0 + x1) / 2, title_y.get(side, strip.get(side, edge + sgn * 1.7)), ZS, font=FONTB, col=col))
            continue
        near = edge if pol[0]["seitlich"] else pol[0]["ly"] + sgn * 1.05
        room = abs(capedge - near)
        if room >= 2.2:
            title_y.setdefault(side, (capedge + near) / 2)
            labels.append(txt(t, 2.2 if room >= 3.6 else 1.8, (x0 + x1) / 2, title_y[side], ZS, font=FONTB, col=col))
        else:                                        # kein Platz im Streifen: auf den Rand der Frontkappe
            cap_extra.append(txt(t, 1.8, (x0 + x1) / 2, capedge + sgn * 1.9, ZF, font=FONTB, col=col))
    # ---------------------------------------------------------------- Frontkappe
    cap_cuts, cap_parts, cap_labels = [], [], list(cap_extra)
    leds = {f"LED{i}": front[f"LED{i}"]["pos"] for i in range(1, 15)}
    keys = {f"SW{i}": front[f"SW{i}"]["pos"] for i in range(3, 17)}
    lit = cfg.get("leuchten", {"LED1": [0.2, 0.9, 0.3]})
    fenster, schacht = [], []       # eingelegte Fenster (weiß/rot), Lichtschächte hinter der Front
    def licht(X, Y, d, wand, unten, col, ansicht):
        """geschlossenes Fenster (0,6 mm eingelegt), dahinter ein Schacht bis knapp über die LED: kein Übersprechen"""
        fenster.append(f"color([{col[0]},{col[1]},{col[2]}]) translate([{n(X)},{n(Y)},{ZF - INLAY}]) cylinder(d={d},h={INLAY + 0.02},$fn=48);")
        cap_cuts.append(f"translate([{n(X)},{n(Y)},{ZF - KW - 0.5}]) cylinder(d={d},h={n(KW - INLAY + 0.51)},$fn=48);")
        schacht.append(f"translate([{n(X)},{n(Y)},{n(unten)}]) difference() {{ cylinder(d={n(d + 0.6 + 2 * wand)},h={n(ZF - KW - unten + 0.1)},$fn=48); "
                       f"translate([0,0,-1]) cylinder(d={n(d + 0.6)},h={n(ZF - KW - unten + 1)},$fn=48); }}")
        cap_parts.append(f"color([{ansicht[0]},{ansicht[1]},{ansicht[2]}]) translate([{n(X)},{n(Y)},{ZF - 0.3}]) cylinder(d={d},h=0.34,$fn=48);")
    for ref, (x, y) in leds.items():
        licht(fx(x), fy(y), 2.6, 0.9, FP1 + 1.5, C_TXT, lit.get(ref, C_WIN))
    # PROG-LED (rot, diskret) zwischen RESET und PROG-Taste
    x, y = front["D3"]["pos"]
    licht(fx(x), fy(y), 1.8, 0.7, FP1 + 2.3, C_RED if rot else C_TXT, [0.95, 0.25, 0.2])
    for ref, (x, y) in keys.items():
        X, Y = fx(x), fy(y)
        cap_cuts.append(f"translate([{n(X)},{n(Y)},{ZF - 3}]) cylinder(d=4.9,h=4,$fn=40);")
        col = C_RED if (rot and ref == "SW3") else C_KEY
        cap_parts.append(f"color([{col[0]},{col[1]},{col[2]}]) translate([{n(X)},{n(Y)},{ZF - 3}]) "
                         f"hull() {{ cylinder(d=4.4,h=3.3,$fn=40); cylinder(d=3.8,h=3.6,$fn=40); }}")
    # Servicefeld: USB-C, BOOT, RESET (vertieft), PROG
    ux, uy = fx(front["J2"]["pos"][0]), fy(front["J2"]["pos"][1])
    # Mulde 13,0 x 7,2 mm, 1,2 mm tief: die Buchse endet an ihrem Boden, das Steckergehäuse (nach USB-Norm bis 12,35 x 6,5 mm)
    # taucht ganz ein. Der Durchbruch liegt mit 0,45 mm Luft um die Buchse (8,94 x 3,16 mm).
    # Stützfrei mit der Front auf dem Bett: die erste Schicht des Bodens (0,2 mm) ist längs offen, sie wird als zwei gerade
    # Streifen überbrückt, erst die nächste schließt die Enden. Maße passend zu 0,2-mm-Schichten.
    MT = 1.2
    umr = lambda b, l, d=0: f"offset(r={n(b / 2 + d)},$fn=64) square([0.01,{n(l - b)}],center=true);"
    ort = lambda z: f"translate([{n(ux)},{n(uy)},{n(z)}])"
    cap_cuts.append(f"{ort(ZF - MT)} linear_extrude({MT + 1}) {umr(7.2, 13.0)}")
    cap_cuts.append(f"{ort(ZF - MT - 0.2)} linear_extrude(0.3) intersection() {{ {umr(7.2, 13.0)} square([4.06,20],center=true); }}")
    cap_cuts.append(f"{ort(ZF - 6)} linear_extrude({n(6 - MT)}) {umr(4.06, 9.84)}")
    # Verstärkung hinter dem Muldenboden, neben den Kragen der Tasten ausgespart
    um_tasten = " ".join(f"translate([{n(fx(x))},{n(fy(y))},{ZF - 5}]) cylinder(d=6.5,h=5,$fn=48);" for x, y in keys.values())
    schacht.append(f"difference() {{ {ort(ZF - 2.8)} linear_extrude({n(2.8 - KW + 0.1)}) {umr(7.2, 13.0, 0.8)} {um_tasten} }}")
    cap_parts.append(f"color([0.30,0.31,0.32]) translate([{n(ux)},{n(uy)},{FP1}]) linear_extrude({USB_H}) offset(r=1.55,$fn=32) difference() {{ square([0.2,6.0],center=true); }}")
    cap_parts.append(f"color([0.02,0.02,0.02]) translate([{n(ux)},{n(uy)},{n(FP1 + USB_H - 0.1)}]) linear_extrude(0.2) offset(r=1.2,$fn=32) square([0.2,6.0],center=true);")
    # Servicefeld-Beschriftung: alle Texte linksbündig in einer Spalte, gleiche Größe
    px, py = fx(front["SW3"]["pos"][0]), fy(front["SW3"]["pos"][1])
    LX = px - 4.6          # endet vor der USB-Mulde
    for ref, lab in (("SW1", "BOOT"), ("SW2", "RESET")):
        X, Y = fx(front[ref]["pos"][0]), fy(front[ref]["pos"][1])
        cap_cuts.append(f"translate([{n(X)},{n(Y)},{ZF - 3}]) cylinder(d=1.6,h=4,$fn=24);")
        red = rot and lab == "RESET"
        cap_labels.append(txt(lab, 1.6, LX, Y + (0.35 if lab == "RESET" else 0), ZF, halign="left", col=C_RED if red else C_TXT))
        if red:
            cap_labels.append(f"color([{C_RED[0]},{C_RED[1]},{C_RED[2]}]) translate([{n(X)},{n(Y)},{ZF - INLAY}]) difference() {{ cylinder(d=2.8,h={INLAY + 0.02},$fn=40); translate([0,0,-1]) cylinder(d=1.7,h=3,$fn=32); }}")
    cap_labels.append(txt("USB", 1.6, LX, uy, ZF, halign="left"))
    cap_labels.append(txt("PROG", 1.6, LX, py - 4.3, ZF, halign="left"))
    # Kanalnummern, NETZ, HAND
    for i in range(12):
        x, y = leds[f"LED{3 + i}"]
        cap_labels.append(txt(str(i + 1), 2.3, fx(x), fy(y) + 3.3, ZF, font=FONTB))
    x, y = leds["LED1"]
    cap_labels.append(txt("NETZ", 2.0, fx(x), fy(y) + 3.3, ZF))
    x, y = leds["LED2"]
    cap_labels.append(txt("HAND", 2.0, fx(x), fy(y) + 3.3, ZF))   # über der Leuchte, in der Flucht von NETZ
    # Trennlinie Servicefeld
    sx = fx(13.6)
    for ya, yb in ((34.5, 27.2), (11.6, 1.5)):   # an der USB-Öffnung unterbrochen
        cap_labels.append(box(sx - 0.21, fy(ya), ZF - INLAY, sx + 0.21, fy(yb), ZF + 0.02, C_TXT))
    cap_labels += fenster
    # Titel
    t = cfg["titel"]
    if cfg.get("titel_x"):
        tx0 = hx(cfg["titel_x"])
        ty = (cap_y0 + cap_y1) / 2 + 3
    else:
        tx0 = fx(16.0)
        ty = fy(26.5)
    k = t.get("groesse", 1.0)
    cap_labels.append(txt("OpenKNX", 3.4 * k, tx0, ty - 0.7 * k, ZF, halign="left", valign="baseline", font=FONTB))
    cap_labels.append(txt(t["kuerzel"], 3.4 * k, tx0 + 24.0 * k, ty - 0.7 * k, ZF, halign="left", valign="baseline", font=FONTB, col=C_RED if rot else C_TXT))
    cap_labels.append(txt(t["zeile"], 2.1 * k, tx0, ty - 4.0 * k, ZF, halign="left"))

    teile(cfg, repo, W, cap_y0, cap_y1, cuts, parts, labels, cap_cuts, cap_parts, cap_labels, keys, fx, fy, rot, schacht, fh)
    if "--bilder" in sys.argv:
        bilder(repo / "gehaeuse", cfg["kuerzel"])


def bilder(gdir, k):
    """Ansichten für README und Doku (OpenSCAD über xvfb-run): Front, schräg, Explosion"""
    from PIL import Image, ImageChops
    out = gdir / "bilder"
    out.mkdir(exist_ok=True)
    views = [(f"{k}_Gehaeuse.scad", f"{k}_vorn.png", "0,0,0,0,0,0,400", "ortho"),
             (f"{k}_Gehaeuse.scad", f"{k}_schraeg.png", "0,0,0,40,0,20,400", "perspective"),
             (f"{k}_Gehaeuse_Explosion.scad", f"{k}_explosion.png", "0,0,0,60,0,30,600", "perspective")]
    for src, dst, cam, proj in views:
        raw = out / ("_" + dst)
        subprocess.run(["xvfb-run", "-a", "-s", "-screen 0 3200x2400x24", "openscad", "-o", str(raw), "--imgsize=2800,1800",
                        "--colorscheme=Tomorrow", f"--camera={cam}", "--viewall", "--autocenter", f"--projection={proj}",
                        str(gdir / src)], check=True, capture_output=True)
        im = Image.open(raw).convert("RGB")
        bg = Image.new("RGB", im.size, im.getpixel((0, 0)))
        bb = ImageChops.difference(im, bg).getbbox()
        m = 60
        im = im.crop((max(bb[0] - m, 0), max(bb[1] - m, 0), min(bb[2] + m, im.width), min(bb[3] + m, im.height)))
        im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(out / dst)
        raw.unlink()
        print("Bild:", out / dst)


def teile(cfg, repo, W, cap_y0, cap_y1, cuts, parts, labels, cap_cuts, cap_parts, cap_labels, keys, fx, fy, rot, schacht, fh):
    """Druckteile: Unterteil, Klemmenblende oben/unten, Frontkappe, Tasten, Riegel – dazu Schrift weiß/rot je Teil"""
    import re
    J = " ".join
    G0, G1 = H / 2 - 17.75, H / 2 + 17.75     # Hutschiene TH35 (Mitte des Gehäuses)
    RAIL = 7.6                                 # Tiefe der Schienennut = Oberkante Schiene
    ZT = 42.0                                  # Oberkante Unterteil = Unterseite Blenden
    WL = 2.0                                   # Wandstärke Unterteil
    WO = 1.65                                  # Wand ab der Basisplatine aufwärts: 0,35 mm Luft rundum für die Platine
    # Lage der Riegel; "riegel" in gehaeuse.json, wenn unter der Platine ein hohes Bauteil im Weg ist
    latches = cfg.get("riegel") or ([W / 2] if W < 150 else [W / 4, 3 * W / 4])

    def ycoord(sx):
        m = re.search(r"translate\(\[([-\d.]+),([-\d.]+)", sx)
        return float(m.group(2)) if m else 0.0

    def is_red(sx):
        return f"{C_RED[0]},{C_RED[1]},{C_RED[2]}" in sx

    t_bo = [l for l in labels if ycoord(l) > cap_y1]
    t_bu = [l for l in labels if ycoord(l) < cap_y0]
    groups = {"kappe": cap_labels, "blende_oben": t_bo, "blende_unten": t_bu}

    def snap_arm(xside, yc, z0, z1, zc):
        """Rastarm innen an der Seitenwand (x = WO), Nase nach außen in ein Fenster der Wand; Einführschräge unten"""
        if xside == 0:
            arm = box(WO + 0.2, yc - 3, z0, WO + 1.4, yc + 3, z1)
            nose = (f"hull() {{ translate([{n(WO + 0.2)},{n(yc - 3)},{n(zc - 2.4)}]) cube([0.01,6,0.01]); "
                    f"translate([{n(WO - 0.7)},{n(yc - 3)},{n(zc)}]) cube([0.9,6,0.01]); translate([{n(WO + 0.2)},{n(yc - 3)},{n(zc)}]) cube([0.01,6,0.01]); }}")
        else:
            arm = box(W - WO - 1.4, yc - 3, z0, W - WO - 0.2, yc + 3, z1)
            nose = (f"hull() {{ translate([{n(W - WO - 0.21)},{n(yc - 3)},{n(zc - 2.4)}]) cube([0.01,6,0.01]); "
                    f"translate([{n(W - WO - 0.2)},{n(yc - 3)},{n(zc)}]) cube([0.9,6,0.01]); translate([{n(W - WO - 0.21)},{n(yc - 3)},{n(zc)}]) cube([0.01,6,0.01]); }}")
        win = box(-1 if xside == 0 else W - WO - 0.1, yc - 3.4, zc - 2.6, WO + 0.1 if xside == 0 else W + 1, yc + 3.4, zc + 0.2)
        return arm + " " + nose, win

    # ------------------------------------------------ Frontkappe (Wanne, Front auf dem Druckbett)
    # Rastarme neben dem oberen Ende der Buchse X1 (links sitzt sie 3,5 mm von der Außenwand und liesse dem Arm keinen Federweg)
    kc = fy(9.5)
    k_arms, k_wins = zip(*[snap_arm(xs, kc, 33.0, ZT + 1.0, 35.5) for xs in (0, 1)])
    # Arm mit der Kappenwand verbinden: Sockel unter der Frontplatine, zur Wand hin 45° angeschrägt (stützfrei)
    k_fuss = []
    for x0, sg in ((KW - 0.3, 1), (W - KW + 0.3, -1)):
        x1 = WO + 1.4 if sg > 0 else W - WO - 1.4
        a_, b_ = sorted((x0, x1))
        c_, d_ = sorted((x0, x0 + sg * 0.35))
        k_fuss.append(f"hull() {{ {box(a_, kc - 3, ZT + 0.01, b_, kc + 3, ZT + 3.2)} {box(c_, kc - 3, ZT, d_, kc + 3, ZT + 5.2)} }}")
    # Halter für die Frontplatine an den langen Wänden: vorne Anschlag, hinten Rastnase mit 45°-Flanken
    halter = []
    for yp, sg in ((0.0, 1), (fh, -1)):               # Oberkante / Unterkante der Platine; sg zeigt in die Platine
        Yw = cap_y1 - KW + 0.3 if sg > 0 else cap_y0 + KW - 0.3
        yb = lambda d: fy(yp + sg * d)                 # d = Maß ab Platinenkante nach innen
        for xp in cfg.get("halter", [22.0, 45.2, 70.5, 90.8]):
            X = fx(xp)
            def q(d, z0, z1, w=6.0):
                ya, yc_ = sorted((Yw, yb(d)))
                return box(X - w / 2, ya, z0, X + w / 2, yc_, z1)
            halter.append(q(-0.2, FP0 - 3.2, ZF - KW + 0.1))
            halter.append(q(0.7, FP1 + 0.1, ZF - KW + 0.1))
            halter.append(f"hull() {{ {q(-0.2, FP0 - 2.6, FP0 + 0.1)} {q(0.45, FP0 - 0.9, FP0 - 0.55)} }}")
    kappe = (f"union() {{ difference() {{ union() {{ difference() {{ {chamfer_box(0, cap_y0, ZT, W, cap_y1, ZF, 1.2, C_CAP)} "
             f"translate([{KW},{n(cap_y0 + KW)},{ZT - 1}]) cube([{n(W - 2 * KW)},{n(cap_y1 - cap_y0 - 2 * KW)},{n(ZF - KW - ZT + 1)}]); }} {J(schacht)} }} "
             f"{J(cap_cuts)} {J(cap_labels)} }} {J(k_arms)} {J(k_fuss)} {J(halter)} }}")
    # ------------------------------------------------ Klemmenblenden (Sichtseite auf dem Druckbett)
    def blende(y0, y1):
        yc = (y0 + y1) / 2
        arms, wins = zip(*[snap_arm(xs, yc, 34.0, ZT + 0.5, 36.5) for xs in (0, 1)])
        # Rand innen an den Seitenwänden, unten bis knapp über die Platine: hält die Basis
        rims = [box(WO + 0.2, max(y0 + 1, WO + 0.3), ZB + PT + 0.2, WO + 1.5, min(y1 - 1, H - WO - 0.3), ZT + 0.5),
                box(W - WO - 1.5, max(y0 + 1, WO + 0.3), ZB + PT + 0.2, W - WO - 0.2, min(y1 - 1, H - WO - 0.3), ZT + 0.5)]
        body = (f"difference() {{ intersection() {{ {chamfer_box(0, 0, ZT, W, H, ZS, 0.8, C_CAP)} {box(-1, y0, ZT - 30, W + 1, y1, ZS + 1)} }} }}")
        return body, arms, wins, rims
    bo = blende(cap_y1, H)
    bu = blende(0, cap_y0)
    def blende_scad(b, lab):
        body, arms, wins, rims = b
        return f"difference() {{ union() {{ {body} {J(arms)} {J(rims)} }} {J(cuts)} {J(lab)} }}"
    # ------------------------------------------------ Unterteil (Rücken auf dem Druckbett)
    wall = (f"difference() {{ {box(0, 0, 0, W, H, ZT)} {box(WL, WL, WL, W - WL, H - WL, ZT + 1)} {box(WO, WO, ZB, W - WO, H - WO, ZT + 1)} }}")
    rail = [box(0, G0 - 2, 0, W, G0, RAIL + 2), box(0, G1, 0, W, G1 + 2, RAIL + 2), box(0, G0, RAIL, W, G1, RAIL + 2)]
    # fester Haken oben: hält die obere Schienenkante, unten 35°-Schräge (stützfrei)
    hook = (f"hull() {{ {box(0, G1 - 0.01, 2.0, W, G1, RAIL - 1.3)} {box(0, G1 - 2.4, RAIL - 2.3, W, G1, RAIL - 1.3)} }}")
    # Auflageleisten für die Basis, unten 45° angeschrägt (stützfrei)
    ledges = [f"hull() {{ {box(x0, WL, ZB - 0.8, x0 + 2.5, H - WL, ZB)} {box(xw, WL, ZB - 3.4, xw + 0.1, H - WL, ZB)} }}"
              for x0, xw in ((WL, WL - 0.1), (W - WL - 2.5, W - WL))]
    # Auflageleisten dort aussparen, wo Lötstellen oder Bauteile unter der Platine liegen (sonst läge die Platine schief)
    frei = []
    base, bw, bh = load(repo / cfg["platine"])
    XO, YO = (W - bw) / 2, (H - bh) / 2
    for f in base.values():
        for x0, y0, x1, y1 in f["tief"]:
            a, b_ = XO + x0 - 0.4, XO + x1 + 0.4
            if a < WL + 2.5 or b_ > W - WL - 2.5:
                frei.append(box(max(a, WL), H - YO - y1 - 0.4, ZB - 3.5, min(b_, W - WL), H - YO - y0 + 0.4, ZB + 0.1))
    ledges = [f"difference() {{ union() {{ {J(ledges)} }} {J(frei)} }}"]
    lat_add, lat_cut, riegel = [], [], []
    for xc in latches:
        lat_add.append(box(xc - 12, WL, 0, xc + 12, G0, RAIL))
        lat_cut.append(box(xc - 6.3, -1, 2.0, xc + 6.3, G0 + 1, 5.6))               # Führung des Riegels
        lat_cut.append(box(xc - 10.2, 5.5, 2.0, xc + 10.2, 16.5, 5.6))              # Raum der Federarme
        lat_cut.append(box(xc - 6.3, G0 - 3, 2.0, xc + 6.3, G0 + 1, RAIL + 0.1))     # Durchgang der Riegelnase
        # Riegel: Körper, Nase mit Einführschräge, Federarme, Griff zum Ziehen mit dem Finger
        r = [box(xc - 6, -3, 2.3, xc + 6, G0, 5.3),
             f"hull() {{ {box(xc - 6, G0 - 0.01, 2.3, xc + 6, G0, RAIL - 1.15)} {box(xc - 6, G0, RAIL - 1.16, xc + 6, G0 + 2.4, RAIL - 1.15)} }}",
             box(xc - 6, -7, 2.3, xc + 6, -3, 5.3), box(xc - 6, -7, 2.3, xc + 6, -5.4, 9.0)]
        for sgn in (-1, 1):
            r.append(f"hull() {{ translate([{n(xc + sgn * 5.5)},14,2.3]) cylinder(d=1.0,h=3,$fn=16); translate([{n(xc + sgn * 9.4)},6.2,2.3]) cylinder(d=1.0,h=3,$fn=16); }}")
            r.append(f"translate([{n(xc + sgn * 9.4)},6.2,2.3]) cylinder(d=1.6,h=3,$fn=16);")
        riegel.append(f"union() {{ {J(r)} }}")
    groove = box(-1, G0, -1, W + 1, G1, RAIL)
    # Lüftungsschlitze unter der Basisplatine in der oberen und unteren Wand (1,6 mm breit, von vorne nicht sichtbar)
    schlitze = []
    if cfg.get("lueftung", True):
        x = 9.0
        while x < W - 8:
            schlitze.append(box(x, H - WL - 1, 11.0, x + 1.6, H + 1, 17.5))
            if all(abs(x + 0.8 - xc) > 14 for xc in latches):
                schlitze.append(box(x, -1, 11.0, x + 1.6, WL + 1, 17.5))
            x += 5.0
    unterteil = (f"union() {{ difference() {{ union() {{ {wall} {J(rail)} {J(lat_add)} {J(ledges)} }} {groove} {J(lat_cut)} {J(cuts)} "
                 f"{J(k_wins)} {J(bo[2])} {J(bu[2])} {J(schlitze)} }} {hook} }}")
    # ------------------------------------------------ Tasten (Stößel), Unterkante auf dem Taster der Front
    ZK0 = FP1 + TAST_H + 0.2
    ZKR = ZF - KW - 0.3          # Kragen beginnt 0,3 mm hinter der Front, vorne 45° (Druck mit der Sichtseite auf dem Bett)
    tasten = []
    for ref, (x, y) in keys.items():
        X, Y = fx(x), fy(y)
        tasten.append((ref, f"translate([{n(X)},{n(Y)},0]) union() {{ translate([0,0,{n(ZK0)}]) cylinder(d=4.4,h={n(ZF + 0.2 - ZK0)},$fn=48); "
                            f"translate([0,0,{n(ZF + 0.19)}]) cylinder(d1=4.4,d2=3.8,h=0.31,$fn=48); "
                            f"translate([0,0,{n(ZKR - 1.75)}]) cylinder(d=5.9,h=1.0,$fn=48); "
                            f"translate([0,0,{n(ZKR - 0.76)}]) cylinder(d1=5.9,d2=4.4,h=0.76,$fn=48); }}"))

    # ------------------------------------------------ Isolierhaube (wird auf ein Bauteil der Basis gesteckt, Deckel aufs Bett)
    haube, ZH = None, 0.0
    ih = cfg.get("isolierhaube")
    if ih:
        kx0, ky0, kx1, ky1 = ih["koerper"]
        lu, wd, dk, sz = ih.get("luft", 0.15), ih.get("wand", 1.0), ih.get("deckel", 1.0), ih.get("schuerze", 8.0)
        seiten = ih.get("seiten", ["links", "rechts", "oben", "unten"])
        ZR = ZB + PT + ih["hoehe"]                    # Oberkante des Bauteils
        ZH = ZR + dk                                  # Oberkante der Haube
        ix0, ix1 = XO + kx0 - lu, XO + kx1 + lu       # Innenmaß (Gehäusekoordinaten)
        iy0, iy1 = H - YO - ky1 - lu, H - YO - ky0 + lu
        ax0 = ix0 - (wd if "links" in seiten else 0)
        ax1 = ix1 + (wd if "rechts" in seiten else 0)
        ay0 = iy0 - (wd if "unten" in seiten else 0)
        ay1 = iy1 + (wd if "oben" in seiten else 0)
        sch = [box(ax0, ay0, ZR, ax1, ay1, ZH)]
        if "links" in seiten:
            sch.append(box(ax0, ay0, ZR - sz, ix0, ay1, ZH))
        if "rechts" in seiten:
            sch.append(box(ix1, ay0, ZR - sz, ax1, ay1, ZH))
        if "unten" in seiten:
            sch.append(box(ax0, ay0, ZR - sz, ax1, iy0, ZH))
        if "oben" in seiten:
            sch.append(box(ax0, iy1, ZR - sz, ax1, ay1, ZH))
        haube = f"union() {{ {J(sch)} }}"

    k = cfg["kuerzel"]
    gdir = repo / "gehaeuse"
    # Ansicht (zusammengebaut) und Druckdatei mit Auswahl über teil=…
    def colw(sx, c):
        return f"color([{c[0]},{c[1]},{c[2]}]) {sx}"
    asm = ["// erzeugt von common/werkzeuge/gehaeuse.py – nicht von Hand ändern", "$fn=32;",
           colw(unterteil, C_BODY), colw(blende_scad(bo, t_bo), C_CAP), colw(blende_scad(bu, t_bu), C_CAP), colw(kappe, C_CAP)]
    asm += [colw(r, C_BODY) for r in riegel]
    asm += parts + labels + cap_labels
    asm += [colw(t, C_RED if (rot and ref == "SW3") else C_KEY) for ref, t in tasten]
    asm += [p for p in cap_parts if "h=0.34" in p or "linear_extrude" in p]   # Lichtpunkte, USB-Buchse
    if haube:
        asm.append(colw(haube, C_WIN))
    (gdir / f"{k}_Gehaeuse.scad").write_text("\n".join(asm) + "\n", encoding="utf-8")
    # Explosionsdarstellung
    tb = [l for l in labels]
    ex = ["$fn=32;", colw(unterteil, C_BODY)]
    ex += [f"translate([0,-14,0]) {colw(r, C_BODY)}" for r in riegel]
    ex += [f"translate([0,0,22]) {{ {colw(blende_scad(bo, t_bo), C_CAP)} {colw(blende_scad(bu, t_bu), C_CAP)} {J(tb)} }}"]
    ex += [f"translate([0,0,48]) {{ {colw(kappe, C_CAP)} {J(cap_labels)} }}"]
    ex += [f"translate([0,0,36]) {colw(t, C_RED if ref == 'SW3' else C_KEY)}" for ref, t in tasten]
    if haube:
        ex.append(f"translate([0,0,30]) {colw(haube, C_WIN)}")
    ex += parts
    (gdir / f"{k}_Gehaeuse_Explosion.scad").write_text("\n".join(ex) + "\n", encoding="utf-8")

    flipK = f"translate([0,0,{ZF}]) rotate([180,0,0])"
    flipB = f"translate([0,0,{ZS}]) rotate([180,0,0])"
    def lab(g, red):
        return J([l for l in groups[g] if is_red(l) == red]) or "cube(0.001);"
    druck = {
        "unterteil": unterteil,
        "riegel": f"translate([0,0,-2.3]) union() {{ {J(riegel)} }}",
        "kappe": f"{flipK} union() {{ {kappe} }}",
        "kappe_weiss": f"{flipK} union() {{ {lab('kappe', False)} }}",
        "kappe_rot": f"{flipK} union() {{ {lab('kappe', True)} }}",
        "blende_oben": f"{flipB} union() {{ {blende_scad(bo, t_bo)} }}",
        "blende_oben_weiss": f"{flipB} union() {{ {lab('blende_oben', False)} }}",
        "blende_oben_rot": f"{flipB} union() {{ {lab('blende_oben', True)} }}",
        "blende_unten": f"{flipB} union() {{ {blende_scad(bu, t_bu)} }}",
        "blende_unten_weiss": f"{flipB} union() {{ {lab('blende_unten', False)} }}",
        "blende_unten_rot": f"{flipB} union() {{ {lab('blende_unten', True)} }}",
        "tasten": f"translate([0,0,{n(ZF + 0.5)}]) rotate([180,0,0]) union() {{ {J(t for r, t in tasten if r != 'SW3')} }}",
        "taste_prog_rot": f"translate([0,0,{n(ZF + 0.5)}]) rotate([180,0,0]) {[t for r, t in tasten if r == 'SW3'][0]}",
    }
    if haube:
        druck["isolierhaube"] = f"translate([0,0,{n(ZH)}]) rotate([180,0,0]) {haube}"
    lines = ["// Druckteile – openscad -D 'teil=\"kappe\"' -o datei.stl … ; erzeugt von common/werkzeuge/gehaeuse.py", 'teil = "kappe";', "$fn=32;"]
    for name, geo in druck.items():
        lines.append(f'if (teil == "{name}") {{ {geo} }}')
    (gdir / f"{k}_Gehaeuse_Druck.scad").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("geschrieben:", gdir / f"{k}_Gehaeuse.scad", "und _Druck.scad", f"Breite {W} mm")
    return list(druck)


if __name__ == "__main__":
    main()
