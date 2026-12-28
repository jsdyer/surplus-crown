import {facts,tabular,href,node,primaryColumns} from './view.mjs';
export const config={slug:'surplus-crown',groups:{CA:'Canada'},defaultGroup:'CA',defaultQuery:'',center:[55,-94],zoom:4,allKind:'All three collections',allStatus:'Every recorded status',allOwner:'All publishers and custodians',extras:[['','All records'],['mapped','With a map position'],['priced','With a price record'],['history','Status or price changed since capture']]};
export function qualifies(r,k){return !k||({mapped:!!r.geo,priced:!!r.price,history:r.history?.length>1})[k]}
export const extraTerms=r=>[r.description,r.year,r.file,r.use,r.price];
export function details(r,d){
 const amount=r.price && r.id.startsWith('sale-') && /^\d+$/.test(r.price)
  ? '$'+Number(r.price).toLocaleString('en-CA') : r.price;
 if(amount){
  const price=node('p',(r.priceLabel||'Recorded price')+' · '+amount);
  price.className='value';
  d.append(price);
 }
 facts(d,[['Custodian or publisher',r.owner],['Recorded address',r.address],['Property type',r.use],['Federal property ID',r.property],['Provincial file',r.file],['Fiscal year',r.year],['Map location',r.geo?r.position:'No official coordinates in this extract']]);
 if(r.atlas){
  href(d,r.property?'Compare property '+r.property+' with Federal Property Atlas →':'Open this unnumbered listing in the federal comparison →',r.atlas.compare);
  if(r.atlas.search){
   href(d,'Search directory parcels for '+r.property+' in '+r.province,r.atlas.search);
   d.append(node('p','The comparison checks the full property number in this province or territory. A single number can cover several parcels or listings. A proposal may concern only part of the site.'));
  }else{
   d.append(node('p','This listing has no federal property number. It stays separate even if another record has a similar name or address.'));
  }
 }
 d.append(node('p',r.description||'The public file lists the address and the asking terms available at its publication date.'));
 if(r.history)tabular(d,'First observation of each change',['Observed on','Published status','Asking price (CAD)'],r.history);
 href(d,'Open the source collection',r.source);

}
export const columns=()=>[...primaryColumns,['Source collection',r=>r.source],['Asking or recorded price',r=>r.price],['Price basis',r=>r.priceLabel],['Fiscal year',r=>r.year],['Provincial file',r=>r.file]];

export const sorts=[['','Record name'],['place','Municipality / area',(a,b)=>a.place.localeCompare(b.place)],['fiscal','Latest disposal year',(a,b)=>(b.year||'').localeCompare(a.year||'')]];
