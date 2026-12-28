import {currency,quote} from '../model.mjs';
import {amount,measures,seriesRows,timeline} from './model.mjs';

const $=id=>document.getElementById(id);
const make=(tag,text)=>{const el=document.createElement(tag);el.textContent=text;return el};
const link=(url,text)=>{const a=make('a',text);a.href=url;return a};
const params=new URLSearchParams(location.search);
let rows,meta,points=[],period=params.get('period'),money=false;
const format=v=>v===null?'Unavailable':money?currency(v):v.toLocaleString('en-CA');
function choose(id,options,value){
  $(id).replaceChildren(...options.map(([v,label])=>new Option(label,v)));
  if(options.some(([v])=>v===value))$(id).value=value;
}
function setup(initial=false){
  const series=$('series').value,ns=series==='ns',source=seriesRows(rows,series);
  const unique=values=>[...new Set(values.filter(Boolean))].sort().map(v=>[v,v]);
  choose('metric',Object.entries(measures[series]),initial?params.get('metric'):'count');
  choose('place',[['',ns?'All locations':'All provinces and territories'],...unique(source.map(r=>ns?r.place:r.province))],initial?params.get('place'):'');
  choose('stage',[['','Every stage'],...unique(source.flatMap(r=>r.history?.map(s=>s[1]).filter(x=>x.startsWith('Land bank'))||[]))],initial?params.get('stage'):'');
  $('stage-wrap').hidden=series!=='bank';
  $('geography').textContent=ns?'Location as filed':'Province or territory';
  $('q').value=initial?params.get('q')||'':'';
  $('exclude').checked=initial&&params.get('exclude')==='1';
  $('q').placeholder=ns?'Try Upper Tantallon':'Name or property number';
  if(!initial)period=null;
  render();
}
function share(){
  const p=new URLSearchParams();
  for(const key of ['series','metric','place','q','stage'])if($(key).value)p.set(key,$(key).value);
  if(!$('exclude-wrap').hidden&&$('exclude').checked)p.set('exclude','1');
  p.set('period',period);
  $('share').href='?'+p;
  history.replaceState(null,'','?'+p);
}
function select(i,scroll=false){
  const point=points[i],prior=points[i-1];
  if(!point)return;
  period=point.period;
  [...$('bars').children].forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
  $('period').textContent=period;
  const active=[$('place').value,$('q').value,!$('stage-wrap').hidden&&$('stage').value,!$('exclude-wrap').hidden&&$('exclude').checked&&'Excluding $1'];
  $('active').textContent=active.filter(Boolean).map(x=>' · '+x).join('');
  $('result').textContent=$('heading').textContent+' · '+format(point.value);
  $('back').disabled=i===0;
  $('next').disabled=i===points.length-1;
  const diff=prior&&prior.value!==null&&point.value!==null?point.value-prior.value:null;
  $('delta').textContent=diff===null?'':(diff===0?'Unchanged':format(Math.abs(diff))+(diff>0?' higher':' lower'))+' than '+prior.period+'.';
  $('coverage').textContent=point.baseline?'This first check has no earlier observation to compare.':
    money?`Included ${point.matches.length} of ${point.total} matching records with the selected price rules.`:
    point.matches.length+' contributing records. Open a file to inspect the latest details and its source.';
  const list=$('files');
  list.replaceChildren();
  for(const r of [...point.matches].sort((a,b)=>(amount(b.price)??-1)-(amount(a.price)??-1)||a.title.localeCompare(b.title))){
    const li=make('li','');
    li.append(link('../?id='+encodeURIComponent(r.id)+'#detail',r.title||r.id),
      make('small',[r.place,r.file&&'File '+r.file,r.status].filter(Boolean).join(' · ')));
    if(r.before)li.append(make('small','Previous check · '+r.before));
    if(r.price)li.append(make('strong',r.priceLabel+' · '+r.price));
    list.append(li);
  }
  share();
  if(scroll&&matchMedia('(max-width:760px)').matches)$('records').scrollIntoView({block:'start'});
}
function render(){
  const series=$('series').value,metric=$('metric').value,ns=series==='ns';
  money=['median','sum'].includes(metric);
  $('exclude-wrap').hidden=!ns||!money;
  points=timeline(rows,meta.checks,{series,metric,place:$('place').value,query:$('q').value,
    exclude:$('exclude').checked,stage:$('stage').value});
  $('scope').textContent=(ns?'FISCAL YEARS':'SAVED CHECKS')+' · '+points[0].period+' – '+points.at(-1).period;
  $('heading').textContent=measures[series][metric]+(money?' (CAD)':'');
  $('explain').textContent=ns?
    (money?'Prices are nominal Canadian dollars. A $1 transfer or a land exchange can pull down the median. Try excluding $1 entries.':
    'Each row counts matching provincial files. One file can describe more than one parcel.'):
    'Each date is a successful check of the federal file. A flat series means the selected measure matched on those dates. Changes between checks can go unseen.';
  $('method').textContent=ns?
    'Fiscal years come from the latest Nova Scotia disposal file. We keep the original location labels, so similar names may appear separately. Price summaries use clearly written amounts, including entries marked as funds deemed paid or land exchanges. Ambiguous and missing amounts remain visible under “Unclear or missing prices”. A sum of filed prices cannot establish cash proceeds. The mix of properties changes each year.':
    'The first check establishes a baseline. Later changes compare the last observed status and asking-price text on each saved date with the previous check. A disappearance alone cannot establish a sale. A land-bank site can remain in the file after completion. Stage filters use the earlier stage for removals. Names and locations use the latest saved metadata. Record links open the latest details and dated history.';
  $('dates').textContent='Source edition retrieved '+meta.retrieved+'. A zero means no matching records for that measure. Unavailable means there was no usable price or no earlier check.';
  if(meta.reconciliation?.sale_table_retained) $('dates').textContent+=' The unchanged federal sales CSV was last matched against the separate PSPC table on '+meta.reconciliation.sale_table_checked+'.';
  const source=meta.sources[ns?2:series==='sales'?0:1];
  $('sources').replaceChildren(link(source.url,source.name),link('../','Search all records and download matches'));
  const valid=points.filter(p=>p.value!==null);
  const max=Math.max(0,...valid.map(p=>p.value));
  const high=valid.filter(p=>p.value===max);
  $('finding').textContent=!valid.length?'No comparable values in this view.':
    high.length===valid.length?'Every available period shows '+format(max)+'.':
    'Highest value · '+format(max)+' in '+high.map(p=>p.period).join(', ')+'.';
  const bars=$('bars');
  bars.replaceChildren();
  points.forEach((p,i)=>{
    const b=make('button',''),track=make('span',''),fill=make('i','');
    fill.style.width=(max&&p.value!==null?100*p.value/max:0)+'%';
    track.className='track';
    track.append(fill);
    b.append(make('span',p.period),track,make('strong',p.baseline?'First check':format(p.value)));
    b.onclick=()=>select(i,true);
    bars.append(b);
  });
  const index=points.findIndex(p=>p.period===period);
  const lastMatch=points.findLastIndex(p=>p.matches.length);
  select(index>=0?index:lastMatch>=0?lastMatch:points.length-1);
}
$('series').onchange=()=>setup();
function refilter(){period=null;render()}
for(const id of ['place','stage'])$(id).onchange=refilter;
for(const id of ['metric','exclude'])$(id).onchange=render;
$('q').oninput=refilter;
for(const [id,step] of [['back',-1],['next',1]])$(id).onclick=()=>select(points.findIndex(p=>p.period===period)+step);
$('download').onclick=()=>{
  const fields=['Collection','Period','Measure','Value','Unit','Contributing records','Location','Search','Stage','Exclude $1','Edition','View'];
  const data=points.map(p=>[$('series').selectedOptions[0].text,p.period,$('heading').textContent,p.value,money?'CAD':'records',
    p.baseline?'':p.matches.length,$('place').value,$('q').value,$('stage').value,!$('exclude-wrap').hidden&&$('exclude').checked,meta.retrieved,$('share').href]);
  const safe=v=>quote(typeof v==='string'&&/^\s*[=+@-]/.test(v)?"'"+v:v);
  const csv=[fields,...data].map(row=>row.map(safe).join(',')).join('\r\n');
  const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
  const a=link(url,'CSV');a.download='surplus-crown-'+$('series').value+'-'+$('metric').value+'.csv';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),2000);
};
async function read(path){
  const response=await fetch('../data/'+path+'.json');
  if(!response.ok)throw Error('Missing edition');
  return response.json();
}
try{
  [meta,rows]=await Promise.all([read('status'),read('CA')]);
  if(Object.hasOwn(measures,params.get('series')))$('series').value=params.get('series');
  setup(true);
  $('loading').hidden=true;
  $('explore').hidden=false;
  if(params.has('period') && params.get('period')===period){
    document.querySelector('.trend-grid').classList.add('period-first');
  }
}catch{
  $('loading').textContent='The saved history could not load. Reload the page to try again.';
}
