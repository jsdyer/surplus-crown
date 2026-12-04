import test from 'node:test';
import assert from 'node:assert/strict';
import {amount,timeline} from '../web/trends/model.mjs';

test('strict monetary parsing keeps explicit zero, annotated nominal amounts and ambiguous text distinct',()=>{
 assert.equal(amount('$ 1.00\n(Funds Deemed Paid)'),1);
 assert.equal(amount('$1.00 (Land Exchange)'),1);
 assert.equal(amount('1,234.50'),1234.5);
 assert.equal(amount('0'),0);
 for(const value of ['','$1,00.00','10 to 20','1 + costs',null])assert.equal(amount(value),null);
});

test('all fiscal years stay visible and only included records contribute to the chart',()=>{
 const rows=['1','2.01','bad','0'].map((price,i)=>({id:'ns-'+i,year:i===3?'B':'A',price,place:i===3?'Y':'X'}));
 const chart=opts=>timeline(rows,[],{series:'ns',...opts});
 assert.deepEqual(chart({metric:'median'}).map(p=>p.value),[1.505,0]);
 assert.deepEqual(chart({metric:'sum',exclude:true,place:'X'}).map(p=>p.value),[2.01,null]);
 assert.deepEqual(chart({metric:'one'}).map(p=>p.value),[1,0]);
 assert.equal(chart({metric:'unknown'})[0].matches[0].id,'ns-2');
});

test('unchanged checks, removals, reappearances and missing baselines are separate',()=>{
 const rows=[{id:'sale-x',history:[['01','Listed','100'],['04','Listed','110'],['07','No longer listed','110'],['09','Listed','90']]}];
 const chart=metric=>timeline(rows,['01','02','04','07','09'],{series:'sales',metric}).map(p=>p.value);
 assert.deepEqual(chart('count'),[1,1,1,0,1]);
 assert.deepEqual(chart('median'),[100,100,110,null,90]);
 assert.deepEqual(chart('added'),[null,0,0,0,1]);
 assert.deepEqual(chart('left'),[null,0,0,1,0]);
 assert.deepEqual(chart('changed'),[null,0,1,0,0]);
});
