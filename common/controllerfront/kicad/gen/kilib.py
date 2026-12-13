"""Hilfsfunktionen: KiCad-Symbolbibliotheken lesen, Symbole einbetten, Pin-Positionen."""
import re, os, uuid as _uuid

SYMDIR = "/usr/share/kicad/symbols"


def uid():
    return str(_uuid.uuid4())


def tokenize(s):
    return re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()]+', s)


def parse(s):
    toks = tokenize(s)
    pos = 0

    def rd():
        nonlocal pos
        t = toks[pos]
        pos += 1
        if t == "(":
            lst = []
            while toks[pos] != ")":
                lst.append(rd())
            pos += 1
            return lst
        return t

    out = []
    while pos < len(toks):
        out.append(rd())
    return out


def dump(x, ind=0):
    if not isinstance(x, list):
        return x
    if not any(isinstance(e, list) for e in x):
        return "(" + " ".join(x) + ")"
    out = "("
    first = True
    for e in x:
        if isinstance(e, list):
            out += "\n" + "  " * (ind + 1) + dump(e, ind + 1)
        else:
            out += ("" if first else " ") + e
        first = False
    return out + ")"


def unq(t):
    return t[1:-1] if t.startswith('"') else t


_libcache = {}


def load_lib(path):
    if path in _libcache:
        return _libcache[path]
    with open(path) as f:
        tree = parse(f.read())[0]
    syms = {}
    for e in tree:
        if isinstance(e, list) and e[0] == "symbol":
            syms[unq(e[1])] = e
    _libcache[path] = syms
    return syms


def lib_path(lib):
    p = os.path.join(SYMDIR, lib + ".kicad_sym")
    if os.path.exists(p):
        return p
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib", lib + ".kicad_sym")
    return os.path.abspath(p)


def get_symbol(lib_id):
    """liefert flache Symboldefinition (extends aufgelöst), Name = lib_id"""
    lib, name = lib_id.split(":")
    syms = load_lib(lib_path(lib))
    s = syms[name]
    ext = [e for e in s if isinstance(e, list) and e[0] == "extends"]
    if ext:
        parent = syms[unq(ext[0][1])]
        props = [e for e in s if isinstance(e, list) and e[0] == "property"]
        body = [e for e in parent if isinstance(e, list) and e[0] not in ("property",)]
        pname = unq(parent[1])
        nb = []
        for e in body:
            if e[0] == "symbol":
                e = [e[0], '"%s%s"' % (name, unq(e[1])[len(pname):])] + e[2:]
            nb.append(e)
        s = ["symbol", '"%s"' % name] + props + nb
    s = ["symbol", '"%s"' % lib_id] + [e for e in s[2:]]
    return s


def pins(sym):
    """dict pin_number -> (x, y, angle, name, type)"""
    res = {}

    def walk(e):
        if isinstance(e, list):
            if e and e[0] == "pin":
                at = [a for a in e if isinstance(a, list) and a[0] == "at"][0]
                num = [a for a in e if isinstance(a, list) and a[0] == "number"][0]
                nm = [a for a in e if isinstance(a, list) and a[0] == "name"][0]
                res[unq(num[1])] = (float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0,
                                    unq(nm[1]), e[1])
            for c in e:
                walk(c)

    walk(sym)
    return res


def prop(sym, key):
    for e in sym:
        if isinstance(e, list) and e[0] == "property" and unq(e[1]) == key:
            return unq(e[2])
    return None
