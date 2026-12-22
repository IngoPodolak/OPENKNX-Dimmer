// Fertige uf2 in einem RP2040-Emulator an nachgebildeter KNX-Ankopplung und Grundplatine, siehe LIESMICH.md
import {readFileSync} from 'fs'; import {decodeBlock} from 'uf2'; import {bootromB1} from './bootrom.js'; // aus rp2040js, demo/bootrom.ts
import {Simulator,USBCDC,GPIOPinState} from 'rp2040js';
const [,,img,secs,baseV,cmds]=process.argv; const sim=new Simulator(); const m:any=sim.rp2040; m.loadBootrom(bootromB1);
const f=readFileSync(img); for(let i=0;i<f.length;i+=512){const b=decodeBlock(f.subarray(i,i+512)); m.flash.set(b.payload,b.flashAddress-0x10000000);}
m.logger={debug(){},info(){},warn(c:string,t:string){W[c+t]=(W[c+t]||0)+1;},error(c:string,t:string){W['E '+c+t]=(W['E '+c+t]||0)+1;}}; const W:any={}; const now=()=>(sim.clock as any).nanos/1e6; 
// USB-Konsole
const cdc:any=new USBCDC(m.usbCtrl); let line=''; cdc.onSerialData=(b:Uint8Array)=>{for(const c of b){if(c===10){console.log(`[${now().toFixed(0)}] `+line.replace(/\x1b\[2K\$ /g,"").replace(/\x1b\[[0-9;]*m/g,''));line='';}else if(c!==13)line+=String.fromCharCode(c);}};
// NCN5130
const tx:number[]=[]; 
const q:any[]=[]; function setTimeout0(fn:any){q.push([now()+2,fn]);}
const U:any=m.uart[0]; const oR=U.readUint32.bind(U); let ts=0; U.readUint32=(o:number)=>{const v=oR(o); if(o===0&&U.rxFIFO.empty){m.dma.clearDREQ(U.dreq.rx); m.setInterrupt(U.irq,true); ts=now()+0.02;} return v;};
let txq:number[]=[],nextTx=0; function feed(b:number[]){txq.push(...b);} let fr:number[]=[], skip=0; const L:any[]=[]; let ncnt=0;
U.onByte=(v:number)=>{tx.push(v); if(skip>0){skip--; return;}
 if(v===1)feed([3]); else if(v===2)feed([7]); else if(v===0x20)feed([0x42]); else if(v===0xF1||v===0xF8)skip=3; else if(v===0x28)skip=2; else if(v===0x29)skip=1;
 else if((v&0xC0)===0x80){skip=1; data=true;} else if((v&0xC0)===0x40){skip=1;end1=true;} };
let data=false,end1=false; const oB=U.onByte; U.onByte=(v:number)=>{ const s0=skip; oB(v); if(s0>0&&(data||end1)){fr.push(v); if(end1){L.push([now().toFixed(0),fr.map(x=>x.toString(16).padStart(2,'0')).join(' ')]); feed([...fr,0x8b]); {const f=fr; const x=(f[0]&0x80)?f.slice(6,-1):f.slice(7,-1); resp.push(x); } fr=[];end1=false;} data=false;} };
function bus(){ if(ts&&now()>ts){ts=0; m.setInterrupt(U.irq,false);} if(txq.length&&now()>nextTx){nextTx=now()+0.6; U.rxFIFO.push(txq.shift()!); m.dma.setDREQ(U.dreq.rx);} }
// 74HC165-Kette nach Netzliste der Front: U7 (HAND,K1..K7) dann U8 (K8..K12)
const btn:any={}; let sh:number[]=[]; const load=()=>{const g=(k:string)=>btn[k]?0:1; sh=[...['K7','K6','K5','K4','K3','K2','K1','HAND'].map(g),1,1,1,...['K12','K11','K10','K9','K8'].map(g)]; m.gpio[13].setInputValue(!!sh[0]);};
m.gpio[12].addListener((s:any)=>{if(s===GPIOPinState.Low)load();}); m.gpio[11].addListener((s:any)=>{if(s===GPIOPinState.High){sh.shift(); sh.push(0); m.gpio[13].setInputValue(!!sh[0]);}});
// ADC: KNX 30 V/11, 5 V/2, Kennung
const V=[30/11,2.4,+baseV,0,0.706]; m.adc.channelValues=V.map(v=>Math.round(v/3.3*4095));
// Tasten: Schieberegister 74HC165, alle offen (high)
const bits:number[]=new Array(16).fill(1); (globalThis as any).bits=bits; let sr:number[]=[...bits];
for(const p of [1,2,10,13,19]) m.gpio[p].setInputValue(true);
const spi:number[]=[]; let lat:any[]=[]; m.spi[0].onTransmit=(v:number)=>{spi.push(v); m.spi[0].completeTransmit(0xff);};
let lw=''; const cnt:any={}; const want=[5,6,8,9,11,12,15];
for(const p of want){cnt[p]=0; m.gpio[p].addListener((s:any)=>{cnt[p]++; if(p===15&&s===GPIOPinState.High){if(process.env.KIND){spi.length=0;return;} const t=spi.splice(0).map(x=>x.toString(16)).join(' '); const w=t.split(' ').slice(+process.env.TAIL!||-2).join(' '); if(w!==lw){lw=w; console.log(`[${now().toFixed(0)}] LATCH neu: ${w}`);} lat.push(t);} });}
// ---- Grundplatinen nach Netzliste
const NL=JSON.parse(readFileSync('netz.json','utf8')); const kind=process.env.KIND||''; const chain:string[]=NL[kind]?.kette||[]; const chain0=new Array(chain.length).fill(0);
let reg=[...chain0], on=new Set<string>(), lastLatch=-1e9, wdOn=false; const rly=new Array(13).fill(0); const relLog:string[]=[]; const puls:any={}; let maxCoil=0;
const wd=kind==='sa'?220:470; const irq=(v:boolean)=>m.gpio[22].setInputValue(v);
const amps=(ch:number,t:number)=>{const w=2*Math.PI*0.05*(t); return kind==='hza'?(on.has('G'+ch)?0.02*Math.SQRT2*Math.sin(w):0):0;};
let adcN=0, adcCmd=0;
if(kind){ if(kind==='hza')irq(true);
 m.spi[0].onTransmit=(v:number)=>{ spi.push(v); let r=0xff;
  if(kind==='hza'&&m.gpio[5].value===GPIOPinState.Low){ if(adcN===0){} else if(adcN===1){ const ch=(v>>6)&1; let i=0; for(let c=1;c<=12;c++)i+=amps(c,now()); adcCmd=Math.max(0,Math.min(4095,Math.round(2048+i*0.05*(ch?5:19.608)/5*4096))); r=adcCmd>>8;} else r=adcCmd&255; adcN=(adcN+1)%3; }
  for(let b=7;b>=0;b--){reg.pop(); reg.unshift((v>>b)&1);} m.spi[0].completeTransmit(r);};
 m.gpio[5].addListener((s:any)=>{adcN=0;});
 if(kind!=='dim')m.gpio[15].addListener((s:any)=>{ if(s!==GPIOPinState.High)return; const t=now(); lastLatch=t; if(!wdOn){wdOn=true; relLog.push(`[${t.toFixed(1)}] Waechter gibt Ausgaenge frei`); if(kind==='hza')irq(false);}
  const n2=new Set<string>(); reg.forEach((b,i)=>{if(b&&chain[i])n2.add(chain[i]);});
  let coils=0; for(const x of n2)if(/^(SET|RST)/.test(x))coils++; maxCoil=Math.max(maxCoil,coils);
  for(const x of n2)if(!on.has(x)&&/^(SET|RST|G)/.test(x))puls[x]=t;
  for(const x of on)if(!n2.has(x)&&/^(SET|RST|G)/.test(x)){const d=t-puls[x]; const c=+x.slice(4); if(/^S/.test(x)&&d>=50)rly[c]=1; if(/^R/.test(x)&&d>=50)rly[c]=0; relLog.push(`[${t.toFixed(1)}] ${x} aus nach ${d.toFixed(1)} ms`+(/^S/.test(x)?` (Einschaltflanke bei Phase ${((puls[x]-ph0(c))%20/20*360).toFixed(0)} Grad)`:''));}
  for(const x of n2)if(!on.has(x)&&/^G/.test(x))relLog.push(`[${t.toFixed(1)}] ${x} EIN`);
  on=n2; });
}
// ---- Dimmer-Basis: 48-Byte-Rahmen
const crc16=(b:number[])=>{let c=0xffff; for(const x of b){c^=x<<8; for(let i=0;i<8;i++)c=c&0x8000?((c<<1)^0x1021)&0xffff:(c<<1)&0xffff;} return c;};
const D:any={lvl:new Array(12).fill(0),flags:0,seq:0,f:500,frames:0,bad:0,last:-1e9,load:new Array(12).fill(2)}; const w16=(v:number)=>[v&255,v>>8&255];
if(kind==='dim'){ let out:number[]=[],inn:number[]=[]; irq(true); const amp=(i:number)=>(D.flags&1)?D.load[i]*D.lvl[i]/65535:0;
 m.gpio[5].addListener((s:any)=>{ if(s===GPIOPinState.Low){ if(now()-D.last>1000)D.flags&=~1; const a:number[]=[]; for(let i=0;i<12;i++)a.push(...w16(Math.min(65520,Math.round(60+amp(i)*0.2/2.5*65536)))); a.push(...w16(Math.round((24-0.35)/11/2.5*65536)),...w16(32768),...w16(Math.round(12/5.545/2.5*65536)));
   const p=[0x5a,(D.flags&1)|2,D.seq,1,0x00,0x01,0,0,...a,...w16(D.f),0,0,0,0,0,0]; out=[...p,...w16(crc16(p))]; inn=[]; }
  else if(inn.length===48){ const ok=inn[0]===0xa5&&crc16(inn.slice(0,46))===(inn[46]|inn[47]<<8); if(ok){D.frames++; D.last=now(); D.flags=inn[1]; D.seq=inn[2]; D.f=inn[4]|inn[5]<<8; const o=D.lvl; D.lvl=[...Array(12).keys()].map(i=>inn[6+2*i]|inn[7+2*i]<<8); for(let i=0;i<12;i++)if((o[i]===0)!==(D.lvl[i]===0))relLog.push(`[${now().toFixed(0)}] Kanal ${i+1} ${D.lvl[i]?'EIN':'AUS'}`); D.t=now();} else D.bad++; } else if(inn.length)relLog.push('Rahmenlaenge '+inn.length+' '+inn.slice(0,6)); });
 m.spi[0].onTransmit=(v:number)=>{const low=m.gpio[5].value===GPIOPinState.Low&&m.gpio[15].value!==GPIOPinState.Low; if(low)inn.push(v); m.spi[0].completeTransmit(low&&inn.length<=48?out[inn.length-1]:0xff);}; m.gpio[15].addListener((s:any)=>relLog.push(`[${now().toFixed(0)}] Basis-Reset ${s===GPIOPinState.Low?'aktiv':'los'}`)); }
const ph0=(c:number)=>c<=4?0:c<=8?20/3:40/3;
// BL0942: UART 9600 an MOSI/MISO, Auswahl NCS_xx (low)
const BIT=1000/9600; let rxT=-1, rxB:number[]=[], cf1=false, blReq=0, blOk=0; const pinQ:any[]=[];
if(kind==='sa'){ let dbe=0; let level=true; let st=-1; const edges:any[]=[]; 
 m.gpio[7].addListener((s:any)=>{ const h=s===GPIOPinState.High; if(h===level)return; level=h; if(m.gpio[4].functionSelect===1&&false)return; if(dbe++<0)relLog.push(`   MOSI ${h?1:0} @${now().toFixed(3)}`); if(!h&&st<0){st=now(); let k=0; for(let i=0;i<8;i++)pinQ.push([st+BIT*(1.5+i),()=>{k|=(level?1:0)<<i;}]); pinQ.push([st+BIT*9.5,()=>{st=-1; if(level)got(k); else rxB=[];}]); pinQ.sort((a,b)=>a[0]-b[0]);} });
 const out=(p:number[])=>{let t=now()+0.2; for(const v of p){const b=[0,...[0,1,2,3,4,5,6,7].map(i=>v>>i&1),1]; b.forEach((x,i)=>pinQ.push([t+i*BIT,()=>m.gpio[4].setInputValue(!!x)])); t+=BIT*10.2;} pinQ.sort((a,b)=>a[0]-b[0]);};
 const sel=()=>{const a:number[]=[]; for(let c=1;c<=12;c++)if(!on.has('NCS_'+String(c).padStart(2,'0')))a.push(c); return a;};
 let last=0; const u=(v:number)=>{v=Math.round(v); return [v&255,v>>8&255,v>>16&255];};
 let dbn=0; const got=(k:number)=>{ if(dbn++<0)relLog.push(`   MOSI-Byte ${k.toString(16)} @${now().toFixed(2)}`); if(now()-last>3)rxB=[]; last=now(); rxB.push(k); if(rxB.length>6)rxB=rxB.slice(-6);
  const [a,b]=rxB; if(rxB.length===2&&a===0x58){ const s=sel(); blReq++; if(s.length!==1){relLog.push(`[${now().toFixed(0)}] Auswahl ${s}`);return;} blOk++; const c=s[0]; const I=rly[c]?0.5*c:0;
   if(b===0xAA){const p=[0x55,...u(I*325097),...u(230*13854.4),...u(I*325097),...u(I*230*703.7),...u(1000),0x20,0x4e,0,0,0,0]; p.push(~(0x58+p.reduce((x,y)=>x+y,0))&255); out(p);}
   else {const w=Math.sin(2*Math.PI*(now()-ph0(c))/20); const v=Math.round(b===2?300000*w:I*40000*w)&0xFFFFF; const p=u(v); p.push(~(0x58+b+p[0]+p[1]+p[2])&255); out(p);} rxB=[]; }
  if(rxB.length===6&&a===0xA8){ if((~(rxB.slice(0,5).reduce((x,y)=>x+y,0))&255)===rxB[5]&&b===0x18+0){} if(rxB[2]===0x26){cf1=true; relLog.push(`[${now().toFixed(0)}] CF1 auf Nulldurchgang gestellt (Reg ${b.toString(16)})`);} rxB=[]; } };
 const z=()=>{ if(cf1){irq(false); pinQ.push([now()+10,()=>irq(true)]);} pinQ.push([Math.floor(now()/20+1.0001)*20+0,z]); pinQ.sort((a,b)=>a[0]-b[0]); }; pinQ.push([20,z]); irq(true);
}
for(const c of m.pwm.channels)for(const a of [c.alarmA,c.alarmB,c.alarmBottom]){a.cancel(); a.schedule=()=>{};}
const NS=1000/133; const smT:any={}; for(const p of m.pio)p.run=()=>{};
function pios(){const t=(sim.clock as any).nanos; for(let pi=0;pi<2;pi++){const p=m.pio[pi]; if(p.stopped)continue; for(let k=0;k<4;k++){const sm=p.machines[k]; if(!sm.enabled)continue; const id=pi*4+k; let n=smT[id]; if(n===undefined||n<t-200000||sm.waiting)n=t; const div=(sm.clockDivInt+sm.clockDivFrac/256)*NS; let g=0; while(n<=t&&g++<200){const c=sm.cycles; sm.step(); p.checkChangedPins(); n+=Math.max(1,sm.cycles-c)*div; if(sm.waiting)break;} smT[id]=n;}}}
function phys(){ pios();  while(pinQ.length&&pinQ[0][0]<=now())pinQ.shift()[1](); if(wdOn&&now()-lastLatch>wd){wdOn=false; relLog.push(`[${now().toFixed(1)}] WAECHTER: alle Ausgaenge aus`); on=new Set(); if(kind==='hza')irq(true);} }
// ---- ETS-Ersatz: Programmierung ueber den nachgebildeten Bus
const ETS=process.env.ETS?JSON.parse(readFileSync(process.env.ETS,'utf8')):null; const PA=0x1105, SRC=0x11FA; const rx:any[]=[];
const frame=(dst:number,grp:boolean,apdu:number[])=>{let f:number[]; const l=apdu.length-1; if(l<=15)f=[0xBC,SRC>>8,SRC&255,dst>>8,dst&255,(grp?0x80:0)|0x60|l,...apdu]; else f=[0x3C,(grp?0x80:0)|0x60,SRC>>8,SRC&255,dst>>8,dst&255,l,...apdu]; f.push(~f.reduce((a,b)=>a^b,0)&255); return f;};
const send=(dst:number,grp:boolean,apdu:number[])=>{feed(frame(dst,grp,apdu)); nextTx=Math.max(nextTx,now()+4);};
let gen:any=null, wait=0; const resp:any[]=[];
function* prog():any{ const pw=(o:number,pid:number,d:number[],n=1)=>send(PA,false,[3,0xD7,o,pid,n<<4,1,...d]); 
 console.log(`[${now().toFixed(0)}] ETS: PROG-Taste druecken`); m.gpio[10].setInputValue(false); yield 150; m.gpio[10].setInputValue(true); yield 300; console.log('   PROG-LED',m.gpio[9].value===GPIOPinState.High?'an':'aus');
 send(0,true,[0,0xC0,PA>>8,PA&255]); yield 400;
 resp.length=0; send(PA,false,[3,0x00]); yield 200; console.log('   Maske',JSON.stringify(resp));
 const st=async()=>0;
 for(const o of [4,3,2,1]){pw(o,5,[4,0,0,0,0,0,0,0,0,0]); yield 200;}
 for(const o of [4,1,2,3]){ const d=Buffer.from(ETS.tab[o],'hex'); pw(o,5,[1,0,0,0,0,0,0,0,0,0]); yield 150; const L=d.length; pw(o,5,[3,0x0B,L>>>24,L>>16&255,L>>8&255,L&255,1,0,0,0]); yield 400;
  resp.length=0; send(PA,false,[3,0xD5,o,7,0x10,1]); yield 200; const r=resp.find((x:any)=>(x[0]&3)===3&&x[1]===0xD6&&x[3]===7); if(!r){console.log('keine Tabellenadresse',resp);return;} const base=(r[6]<<24|r[7]<<16|r[8]<<8|r[9])>>>0;
  let ok=0,k=0; for(let i=0;i<L;i+=200){const b=[...d.subarray(i,i+200)]; const a=base+i; resp.length=0; send(PA,false,[1,0xFB,b.length,a>>16&255,a>>8&255,a&255,...b]); k++; let w=0; while(w<1500&&!resp.some((x:any)=>x[1]===0xFC)){yield 20; w+=20;} const q=resp.find((x:any)=>x[1]===0xFC); if(q&&(q[2]===0||q[2]===1))ok++; else if(k<4)console.log('  Schreiben?',JSON.stringify(q));}
  if(o===4){pw(4,13,[0,0xFA,ETS.app>>8,ETS.app&255,ETS.ver]); yield 200;}
  resp.length=0; pw(o,5,[2,0,0,0,0,0,0,0,0,0]); yield 1200; console.log(`[${now().toFixed(0)}] ETS: Tabelle ${o}: ${L} Byte ab ${base}, ${ok}/${k} Bloecke bestaetigt, Zustand ${JSON.stringify(resp.map((x:any)=>x.slice(6)))}`); }
 send(PA,false,[3,0x80]); yield 1500; require0('writeFileSync')(process.env.FLASHOUT!,m.flash); console.log(`[${now().toFixed(0)}] ETS: fertig, Flash gesichert, geloescht/geschrieben ${er}/${pr}`); ende=now(); }
import * as fs0 from 'fs'; const require0=(n:string)=>(fs0 as any)[n]; let ende=1e12; let lp=0; const prog1=()=>{if(Date.now()-lp>8000){lp=Date.now(); console.log(`   .. sim ${now().toFixed(1)} ms, pinQ ${pinQ.length}, txq ${txq.length}, bl ${blReq}/${blOk}, PC ${m.core.PC.toString(16)}, wait ${m.core.waiting}`);}};
if(process.env.FLASHIN)m.flash.set(readFileSync(process.env.FLASHIN).subarray(+(process.env.FB||0xC0000)),+(process.env.FB||0xC0000));
const C=(cmds||'').split(',').filter(Boolean); let ci=0; let nextCmd=4000;
m.core.PC=0x10000000; const end=+secs*1000; const t0=Date.now();
const mm:any=m; 
const br:Uint32Array=bootromB1; const rb=new Uint8Array(br.buffer,br.byteOffset,br.byteLength); const h=(a:number)=>rb[a]|rb[a+1]<<8;
const rom:any={}; for(let t=h(0x14);h(t);t+=4) rom[String.fromCharCode(rb[t],rb[t+1])]=h(t+2)&~1;
const hook:any={}; let er=0,pr=0; const rd=(a:number)=>m.readUint8(a);
hook[rom['RE']]=()=>{er++; m.flash.fill(255,m.core.registers[0],m.core.registers[0]+m.core.registers[1]);};
hook[rom['RP']]=()=>{pr++; const [d,a,n]=m.core.registers; for(let i=0;i<n;i++)m.flash[d+i]&=rd(a+i);};
for(const k of ['IF','EX','FC','CX'])hook[rom[k]]=()=>{};
const rel:any[]=[];
function step(){ prog1(); for(let i=0;i<4000;i++){ if(m.core.waiting){const n=(sim.clock as any).nanosToNextAlarm; (sim.clock as any).tick(n>0?n:1000); m.core.waiting=m.core.waiting&&!0;} else {const hk=m.core.PC<0x4000&&hook[m.core.PC]; if(hk){hk(); m.core.PC=m.core.registers[14]&~1;} const c=m.core.executeInstruction(); (sim.clock as any).tick(c*NS);} bus(); if(!(i&7))phys(); }
 for(const r of rel)if(btn[r[1]]&&now()>r[0])btn[r[1]]=0;

 if(ETS&&!process.env.FLASHIN&&now()>1500){ if(!gen){gen=prog();} if(now()>=wait&&txq.length===0){const r=gen.next(); if(!r.done)wait=now()+r.value;} }
 if(ci<C.length&&now()>nextCmd){nextCmd=now()+400; console.log('>>> '+C[ci]); if(C[ci][0]==='!'){relLog.push(`[${now().toFixed(0)}] Pegel `+D.lvl.map((x:number)=>(x/655.35).toFixed(1)).join(' '));} else if(C[ci][0]==='#'){const [g,...v]=C[ci].slice(1).split('='); send(parseInt(g,16),true,[0,0x80,...v[0].split('.').map(x=>parseInt(x,16))]);} else if(C[ci][0]==='@'){const [g,v]=C[ci].slice(1).split('='); send(parseInt(g,16),true,[0,0x80|+v]);} else if(C[ci][0]==='~'){nextCmd=now()+ +C[ci].slice(1);} else if(C[ci][0]==='+'){const k=C[ci].slice(1).split(':'); btn[k[0]]=1; const t=now()+(+k[1]||250); rel.push([t,k[0]]); nextCmd=t+400;} else for(const ch of C[ci]+'\r')cdc.sendSerialByte(ch.charCodeAt(0)); ci++;}
 if(now()<end&&now()<ende&&Date.now()-t0<(+(process.env.WALL||540))*1000)setImmediate(step); else {console.log('Zeit',now().toFixed(0),'ms; UART→BCU',tx.length,'Byte:',tx.slice(0,40).map(x=>x.toString(16)).join(' '),'Baud',m.uart[0].baudRate); console.log(relLog.slice(0,60).join('\n')); console.log('Relais',rly.slice(1).join(''),'max Spulen',maxCoil,'BL-Anfragen',blReq,blOk,'an:',[...on].filter(x=>!x.startsWith('NCS')).join(' ')); if(kind==='dim')console.log('Rahmen',D.frames,'fehlerhaft',D.bad,'Freigabe',D.flags,'PWM',D.f,'Pegel %',D.lvl.map((x:number)=>(x/655.35).toFixed(1)).join(' ')); console.log('Telegramme',L); console.log('Flash loeschen/schreiben',er,pr); console.log('Flanken GPIO',cnt); console.log('Latch',lat.length,lat.slice(0,3),lat.slice(-3)); console.log(Object.entries(W).sort((a:any,b:any)=>b[1]-a[1]).slice(0,8)); const st:any={}; for(let k=0;k<20000;k++){const p=m.core.PC.toString(16); st[p]=(st[p]||0)+1; m.core.waiting=false; m.core.executeInstruction(); (sim.clock as any).tick(NS);} console.log('PCS',Object.entries(st).sort((a:any,b:any)=>b[1]-a[1]).slice(0,12).map((x:any)=>x[0]).join(' '),'LR',(m.core.registers[14]>>>0).toString(16)); process.exit(0);} }
step();
