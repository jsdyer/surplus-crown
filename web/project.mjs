import {facts,tabular,href,node,primaryColumns} from './view.mjs';
export const config={slug:'surplus-crown',groups:{CA:'Canada'},defaultGroup:'CA',defaultQuery:'',center:[55,-94],zoom:4,allKind:'All three collections',allStatus:'Every recorded status',allOwner:'All publishers and custodians',extras:[['','All records'],['mapped','With a map position'],['priced','With a price record'],['history','Status or price changed since capture']]};
export function qualifies(r,k){return !k||({mapped:!!r.geo,priced:!!r.price,history:r.history?.length>1})[k]}
export const extraTerms=r=>[r.description,r.year,r.file,r.use,r.price];
// Only federal sale prices have a known whole-dollar numeric format.
// Nova Scotia terms (including nominal amounts and notes) stay exactly as filed.
export function publishedAmount(r){
 return r.price && r.id.startsWith('sale-') && /^\d+$/.test(r.price)
  ? '$'+Number(r.price).toLocaleString('en-CA') : r.price;
}
export function matchSummary(r){
 const amount=publishedAmount(r);
 if(!amount)return r.status;
 if(r.id.startsWith('sale-'))return (r.priceLabel||'Recorded price')+' · '+amount;
 return ['Contract as filed',r.year,amount].filter(Boolean).join(' · ');
}
export function recordStatus(r){
 // The source repeats the collection name in its housing status field.
 if(r.kind==='Housing land bank' && r.status.startsWith('Land bank · ')){
  return 'Housing '+r.status.replace(/^Land /,'land ');
 }
 return r.kind+' · '+r.status;
}
export function details(r,d,manifest,actions){
 const amount=publishedAmount(r);
 if(amount){
  const price=node('p',r.priceLabel||'Recorded price');
  price.className='value';
  price.append(node('strong',amount));
  d.append(price);
 }
 const status=manifest.reconciliation;
 const retained=r.id.startsWith('sale-') && status?.sale_table_retained;
 const edition=node('p',retained?'Saved sale file · Last verified '+status.sale_table_checked+'. PSPC check timed out.':'Retrieved '+manifest.retrieved);
 edition.className='record-edition';
 d.append(edition);
 const more=node('details','');
 more.className='record-notes';
 more.append(node('summary',r.history?.length?'Details & history':'Record details'));
 more.append(node('p',r.description||'The public file lists the address and the asking terms available at its publication date.'));
 more.append(node('p','Map location · '+(r.geo&&r.position?r.position:'No official coordinates in this extract')));
 if(r.atlas){
  href(d,r.property?'Compare in Federal Property Atlas →':'Compare federal listings →',r.atlas.compare);
  if(r.atlas.search){
   href(more,'Search directory parcels for '+r.property+' in '+r.province,r.atlas.search);
   more.append(node('p','One federal property number can cover several parcels in this province or territory. A proposal may cover only part of a property.'));
  }else{
   more.append(node('p','This listing has no federal property number. It stays separate even if another record has a similar name or address.'));
  }
 }
 if(r.history)tabular(more,'First observation of each change',['Observed on','Published status','Asking price (CAD)'],r.history);
 d.append(actions);
 facts(d,[['Address',r.address],['Property type',r.use],['Federal property ID',r.property],['Provincial file',r.file],['Fiscal year',r.year],['Publisher / custodian',r.owner]]);
 d.append(more);
}
export const columns=()=>[...primaryColumns,['Source collection',r=>r.source],['Asking or recorded price',r=>r.price],['Price basis',r=>r.priceLabel],['Fiscal year',r=>r.year],['Provincial file',r=>r.file]];

export const sorts=[['','Record name'],['place','Municipality / area',(a,b)=>a.place.localeCompare(b.place)],['fiscal','Latest disposal year',(a,b)=>(b.year||'').localeCompare(a.year||'')]];
