"""DRC mit Projektregeln: drc.py <board> -> Zusammenfassung"""
import sys, re, collections
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
rpt = "/tmp/drc_full.rpt"
pcbnew.WriteDRCReport(b, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
txt = open(rpt).read()
blocks = re.split(r"\n(?=\[)", txt)
cnt = collections.Counter()
detail = collections.defaultdict(list)
for bl in blocks:
    m = re.match(r"\[(\w+)\]: (.*)", bl)
    if not m:
        continue
    kind = m.group(1)
    cnt[kind] += 1
    if len(detail[kind]) < int(sys.argv[2] if len(sys.argv) > 2 else 6):
        detail[kind].append(bl.strip().replace("\n", " | ")[:330])
print(dict(cnt))
for k, v in detail.items():
    if k in ("unconnected_items",):
        continue
    print("==", k)
    for d in v:
        print("  ", d)
