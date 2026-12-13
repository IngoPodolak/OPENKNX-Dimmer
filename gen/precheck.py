import tempfile, os
"""Vor dem Verlegen: Abstandsfehler der festen Kupferteile und Flächennetz-Pads ohne Anschluss melden."""
import sys, re, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.WriteDRCReport(b, os.path.join(tempfile.gettempdir(), 'pre.rpt'), pcbnew.EDA_UNITS_MILLIMETRES, True)
s = open(os.path.join(tempfile.gettempdir(), 'pre.rpt')).read(); n = 0
for blk in s.split('\n[')[1:]:
    k = blk.split(']')[0]
    if k in ('clearance', 'hole_clearance', 'items_not_allowed', 'shorting_items', 'tracks_crossing', 'copper_edge_clearance', 'hole_to_hole'):
        n += 1; print(k, ' | '.join(l.strip()[:75] for l in blk.split('\n')[2:4]))
print("Abstandsfehler fest:", n)
planes = set(sys.argv[2].split(','))
m = 0
for blk in s.split('\n[')[1:]:
    if blk.startswith('unconnected_items') and any(f'[{p}]' in blk for p in planes):
        m += 1
        if m <= 25: print('offen', ' | '.join(re.sub(r'@\([^)]*\): ', '', l.strip())[:60] for l in blk.split('\n')[2:4]))
print("Flächennetze offen:", m)
