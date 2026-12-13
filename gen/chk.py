"""chk.py platine  -> Abstandsfehler und offene Verbindungen (Koordinaten ohne 100-mm-Versatz)"""
import sys, re, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.WriteDRCReport(b, '/tmp/chk.rpt', pcbnew.EDA_UNITS_MILLIMETRES, True)
s = open('/tmp/chk.rpt').read(); ne = nu = 0
fix = lambda l: re.sub(r'@\(([\d.]+) mm, ([\d.]+) mm\)', lambda m: f"({float(m.group(1))-100:.2f},{float(m.group(2))-100:.2f})", l)
for blk in s.split('\n[')[1:]:
    k = blk.split(']')[0]; L = [fix(l.strip())[:78] for l in blk.split('\n')[1:4]]
    if k == 'unconnected_items': nu += 1; print('OFFEN', ' | '.join(L[1:]))
    elif k in ('clearance', 'hole_clearance', 'shorting_items', 'tracks_crossing', 'copper_edge_clearance', 'hole_to_hole', 'items_not_allowed', 'solder_mask_bridge'):
        if k == 'solder_mask_bridge': continue
        ne += 1; print('FEHLER', k, ' | '.join(L))
print("Abstandsfehler", ne, "offen", nu)
if len(sys.argv) > 2: b.Save(sys.argv[2])
