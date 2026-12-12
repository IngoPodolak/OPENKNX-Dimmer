"""Druckdateien exportieren: STEP + STL je Teil, Frontblende zusätzlich als Mehrfarb-3MF."""
import os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cadquery as cq
import case as K

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "druckdateien")
os.makedirs(OUT, exist_ok=True)


def flip(s):
    """180° um X drehen und auf z=0 legen."""
    s = s.rotate((0, 0, 0), (1, 0, 0), 180)
    bb = s.val().BoundingBox()
    return s.translate((0, 0, -bb.zmin))


def onbed(s):
    bb = s.val().BoundingBox()
    return s.translate((0, 0, -bb.zmin))


def save(name, s):
    cq.exporters.export(s, f"{OUT}/{name}.step")
    cq.exporters.export(s, f"{OUT}/{name}.stl", tolerance=0.02, angularTolerance=0.1)
    print("ok", name)


def mesh(shape, tol=0.02):
    v, t = shape.val().tessellate(tol, 0.1)
    return [(p.x, p.y, p.z) for p in v], t


def write_3mf(path, objects):
    """objects: [(name, cq-Workplane, farbe_hex)] -> 3MF mit mehreren Objekten am gleichen Ort."""
    res = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<model unit="millimeter" xml:lang="de-DE" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">',
           '<resources>', '<basematerials id="1">']
    for k, (n, s, col) in enumerate(objects):
        res.append(f'<base name="{n}" displaycolor="{col}"/>')
    res.append('</basematerials>')
    for k, (n, s, col) in enumerate(objects):
        vs, ts = mesh(s)
        res.append(f'<object id="{k+2}" name="{n}" type="model" pid="1" pindex="{k}"><mesh><vertices>')
        res += [f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in vs]
        res.append('</vertices><triangles>')
        res += [f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in ts]
        res.append('</triangles></mesh></object>')
    res.append('</resources><build>')
    res += [f'<item objectid="{k+2}" transform="1 0 0 0 1 0 0 0 1 100 100 0"/>' for k in range(len(objects))]
    res.append('</build></model>')
    ct = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            '</Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", "\n".join(res))
    print("ok", os.path.basename(path))


if __name__ == "__main__":
    base, tx, win, field = K.front_plate()
    def fl(s):
        return s.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, K.FP_T))
    fb, ft, fw, ff = fl(base), fl(tx), fl(win), fl(field)
    save("Frontblende_1_Grund_schwarz", fb)
    save("Frontblende_2_Schrift_weiss", ft)
    save("Frontblende_3_Fenster_klar", fw)
    save("Frontblende_4_Beschriftungsfeld_dunkelgrau", ff)
    write_3mf(f"{OUT}/Frontblende_Mehrfarbig.3mf",
              [("Grund (schwarz)", fb, "#111112FF"), ("Schrift (weiß)", ft, "#F2F2F2FF"),
               ("LED-Fenster (klar)", fw, "#D8F2E6FF"), ("Beschriftungsfeld (dunkelgrau)", ff, "#3A3B3EFF")])
    save("Hutschiene_Unterteil", onbed(K.din_base()))
    for sy, n in ((1, "oben"), (-1, "unten")):
        bl, bt = K.din_blende(sy)
        save(f"Klemmenblende_{n}_schwarz", bl.translate((0, 0, -(K.KZ - K.BT))))
        save(f"Klemmenblende_{n}_Schrift_weiss", bt.translate((0, 0, -(K.KZ - K.BT))))
        write_3mf(f"{OUT}/Klemmenblende_{n}_Mehrfarbig.3mf",
                  [("Blende (schwarz)", bl.translate((0, 0, -(K.KZ - K.BT))), "#111112FF"),
                   ("Schrift (weiß)", bt.translate((0, 0, -(K.KZ - K.BT))), "#F2F2F2FF")])
    save("Hutschiene_Frontkappe", flip(K.din_cap()))
    save("Hutschiene_Rastschieber", onbed(K.din_slider()))
    save("Aufputz_Unterteil", onbed(K.ap_base()))
    save("Aufputz_Deckel", flip(K.ap_lid()))
    save("Aufputz_Tuelle_TPU", onbed(K.ap_grommet()))
    save("Tasterstoessel", onbed(K.btn_stem()))
    save("Abstandshuelse_22mm", onbed(K.standoff()))
