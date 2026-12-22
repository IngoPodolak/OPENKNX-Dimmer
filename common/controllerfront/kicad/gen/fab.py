"""Fertigungsdaten für JLCPCB: fab.py <projektordner>  ->  <projektordner>/fertigung/
Gerber + Bohrdaten (ZIP), BOM und CPL im JLCPCB-Format. THT-Teile (NanoBCU, X1) stehen in der BOM,
werden aber selbst gelötet (Spalte 'Bestückung')."""
import sys, os, csv, subprocess, zipfile, glob, collections
import pcbnew

P = sys.argv[1].rstrip("/")
N = os.path.basename(P)
B = os.path.join(P, N + ".kicad_pcb")
OUT = os.path.join(P, "fertigung")
G = os.path.join(OUT, "gerber")
os.makedirs(G, exist_ok=True)
for f in glob.glob(G + "/*"):
    os.remove(f)
layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "-l", layers, "--subtract-soldermask", "-o", G + "/", B],
               check=True, capture_output=True)
subprocess.run(["kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
                "--generate-map", "--map-format", "gerberx2", "-o", G + "/", B], check=True, capture_output=True)
zp = os.path.join(OUT, N + "_gerber.zip")
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(glob.glob(G + "/*")):
        z.write(f, os.path.basename(f))

# Drehwinkel für JLCPCB. Die Bestückung richtet sich nach dem Lötbild der JLC-Bibliothek (EasyEDA), nicht nach KiCad.
# 1. Bauteile auf der Rückseite: Winkel an der Y-Achse spiegeln (180 - Winkel), wie es JLCPCB erwartet.
# 2. Korrektur je Bauteil: um so viel ist das JLC-Lötbild gegen das KiCad-Lötbild verdreht (Pin 1 verglichen,
#    ermittelt aus den EasyEDA-Lötbildern der LCSC-Nummern). Nicht aufgeführte Teile brauchen keine Korrektur
#    (geprüft: RP2040, WS2812B-2020, B5819W, LED 0603, Quarz, USB-C, Taster).
#    Bewusst je LCSC-Nummer und nicht je Bauform: die üblichen Tabellen "je Bauform" (QFN 270, SOT-23 -90, LED +90)
#    stimmen hier für drei Teile nicht mit dem JLC-Lötbild überein: RP2040 (C2040) und WS2812B-2020 (C52917434) liegen im
#    JLC-Lötbild genauso wie in KiCad (keine Korrektur), der SN74AHCT1G125 (C7484) ist gegenüber den anderen SOT-23
#    um weitere 90 Grad gedreht. Nachprüfen: easyeda2kicad --lcsc_id <Nr> --footprint, Lage von Pad 1 vergleichen.
ROT_JLC = {
    "C82942": 270,   # ME6211C33 (SOT-23-5)
    "C7519": 270,    # USBLC6-2SC6 (SOT-23-6)
    "C124886": 270,  # DS2484R (SOT-23-6)
    "C7484": 180,    # SN74AHCT1G125DBVR (SOT-23-5, JLC-Lötbild anders gedreht als beim ME6211)
    "C97521": 270,   # W25Q128JVS (SOIC-8)
    "C5613": 270,    # 74HC165D (SOIC-16)
}


def jlc_rotation(fp, lcsc):
    rot = fp.GetOrientationDegrees() % 360
    if fp.IsFlipped():
        rot = (180 - rot) % 360
    return (rot + ROT_JLC.get(lcsc, 0)) % 360


b = pcbnew.LoadBoard(B)
THT = {"NanoBCU2", "X1 zur Basis"}
groups = collections.OrderedDict()
cpl = []
for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
    ref = fp.GetReference()
    if ref.startswith("H") or ref.startswith("TP"):
        continue
    v = fp.GetValue()
    fpn = fp.GetFPID().GetLibItemName().wx_str()
    lcsc = fp.GetProperty("LCSC") if fp.HasProperty("LCSC") else ""
    tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads()) and not any(p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD for p in fp.Pads())
    key = (fpn, lcsc, tht)
    groups.setdefault(key, []).append((ref, v))
    if tht:
        continue
    pos = fp.GetPosition()
    cpl.append([ref, "%.3f" % pcbnew.ToMM(pos.x), "%.3f" % -pcbnew.ToMM(pos.y),
                "Bottom" if fp.IsFlipped() else "Top", "%.1f" % jlc_rotation(fp, lcsc)])
with open(os.path.join(OUT, N + "_BOM_JLCPCB.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Bestückung"])
    for (fpn, lcsc, tht), items in groups.items():
        vals = sorted({v for r, v in items})
        v = vals[0] if len(vals) == 1 else fpn
        w.writerow([v, ",".join(r for r, x in items), fpn, lcsc, "selbst löten (THT)" if tht else "JLCPCB"])
with open(os.path.join(OUT, N + "_CPL_JLCPCB.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    w.writerows(cpl)
missing = [(fpn) for (fpn, l, tht), r in groups.items() if not l and not tht]
print("ok", zp, "Positionen:", len(groups), "ohne LCSC-Nummer:", len(missing))
for m in missing:
    print("   ", m)
# Gegenprobe mit der Bauteil-Bibliothek von JLCPCB (Drehung, Lage, passt das Teil auf die Pads?)
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "werkzeuge", "cpl_pruefen.py")
subprocess.run([sys.executable, W, B, os.path.join(OUT, N + "_BOM_JLCPCB.csv"), os.path.join(OUT, N + "_CPL_JLCPCB.csv")])
