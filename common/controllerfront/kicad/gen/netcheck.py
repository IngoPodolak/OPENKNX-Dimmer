"""Netzliste pruefen: netcheck.py <netlist> -> Netze mit nur einem Anschluss, Bauteilzahl"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kilib
t = kilib.parse(open(sys.argv[1]).read())[0]
def f(n, k): return [e for e in n if isinstance(e, list) and e and e[0] == k]
comps = f(f(t, "components")[0], "comp")
nets = f(f(t, "nets")[0], "net")
single = []
for n in nets:
    name = kilib.unq(f(n, "name")[0][1])
    nodes = f(n, "node")
    if len(nodes) < 2 and not name.startswith("unconnected"):
        single.append((name, [kilib.unq(f(x, "ref")[0][1]) + "." + kilib.unq(f(x, "pin")[0][1]) for x in nodes]))
print("Bauteile:", len(comps), "Netze:", len(nets))
print("Netze mit nur einem Anschluss:", single)
