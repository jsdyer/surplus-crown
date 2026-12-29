import {folded,selectRows,quote} from './model.mjs';
import {config, details, columns, qualifies, extraTerms, sorts, matchSummary, recordStatus} from './project.mjs?v=lookup29';
const $=id=>document.getElementById(id);
const el=(tag,text,cls)=>{const v=document.createElement(tag);if(text!==undefined)v.textContent=text;if(cls)v.className=cls;return v};
export {el};
function link(label,url){const a=el('a',label);a.href=url;return a}
export {link};
const map=L.map('map',{preferCanvas:true,scrollWheelZoom:false,zoomControl:true,maxZoom:18}).setView([49,-95],3);
const areas=L.layerGroup().addTo(map), marks=L.layerGroup().addTo(map);
const tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'});
map.attributionControl.addAttribution('<a href="https://www.naturalearthdata.com/">Natural Earth</a>');
fetch('./basemap.json').then(r=>r.json()).then(data=>{
 const shape=L.geoJSON(data,{interactive:false,style:f=>({color:'#97ad9b',weight:1,fillColor:f.properties.country==='Canada'?'#dae1cc':'#e7e5d8',fillOpacity:1})});areas.addLayer(shape);shape.bringToBack();
}).catch(()=>{$('mapnote').textContent='The regional outline could not load. Street map and record lists are still available.'});
tiles.on('tileerror',()=>{$('mapnote').textContent='Some street tiles are unavailable. The regional outlines and record points remain available.'});
$('streets').onchange=()=>{if($('streets').checked){tiles.addTo(map);map.removeLayer(areas)}else{map.removeLayer(tiles);areas.addTo(map);areas.eachLayer(s=>s.bringToBack())}};
let records=[], filtered=[],selected=null,start=0,manifest, generation=0;
// The search field is available before this module and both data requests.
// Apply a shared search once, then let typing win over the saved record.
const initialParams=new URLSearchParams(location.search);
let edited=Boolean($('query').value), ready=false;
if(!edited)$('query').value=initialParams.get('q')??(initialParams.has('id')?'':config.defaultQuery);
function setReady(value){
 ready=value;
 for(const id of ['region','province','kind','status','owner','extra','order','clear','go','export','frame','prev','next'])$(id).disabled=!value;
 if(!value)$('count').textContent='Reading records…';
}
const defaultOrder=(a,b)=>a.title.localeCompare(b.title)||a.id.localeCompare(b.id);
const perPage=24;
function options(id,list,first){
 const input=$(id);const current=input.value;
 input.replaceChildren(new Option(first,''),...Array.from(new Set(list.filter(Boolean))).sort((a,b)=>a.localeCompare(b)).map(x=>new Option(x,x)));
 if([...input.options].some(x=>x.value===current))input.value=current;
}
function gridMarkers(){
 marks.clearLayers();const bins=new Map(),bounds=map.getBounds().pad(.1), zoom=map.getZoom();
 for(const r of filtered){
  if(!r.geo||!bounds.contains(r.geo))continue;
  const p=map.project(r.geo,zoom),cell=zoom<12?44:20,key=Math.floor(p.x/cell)+','+Math.floor(p.y/cell);
  if(!bins.has(key))bins.set(key,[]);bins.get(key).push(r);
 }
 for(const group of bins.values()){
  const first=group[0],cluster=group.length>1, marker=L.circleMarker(first.geo,{radius:cluster?Math.min(18,8+Math.log2(group.length)*1.7):6,weight:2,color:'#fffdf4',fillColor:cluster?'#28554e':'#ac4c23',fillOpacity:.94}).addTo(marks);
  const point=map.latLngToContainerPoint(first.geo);
  marker.bindTooltip(el('span',cluster?group.length+' records':first.title),{
   direction:point.y<=map.getSize().y/2?'bottom':'top',opacity:1
  });
  marker.on('tooltipopen',({tooltip})=>{
   // Leaflet positions the label relative to a zero-width pane. Give it room
   // to wrap at words, then keep it inside the map near either edge.
   const label=tooltip.getElement(), bounds=map.getContainer().getBoundingClientRect();
   label.style.maxWidth=Math.min(280,bounds.width-16)+'px';
   label.style.removeProperty('--shift');
   tooltip.update();
   const box=label.getBoundingClientRect();
   const shift=Math.max(bounds.left+8-box.left,Math.min(0,bounds.right-8-box.right));
   label.style.setProperty('--shift',shift+'px');
  });
  marker.on('click',()=>{
   if(cluster&&zoom<17){map.fitBounds(group.map(x=>x.geo),{padding:[40,40],maxZoom:zoom+3});return}
   if(cluster){
    const div=el('div');div.append(el('strong',group.length+' records here'));const box=el('div',undefined,'map-group');div.append(box);
    for(const row of group){const b=el('button',row.title);b.onclick=()=>{map.closePopup();pick(row,false)};box.append(b)}marker.bindPopup(div,{maxWidth:Math.min(280,map.getSize().x-64)}).openPopup();
   } else pick(first,false);
  });
 }
}
map.on('moveend zoomend',gridMarkers);
function frame(){
 const pts=filtered.filter(x=>x.geo).map(x=>x.geo);
 if(pts.length)map.fitBounds(pts,{padding:[24,24],maxZoom:12});
 else map.setView(config.center,config.zoom);
 gridMarkers();
}
function openRecord(row){
 pick(row);
 document.querySelector('.workspace').classList.add('record-first');
 $('detail').focus({preventScroll:true});
 $('detail').scrollIntoView({block:'start'});
}
function recordActions(row){
 const actions=el('div',undefined,'record-actions');
 if(row.geo){
  const locate=el('button','Show on map');
  locate.type='button';
  locate.onclick=()=>{
   map.setView(row.geo,Math.max(12,map.getZoom()));
   $('map').focus({preventScroll:true});
   $('map').scrollIntoView({block:'center'});
  };
  actions.append(locate);
 }
 const source=link('Source ↗',row.source);
 const copy=el('button','Copy link');
 copy.type='button';
 const feedback=el('span');feedback.setAttribute('role','status');
 const url=new URL(location.pathname,location.href);
 url.searchParams.set('region',row.group||$('region').value);
 url.searchParams.set('id',row.id);
 url.hash='detail';
 copy.onclick=async()=>{
  try{
   await navigator.clipboard.writeText(url.href);
   feedback.textContent='Record link copied';
  }catch{
   const address=el('input');
   address.readOnly=true;
   address.value=url.href;
   address.setAttribute('aria-label','Record link');
   feedback.replaceChildren(address);
   address.select();
  }
 };
 actions.append(copy,source,feedback);
 return actions;
}
function pick(row,move=true){
 selected=row;$('detail').replaceChildren();
 if(row){
  const d=$('detail');
  d.append(el('p',recordStatus(row),'eyebrow'),el('h2',row.title),
    el('p',[row.place,row.province].filter(Boolean).join(', '),'subtitle'));
  details(row,d,manifest,recordActions(row));
  const back=el('button','Back to matches','return-list');
  back.onclick=()=>{
   document.querySelector('.workspace').classList.remove('record-first');
   const target=$('recordlist').querySelector('.active')||$('recordlist').querySelector('button')||$('query');
   target.focus({preventScroll:true});target.scrollIntoView({block:'center'});
  };
  const again=el('button','Search again','return-list');
  again.onclick=()=>{$('query').focus();$('query').select()};
  d.append(back,again);
  if(move&&row.geo){map.setView(row.geo,Math.max(12,map.getZoom()));gridMarkers()}
 }else $('detail').append(el('p','No matching record. Try part of the name or reset the filters.'));
 drawList();const u=new URL(location.href);if(row)u.searchParams.set('id',row.id);else u.searchParams.delete('id');for(const id of ['query','province','kind','status','owner','extra','order']){const key=id==='query'?'q':id,val=$(id).value;if(val)u.searchParams.set(key,val);else u.searchParams.delete(key)}history.replaceState(null,'',u);
}
function drawList(){
 const wrap=$('recordlist');wrap.replaceChildren();
 for(const row of filtered.slice(start,start+perPage)){
  const li=el('li'),btn=el('button');btn.type='button';btn.className=row.id===selected?.id?'active':'';
  btn.setAttribute('aria-pressed',String(row.id===selected?.id));
  btn.append(el('strong',row.title),el('small',[row.place,row.province].filter(Boolean).join(' · ')),
    el('span',matchSummary(row),'row-summary'));
  btn.onclick=()=>openRecord(row);li.append(btn);wrap.append(li)
 }
 $('paging').parentElement.hidden=filtered.length<=perPage;
 $('paging').textContent=filtered.length?(start+1)+'–'+Math.min(start+perPage,filtered.length)+' of '+filtered.length.toLocaleString('en-CA'):'0 results';
 $('prev').disabled=start===0;$('next').disabled=start+perPage>=filtered.length;
}
function render(fit=true,preferred){
 const old=selected?.id;
 filtered=selectRows(records,$('query').value,$('kind').value,$('status').value,$('owner').value,r=>(!$('province').value||r.province===$('province').value)&&qualifies(r,$('extra').value));
 const order=sorts.find(x=>x[0]===$('order').value);
 if(order?.[2])filtered.sort((a,b)=>order[2](a,b)||defaultOrder(a,b));
 start=0;
 const choice=preferred?filtered.find(r=>r.id===preferred):filtered.find(r=>r.id===old)||filtered[0];
 if(choice&&preferred){start=Math.floor(filtered.indexOf(choice)/perPage)*perPage;}
 $('count').textContent=filtered.length.toLocaleString('en-CA')+(filtered.length===1?' match':' matching')+' · '+filtered.filter(x=>x.geo).length.toLocaleString('en-CA')+' mapped';
 const active=['province','kind','status','owner','extra','order'].map($).filter(i=>i.value).map(i=>i.selectedOptions[0].textContent);
 $('selected-filters').textContent=active.length?' · '+active.join(' · '):'';
 document.querySelector('.workspace').classList.toggle('record-first',!!preferred||filtered.length<2);
 pick(choice,false);if(preferred&&!choice)$('detail').replaceChildren(el('h2','Record unavailable'),el('p','This record ID is absent from the selected region or current filters. Clear filters or select a listed record.'));if(fit)frame();
}
async function read(file){const r=await fetch(file);if(!r.ok)throw Error('Record file failed');return r.json()}
async function region(preferred, initial){
 setReady(false);
 const version=++generation; const g=$('region').value;
 const data=await read('./data/'+g+'.json?v=atlas');if(version!==generation)return;
 records=data.map(r=>({...r,search:folded([r.title,r.province,r.place,r.address,r.id,r.property,r.kind,r.status,r.owner,...extraTerms(r)].join(' '))})).sort((a,b)=>a.title.localeCompare(b.title)||a.id.localeCompare(b.id));
 options('kind',records.map(r=>r.kind),config.allKind);options('owner',records.map(r=>r.owner),config.allOwner);options('status',records.map(r=>r.status),config.allStatus);
 options('province',records.map(r=>r.province),'All represented places');
 // Old links used the details filter for BC and Nova Scotia.
 if(initial&&!initial.has('province')&&['bc','ns'].includes(initial.get('extra'))){
  initial.set('province',initial.get('extra')==='bc'?'British Columbia':'Nova Scotia');
 }
 if(initial)for(const k of ['province','kind','status','owner','extra','order']){const val=initial.get(k);if([...$(k).options].some(o=>o.value===val))$(k).value=val}
 const u=new URL(location.href);u.searchParams.set('region',g);history.replaceState(null,'',u);
 setReady(true);
 render(true,initial&&edited?undefined:preferred);
}
function fail(){ $('count').textContent='The record file could not load. Reload this page to try again.'; }
$('region').onchange=()=>{for(const id of ['query','kind','owner','status','extra'])$(id).value='';region().catch(fail)};
function findMatch(){
 if(!ready)return;
 if(filtered.length===1)openRecord(filtered[0]);
 else {
  const first=$('recordlist').querySelector('button');
  if(first){first.focus({preventScroll:true});first.scrollIntoView({block:'center'})}
  else $('query').focus();
 }
}
$('go').onclick=findMatch;
$('query').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)findMatch()};
$('query').oninput=()=>{edited=true;if(ready)render()};
for(const id of ['province','kind','status','owner','extra','order'])$(id).onchange=()=>render();
$('clear').onclick=()=>{for(const id of ['query','province','kind','status','owner','extra','order'])$(id).value='';render()};
$('prev').onclick=()=>{start=Math.max(0,start-perPage);drawList()};$('next').onclick=()=>{start+=perPage;drawList()};
$('frame').onclick=frame;
$('export').onclick=()=>{
 const fields=columns(), text=[fields.map(f=>quote(f[0])),...filtered.map(r=>fields.map(f=>quote(f[1](r))))].map(row=>row.join(',')).join('\r\n');
 const href=URL.createObjectURL(new Blob([text],{type:'text/csv;charset=utf-8'}));const a=link('Download',href);a.download=config.slug+'-'+$('region').value+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(href),3000)
};
async function startApp(){
 manifest=await read('./data/status.json');
 const qs=initialParams;
 for(const g of manifest.groups)$('region').add(new Option(config.groups[g]||g,g));
 $('region').value=manifest.groups.includes(qs.get('region'))?qs.get('region'):config.defaultGroup;
 $('order').replaceChildren(...sorts.map(([v,l])=>new Option(l,v)));
 $('extra').replaceChildren(...config.extras.map(([v,l])=>new Option(l,v)));
 $('retrieved').textContent='Retrieved '+manifest.retrieved;
 $('source-status').textContent=manifest.count.toLocaleString('en-CA')+' records.';
 if(manifest.reconciliation?.sale_table_retained) $('source-status').textContent+=' Sales file unchanged. PSPC comparison timed out. Last match '+manifest.reconciliation.sale_table_checked+'.';
 for(const s of manifest.sources)$('sources').append(link(s.name,s.url));
 await region(qs.get('id'),qs);
 if(!edited&&location.hash==='#detail')$('detail').scrollIntoView({block:'start'});
 if(location.hash==='#map')$('map').scrollIntoView({block:'center'});
}
startApp().catch(fail);
