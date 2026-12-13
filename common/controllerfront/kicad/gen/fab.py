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
                "Bottom" if fp.IsFlipped() else "Top", "%.1f" % (fp.GetOrientationDegrees() % 360)])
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
