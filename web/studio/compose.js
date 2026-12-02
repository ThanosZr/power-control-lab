'use strict';
// 5.1.8 (ROADMAP §104 step 2, §102 foundation 2): circuits from code. One implementation of the checks, used by JavaScript
// (Compose.Circuit, in the page and in Node) and by Python (pcl/compose.py sends {action:'compose', op, project, …}
// through scenario.js, so the messages are the same in both). Everything works on the project JSON of the editor:
// components {id, type, x, y, rot, flip, label, params} and wires {id, a:{c,p}, b:{c,p}, pts}; a wire without points
// is routed by the editor when the project opens.
//   add(type, id, params, at)      a part: the type (a suggestion when it is close to one), the id, every parameter
//                                  (its name, its value by its kind, and for numbers the unit: '10 µF', '4,7k', '100 Ω')
//   connect(a, b)                  two pins ('R1.b', 'C1.p', or 'gnd'): they exist, electrical with electrical, signal with
//                                  signal (never two outputs), the same width of a bus
//   disconnect(a, b), remove(id), set(id, k, v), rename(old, new)
//   ends(id)                       the two pins a part has in a series chain (R: a → b, a source: n → p, a block: input →
//                                  output), or why it has none
//   check()                        what the solver says of the whole circuit (MNA.buildNetlist) and the free pins
// No part is placed on another: without a place, the next free cell of a grid of 140 × 140.
(function(root){
 const P=root.Parts||(typeof require!=='undefined'?require('./parts.js'):null);
 const MNA=()=>root.MNA||(typeof require!=='undefined'?require('./mna.js'):null);

 class ComposeError extends Error{constructor(msg){super(msg);this.name='ComposeError';}}
 const fail=m=>{throw new ComposeError(m);};
 // types that only the app makes (a junction of wires, an instance of a subcircuit, the inner parts of the detailed models)
 const INTERNAL=new Set(Object.keys(P.PARTS).filter(k=>P.PARTS[k].hidden));
 const ID_RX=/^[A-Za-z][A-Za-z0-9_]*$/;
 const SOURCES=new Set(['VDC','VAC','IDC','ILG','VIMP']);   // in a chain they are passed from n to p
 const GRID=140,COLS=6,X0=100,Y0=100;

 // ---------------------------------------------------------------- names, and the nearest one
 function dist(a,b){const m=a.length,n=b.length;if(!m)return n;if(!n)return m;let p=Array.from({length:n+1},(_,j)=>j);
  for(let i=1;i<=m;i++){const q=[i];for(let j=1;j<=n;j++)q[j]=Math.min(p[j]+1,q[j-1]+1,p[j-1]+(a[i-1]===b[j-1]?0:1));p=q;}return p[n];}
 function nearest(word,list){const w=String(word).toLowerCase();let best=null,bd=Infinity;
  for(const x of list){const d=dist(w,String(x).toLowerCase());if(d<bd){bd=d;best=x;}}
  return best!==null&&bd<=Math.max(1,Math.floor(w.length/3))?best:null;}
 const maybe=(word,list)=>{const n=nearest(word,list);return n?` Μήπως εννοείς «${n}»;`:'';};
 const listOf=(a,n=12)=>a.length>n?a.slice(0,n).join(', ')+`, … (${a.length})`:a.join(', ');

 function types(){return Object.keys(P.PARTS).filter(k=>!INTERNAL.has(k));}
 function typeOf(t){const s=String(t??'').trim();if(P.PARTS[s]&&!INTERNAL.has(s))return s;
  const up=types().find(k=>k.toLowerCase()===s.toLowerCase());if(up)return up;
  if(INTERNAL.has(s))fail(`Ο τύπος «${s}» φτιάχνεται μόνο από την εφαρμογή (${P.PARTS[s].name}).`);
  fail(`Δεν υπάρχει τύπος στοιχείου «${s}».`+maybe(s,types())+' Όλοι οι τύποι: Compose.types() (στην Python: parts()).');}

 // ---------------------------------------------------------------- values
 const EXP={G:9,M:6,k:3,K:3,m:-3,u:-6,'µ':-6,'μ':-6,n:-9,p:-12,f:-15};
 const ALIAS={ohm:'Ω',ohms:'Ω',Ohm:'Ω',Ohms:'Ω',deg:'°',degrees:'°','Ω':'Ω'};
 const normU=u=>{u=String(u??'').replace(/\s+/g,'');return ALIAS[u]??u;};
 const scale=(x,e)=>e?Number(x+'e'+e):Number(x);   // through the exponent, so 50u is exactly 5e-05 (as pcl.parse_value)
 // a number written with its unit: '10 µF', '4,7k', '100Ω', '5 mm' (unit m), '2 MW' (unit kW → 2000)
 function parseNum(v,unit){
  if(typeof v==='number')return Number.isFinite(v)?{x:v}:{err:'δεν είναι πεπερασμένος αριθμός'};
  if(typeof v==='boolean'||v===null||v===undefined||typeof v==='object')return {err:'θέλει αριθμό'};
  const s=String(v).trim();if(!s)return {err:'είναι κενό'};
  if(s.startsWith('='))return {x:s};                                    // an expression of the inputs of the circuit (4.17.1)
  const m=s.replace(/(\d),(\d)/g,'$1.$2').match(/^([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*(.*)$/);
  if(!m)return {err:'δεν είναι αριθμός'};
  let mant=m[1];const rest=normU(m[2]),U=normU(unit);
  let e0=0;if(/[eE]/.test(mant)){const [a,b]=mant.split(/[eE]/);mant=a;e0=+b;}
  const ok=e=>({x:scale(mant,e0+e)});
  if(!rest||rest===U)return ok(0);
  const pe=EXP[rest[0]],base=normU(rest.slice(1)),ue=U&&EXP[U[0]]!==undefined&&U.length>1?EXP[U[0]]:null;
  if(pe!==undefined&&(!base||base===U))return ok(pe);
  if(ue!==null&&base===U.slice(1)&&pe!==undefined)return ok(pe-ue);  // 2 MW for a parameter in kW
  if(ue!==null&&rest===U.slice(1))return ok(-ue);                     // 500 W for a parameter in kW
  return {err:U?`θέλει ${U}, όχι ${rest}`:`είναι χωρίς μονάδα (όχι ${rest})`};}

 function paramDefs(type){return P.PARTS[type].params||[];}
 // the value of parameter k of a part of `type`, checked: what is stored in the project
 function value(type,id,k,v){const d=paramDefs(type).find(q=>q.k===k);
  if(!d){const names=paramDefs(type).map(q=>q.k);fail(`Το ${id} (${P.PARTS[type].name}) δεν έχει παράμετρο «${k}».`+maybe(k,names)+(names.length?` Έχει: ${listOf(names)}.`:' Δεν έχει παραμέτρους.'));}
  const where=`${id}.${k} (${d.label||k})`;
  if(d.type==='num'){
   if(Array.isArray(v))return v.map(x=>{const r=parseNum(x,d.unit);if(r.err)fail(`${where}: «${x}» ${r.err}.`);return r.x;}).join('; ');
   if(typeof v==='string'&&v.includes(';')){const parts=v.split(';').map(x=>x.trim()).filter(Boolean);for(const x of parts){const r=parseNum(x,d.unit);if(r.err)fail(`${where}: «${x}» ${r.err}.`);}return v;}
   const r=parseNum(v,d.unit);if(r.err)fail(`${where}: «${v}» ${r.err}.`);return r.x;}
  if(d.type==='select'){const opts=(d.options||[]).map(o=>Array.isArray(o)?o:[o,o]),s=String(v??'').trim();
   const o=opts.find(q=>String(q[0])===s)||opts.find(q=>String(q[0]).toLowerCase()===s.toLowerCase()||String(q[1]).toLowerCase()===s.toLowerCase());
   if(!o)fail(`${where}: «${v}» δεν είναι μία από τις επιλογές: ${opts.map(q=>q[0]===q[1]?`«${q[0]}»`:`«${q[0]}» (${q[1]})`).join(', ')}.`+maybe(s,opts.map(q=>q[0])));
   return o[0];}
  if(d.type==='bool'){if(v===true||v===false)return v;const s=String(v).trim().toLowerCase();
   if(['1','true','on','ναι','yes'].includes(s))return true;if(['0','false','off','όχι','no'].includes(s))return false;
   fail(`${where}: «${v}» θέλει true ή false.`);}
  if(d.type==='ref'){const s=String(v??'').trim();if(s&&!ID_RX.test(s))fail(`${where}: «${v}» δεν είναι id στοιχείου.`);return s;}
  if(typeof v==='object'&&v!==null)fail(`${where}: θέλει κείμενο.`);
  return String(v??'');}

 // ---------------------------------------------------------------- pins
 function pinInfo(c){const o={};for(const k of Object.keys(P.elPins(c)))o[k]={kind:'el',w:P.pinWidth(c,k)};
  for(const [k,s] of Object.entries(P.sigPins(c)))o[k]={kind:s.dir,w:P.pinWidth(c,k)};return o;}
 // a stored value as the person reads it: 4,7 kΩ, 10 μF, «sig»
 function show(type,k,v){const d=paramDefs(type).find(q=>q.k===k);if(!d)return String(v);
  if(d.type==='num'&&typeof v==='number')return d.unit?P.eng(v,d.unit):P.fmtNum(v,{maximumSignificantDigits:6});
  if(typeof v==='string')return d.type==='num'?v:`«${v}»`;return String(v);}
 const kindText=k=>k==='el'?'ηλεκτρικός':k==='in'?'είσοδος σήματος':'έξοδος σήματος';

 // ---------------------------------------------------------------- the circuit
 class Circuit{
  constructor(project){this.p=project||{version:4,components:[],wires:[]};if(!Array.isArray(this.p.components))this.p.components=[];if(!Array.isArray(this.p.wires))this.p.wires=[];
   if(this.p.version===undefined)this.p.version=4;this.log=[];}
  project(){return JSON.parse(JSON.stringify(this.p));}
  comp(id){const c=this.p.components.find(x=>x.id===id);if(c)return c;
   const ids=this.p.components.filter(x=>x.type!=='JUNC'&&x.type!=='GND').map(x=>x.id);
   fail(`Δεν υπάρχει στοιχείο «${id}».`+maybe(id,ids)+(ids.length?` Υπάρχουν: ${listOf(ids)}.`:' Το κύκλωμα είναι άδειο.'));}
  taken(id){return this.p.components.some(c=>c.id===id)||this.p.wires.some(w=>w.id===id);}
  newId(prefix){let i=1;while(this.taken(prefix+i))i++;return prefix+i;}
  place(at,type){if(at&&Number.isFinite(+at.x)&&Number.isFinite(+at.y))return [Math.round(+at.x/10)*10,Math.round(+at.y/10)*10];
   const n=this.p.components.filter(c=>c.type!=='GND'&&c.type!=='JUNC').length;
   for(let k=n;;k++){const x=X0+GRID*(k%COLS),y=Y0+GRID*Math.floor(k/COLS);if(!this.p.components.some(c=>c.x===x&&c.y===y))return [x,y];}}

  add(type,id,params,at){const T=typeOf(type),d=P.PARTS[T];
   if(id===undefined||id===null||id===''){id=this.newId(d.prefix||T);}
   else{id=String(id);if(!ID_RX.test(id))fail(`Το id «${id}» θέλει γράμματα, ψηφία και _, και να ξεκινά με γράμμα (όχι . / : ή κενό).`);
    if(this.taken(id))fail(`Το id «${id}» υπάρχει ήδη· διάλεξε άλλο, ή άφησέ το κενό για το επόμενο ελεύθερο (${this.newId(d.prefix||T)}).`);}
   const pr={};for(const [k,v] of Object.entries(params||{}))pr[k]=value(T,id,k,v);
   const [x,y]=this.place(at,T);
   const c={id,type:T,x,y,rot:+(at?.rot)||0,flip:!!at?.flip,label:(at?.label)||id,params:pr};
   this.p.components.push(c);this.log.push({op:'add',id,type:T,name:d.name,params:Object.fromEntries(Object.entries(pr).map(([k,v])=>[k,show(T,k,v)]))});return id;}

  endpoint(e){if(e&&typeof e==='object'&&e.c)return {c:String(e.c),p:String(e.p)};
   const s=String(e??'').trim();const m=s.match(/^([A-Za-z][A-Za-z0-9_]*)(?:[.:]([A-Za-z0-9_]+))?$/);
   if(!m)fail(`«${s}»: γράψε <id>.<ακροδέκτης>, π.χ. R1.a ή C1.p.`);
   const c=this.comp(m[1]);let p=m[2];const pins=Object.keys(pinInfo(c));
   if(!p){if(pins.length===1)p=pins[0];else fail(`Το ${c.id} έχει ${pins.length} ακροδέκτες (${listOf(pins)}): γράψε ποιον, π.χ. ${c.id}.${pins[0]}.`);}
   if(!pins.includes(p))fail(`Το ${c.id} (${P.PARTS[c.type].name}) δεν έχει ακροδέκτη «${p}».`+maybe(p,pins)+` Έχει: ${listOf(pins)}.`);
   return {c:c.id,p};}
  pinOf(e){const c=this.comp(e.c);return pinInfo(c)[e.p];}
  connect(a,b){
   if(isGnd(a)&&isGnd(b))fail('Δύο γειώσεις μαζί δεν κάνουν σύνδεση.');
   if(isGnd(a))[a,b]=[b,a];
   const A=this.endpoint(a);if(isGnd(b))return this.ground(A);
   const B=this.endpoint(b);
   if(A.c===B.c&&A.p===B.p)fail(`${A.c}.${A.p}: ένας ακροδέκτης δεν συνδέεται με τον εαυτό του.`);
   const pa=this.pinOf(A),pb=this.pinOf(B);
   if((pa.kind==='el')!==(pb.kind==='el'))fail(`${A.c}.${A.p} είναι ${kindText(pa.kind)}, ${B.c}.${B.p} ${kindText(pb.kind)}: ένα σύρμα ενώνει ηλεκτρικό με ηλεκτρικό, σήμα με σήμα (για να μετρήσεις, ένα όργανο μέτρησης).`);
   if(pa.kind==='out'&&pb.kind==='out')fail(`${A.c}.${A.p} και ${B.c}.${B.p} είναι και οι δύο έξοδοι σήματος: μία έξοδος οδηγεί εισόδους, όχι άλλη έξοδο.`);
   if(pa.w!==pb.w)fail(`${A.c}.${A.p} είναι δίαυλος ${pa.w} γραμμών, ${B.c}.${B.p} ${pb.w}: ίδιο πλάτος στις δύο άκρες.`);
   const same=w=>(w.a.c===A.c&&w.a.p===A.p&&w.b.c===B.c&&w.b.p===B.p)||(w.a.c===B.c&&w.a.p===B.p&&w.b.c===A.c&&w.b.p===A.p);
   if(this.p.wires.some(same))return null;
   const id=this.newId('w');this.p.wires.push({id,a:A,b:B,pts:[]});this.log.push({op:'connect',a:A.c+'.'+A.p,b:B.c+'.'+B.p});return id;}
  ground(A){const pa=this.pinOf(A);if(pa.kind!=='el')fail(`${A.c}.${A.p} είναι ${kindText(pa.kind)}: η γείωση μπαίνει σε ηλεκτρικό ακροδέκτη.`);
   const c=this.comp(A.c),q=P.pinPos(c,A.p)||[c.x,c.y];const id=this.newId('G');
   const gx=Math.round(q[0]/10)*10,gy=Math.round((q[1]+40)/10)*10;
   this.p.components.push({id,type:'GND',x:gx,y:gy,rot:0,flip:false,label:'0 V',params:{}});
   const w=this.newId('w');this.p.wires.push({id:w,a:A,b:{c:id,p:'g'},pts:[]});this.log.push({op:'ground',a:A.c+'.'+A.p,g:id});return w;}
  disconnect(a,b){const A=this.endpoint(a),B=this.endpoint(b),n0=this.p.wires.length;
   this.p.wires=this.p.wires.filter(w=>!((w.a.c===A.c&&w.a.p===A.p&&w.b.c===B.c&&w.b.p===B.p)||(w.a.c===B.c&&w.a.p===B.p&&w.b.c===A.c&&w.b.p===A.p)));
   if(this.p.wires.length===n0)fail(`Δεν υπάρχει σύρμα από το ${A.c}.${A.p} στο ${B.c}.${B.p}.`);this.log.push({op:'disconnect',a:A.c+'.'+A.p,b:B.c+'.'+B.p});return n0-this.p.wires.length;}
  remove(id){const w=this.p.wires.find(x=>x.id===id);if(w){this.p.wires=this.p.wires.filter(x=>x!==w);this.log.push({op:'unwire',id});return 1;}
   const c=this.comp(id),gone=new Set([c.id]);
   // a ground left alone goes with the part
   for(const x of this.p.wires){const o=x.a.c===c.id?x.b.c:x.b.c===c.id?x.a.c:null;if(o){const g=this.p.components.find(q=>q.id===o);
    if(g&&g.type==='GND'&&this.p.wires.filter(y=>y.a.c===o||y.b.c===o).length===1)gone.add(o);}}
   this.p.components=this.p.components.filter(x=>!gone.has(x.id));const n=this.p.wires.length;
   this.p.wires=this.p.wires.filter(x=>!gone.has(x.a.c)&&!gone.has(x.b.c));this.log.push({op:'remove',id:c.id,wires:n-this.p.wires.length});return 1+n-this.p.wires.length;}
  set(id,k,v){if(v===undefined&&String(id).includes('.')){v=k;k=undefined;}if(k===undefined){const s=String(id),i=s.indexOf('.');if(i<1)fail(`«${s}»: γράψε <id>.<παράμετρος>, π.χ. R1.R.`);k=s.slice(i+1);id=s.slice(0,i);}
   const c=this.comp(id);const x=value(c.type,c.id,k,v);(c.params||(c.params={}))[k]=x;this.log.push({op:'set',id:c.id,k,v:x,text:show(c.type,k,x)});return x;}
  get(id,k){if(k===undefined){const s=String(id),i=s.indexOf('.');k=s.slice(i+1);id=s.slice(0,i);}
   const c=this.comp(id);const d=paramDefs(c.type).find(q=>q.k===k);if(!d){value(c.type,c.id,k,0);}
   return (c.params&&k in c.params)?c.params[k]:d.def;}
  rename(old,nw){const c=this.comp(old);nw=String(nw);if(nw===old)return old;
   if(!ID_RX.test(nw))fail(`Το id «${nw}» θέλει γράμματα, ψηφία και _, και να ξεκινά με γράμμα.`);if(this.taken(nw))fail(`Το id «${nw}» υπάρχει ήδη.`);
   c.id=nw;if(c.label===old)c.label=nw;
   for(const w of this.p.wires){if(w.a.c===old)w.a.c=nw;if(w.b.c===old)w.b.c=nw;}
   for(const q of this.p.components)for(const d of paramDefs(q.type))if(d.type==='ref'&&q.params&&q.params[d.k]===old)q.params[d.k]=nw;
   this.log.push({op:'rename',from:old,to:nw});return nw;}
  // the two pins of a part in a series chain
  ends(id){const c=this.comp(id),pi=pinInfo(c),el=Object.keys(pi).filter(k=>pi[k].kind==='el');
   const ins=Object.keys(pi).filter(k=>pi[k].kind==='in'),outs=Object.keys(pi).filter(k=>pi[k].kind==='out');
   if(el.length===2)return SOURCES.has(c.type)?[el[1],el[0]]:[el[0],el[1]];
   if(el.length===1&&!ins.length&&!outs.length)return [el[0],el[0]];
   if(!el.length&&ins.length<=1&&outs.length<=1&&(ins.length||outs.length))return [ins[0]||null,outs[0]||null];
   const all=Object.keys(pi);
   fail(`Το ${c.id} (${P.PARTS[c.type].name}) έχει ${all.length} ακροδέκτες (${listOf(all)}): σε σειρά γράψε ποιον, π.χ. ${c.id}.${all[0]}.`);}
  // the pins nothing is connected to (electrical pins and signal inputs; an unused output is fine)
  free(){const used=new Set();for(const w of this.p.wires){used.add(w.a.c+'.'+w.a.p);used.add(w.b.c+'.'+w.b.p);}const out=[];
   for(const c of this.p.components){if(c.type==='JUNC'||c.type==='NOTE')continue;const pi=pinInfo(c);
    for(const [k,q] of Object.entries(pi))if(q.kind!=='out'&&!used.has(c.id+'.'+k))out.push(c.id+'.'+k);}return out;}
  // what the solver says of the circuit: its warnings, or the error that stops it
  check(){const free=this.free(),M=MNA();let warnings=[],error=null;
   if(!this.p.components.length)return {ok:false,error:'Το κύκλωμα είναι άδειο.',warnings,free};
   if(M){try{const net=M.buildNetlist(this.p);warnings=(net.warnings||[]).map(String);}catch(e){error=String(e&&e.message||e);}}
   return {ok:!error,error,warnings,free};}
  info(id){const c=this.comp(id),d=P.PARTS[c.type],pi=pinInfo(c);
   return {id:c.id,type:c.type,name:d.name,params:{...P.defaults(c.type),...(c.params||{})},set:Object.keys(c.params||{}),shown:Object.fromEntries(Object.entries(c.params||{}).map(([k,v])=>[k,show(c.type,k,v)])),
    pins:Object.fromEntries(Object.entries(pi).map(([k,q])=>[k,{...q,to:this.p.wires.filter(w=>(w.a.c===c.id&&w.a.p===k)||(w.b.c===c.id&&w.b.p===k)).map(w=>w.a.c===c.id&&w.a.p===k?w.b.c+'.'+w.b.p:w.a.c+'.'+w.a.p)}]))};}
 }
 const isGnd=e=>typeof e==='string'&&/^(gnd|0)$/i.test(e.trim());

 // ---------------------------------------------------------------- a part type, for help and for the catalogue
 function describe(type,params){const T=typeOf(type),d=P.PARTS[T],c={id:T,type:T,params:params||{}},pi=pinInfo(c);
  let ends=null;try{ends=new Circuit({version:4,components:[{...c,x:0,y:0}],wires:[]}).ends(T);}catch(e){}
  return {type:T,name:d.name,group:d.group,prefix:d.prefix||T,pins:pi,ends,
   params:paramDefs(T).map(q=>({k:q.k,label:q.label||q.k,type:q.type,unit:q.unit||'',def:q.def,...(q.options?{options:q.options.map(o=>Array.isArray(o)?o:[o,o])}:{}),...(q.hint?{hint:q.hint}:{})}))};}

 // ---------------------------------------------------------------- one request (pcl/compose.py, through scenario.js)
 // {op, project, …} → {project, value}; the project comes back changed only when the request changes it
 function apply(q){const C=new Circuit(q.project);const a=q.args||[];let v;
  switch(q.op){
   case 'add':v=C.add(a[0],a[1],a[2],a[3]);break;
   case 'connect':v=C.connect(a[0],a[1]);break;
   case 'disconnect':v=C.disconnect(a[0],a[1]);break;
   case 'remove':v=C.remove(a[0]);break;
   case 'set':v=C.set(a[0],a[1],a[2]);break;
   case 'get':v=C.get(a[0],a[1]);break;
   case 'rename':v=C.rename(a[0],a[1]);break;
   case 'ends':v=C.ends(a[0]);break;
   case 'free':v=C.free();break;
   case 'check':v=C.check();break;
   case 'info':v=C.info(a[0]);break;
   case 'describe':return {value:describe(a[0],a[1])};
   case 'num':{const r=parseNum(a[0],a[1]||'');if(r.err)fail(`«${a[0]}» ${r.err}.`);return {value:r.x};}
   case 'types':return {value:types().map(k=>({type:k,name:P.PARTS[k].name,group:P.PARTS[k].group}))};
   default:fail(`Άγνωστη ενέργεια σύνθεσης «${q.op}».`);}
  return {project:C.p,value:v===undefined?null:v,log:C.log};}

 const api={ComposeError,Circuit,apply,describe,types,parseNum,nearest};
 root.Compose=api;if(typeof module!=='undefined')module.exports=api;
})(typeof window!=='undefined'?window:globalThis);
