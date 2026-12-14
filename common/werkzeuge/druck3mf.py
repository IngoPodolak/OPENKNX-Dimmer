#!/usr/bin/env python3
"""Druckdateien als 3MF: je Druckteil EINE Datei, Grundkörper und eingelegte Schrift als Teile eines Objekts.

Aufruf:  python3 druck3mf.py <repo>/gehaeuse <Kürzel>
Liest <Kürzel>_Gehaeuse_Druck.scad, erzeugt die Teilkörper mit OpenSCAD und schreibt nach gehaeuse/druck/:
  <Kürzel>_unterteil.3mf, _riegel.3mf, _kappe.3mf, _blende_oben.3mf, _blende_unten.3mf, _tasten.3mf
Jede Datei enthält ein Objekt mit mehreren Teilen (schwarz, weiß, rot). Der Slicer lädt es als ein Objekt;
die Farben sind vorbelegt und lassen sich den Filamenten zuordnen.
"""
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import trimesh

FARBE = {"schwarz": "#1A1A1AFF", "weiss": "#F5F5F5FF", "rot": "#C81E1EFF"}
TEILE = {
    "unterteil": [("unterteil", "schwarz")],
    "riegel": [("riegel", "schwarz")],
    "kappe": [("kappe", "schwarz"), ("kappe_weiss", "weiss"), ("kappe_rot", "rot")],
    "blende_oben": [("blende_oben", "schwarz"), ("blende_oben_weiss", "weiss"), ("blende_oben_rot", "rot")],
    "blende_unten": [("blende_unten", "schwarz"), ("blende_unten_weiss", "weiss"), ("blende_unten_rot", "rot")],
    "tasten": [("tasten", "schwarz"), ("taste_prog_rot", "rot")],
}


def mesh(scad, teil, tmp):
    out = Path(tmp) / f"{teil}.stl"
    subprocess.run(["openscad", "-D", f'teil="{teil}"', "-o", str(out), str(scad)], check=True, capture_output=True)
    if out.stat().st_size < 3000:      # leerer Platzhalter (Teil ohne diese Farbe)
        return None
    m = trimesh.load(out, force="mesh")
    return m if len(m.faces) else None


def schreibe_3mf(pfad, name, koerper):
    names = list(FARBE)
    xml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<model unit="millimeter" xml:lang="de-DE" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">',
           f'<metadata name="Title">{name}</metadata>', '<resources>',
           '<basematerials id="1">' + "".join(f'<base name="{n}" displaycolor="{FARBE[n]}"/>' for n in names) + '</basematerials>']
    for i, (teil, farbe, m) in enumerate(koerper, start=2):
        v = "".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in m.vertices)
        t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
        xml.append(f'<object id="{i}" name="{teil}" type="model" pid="1" pindex="{names.index(farbe)}">'
                   f'<mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>')
    top = len(koerper) + 2
    xml.append(f'<object id="{top}" name="{name}" type="model"><components>'
               + "".join(f'<component objectid="{i}"/>' for i in range(2, top)) + '</components></object>')
    xml += ['</resources>', f'<build><item objectid="{top}"/></build>', '</model>']
    ct = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(pfad, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", "\n".join(xml))


def main():
    gdir, k = Path(sys.argv[1]), sys.argv[2]
    scad = gdir / f"{k}_Gehaeuse_Druck.scad"
    out = gdir / "druck"
    out.mkdir(exist_ok=True)
    for f in out.glob("*.3mf"):
        f.unlink()
    with tempfile.TemporaryDirectory() as tmp:
        for datei, teile in TEILE.items():
            koerper = []
            for teil, farbe in teile:
                m = mesh(scad, teil, tmp)
                if m is not None:
                    koerper.append((teil, farbe, m))
            # gemeinsam aufs Bett: tiefster Punkt aller Teile auf z = 0, Mitte auf den Ursprung
            lo = np.min([m.bounds[0] for _, _, m in koerper], axis=0)
            hi = np.max([m.bounds[1] for _, _, m in koerper], axis=0)
            shift = [-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]]
            for _, _, m in koerper:
                m.apply_translation(shift)
            schreibe_3mf(out / f"{k}_{datei}.3mf", f"{k} {datei}", koerper)
            print(f"{k}_{datei}.3mf:", ", ".join(f"{t} ({f})" for t, f, _ in koerper))


if __name__ == "__main__":
    main()
