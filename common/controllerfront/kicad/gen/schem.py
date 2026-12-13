"""Minimaler KiCad-7-Schaltplangenerator: Bauteile mit globalen Labels an jedem Pin."""
import os
import kilib
from kilib import uid

FONT = '(effects (font (size 1.27 1.27)))'
G = 2.54


def snap(v):
    return round(v / 1.27) * 1.27


class Comp:
    def __init__(self, lib_id, ref, value, fp, nets, unit=1, dnp=False, fields=None):
        self.ref, self.lib_id, self.value, self.fp, self.nets = ref, lib_id, value, fp, nets
        self.unit, self.dnp, self.fields = unit, dnp, fields or {}
        self.sym = kilib.get_symbol(lib_id)
        self.pins = kilib.pins(self.sym)
        if not fp:
            self.fp = kilib.prop(self.sym, "Footprint") or ""
        for p in nets:
            if p not in self.pins:
                raise KeyError("%s: Pin %s gibt es in %s nicht" % (ref, p, lib_id))

    def bbox(self):
        xs, ys = [0], [0]
        for (x, y, a, n, t) in self.pins.values():
            xs.append(x)
            ys.append(-y)
        lab = max([len(n) for n in self.nets.values() if n] + [4]) * 1.1 + 6
        vert = all(abs(x) < 0.01 for x in xs)
        if vert:
            return -3, min(ys) - lab, 3 + max(len(self.value), len(self.ref)) * 1.0 + 3, max(ys) + lab
        return min(xs) - lab, min(ys) - 9, max(xs) + lab, max(ys) + 4


class Sheet:
    def __init__(self, fname, title, paper="A2"):
        self.fname, self.title, self.paper = fname, title, paper
        self.comps = []
        self.texts = []
        self.uuid = uid()

    def add(self, *a, **k):
        c = Comp(*a, **k)
        self.comps.append(c)
        return c

    def newrow(self):
        self.comps.append("BR")

    def note(self, text):
        self.texts.append(text)

    def layout(self):
        W = {"A4": 297, "A3": 420, "A2": 594, "A1": 841, "A0": 1189}[self.paper]
        x, y, rowh = 25.4, 45.72, 0
        for c in self.comps:
            if c == "BR":
                if x > 25.4:
                    x = 25.4
                    y += rowh + 5
                    rowh = 0
                continue
            x0, y0, x1, y1 = c.bbox()
            w, h = x1 - x0, y1 - y0
            if x + w > W - 20:
                x = 25.4
                y += rowh + 5
                rowh = 0
            c.at = (snap(x - x0 + 1.27) // G * G, snap(y - y0) // G * G)
            x += w + 5
            rowh = max(rowh, h)
        self.height_used = y + rowh

    def render(self, project, root_uuid, sheet_path, lib_syms):
        self.layout()
        out = []
        for c in self.comps:
            if c == "BR":
                continue
            sx, sy = c.at
            lib_syms[c.lib_id] = c.sym
            fields = [("Reference", c.ref), ("Value", c.value), ("Footprint", c.fp), ("Datasheet", "")]
            fields += list(c.fields.items())
            s = '  (symbol (lib_id "%s") (at %.2f %.2f 0) (unit %d) (in_bom yes) (on_board yes) (dnp %s) (uuid %s)\n' % (
                c.lib_id, sx, sy, c.unit, "yes" if c.dnp else "no", uid())
            vert = all(abs(px) < 0.01 for (px, py, a, n, t) in c.pins.values())
            ytop = min([-py for (px, py, a, n, t) in c.pins.values()] + [0])
            for i, (k, v) in enumerate(fields):
                hide = "" if k in ("Reference", "Value") else " hide"
                if vert:
                    fx, fy, just = sx + 2.54, sy - 1.27 + 2.54 * i, " (justify left)"
                else:
                    fx, fy, just = sx, sy + ytop - 6.35 + 2.54 * i, ""
                if i >= 2:
                    fx, fy, just = sx, sy, ""
                s += '    (property "%s" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27))%s%s))\n' % (
                    k, v.replace('"', "'"), fx, fy, just, hide)
            for p in c.pins:
                s += '    (pin "%s" (uuid %s))\n' % (p, uid())
            s += '    (instances (project "%s" (path "%s" (reference "%s") (unit %d))))\n  )\n' % (
                project, sheet_path, c.ref, c.unit)
            out.append(s)
            done = set()
            for pn, (px, py, ang, nm, typ) in c.pins.items():
                X, Y = sx + px, sy - py
                key = (round(X, 2), round(Y, 2))
                net = c.nets.get(pn)
                if key in done:
                    continue
                done.add(key)
                if net is None:
                    out.append('  (no_connect (at %.2f %.2f) (uuid %s))\n' % (X, Y, uid()))
                    continue
                # Richtung vom Pin weg (Pin zeigt mit 'ang' in den Körper)
                outa = (ang + 180) % 360
                d = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}[int(outa)]
                X2, Y2 = X + d[0] * G, Y + d[1] * G
                out.append('  (wire (pts (xy %.2f %.2f) (xy %.2f %.2f)) (stroke (width 0) (type default)) (uuid %s))\n'
                           % (X, Y, X2, Y2, uid()))
                lang = {0: 0, 90: 90, 180: 180, 270: 270}[int(outa)]
                just = {0: "left", 180: "right", 90: "left", 270: "right"}[lang]
                out.append('  (global_label "%s" (shape passive) (at %.2f %.2f %d) (fields_autoplaced) '
                           '(effects (font (size 1.27 1.27)) (justify %s)) (uuid %s)\n'
                           '    (property "Intersheetrefs" "${INTERSHEET_REFS}" (at %.2f %.2f 0) '
                           '(effects (font (size 1.27 1.27)) hide)))\n' % (net, X2, Y2, lang, just, uid(), X2, Y2))
        ty = 20
        for t in self.texts:
            out.append('  (text "%s" (at 25.4 %.2f 0) (effects (font (size 2 2)) (justify left bottom)) (uuid %s))\n'
                       % (t.replace('"', "'"), ty, uid()))
            ty += 4
        return out

    def write(self, outdir, project, root_uuid, sheet_path):
        lib_syms = {}
        body = self.render(project, root_uuid, sheet_path, lib_syms)
        with open(os.path.join(outdir, self.fname), "w") as f:
            f.write('(kicad_sch (version 20230121) (generator eeschema)\n  (uuid %s)\n  (paper "%s")\n'
                    % (self.uuid, self.paper))
            f.write('  (title_block (title "%s") (company "OpenKNX-Controllerfront"))\n' % self.title)
            f.write('  (lib_symbols\n')
            for k, s in lib_syms.items():
                f.write("    " + kilib.dump(s, 2) + "\n")
            f.write('  )\n')
            f.writelines(body)
            f.write(')\n')


def write_project(outdir, project, sheets, title):
    os.makedirs(outdir, exist_ok=True)
    root = uid()
    out = ['(kicad_sch (version 20230121) (generator eeschema)\n  (uuid %s)\n  (paper "A4")\n' % root,
           '  (title_block (title "%s") (company "OpenKNX-Controllerfront"))\n  (lib_symbols)\n' % title]
    x, y = 25.4, 30.48
    for i, sh in enumerate(sheets):
        su = uid()
        sh.write(outdir, project, root, "/%s/%s" % (root, su))
        out.append('  (sheet (at %.2f %.2f) (size 50.8 12.7) (fields_autoplaced) (stroke (width 0.1524) (type solid)) '
                   '(fill (color 0 0 0 0.0000)) (uuid %s)\n'
                   '    (property "Sheetname" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) (justify left bottom)))\n'
                   '    (property "Sheetfile" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) (justify left top)))\n'
                   '    (instances (project "%s" (path "/%s" (page "%d"))))\n  )\n'
                   % (x, y, su, sh.title, x, y - 0.7, sh.fname, x, y + 13.3, project, root, i + 2))
        x += 63.5
        if x > 230:
            x = 25.4
            y += 25.4
    out.append('  (sheet_instances (path "/" (page "1")))\n)\n')
    with open(os.path.join(outdir, project + ".kicad_sch"), "w") as f:
        f.writelines(out)
    with open(os.path.join(outdir, project + ".kicad_pro"), "w") as f:
        f.write('{"meta": {"filename": "%s.kicad_pro", "version": 1}, "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []}}\n' % project)
    lib = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "lib"))
    with open(os.path.join(outdir, "sym-lib-table"), "w") as f:
        f.write('(sym_lib_table\n  (lib (name "ckf")(type "KiCad")(uri "${KIPRJMOD}/../lib/ckf.kicad_sym")(options "")(descr ""))\n)\n')
    with open(os.path.join(outdir, "fp-lib-table"), "w") as f:
        f.write('(fp_lib_table\n  (lib (name "ckf")(type "KiCad")(uri "${KIPRJMOD}/../lib/ckf.pretty")(options "")(descr ""))\n)\n')
