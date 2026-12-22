#!/usr/bin/env python3
"""Parameterspeicher mit den ETS-Standardwerten aus der aufgelösten Applikation (Schaltaktor12.xml) erzeugen.
Aufruf: param_abbild.py <Schaltaktor12.xml> <ziel.bin>     Grundlage für test_sax.cpp (Kanalfunktionen im Rechnertest)"""
import struct, sys
import xml.etree.ElementTree as ET
typ, werte, seg, groesse = {}, {}, None, 0
tag = lambda e: e.tag.split('}')[-1]
bild = bytearray(200000); hoch = 0


def setzen(off, bit, tid, wert):
    global hoch
    art, bits = typ.get(tid, (None, 0))
    if not bits or wert is None: return
    if art == 'text':
        b = wert.encode('latin1', 'replace')[:bits // 8]; bild[off:off + len(b)] = b
    elif art == 'float':
        bild[off:off + 4] = struct.pack('>f', float(wert)) if bits == 32 else bytes(bits // 8)
    else:
        try: v = int(float(wert)) & ((1 << bits) - 1)
        except ValueError: return
        n = (bit + bits + 7) // 8; ganz = int.from_bytes(bild[off:off + n], 'big'); s = n * 8 - bit - bits
        ganz = ganz & ~(((1 << bits) - 1) << s) | v << s; bild[off:off + n] = ganz.to_bytes(n, 'big')
    hoch = max(hoch, off + (bit + bits + 7) // 8)


for ev, e in ET.iterparse(sys.argv[1], events=('end',)):
    t = tag(e)
    if t == 'ParameterType':
        k = list(e)[0] if len(e) else None
        if k is not None:
            n = tag(k); typ[e.get('Id')] = ({'TypeText': 'text', 'TypeFloat': 'float'}.get(n, 'int'), int(k.get('SizeInBit') or (32 if n == 'TypeFloat' else 0)))
    elif t == 'Union':
        m = next((x for x in e if tag(x) == 'Memory'), None)
        if m is not None:
            for p in sorted((x for x in e if tag(x) == 'Parameter'), key=lambda x: x.get('DefaultUnionParameter') in ('true', '1')):
                    setzen(int(m.get('Offset')) + int(p.get('Offset') or 0), int(m.get('BitOffset') or 0) + int(p.get('BitOffset') or 0), p.get('ParameterType'), p.get('Value'))
        e.clear()
    elif t == 'Parameter':
        m = next((x for x in e if tag(x) == 'Memory'), None)
        if m is not None: setzen(int(m.get('Offset')), int(m.get('BitOffset') or 0), e.get('ParameterType'), e.get('Value'))
open(sys.argv[2], 'wb').write(bild[:hoch]); print(hoch, 'Byte')
