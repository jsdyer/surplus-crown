import {facts,tabular,href,node,primaryColumns} from './view.mjs';
export const config={slug:'surplus-crown',groups:{CA:'Canada'},defaultGroup:'CA',defaultQuery:'',center:[55,-94],zoom:4,allKind:'All three collections',allStatus:'Every recorded status',allOwner:'All publishers and custodians',extras:[['','All records'],['mapped','With a map position'],['priced','With a price record'],['history','Status or price changed since capture']]};
export function qualifies(r,k){return !k||({mapped:!!r.geo,priced:!!r.price,history:r.history?.length>1})[k]}
export const extraTerms=r=>[r.description,r.year,r.file,r.use,r.price];
export function details(r,d){
 if(r.property&&['Nova Scotia','British Columbia'].includes(r.province)){
  const region=r.province==='Nova Scotia'?'NS':'BC';
  href(d,'Compare property '+r.property+' with Federal Property Atlas →','/federal-property-atlas/compare/?'+new URLSearchParams({region,property:r.property}));
  href(d,'Search the Atlas for '+r.property,'/federal-property-atlas/?'+new URLSearchParams({region,q:r.property}));
 }else if(r.property){
  const region=Object.entries({AB:'Alberta',MB:'Manitoba',NB:'New Brunswick',NL:'Newfoundland and Labrador',NT:'Northwest Territories',NU:'Nunavut',ON:'Ontario',PE:'Prince Edward Island',QC:'Quebec',SK:'Saskatchewan',YT:'Yukon'}).find(([,name])=>name===r.province)?.[0];
  if(region)href(d,'See all federal listings for property '+r.property+' →','/federal-property-atlas/compare/?'+new URLSearchParams({region,property:r.property}));
  d.append(node('p','The Atlas currently has parcel details for BC and Nova Scotia only.'));
 }
 facts(d,[['Custodian or publisher',r.owner],['Recorded address',r.address],['Property type',r.use],['Federal property ID',r.property],['Provincial file',r.file],['Fiscal year',r.year],[r.priceLabel||'Recorded price',r.price],['Map location',r.geo?r.position:'No official coordinates in this extract']]);
 d.append(node('p',r.description||'The public file lists the address and the asking terms available at its publication date.'));
 if(r.history)tabular(d,'First observation of each change',['Observed on','Published status','Asking price (CAD)'],r.history);
 href(d,'Open the source collection',r.source);

}
export const columns=()=>[...primaryColumns,['Source collection',r=>r.source],['Asking or recorded price',r=>r.price],['Price basis',r=>r.priceLabel],['Fiscal year',r=>r.year],['Provincial file',r=>r.file]];

export const sorts=[['','Record name'],['place','Municipality / area',(a,b)=>a.place.localeCompare(b.place)],['fiscal','Latest disposal year',(a,b)=>(b.year||'').localeCompare(a.year||'')]];
