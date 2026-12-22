import pcbnew
"""JLCPCB-Fertigungsdaten: Gerber+Bohrdaten (ZIP), BOM und Bestückungsliste (CPL)."""
import sys, os, subprocess, csv, zipfile, shutil, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import parts

ROT_FIX = {  # bekannte Drehkorrekturen KiCad -> JLC für KiCad-Standardfootprints
    "Package_TO_SOT_SMD:SOT-223-3_TabPin2": 180,
    "Package_QFP:LQFP-64_10x10mm_P0.5mm": 270,  # JLC-Footprint: Pin 1 unten links, KiCad: links oben
}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout, r.stderr)
    return r


def export(pcb, board, name, outdir):
    os.makedirs(outdir, exist_ok=True)
    g = os.path.join(outdir, "gerber_tmp")
    shutil.rmtree(g, ignore_errors=True)
    os.makedirs(g)
    nl = pcbnew.LoadBoard(pcb).GetCopperLayerCount()
    inner = ",".join(f"In{k}.Cu" for k in range(1, nl - 1))
    layers = f"F.Cu,{inner},B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
    run(["kicad-cli", "pcb", "export", "gerbers", "--layers", layers, "--subtract-soldermask",
         "--no-x2", "--use-drill-file-origin", "-o", g + "/", pcb])
    run(["kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
         "--generate-map", "--map-format", "gerberx2", "-o", g + "/", pcb])
    z = os.path.join(outdir, f"{name}_Gerber.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(g)):
            zf.write(os.path.join(g, f), f)
    shutil.rmtree(g)

    # Bestückungsliste
    pos = os.path.join(outdir, "pos_tmp.csv")
    run(["kicad-cli", "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
         "--use-drill-file-origin", "-o", pos, pcb])
    rows = list(csv.DictReader(open(pos)))
    os.remove(pos)
    with open(os.path.join(outdir, f"{name}_CPL.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in rows:
            ref = r["Ref"]
            p = parts.get(ref)
            if not p or not p.get("lcsc"):
                continue
            rot = float(r["Rot"]) % 360
            if r["Side"] != "top":
                rot = (180 - rot) % 360      # Rückseite: JLCPCB erwartet den Winkel an der Y-Achse gespiegelt
            rot = (rot + ROT_FIX.get(p["fp"], 0)) % 360
            w.writerow([ref, f'{float(r["PosX"]):.3f}mm', f'{float(r["PosY"]):.3f}mm',
                        "Top" if r["Side"] == "top" else "Bottom", f"{rot:.1f}"])

    # Stückliste (gruppiert nach LCSC-Nummer)
    groups = {}
    dnp = []
    for ref, p in parts.items():
        if p["board"] != board:
            continue
        if not p["fp"] or not p["pins"] and "Mounting" in p["fp"]:
            continue
        key = (p["lcsc"], p["value"], p["fp"].split(":")[-1])
        if not p["lcsc"]:
            dnp.append((ref, p))
            continue
        groups.setdefault(key, []).append(ref)
    with open(os.path.join(outdir, f"{name}_BOM.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "MPN", "Qty"])
        for (lc, val, fp), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
            mpn = parts[refs[0]]["mpn"]
            w.writerow([val, ",".join(refs), fp, lc, mpn, len(refs)])
    return z, dnp


if __name__ == "__main__":
    pcb, board, name, out = sys.argv[1:5]
    z, dnp = export(pcb, board, name, out)
    print(z)
    # Drehung und Lage gegen die Bauteil-Bibliothek von JLCPCB prüfen und berichtigen
    werkzeug = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common", "werkzeuge", "cpl_pruefen.py")
    subprocess.run([sys.executable, werkzeug, pcb, os.path.join(out, f"{name}_BOM.csv"), os.path.join(out, f"{name}_CPL.csv")])
    for ref, p in dnp:
        print("ohne LCSC:", ref, p["value"], p["mpn"], p["note"])
