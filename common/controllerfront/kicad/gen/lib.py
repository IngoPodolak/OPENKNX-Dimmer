"""Erzeugt lib/ckf.kicad_sym mit den Bauteilen, die KiCad nicht mitbringt."""
import os

F = '(effects (font (size 1.27 1.27)))'


def sym(name, ref, value, fp, left, right, top=(), bottom=(), w=10.16, desc=""):
    n = max(len(left), len(right), 1)
    h = (n + 1) * 2.54
    top_y = h / 2
    out = []
    out.append('  (symbol "%s" (in_bom yes) (on_board yes)' % name)
    out.append('    (property "Reference" "%s" (at 0 %.2f 0) %s)' % (ref, top_y + 3.81, F))
    out.append('    (property "Value" "%s" (at 0 %.2f 0) %s)' % (value, top_y + 1.27, F))
    out.append('    (property "Footprint" "%s" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))' % fp)
    out.append('    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
    out.append('    (property "Description" "%s" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))' % desc)
    out.append('    (symbol "%s_0_1" (rectangle (start %.2f %.2f) (end %.2f %.2f) (stroke (width 0.254) (type default)) (fill (type background))))'
               % (name, -w / 2, top_y, w / 2, -top_y))
    out.append('    (symbol "%s_1_1"' % name)

    def pin(num, nm, typ, x, y, ang):
        return '      (pin %s line (at %.2f %.2f %d) (length 2.54) (name "%s" %s) (number "%s" %s))' % (
            typ, x, y, ang, nm, F, num, F)

    for i, p in enumerate(left):
        if p is None:
            continue
        num, nm, typ = p
        out.append(pin(num, nm, typ, -w / 2 - 2.54, top_y - 2.54 * (i + 1), 0))
    for i, p in enumerate(right):
        if p is None:
            continue
        num, nm, typ = p
        out.append(pin(num, nm, typ, w / 2 + 2.54, top_y - 2.54 * (i + 1), 180))
    out.append('    )')
    out.append('  )')
    return "\n".join(out)


P = "passive"
I = "input"
O = "output"
PI = "power_in"
PO = "power_out"
B = "bidirectional"

syms = []
syms.append(sym("NanoBCU2", "M", "NanoBCU2 (NCN5130, VCC2 5 V)", "ckf:NanoBCU",
                left=[("1", "KNX", P), ("2", "GND", PI)],
                right=[("6", "3V3", PO), ("7", "VCC2", PO), ("3", "SAVE", O), ("4", "RX", I), ("5", "TX", O)],
                w=12.7, desc="OpenKNX NanoBCU V2, Pinbelegung laut OpenKNX-KiCad-Lib: 1 KNX, 2 GND, 3 Save, 4 Rx, 5 Tx, 6 3V3, 7 Vcc2"))
syms.append(sym("DS2484", "U", "DS2484R+T", "Package_TO_SOT_SMD:SOT-23-6",
                left=[("6", "VCC", PI), ("2", "SDA", B), ("3", "SCL", I), ("1", "SLPZ", I)],
                right=[("5", "IO", B), None, None, ("4", "GND", PI)], w=10.16,
                desc="I2C -> 1-Wire Master (SOT-23-6), Pinbelegung gegen Datenblatt pruefen"))
syms.append(sym("TS1187A", "SW", "TS-1187A-B-A-B", "ckf:SW_TS-1187A_5.1x5.1",
                left=[("1", "A", P)], right=[("4", "B", P)], w=7.62,
                desc="Taster 5,1 x 5,1 mm (XKB TS-1187A), Anschluss 1 und 4 (diagonal, verschiedene Kontaktseiten); 2 und 3 frei"))
hdr = '(kicad_symbol_lib (version 20220914) (generator ckf_gen)\n'
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib", "ckf.kicad_sym")
with open(out, "w") as f:
    f.write(hdr + "\n".join(syms) + "\n)\n")
print("ok", len(syms))
