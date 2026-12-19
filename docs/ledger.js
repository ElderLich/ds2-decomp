'use strict';
const $=id=>document.getElementById(id), num=value=>value.toLocaleString('en-US');
const repo='https://github.com/ElderLich/ds2-decomp';
const el=(tag,text='',cls='')=>{const x=document.createElement(tag);x.textContent=text;x.className=cls;return x};
const hex=n=>'0x'+n.toString(16).toUpperCase();
let key='original',show='tracked',sort=false,page=0,bin=-1,db,tracked,active,mainCount;
const statuses={exact:'Byte match',work:'In progress',review:'Boundary review',unclaimed:'Unassigned'};
const npage=12;
function set(id,text){$(id).textContent=text}
function buttonState(data,value){for(const b of document.querySelectorAll('[data-'+data+']'))b.setAttribute('aria-pressed',String(b.dataset[data]===value))}
function describeBin(i){
 set('dialTitle',i<0?'Exact matches':'Sector '+String(i+1).padStart(2,'0'));
 set('dialValue',i<0?num(mainCount):num(Math.round(db.bins[i]/1024)));
 set('dialUnit',i<0?'of '+num(db.count)+' candidates':'KiB indexed');
}
function ring(){
 const svg=$('map'),pi=Math.PI,scale=Math.max(...db.bins);
 svg.replaceChildren();
 function add(tag,atts,text){
  let n=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(let k in atts)n.setAttribute(k,atts[k]);if(text)n.textContent=text;
  svg.append(n);return n
 }
 function pt(r,i){let a=2*pi*i/96;return [225+r*Math.sin(a),225-r*Math.cos(a)]}
 function line(r,t,i,c,w){let [x1,y1]=pt(r,i),[x2,y2]=pt(t,i);return add('line',{x1,y1,x2,y2,stroke:c,'stroke-width':w})}
 function circle(r,c,w,dash=''){add('circle',{r,cx:225,cy:225,stroke:c,fill:'none','stroke-width':w,'stroke-dasharray':dash})}
 circle(207,'#575543',.8);circle(192,'#ae9060',.7);circle(184,'#575947',.8,'2 5');
 circle(109,'#987850',1);circle(103,'#514e40',1);circle(97,'#75614b',.65,'1 5');
 for(let i=0;i<384;i++)line(i%8?199:193,204,i/4,i%8?'#766849':'#ba9b69',i%8?.6:1);
 for(let i=0;i<96;i++){
  const h=db.bins[i]/scale;
  line(115,181,i,'#35403d',4);
  line(115,115+66*h,i,i===bin?'#fff5dc':i%4===0?'#e7bf83':'#a98c65',i%4===0?4.6:3.3);
  if(i%12===0){
   const [cx,cy]=pt(207,i);add('path',{d:'M'+cx+' '+(cy-5)+'l4 5 -4 5 -4 -5Z',fill:'#e5bf86',stroke:'#211f1a'})
  }
  if(tracked.some(q=>q.status==='exact'&&binOf(q.rva)===i)){let [cx,cy]=pt(186,i);add('circle',{cx,cy,r:3.5,fill:'#a2e3ca'})}
 }
 for(let i=0;i<96;i++){
  const poly=add('polygon',{points:[pt(110,i-.5),pt(208,i-.5),pt(208,i+.5),pt(110,i+.5)].map(p=>p.join(',')).join(' '),class:'hit'});
  poly.onmouseenter=()=>describeBin(i);poly.onmouseleave=()=>describeBin(bin);
  poly.onclick=()=>{bin=i;show='all';$('q').value='';$('state').value='';page=0;update();ring();$('functions').scrollIntoView()}
 }
 describeBin(bin)
}
function binOf(r){return Math.floor(r*96/db.limit)}
function edition(target){
 key=target;db=LEDGER.targets[key];buttonState('key',key);
 tracked=db.tracked.map(t=>({...t,rva:Number(t.rva)}));
 const matched=tracked.filter(t=>t.status==='exact'),bytes=matched.reduce((n,t)=>n+t.size,0);
 mainCount=matched.length;
 const pct=(n,total)=>(100*n/total).toFixed(5)+'%';
 set('version',db.program+'  ·  '+db.arch.toUpperCase());set('matches',mainCount);
 set('candidateCount','/ '+num(db.count));set('bytes',bytes);set('candidateBytes','/ '+num(db.size));
 set('rate',pct(mainCount,db.count)+' of candidates');set('byteRate',pct(bytes,db.size)+' of indexed bytes');
 set('tracked',tracked.length);set('outcome',(tracked.length-mainCount)+' open · '+(key==='original'?'Primary':'Comparison')+' build');
 set('date',new Date(LEDGER.asOf+'T00:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'}));
 set('linker','PE linker '+db.linker+' · MSVC build');
 const s=$('scopeData');s.replaceChildren(el('p',db.label+' · SHA-256'),el('code',db.sha256),
 el('p','Image base '+hex(Number(db.base))+'. The candidate pool uses contiguous primary code ranges in .text identified by IDA 9.2. It may still contain runtime code, fragments and folded functions.'),
 el('p','Excluded rows include '+Object.entries(db.classes).filter(([k])=>k!=='candidate').map(([k,v])=>num(v)+' '+({lib:'library',thunk:'thunk',split:'split',outside:'outside .text',review:'under review'}[k])).join(', ')+'.'),
 el('p','Gold bars show candidate bytes grouped by starting address. Green dots mark sectors with an exact function. The dates describe the local record, not a release date.'));
 if(key==='scholar')s.append(el('p','The review category includes an extra virtual entry inside a disputed IDA span. Neither range contributes to the denominator.'));
 const names=new Map(tracked.map(t=>[t.rva,t]));
 active=db.candidates.map(([rva,size])=>names.get(rva)||{rva,size,status:'unclaimed'});
 for(const q of tracked)if(q.status==='review')active.push(q);
 reset(true)
}
function reset(full=false){
 $('q').value='';$('state').value='';bin=-1;page=0;
 if(full){show='tracked';sort=false}
 ring();update()
}
function badge(t){return el('span',statuses[t.status],'status '+t.status)}
function makeRow(t){
 const b=el('button','','row'),va=hex(Number(db.base)+t.rva),x=el('span',t.label||'Unassigned function'),info=el('div','','extra');
 b.setAttribute('aria-expanded','false');
 const sign=el('span','+');
 x.append(el('small',t.symbol||('RVA '+hex(t.rva))));
 b.append(el('code',va),x,el('span',num(t.size),'size'),badge(t),sign);
 info.hidden=true;
 info.append(el('p','RVA '+hex(t.rva)+'  ·  VA '+va+'  ·  '+t.size+' bytes in the reference image'));
 if(t.owner)info.append(el('p',t.owner+' · virtual slot '+t.slot));
 if(t.source){
  info.append(el('p',({exact:'Every byte matches, including the return instruction.',different:'Same extent, different machine instructions.',length:'Compiled length is '+t.compiled+' bytes.',review:'A virtual entry overlaps a proposed function. Excluded until the boundary is reviewed.',relocations:'The object has relocations. The current matcher declines it.'})[t.result]));
  let link=el('a',t.source+' ↗');link.href=repo+'/blob/main/'+t.source;info.append(link)
 }else{
  let link=el('a','Propose a study ↗');link.href=repo+'/issues/new?title='+encodeURIComponent('Study '+db.label+' '+va);info.append(link)
 }
 b.onclick=()=>{info.hidden=!info.hidden;b.setAttribute('aria-expanded',String(!info.hidden));sign.textContent=info.hidden?'+':'−'};
 $('rows').append(b,info)
}
function update(){
 buttonState('show',show);
 const query=$('q').value.trim().toLowerCase(),state=$('state').value;
 let list=(show==='tracked'?tracked:active).filter(t=>(!state||state===t.status)&&(bin<0||binOf(t.rva)===bin)&&
 (!query||[hex(t.rva),hex(Number(db.base)+t.rva),t.symbol,t.label,t.source,t.owner].join(' ').toLowerCase().includes(query)));
 list.sort((a,b)=>sort?b.size-a.size||a.rva-b.rva:a.rva-b.rva);
 const last=Math.max(0,Math.ceil(list.length/npage)-1);page=Math.min(page,last);
 set('found',num(list.length)+' '+(list.length===1?'entry':'entries')+'  ·  '+db.arch);
 set('region',bin<0?'':('Sector '+(bin+1)+' · '+num(db.bins[bin])+' bytes'));
 $('clear').hidden=!(query||state||bin>=0);
 $('rows').replaceChildren();list.slice(page*npage,page*npage+npage).forEach(makeRow);
 if(!list.length)$('rows').append(el('p','No entries match this selection. Try Inventory or clear the filters.'));
 $('prev').disabled=!page;$('next').disabled=page===last;set('page',num(page+1)+' / '+num(last+1));set('sort',sort?'Sort by address ↑':'Sort by size ↓')
}
for(const b of document.querySelectorAll('[data-key]'))b.onclick=()=>edition(b.dataset.key);
for(const b of document.querySelectorAll('[data-show]'))b.onclick=()=>{show=b.dataset.show;reset()};
$('q').oninput=()=>{page=0;update()};$('state').onchange=()=>{page=0;if($('state').value==='unclaimed')show='all';update()};
$('sort').onclick=()=>{sort=!sort;page=0;update()};$('clear').onclick=()=>reset();
for(let [id,delta] of [['prev',-1],['next',1]])$(id).onclick=()=>{page+=delta;update();$('functions').scrollIntoView()};
edition('original');
