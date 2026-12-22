"""Schieberegister- und Steckerbelegung aus den echten Platinen lesen: netz.py <Ordner mit den drei Repos> -> netz.json"""
import pcbnew,json,sys
def board(p):
    b=pcbnew.LoadBoard(p); return {f.GetReference():(f.GetValue(),{q.GetNumber():q.GetNetname() for q in f.Pads() if q.GetNumber()}) for f in b.GetFootprints()}
V=sys.argv[1].rstrip('/')+'/'; o={}
F=board(V+'openknx-schaltaktor/common/controllerfront/kicad/front/front.kicad_pcb'); x=F['J1'][1]
for n,p,c in (('sa','openknx-schaltaktor/leistung/aktor_leistung.kicad_pcb','J1'),('hza','openknx-heizungsaktor/leistung/HZA12_Base.kicad_pcb','J5')):
    B=board(V+p); iso=next(v for v in B.values() if v[1].get('16') and 'IS3762' in v[0])[1]
    pair=dict(zip([iso[str(i)] for i in range(2,8)],[iso[str(17-i)] for i in range(2,8)])); 
    fr={x[k]:pair.get(B[c][1][k],B[c][1][k]) for k in x if k!='14'}
    mosi=fr['SPI_MOSI']; ch=[]; net=mosi
    dev={}
    for r,(v,n_) in B.items():
        if '74HC595' in v: dev[n_['14']]=(r,[n_['15']]+[n_[str(i)] for i in range(1,8)],n_['9'],n_)
        if v=='TLC5925': dev[n_['2']]=(r,[n_[str(i)] for i in range(5,21)],n_['22'],n_)
    while net in dev:
        r,q,nx,n_=dev[net]; ch+=q; assert n_['12' if '16' in n_ and 'TLC' not in B[r][0] else '4']==fr['LATCH'],r; net=nx
    dr={}
    for r,(v,n_) in B.items():
        if 'ULN2003' in v:
            for i in range(1,8):
                if n_[str(i)]: dr[n_[str(i)]]=n_[str(17-i)]
        if r[0]=='R' and v=='120R': dr[n_['2']]=n_['1']
    o[n]={'kette':[dr.get(q,q) for q in ch],'front':fr}
    print(n,o[n])
json.dump(o,open('netz.json','w'))
