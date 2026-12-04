import {folded,knownSum} from '../model.mjs';

export const measures={
  ns:{count:'Disposal records',median:'Median contract price',sum:'Sum of contract prices',one:'Records filed at $1',unknown:'Unclear or missing prices'},
  sales:{count:'Listings in the file',median:'Median asking price',added:'New or returning listings',left:'Listings no longer in file',changed:'Changed asking prices'},
  bank:{count:'Sites in the file',added:'New or returning sites',left:'Sites no longer in file',changed:'Changed project stages'}
};

// Accept only one complete monetary amount with optional known non-cash notes.
// Preserve the source string for inspection, including malformed separators.
export function amount(raw){
  const match=String(raw??'').trim().match(/^\$?\s*(\d+|\d{1,3}(?:,\d{3})+)(?:\.(\d{1,2}))?(?:\s*\((?:funds deemed paid|land exchange)\))?$/i);
  if(!match)return null;
  return Number(match[1].replaceAll(',',''))+Number((match[2]||'').padEnd(2,'0'))/100;
}

function median(values){
  if(!values.length)return null;
  const v=[...values].sort((a,b)=>a-b),i=Math.floor(v.length/2);
  return v.length%2?v[i]:(v[i-1]+v[i])/2;
}

export function seriesRows(rows,series){
  return rows.filter(r=>r.id.startsWith(({ns:'ns-',sales:'sale-',bank:'bank-'})[series]));
}

const present=state=>state && state[1]!=='No longer listed';
const stateAt=(row,date)=>row.history?.filter(s=>s[0]<=date).at(-1);
function federal(rows,date,previous,metric,stage){
  const matches=[];
  const needsPrior=['added','left','changed'].includes(metric);
  for(const row of rows){
    const now=stateAt(row,date),before=stateAt(row,previous);
    if(!now)continue;
    const include=metric==='added'?present(now)&&!present(before):
      metric==='left'?!present(now)&&present(before):
      metric==='changed'?present(now)&&present(before)&&(now[1]!==before[1]||now[2]!==before[2]):present(now);
    if(!include || (stage && (metric==='left'?before:now)[1]!==stage))continue;
    matches.push({...row,status:now[1],price:present(now)?now[2]:'',before:needsPrior&&before?before.slice(1).filter(Boolean).join(' · '):''});
  }
  return {matches:needsPrior&&!previous?[]:matches,baseline:needsPrior&&!previous};
}

export function timeline(all,checks,{series,metric,place='',query='',exclude=false,stage=''}){
  const source=seriesRows(all,series),ns=series==='ns';
  const periods=ns?[...new Set(source.map(r=>r.year))].sort():checks;
  const words=folded(query).split(/\s+/).filter(Boolean);
  const rows=source.filter(r=>(!place||(ns?r.place:r.province)===place)&&
    words.every(word=>folded([r.title,r.place,r.province,r.file,r.property].join(' ')).includes(word)));
  return periods.map((period,i)=>{
    let matches,baseline=false;
    if(ns)matches=rows.filter(r=>r.year===period);
    else ({matches,baseline}=federal(rows,period,periods[i-1],metric,stage));
    const total=matches.length;
    if(metric==='one')matches=matches.filter(r=>amount(r.price)===1);
    if(metric==='unknown')matches=matches.filter(r=>amount(r.price)===null);
    if(['median','sum'].includes(metric))matches=matches.filter(r=>{
      const v=amount(r.price);
      return v!==null && !(ns&&exclude&&v===1);
    });
    const values=matches.map(r=>amount(r.price)).filter(Number.isFinite).map(v=>Math.round(v*100));
    const price=metric==='median'?median(values):knownSum(values);
    const value=baseline?null:['median','sum'].includes(metric)?(price===null?null:price/100):matches.length;
    return {period,previous:periods[i-1],matches,baseline,total,value};
  });
}
