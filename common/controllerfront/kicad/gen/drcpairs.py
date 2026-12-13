import pcbnew,re,collections,sys
b=pcbnew.LoadBoard(sys.argv[1])
pcbnew.WriteDRCReport(b,"/tmp/d.rpt",pcbnew.EDA_UNITS_MILLIMETRES,True)
t=open("/tmp/d.rpt").read()
blocks=re.split(r"\n(?=\[)",t)
cnt=collections.Counter()
skip=set(sys.argv[2].split(",")) if len(sys.argv)>2 else {"unconnected_items","text_height","lib_footprint_issues","silk_over_copper","silk_overlap"}
for bl in blocks:
    m=re.match(r"\[(\w+)\]",bl)
    if not m: continue
    cnt[m.group(1)]+=1
    if m.group(1) in skip: continue
    items=re.findall(r"@\(([\d.\-]+) mm, ([\d.\-]+) mm\): (.*)",bl)
    print(m.group(1), " || ".join("%s (%s,%s)"%(i[2][:60],i[0],i[1]) for i in items))
print(dict(cnt))
