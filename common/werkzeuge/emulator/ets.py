"""Daten fuer die nachgebildete ETS-Programmierung: ets.py <App.xml> <param.bin> <ziel.json> "Offset:Maske:Wert,..." "Objekt=GA(hex),..."
param.bin erzeugt firmware/test/param_abbild.py des Schaltaktors oder Dimmers."""
import re,sys,json,struct
xml,par,out,mods,gas=sys.argv[1:6]   # mods: "off:mask:val,..."  gas: "ko=GA hex,..."
s=open(xml,encoding='utf8').read()
co=[dict(re.findall(r'(\w+)="([^"]*)"',m)) for m in re.findall(r'<ComObject ([^>]*)>',s)]
app=int(re.search(r'ApplicationNumber="(\d+)"',s)[1]); ver=int(re.search(r'ApplicationVersion="(\d+)"',s)[1])
SZ={'1 Bit':0,'2 Bit':1,'4 Bit':3,'1 Byte':7,'2 Bytes':8,'3 Bytes':9,'4 Bytes':10,'6 Bytes':11,'10 Bytes':13,'8 Bytes':12,'14 Bytes':14}
n=max(int(c['Number']) for c in co); got=[0]*(n+1); got[0]=n
F=lambda c,k:c.get(k)=='Enabled'
gm=dict((int(a),int(b,16)) for a,b in (x.split('=') for x in gas.split(',')))
for c in co:
    k=int(c['Number']); v=SZ[c['ObjectSize']]|3<<8
    if F(c,'CommunicationFlag') or k in gm: v|=1<<10
    v|=F(c,'ReadFlag')<<11|F(c,'WriteFlag')<<12|F(c,'TransmitFlag')<<14|F(c,'UpdateFlag')<<15; got[k]=v
p=bytearray(open(par,'rb').read()); size=int(re.search(r'<RelativeSegment [^>]*Size="(\d+)"',s)[1]); p+=bytes(size-len(p))
for m in filter(None,mods.split(',')):
    o,ma,v=(int(x,0) for x in m.split(':')); p[o]=p[o]&~ma&255|v
ga=sorted(set(gm.values())); at=struct.pack('>%dH'%(len(ga)+1),len(ga),*ga)
ass=sorted((k,ga.index(g)+1) for k,g in gm.items()); asx=struct.pack('>H',len(ass))+b''.join(struct.pack('>HH',t,k) for k,t in ass)
T={1:at,2:asx,3:struct.pack('>%dH'%(n+1),*got),4:bytes(p)}
json.dump({'app':app,'ver':ver,'tab':{k:v.hex() for k,v in T.items()}},open(out,'w')); print(app,hex(app),ver,{k:len(v) for k,v in T.items()})
