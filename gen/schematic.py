"""Schaltplan-PDF + Regelprüfung (ERC-light) aus der Netzliste design.py.

Pinnamen kommen aus den Herstellersymbolen der JLC/EasyEDA-Bibliothek (easyeda2kicad, lib/symbole/lib.kicad_sym),
damit Pin-Nummer -> Funktion unabhängig von der Netzliste geprüft werden kann.
"""
import re, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import schemdraw
import schemdraw.elements as E
from design import parts

SYM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib", "symbole", "lib.kicad_sym")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "")

# ---------------------------------------------------------------- Herstellersymbole lesen
def load_symbols(path):
    t = open(path).read()
    res = {}
    for m in re.finditer(r'\n  \(symbol "([^"]+)"', t):
        s = m.start() + 1
        d = 0
        for j in range(s, len(t)):
            if t[j] == "(":
                d += 1
            elif t[j] == ")":
                d -= 1
                if d == 0:
                    break
        blk = t[s:j + 1]
        lc = re.search(r'"LCSC Part"\s*"([^"]+)"', blk)
        if not lc:
            continue
        pins = {}
        for p in re.finditer(r'\(pin\s+(\w+)\s+\w+.*?\(name\s+"([^"]*)".*?\(number\s+"([^"]*)"', blk, re.S):
            pins[p.group(3)] = (p.group(2), p.group(1))
        res[lc.group(1)] = (m.group(1), pins)
    return res


SYMS = load_symbols(SYM)
for extra in ():
    if os.path.exists(extra):
        for k, v in load_symbols(extra).items():
            SYMS.setdefault(k, v)
# INA381 ist über die EasyEDA-Schnittstelle nicht abrufbar -> Pinbelegung laut TI-Datenblatt (DGS, VSSOP-10)
SYMS.setdefault("C1849466", ("INA381A3IDGSR (Datenblatt)", {
    "1": ("IN+", "input"), "2": ("VS", "power_in"), "3": ("ALERT", "open_collector"), "4": ("RESET", "input"),
    "5": ("GND", "power_in"), "6": ("NC", "no_connect"), "7": ("CMPREF", "input"), "8": ("CMPIN", "input"),
    "9": ("VOUT", "output"), "10": ("IN-", "input")}))

SUPPLY = {"+24V", "+12V", "+5V", "+3V3", "V24L", "BCU_3V3", "VBUS", "+1V1"}
GROUNDS = {"GND", "KNX-", "VIN-"}


def nets_of(board):
    n = collections.defaultdict(list)
    for ref, p in parts.items():
        if p["board"] != board:
            continue
        for pad, net in p["pins"].items():
            if net:
                n[net].append((ref, pad))
    return n


# ---------------------------------------------------------------- Prüfungen
def erc():
    rep = []
    for board in ("P", "F"):
        nets = nets_of(board)
        for net, conns in sorted(nets.items()):
            refs = {r for r, _ in conns}
            if len(conns) < 2:
                rep.append(("FEHLER", board, f"Netz {net} hat nur einen Anschluss: {conns}"))
            elif len(refs) < 2 and net not in SUPPLY | GROUNDS:
                rep.append(("Hinweis", board, f"Netz {net} verbindet nur Pins von {refs.pop()} (Brücke im Bauteil?)"))
    for ref, p in sorted(parts.items()):
        sym = SYMS.get(p["lcsc"])
        if not sym or len(p["pins"]) < 3:
            continue
        name, pins = sym
        for pad, net in p["pins"].items():
            if pad not in pins:
                rep.append(("FEHLER", p["board"], f"{ref}: Pad {pad} gibt es im Herstellersymbol {name} nicht"))
                continue
            pn, typ = pins[pad]
            up = pn.upper()
            if (up in ("GND", "VSS", "AGND", "PGND", "EP", "GND/EP") or up.startswith("GND")) and net not in GROUNDS:
                rep.append(("FEHLER", p["board"], f"{ref} Pin {pad} ({pn}) liegt an {net}, erwartet Masse"))
            if typ == "power_in" and not up.startswith("GND") and up not in ("VSS",) and net not in SUPPLY and net:
                rep.append(("Prüfen", p["board"], f"{ref} Pin {pad} ({pn}, Versorgung) liegt an {net}"))
            if up.startswith(("VCC", "VDD", "VS", "IOVDD", "DVDD", "VIN", "VREG", "VBUS")) and net not in SUPPLY:
                rep.append(("Prüfen", p["board"], f"{ref} Pin {pad} ({pn}) Versorgungsname, liegt an {net}"))
            if (up in ("NC", "DNC") or typ == "no_connect") and net:
                rep.append(("Prüfen", p["board"], f"{ref} Pin {pad} ist laut Symbol NC, hängt aber an {net}"))
        for pad, (pn, typ) in pins.items():
            if pad not in p["pins"] or not p["pins"][pad]:
                if typ in ("power_in",) or pn.upper().startswith(("VCC", "VDD", "IOVDD", "DVDD")):
                    rep.append(("FEHLER", p["board"], f"{ref} Versorgungspin {pad} ({pn}) offen"))
                elif typ not in ("no_connect",) and pn.upper() not in ("NC", "DNC"):
                    rep.append(("Info", p["board"], f"{ref} Pin {pad} ({pn}) unbeschaltet"))
    return rep


# ---------------------------------------------------------------- Zeichnen
def ic_page(pdf, ref, p, title):
    sym = SYMS.get(p["lcsc"])
    names = sym[1] if sym else {}
    pads = sorted(p["pins"].keys(), key=lambda s: (len(s), s))
    allp = sorted(set(pads) | set(names.keys()), key=lambda s: (int(re.sub(r"\D", "", s) or 0), s))
    n = len(allp)
    half = (n + 1) // 2
    left, right = allp[:half], allp[half:][::-1]
    h = max(half, 4) * 0.42 + 1.2
    fig, ax = plt.subplots(figsize=(11.69, 8.27))
    ax.set_xlim(0, 29.7)
    ax.set_ylim(0, 21.0)
    ax.axis("off")
    ax.text(0.8, 20.2, title, fontsize=13, weight="bold")
    ax.text(0.8, 19.5, f"{ref}  ·  {p['value']}  ·  {p['mpn']}  ·  LCSC {p['lcsc'] or '—'}  ·  "
                       f"{'Leistungsplatine' if p['board'] == 'P' else 'Frontplatine'}", fontsize=9)
    bx0, bx1 = 11.5, 18.2
    top = 10.5 + h / 2
    ax.add_patch(plt.Rectangle((bx0, top - h), bx1 - bx0, h, fill=False, lw=1.6))
    ax.text((bx0 + bx1) / 2, top + 0.3, (sym[0] if sym else p["value"]), ha="center", fontsize=9, weight="bold")
    step = (h - 1.0) / max(half - 1, 1) if half > 1 else 0
    for side, lst in (("L", left), ("R", right)):
        for k, pad in enumerate(lst):
            y = top - 0.5 - k * step
            pn = names.get(pad, ("", ""))[0]
            net = p["pins"].get(pad, "")
            if side == "L":
                ax.plot([bx0 - 1.2, bx0], [y, y], "k-", lw=1)
                ax.text(bx0 + 0.15, y, f"{pn}", va="center", fontsize=7)
                ax.text(bx0 - 0.15, y + 0.13, pad, ha="right", fontsize=6, color="#555")
                if net:
                    ax.text(bx0 - 1.3, y, net, ha="right", va="center", fontsize=8, color="#0b4fa0",
                            bbox=dict(boxstyle="larrow,pad=0.15", fc="#eef4ff", ec="#0b4fa0", lw=0.6))
                else:
                    ax.text(bx0 - 1.3, y, "×", ha="right", va="center", fontsize=9, color="#b00")
            else:
                ax.plot([bx1, bx1 + 1.2], [y, y], "k-", lw=1)
                ax.text(bx1 - 0.15, y, f"{pn}", ha="right", va="center", fontsize=7)
                ax.text(bx1 + 0.15, y + 0.13, pad, fontsize=6, color="#555")
                if net:
                    ax.text(bx1 + 1.3, y, net, va="center", fontsize=8, color="#0b4fa0",
                            bbox=dict(boxstyle="rarrow,pad=0.15", fc="#eef4ff", ec="#0b4fa0", lw=0.6))
                else:
                    ax.text(bx1 + 1.3, y, "×", va="center", fontsize=9, color="#b00")
    # zugehörige Passivbauteile (alle 2-Pin-Teile, die an Netzen dieses ICs hängen, ohne reine Versorgungsnetze)
    sig = {n for n in p["pins"].values() if n and n not in SUPPLY | GROUNDS}
    pas = [(r, q) for r, q in parts.items() if q["board"] == p["board"] and len(q["pins"]) <= 2
           and sig & set(q["pins"].values())]
    if pas:
        ax.text(0.8, 3.0, "Beschaltung an Signalnetzen:", fontsize=8, weight="bold")
        line = "   ".join(f"{r} {q['value']} ({'–'.join(q['pins'].values())})" for r, q in sorted(pas)[:14])
        import textwrap
        for k, l in enumerate(textwrap.wrap(line, 190)[:4]):
            ax.text(0.8, 2.4 - k * 0.5, l, fontsize=7)
    pdf.savefig(fig)
    plt.close(fig)


def drawing_page(pdf, title, build, note=""):
    fig, ax = plt.subplots(figsize=(11.69, 8.27))
    ax.axis("off")
    ax.set_title(title, loc="left", fontsize=13, weight="bold")
    d = schemdraw.Drawing(canvas=ax, show=False)
    d.config(fontsize=10, unit=2.5)
    build(d)
    d.draw(show=False)
    if note:
        fig.text(0.06, 0.04, note, fontsize=8, wrap=True)
    pdf.savefig(fig)
    plt.close(fig)


def page_input(d):
    d += E.Dot(open=True).label("J1 +24V (2×)", "left")
    d += E.Line().right(1.5)
    d += (n24 := E.Dot())
    d += E.Line().right(3)
    d += (n24b := E.Dot().label("+24V Ebene (In2)", "right"))
    d.push()
    d += E.Capacitor(polar=True).down().label("CB1, CB2\n2× 470 µF 35 V\nHybrid-Polymer", "right")
    d += (g1 := E.Dot())
    d.pop()
    d += E.Line().at(n24.center).down(1.0)
    d += E.Zener().down().label("D1 SMBJ30A\nTVS", "left")
    d += E.Line().down(1.0)
    d += (g0 := E.Dot().label("GND", "left"))
    d += E.Line().at(g0.center).right(3).to(g1.center)
    d += E.Line().at(g0.center).down(1.5)
    d += (qd := E.NFet(bulk=True).down().anchor("source").reverse().label("QV1 BSC010N04LS\nVerpolschutz", "left"))
    d += E.Line().at(qd.drain).down(1.0)
    d += E.Dot(open=True).label("J1 – (2×) = VIN-", "left")
    d += E.Line().at(qd.gate).right(2.5)
    d += (gt := E.Dot().label("VP_G", "top"))
    d += E.Resistor().up().label("RZ1 10k\nan +24V", "right")
    d += E.Line().at(gt.center).right(2.0)
    d += E.Zener().up().reverse().label("DZ1 12 V", "right")
    d += E.Line().at(gt.center).down(1.5)
    d += E.Resistor().down().label("RZ2 100k → GND", "right")


def page_channel(d):
    d += E.Dot(open=True).label("+24V (Klemme +)", "left")
    d += E.Line().right(2)
    d += (p24 := E.Dot())
    d += E.Line().right(2.5)
    d += E.Line().down(1.0)
    d += E.Diode().down().reverse().label("DFi SS54\nFreilauf", "right")
    d += (drn := E.Dot().label("DRi", "right"))
    d += E.Line().at(p24.center).down(1.0)
    d += E.RBox(w=1.6, h=0.8).down().label("LED-Streifen\n(extern)", "left")
    d += E.Dot(open=True).label("Klemme CHi", "left")
    d += E.Fuse().down().label("Fi Mini-Flachsich. 10 A", "left")
    d += (dr2 := E.Dot())
    d += E.Line().at(dr2.center).right(2.5).to(drn.center)
    d += E.Line().at(dr2.center).down(0.8)
    d += (q := E.NFet().down().anchor("drain").label("Qi BSC016N06NS\n60 V / 1,6 mΩ", "left"))
    d += (sh := E.Dot().at(q.source).label("SHi", "right"))
    d += E.Resistor().down().label("RSi 2 mΩ 2512\nKelvin", "left")
    d += E.Ground()
    d += E.Line().at(q.gate).left(1.2)
    d += E.Resistor().left().label("RGi 10 Ω", "top")
    d += E.RBox(w=2.4, h=1.2).left().label("UCC27524\n(½, 12 V)\nIN / EN", "top")
    d += E.Line().at(sh.center).right(4)
    d += E.RBox(w=2.6, h=1.4).right().label("INA381A3\nGain 100\nOUT→ADS7828\nALERT→EN", "top")


def main():
    rep = erc()
    with open(OUT + "ERC_Bericht.txt", "w") as fh:
        for lvl, b, msg in rep:
            fh.write(f"[{lvl}] {'Leistung' if b == 'P' else 'Front'}: {msg}\n")
    cnt = collections.Counter(l for l, _, _ in rep)
    with PdfPages(OUT + "Schaltplan_LED-Dimmer_12x.pdf") as pdf:
        # Deckblatt
        fig, ax = plt.subplots(figsize=(11.69, 8.27))
        ax.axis("off")
        ax.text(0.02, 0.92, "LED-Dimmer 12x · 24 V · KNX (OpenKNX)", fontsize=20, weight="bold")
        ax.text(0.02, 0.86, "Schaltplan aus der Netzliste (design.py) · Pinnamen aus den Herstellersymbolen (JLC/EasyEDA)",
                fontsize=10)
        blocks = [
            "Grundplatine (Basis) 101 × 86 mm, 6 Lagen, 1,6 mm, Kupfer außen und innen 2 oz",
            "  · Einspeisung 24 V: WAGO 2604-1104, TVS SMBJ30A, 2 × 470 µF 35 V Hybrid-Polymer",
            "  · Verpolschutz: N-MOSFET BSC010N04LS im Minuspfad, Gate 12 V über Z-Diode BZT52C12",
            "  · 12 Kanäle: Mini-Flachsicherung 10 A → MOSFET BSC016N06NS (60 V) → Shunt 2 mΩ,",
            "    Freilauf-Schottky 60 V 3 A (S-LMBR360FT1G) je Kanal",
            "  · Strommessung INA381A3 (Gain 100) je Kanal; Komparator-Ausgang sperrt den Treiber (Überstrom in Hardware)",
            "  · Gate-Treiber UCC27523 × 6 an 12 V (L78L12); 5 V Buck TPS560430, 3,3 V AMS1117, Referenz REF3025",
            "  · Basis-Controller STM32G0B1RBT6: PWM 16 bit und Messung (eigener ADC)",
            "  · Zur Front: SPI über Digitalisolator ISO6762F (ersatzweise ISO7762F), Stecker X1 2 × 7",
            "Controllerfront: Universal-Front 101 × 36 mm, 4 Lagen (eigener Schaltplan in common/controllerfront/kicad/)",
            "  · RP2040 + W25Q128, USB-C, NanoBCU V2 (KNX), DS2484 (1-Wire), 14 RGB-Lichtpunkte WS2812B-2020,",
            "    16 Taster über 2 × 74HC165. Die Seiten dieses PDFs zeigen nur die Grundplatine.",
            "",
            f"Regelprüfung: {cnt.get('FEHLER', 0)} Fehler · {cnt.get('Prüfen', 0)} zu prüfen · "
            f"{cnt.get('Hinweis', 0)} Hinweise · {cnt.get('Info', 0)} Info (Details: ERC_Bericht.txt)",
        ]
        for k, l in enumerate(blocks):
            ax.text(0.02, 0.78 - k * 0.042, l, fontsize=10.5)
        pdf.savefig(fig)
        plt.close(fig)
        order = []
        for ref, p in parts.items():
            if p["board"] == "P" and len(p["pins"]) > 3 and not re.match(r"^(J[3-6]|J10[12]|F\d|S\d|SW|MH)", ref):
                order.append(ref)
        seen = set()
        for ref in order:
            p = parts[ref]
            key = (p["lcsc"], p["board"])
            # gleiche Bauteile mit identischer Beschaltung nur einmal (Kanal 1 als Beispiel)
            if re.match(r"^(Q|UA|U1[0-5])\d+$", ref) and key in seen:
                continue
            seen.add(key)
            ic_page(pdf, ref, p, f"{ref} – {p['value']}")
        # Steckverbinder
        for ref in ("J1", "J2", "J5", "J6"):   # Front-Stecker stehen im Schaltplan der Universal-Front
            if ref in parts:
                ic_page(pdf, ref, parts[ref], f"{ref} – {parts[ref]['value']}")
    print(cnt)


if __name__ == "__main__":
    main()
