#!/usr/bin/env python3
"""Druckdateien als 3MF: je Druckteil EINE Datei, Grundkörper und eingelegte Schrift als Teile eines Objekts.

Aufruf:  python3 druck3mf.py <repo>/gehaeuse <Kürzel>
Liest <Kürzel>_Gehaeuse_Druck.scad, erzeugt die Teilkörper mit OpenSCAD und schreibt nach gehaeuse/druck/:
  <Kürzel>_unterteil.3mf, _riegel.3mf, _kappe.3mf, _blende_oben.3mf, _blende_unten.3mf, _tasten.3mf
  und _isolierhaube.3mf, falls das Gerät eine Isolierhaube hat
Jede Datei enthält ein Objekt mit mehreren Teilen im Aufbau von Bambu Studio/OrcaSlicer: Grundkörper auf Filament 1
(schwarz), Schrift auf Filament 2 (weiß), Akzente auf Filament 3 (rot).
"""
import re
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
    "isolierhaube": [("isolierhaube", "schwarz")],   # nur wenn das Gerät eine hat (gehaeuse.json "isolierhaube")
}


def mesh(scad, teil, tmp):
    out = Path(tmp) / f"{teil}.stl"
    subprocess.run(["openscad", "-D", f'teil="{teil}"', "-o", str(out), str(scad)], check=True, capture_output=True)
    if out.stat().st_size < 3000:      # leerer Platzhalter (Teil ohne diese Farbe)
        return None
    m = trimesh.load(out, force="mesh")
    return m if len(m.faces) else None


def schreibe_3mf(pfad, name, koerper):
    """3MF im Aufbau von Bambu Studio / OrcaSlicer: ein Objekt, je Farbe ein Teil (eigene Teildatei),
    Teile mit Filament 1 = schwarz, 2 = weiß, 3 = rot. Andere Slicer lesen die Geometrie ebenfalls."""
    import uuid
    extr = {"schwarz": 1, "weiss": 2, "rot": 3}
    names = list(FARBE)
    uid = lambda: str(uuid.uuid4())
    sub = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
           'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">',
           '<metadata name="BambuStudio:3mfVersion">1</metadata>', '<resources>']
    # Jedes Teil um seine eigene Mitte gelegt, die Lage steckt in der Transformation (so speichert es Bambu Studio;
    # sonst zentriert der Slicer die Teile beim Laden einzeln und die Schrift rutscht aus den Vertiefungen)
    mitte = [(m.bounds[0] + m.bounds[1]) / 2 for _, _, m in koerper]
    for i, (teil, farbe, m) in enumerate(koerper, start=1):
        c0 = mitte[i - 1]
        v = "".join(f'<vertex x="{a - c0[0]:.4f}" y="{b - c0[1]:.4f}" z="{c - c0[2]:.4f}"/>' for a, b, c in m.vertices)
        t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
        sub.append(f'<object id="{i}" p:UUID="{uid()}" type="model"><mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>')
    sub += ['</resources>', '<build/>', '</model>']
    top = len(koerper) + 1
    main = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">',
            '<metadata name="Application">BambuStudio-02.09.02.65</metadata>',
            '<metadata name="BambuStudio:3mfVersion">1</metadata>',
            f'<metadata name="Title">{name}</metadata>', '<resources>',
            f'<object id="{top}" p:UUID="{uid()}" type="model"><components>'
            + "".join(f'<component p:path="/3D/Objects/object_1.model" objectid="{i}" p:UUID="{uid()}" '
                      f'transform="1 0 0 0 1 0 0 0 1 {mitte[i - 1][0]:.4f} {mitte[i - 1][1]:.4f} {mitte[i - 1][2]:.4f}"/>'
                      for i in range(1, top)) + '</components></object>',
            '</resources>', f'<build p:UUID="{uid()}"><item objectid="{top}" p:UUID="{uid()}" transform="1 0 0 0 1 0 0 0 1 128 128 0" printable="1"/></build>',
            '</model>']
    cfg = ['<?xml version="1.0" encoding="UTF-8"?>', '<config>', f'  <object id="{top}">',
           f'    <metadata key="name" value="{name}"/>', '    <metadata key="extruder" value="1"/>']
    for i, (teil, farbe, m) in enumerate(koerper, start=1):
        cfg += [f'    <part id="{i}" subtype="normal_part">', f'      <metadata key="name" value="{teil}"/>',
                f'      <metadata key="matrix" value="1 0 0 {mitte[i - 1][0]:.4f} 0 1 0 {mitte[i - 1][1]:.4f} 0 0 1 {mitte[i - 1][2]:.4f} 0 0 0 1"/>',
                f'      <metadata key="extruder" value="{extr[farbe]}"/>',
                '      <mesh_stat edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>',
                '    </part>']
    cfg += ['  </object>', '  <plate>', '    <metadata key="plater_id" value="1"/>', '    <metadata key="locked" value="false"/>',
            '    <model_instance>', f'      <metadata key="object_id" value="{top}"/>', '      <metadata key="instance_id" value="0"/>',
            '      <metadata key="identify_id" value="1"/>', '    </model_instance>', '  </plate>', '  <assemble>',
            f'   <assemble_item object_id="{top}" instance_id="0" transform="1 0 0 0 1 0 0 0 1 128 128 0" offset="0 0 0" />',
            '  </assemble>', '</config>']
    ct = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
          '<Default Extension="config" ContentType="text/xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    mrels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             '<Relationship Target="/3D/Objects/object_1.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(pfad, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", "\n".join(main))
        z.writestr("3D/_rels/3dmodel.model.rels", mrels)
        z.writestr("3D/Objects/object_1.model", "\n".join(sub))
        z.writestr("Metadata/model_settings.config", "\n".join(cfg))


def main():
    gdir, k = Path(sys.argv[1]), sys.argv[2]
    scad = gdir / f"{k}_Gehaeuse_Druck.scad"
    out = gdir / "druck"
    out.mkdir(exist_ok=True)
    for f in out.glob("*.3mf"):
        f.unlink()
    vorhanden = set(re.findall(r'if \(teil == "([^"]+)"\)', scad.read_text(encoding="utf-8")))
    with tempfile.TemporaryDirectory() as tmp:
        for datei, teile in TEILE.items():
            koerper = []
            for teil, farbe in teile:
                if teil not in vorhanden:
                    continue
                m = mesh(scad, teil, tmp)
                if m is not None:
                    koerper.append((teil, farbe, m))
            if not koerper:
                continue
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
