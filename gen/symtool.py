"""Pinlisten aus KiCad-Symbolbibliotheken lesen (inkl. extends)."""
import os
import re, glob, sys
SYM = os.environ.get("KICAD7_SYMBOL_DIR", "/usr/share/kicad/symbols")
_cache = {}
def _blocks(text):
    out = {}
    for m in re.finditer(r'\n  \(symbol "([^"]+)"', text):
        s = m.start() + 1; d = 0
        for j in range(s, len(text)):
            c = text[j]
            if c == '(': d += 1
            elif c == ')':
                d -= 1
                if d == 0: break
        out[m.group(1)] = text[s:j+1]
    return out
def lib(name):
    if name not in _cache:
        _cache[name] = _blocks(open(f"{SYM}/{name}.kicad_sym").read())
    return _cache[name]
def pins(libname, sym):
    b = lib(libname)[sym]
    ext = re.search(r'\(extends "([^"]+)"\)', b)
    if ext: return pins(libname, ext.group(1))
    res = []
    for p in re.finditer(r'\(pin (\w+) \w+\s*\(at [^)]*\)\s*\(length [^)]*\)(?:\s*hide)?\s*\(name "([^"]*)".*?\(number "([^"]*)"', b, re.S):
        res.append((p.group(3), p.group(2), p.group(1)))
    return res
def find(sym):
    for f in glob.glob(f"{SYM}/*.kicad_sym"):
        t = open(f).read()
        m = re.search(r'\n  \(symbol "(' + re.escape(sym) + r'[^"]*)"', t)
        if m: return f.split('/')[-1][:-10], m.group(1)
if __name__ == "__main__":
    for a in sys.argv[1:]:
        l, s = a.split(":")
        print("==", a); print(pins(l, s))
