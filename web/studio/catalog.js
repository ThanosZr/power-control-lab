'use strict';
// 5.1.8 (ROADMAP §104 step 1, §102 foundation 1): the catalogue in the page. web/studio/catalog.json (made from the code by
// tools/catalog.py) describes every part, tutorial, card or window, button and section of the GUIDE and of the THEORY; here
// it is searched (Greek or English, with or without accents), «Άνοιγμα» goes there and «Δείξε μου» lights up where to
// click, step by step. Nothing changes the circuit without the person: «Άνοιγμα» of a tutorial loads it as the gallery does.
// The functions without the DOM (norm, search) also run in Node for the tests.
(function(root){
 const C={data:null,loading:null,ctx:null,tour:null};
 const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const KIND={part:['🔩','Στοιχείο'],tutorial:['📘','Tutorial'],panel:['🪟','Κάρτα ή παράθυρο'],control:['🔘','Κουμπί ή πεδίο'],guide:['📖','Οδηγός'],theory:['∑','Θεωρία']};

 // ---------------------------------------------------------------- the search (no DOM)
 const norm=s=>String(s??'').normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/ς/g,'σ');
 const toks=s=>norm(s).split(/[^\p{L}\p{N}+]+/u).filter(w=>w.length>1);
 // every word of the request must be found (as the start of a word of the entry, or inside its title); the score favours the
 // title, then the words, then the sentence, and parts and tutorials over buttons
 function search(entries,q,kind){const ws=toks(q);const out=[];
  for(const e of entries){if(kind&&e.kind!==kind)continue;
   if(!ws.length){out.push({e,s:0});continue;}
   const title=norm(e.title+' '+(e.en||'')),tw=toks(e.title+' '+(e.en||'')+' '+(e.type||'')),kw=[...(e.keys?.el||[]),...(e.keys?.en||[])].map(norm),text=norm(e.text);
   let s=0,all=true;
   for(const w of ws){let best=0;
    if(tw.some(x=>x===w))best=6;else if(tw.some(x=>x.startsWith(w)))best=4;else if(title.includes(w))best=3;
    else if(kw.some(x=>x===w))best=3;else if(kw.some(x=>x.startsWith(w)))best=2;else if(text.includes(w))best=1;
    if(!best){all=false;break;}s+=best;}
   if(all)out.push({e,s:s+(e.kind==='part'||e.kind==='tutorial'?0.5:e.kind==='control'?-0.5:0)});}
  out.sort((a,b)=>b.s-a.s);return out.map(x=>x.e);}

 // ---------------------------------------------------------------- loading
 function load(){if(C.data)return Promise.resolve(C.data);if(C.loading)return C.loading;
  C.loading=fetch('studio/catalog.json').then(r=>{if(!r.ok)throw new Error('HTTP '+r.status);return r.json();}).then(d=>{C.data=d;return d;}).catch(e=>{C.loading=null;throw e;});
  return C.loading;}
 const entry=id=>C.data?.entries.find(e=>e.id===id)||null;

 // ---------------------------------------------------------------- the window
 const $=s=>document.querySelector(s);
 function init(ctx){C.ctx=ctx;const w=$('#catalog');if(!w)return;
  $('#catalog-close').onclick=()=>show(false);$('#cat-q').oninput=draw;$('#cat-kind').onchange=draw;
  $('#cat-q').addEventListener('keydown',e=>{if(e.key==='Escape'){show(false);}e.stopPropagation();});
  $('#cat-list').addEventListener('click',e=>{const b=e.target.closest('[data-cat-open],[data-cat-show],[data-cat-more]');if(!b)return;
   if(b.dataset.catOpen)open(b.dataset.catOpen);else if(b.dataset.catShow)tour(b.dataset.catShow);else more(b.dataset.catMore,b);});}
 function show(on=true,q){const w=$('#catalog');if(!w)return;w.hidden=!on;if(!on)return;
  if(q!==undefined)$('#cat-q').value=q;$('#cat-q').focus();
  $('#cat-list').innerHTML='<p class="muted">Φόρτωση του καταλόγου…</p>';
  load().then(draw,e=>{$('#cat-list').innerHTML=`<p class="bad">Ο κατάλογος δεν φορτώθηκε (${esc(e.message)}).</p>`;});}
 function sentence(t){return esc(t).replace(/`([^`]+)`/g,'<code>$1</code>');}
 function draw(){if(!C.data)return;const q=$('#cat-q').value,kind=$('#cat-kind').value,all=search(C.data.entries,q,kind),N=60;
  $('#cat-count').textContent=`${all.length} από ${C.data.entries.length}`;
  $('#cat-list').innerHTML=all.slice(0,N).map(e=>{const [ic,kn]=KIND[e.kind]||['•',e.kind];
   const sub=e.kind==='part'?` <small class="muted">${esc(e.type)}${e.en?' · '+esc(e.en):''}</small>`:e.en?` <small class="muted">${esc(e.en)}</small>`:'';
   return `<div class="cat-row" data-cat="${esc(e.id)}"><div class="cat-top"><span class="cat-ic" title="${esc(kn)}">${ic}</span><b>${esc(e.title)}</b>${sub}</div>`+
    (e.text?`<p class="cat-text">${sentence(e.text)}</p>`:'')+
    `<div class="cat-acts"><button data-cat-open="${esc(e.id)}">Άνοιγμα</button>`+(e.show&&e.show.length?`<button data-cat-show="${esc(e.id)}">Δείξε μου</button>`:'')+
    (e.kind==='part'||e.kind==='tutorial'?`<button data-cat-more="${esc(e.id)}">Λεπτομέρειες</button>`:'')+`</div></div>`;}).join('')+
   (all.length>N?`<p class="muted">… και ${all.length-N} ακόμη: γράψε περισσότερα.</p>`:all.length?'':'<p class="muted">Τίποτα· δοκίμασε άλλη λέξη, ελληνικά ή αγγλικά.</p>');}
 function more(id,btn){const e=entry(id);if(!e)return;const row=btn.closest('.cat-row');const old=row.querySelector('.cat-more');if(old){old.remove();return;}
  let h='';
  if(e.kind==='part'){h+=`<p><b>Ακροδέκτες:</b> ${Object.entries(e.pins).map(([k,v])=>`${esc(k)} <small class="muted">(${v==='el'?'ηλεκτρικός':v==='in'?'είσοδος':'έξοδος'})</small>`).join(', ')||'—'}</p>`;
   h+=`<table class="cat-params"><tbody>${e.params.map(q=>`<tr><td><code>${esc(q.k)}</code></td><td>${esc(q.label)}</td><td>${esc(q.unit)}</td><td>${q.options?esc(q.options.join(' | ')):esc(q.def??'')}</td></tr>`).join('')}</tbody></table>`;
   if(e.tutorials.length)h+=`<p><b>Στα tutorials:</b> ${e.tutorials.map(t=>`<button class="link" data-cat-open="tut:${esc(t)}">${esc(entry('tut:'+t)?.title||t)}</button>`).join(', ')}</p>`;
   h+=`<p class="muted small">Από κώδικα: <code>${esc(e.type)}(${e.main?esc(e.main):''}…)</code> στη γραμμή εντολών (GUIDE §66).</p>`;}
  if(e.kind==='tutorial'){h+=`<p><b>Στοιχεία:</b> ${e.parts.map(t=>`<button class="link" data-cat-open="part:${esc(t)}">${esc(t)}</button>`).join(', ')}</p>`;
   if(e.show.length)h+=`<ol>${e.show.map(s=>`<li>${esc(s.text)}</li>`).join('')}</ol>`;}
  row.insertAdjacentHTML('beforeend',`<div class="cat-more">${h}</div>`);}

 // ---------------------------------------------------------------- «Άνοιγμα»
 function open(id){const e=entry(id);if(!e)return false;const o=e.open||{},X=C.ctx||{};
  if(o.part){show(false);X.part?.(o.part);return true;}
  if(o.tutorial){show(false);X.tutorial?.(o.tutorial);return true;}
  if(o.doc){docShow(e);return true;}
  if(o.panel&&!o.focus){show(false);X.panel?.(o.panel);return true;}
  if(o.focus){show(false);if(o.panel)X.panel?.(o.panel);setTimeout(()=>{const t=document.querySelector(o.focus);if(t){t.scrollIntoView?.({block:'nearest'});t.focus?.();light(t);}},60);return true;}
  return false;}
 function docShow(e){const o=e.open;const box=$('#cat-list');box.innerHTML=`<p class="muted">Φόρτωση του ${esc(o.doc)}…</p>`;
  fetch('docs/'+o.doc+'.md').then(r=>{if(!r.ok)throw new Error('HTTP '+r.status);return r.text();}).then(t=>{const L=t.split('\n'),a=Math.max(0,(o.line||1)-1);let b=a+1;
    while(b<L.length&&!/^## /.test(L[b]))b++;
    box.innerHTML=`<div class="cat-doc"><button data-cat-back>← Πίσω στον κατάλογο</button><pre>${esc(L.slice(a,b).join('\n').trim())}</pre></div>`;
    box.querySelector('[data-cat-back]').onclick=draw;},
   err=>{box.innerHTML=`<p class="bad">Το ${esc(o.doc)} δεν διαβάστηκε (${esc(err.message)}): τα έγγραφα τα δίνει ο server από τον φάκελο του κώδικα (python run.py). Η ενότητα: ${esc(e.title)}, docs/${esc(o.doc)}.md, γραμμή ${o.line}.</p><button data-cat-back>← Πίσω</button>`;
    box.querySelector('[data-cat-back]').onclick=draw;});}

 // ---------------------------------------------------------------- «Δείξε μου»
 function light(t){t.classList.add('cat-hl');setTimeout(()=>t.classList.remove('cat-hl'),2200);}
 function tour(id){const e=entry(id);if(!e||!e.show?.length)return;const X=C.ctx||{};show(false);
  if(e.kind==='tutorial')X.tutorial?.(e.open.tutorial);
  C.tour={e,i:0};setTimeout(step,e.kind==='tutorial'?400:60);}
 function step(){const T=C.tour;if(!T)return;const s=T.e.show[T.i],X=C.ctx||{};let target=null;
  document.querySelectorAll('.cat-hl').forEach(x=>x.classList.remove('cat-hl'));
  if(s.panel)X.panel?.(s.panel);
  if(s.part)target=X.part?.(s.part);
  else if(s.comps?.length){X.select?.(s.comps);target=document.querySelector('#bench-card');}
  else if(s.target)target=document.querySelector(s.target);
  if(!target&&T.e.kind==='tutorial')target=document.querySelector('#bench-card');
  if(target){target.scrollIntoView?.({block:'nearest'});target.classList.add('cat-hl');}
  let b=$('#cat-tour');if(!b){b=document.createElement('div');b.id='cat-tour';b.className='cat-tour';document.body.appendChild(b);}
  const n=T.e.show.length;
  b.innerHTML=`<div class="small muted">${esc(T.e.title)} · βήμα ${T.i+1} από ${n}</div><p>${sentence(s.text||T.e.text||'')}</p>`+
   (s.comps?.length?`<p class="small muted">Στο σχέδιο: ${s.comps.map(esc).join(', ')} (επιλεγμένα).</p>`:'')+
   `<div class="cat-acts">${T.i>0?'<button data-tour="back">← Πίσω</button>':''}${T.i<n-1?'<button data-tour="next" class="primary">Επόμενο →</button>':'<button data-tour="end" class="primary">Τέλος</button>'}<button data-tour="end">✕</button></div>`;
  const r=target?.getBoundingClientRect?.();b.hidden=false;
  if(r&&r.width){b.style.left=Math.max(8,Math.min(innerWidth-340,r.left))+'px';b.style.top=Math.max(8,Math.min(innerHeight-180,r.bottom+8))+'px';}else{b.style.left='40%';b.style.top='30%';}
  b.querySelectorAll('[data-tour]').forEach(x=>x.onclick=()=>{const a=x.dataset.tour;if(a==='next'){T.i++;step();}else if(a==='back'){T.i--;step();}else end();});}
 function end(){C.tour=null;const b=$('#cat-tour');if(b)b.hidden=true;document.querySelectorAll('.cat-hl').forEach(x=>x.classList.remove('cat-hl'));}

 const api={init,show,load,search,norm,open,tour,end,entry,get data(){return C.data;},get state(){return {tour:C.tour?{id:C.tour.e.id,i:C.tour.i}:null};}};
 root.Catalog=api;if(typeof module!=='undefined')module.exports=api;
})(typeof window!=='undefined'?window:globalThis);
