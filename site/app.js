'use strict';
const $=id=>document.getElementById(id);
const eur=new Intl.NumberFormat('it-IT',{style:'currency',currency:'EUR'});
const fmt=n=>n===null||n===undefined?'—':eur.format(n/100);
const pct=(sale,base)=>base>0&&sale!==null?Math.round(sale/base*100)+'%':'—';
const normalize=s=>s.toLocaleLowerCase('it').normalize('NFD').replace(/[\u0300-\u036f]/g,'');
const el=(tag,cls,text)=>{const a=document.createElement(tag);if(cls)a.className=cls;if(text!==undefined)a.textContent=text;return a;};
let games=[];
function render(){
 const query=normalize($('query').value.trim()), alpha=$('sort').value==='alpha';
 const list=games.filter(g=>normalize(g.title).includes(query)).sort(alpha?(a,b)=>a.title.localeCompare(b.title,'it'):(a,b)=>b.added_order-a.added_order);
 $('count').textContent=list.length+' / '+games.length+' TITOLI';
 $('empty').hidden=list.length>0;
 $('games').replaceChildren(...list.map(g=>{
  const box=el('details','game'); const row=el('summary','summary');
  const img=el('img','cover');img.alt='';img.loading='lazy';if(g.image)img.src=g.image;img.onerror=()=>{img.removeAttribute('src');img.onerror=null;};
  const name=el('div');name.append(el('div','game-title',g.title));
  if(g.current.conditional!==null&&g.current.conditional!==undefined)name.append(el('div','sub','Offerta condizionata: '+fmt(g.current.conditional)));
  const prices=el('div','prices');const cur=g.current;
  prices.append(el('span','base',cur.status==='ok'?fmt(cur.base):'Non disponibile'),el('span','sale',fmt(cur.sale)),el('span','ratio'+(cur.sale!==null&&cur.base>cur.sale?' deal':''),pct(cur.sale,cur.base)));
  row.append(img,name,prices);box.append(row);
  const detail=el('div','detail');const link=el('a',null,'Apri nello Store Xbox ↗');link.href=g.url;link.target='_blank';link.rel='noopener noreferrer';detail.append(link);
  const scroll=el('div','history-scroll'); const table=el('table');const thead=el('thead'), head=el('tr');for(const txt of ['Data','Listino','Vendita','%'])head.append(el('th',null,txt));thead.append(head);table.append(thead);const body=el('tbody');
  for(const h of [...g.history].reverse()){const tr=el('tr');for(const text of [h.date.split('-').reverse().join('/'),fmt(h.base),fmt(h.sale),pct(h.sale,h.base)])tr.append(el('td',null,text));body.append(tr);}table.append(body);scroll.append(table);detail.append(scroll);
  const vals=g.history.filter(h=>h.status==='ok'&&h.sale!==null).map(h=>h.sale);if(vals.length)detail.append(el('p',null,'Minimo osservato: '+fmt(Math.min(...vals))));
  box.append(detail);return box;
 }));
}
$('query').addEventListener('input',render);$('sort').addEventListener('change',render);
fetch('prices.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error(r.status);return r.json();}).then(data=>{games=data.games;const stamp=new Date(data.checked_at);$('status').textContent=games.length+' titoli · Ultimo controllo '+new Intl.DateTimeFormat('it-IT',{dateStyle:'short',timeStyle:'short',timeZone:'Europe/Rome'}).format(stamp);render();}).catch(()=>{$('status').textContent='Prezzi non caricati. Riprova aggiornando la pagina.';});
