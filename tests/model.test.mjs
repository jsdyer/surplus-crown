import test from 'node:test';
import assert from 'node:assert/strict';
import {folded,quote,knownSum,selectRows} from '../web/model.mjs';
test('Filtering combines accent-insensitive search with structured values',()=>{
 const r={kind:'Office',status:'Owned',owner:'Agency',search:folded('Étage Halifax')};
 assert.deepEqual(selectRows([r],'etage HAL','Office','','Agency',()=>true),[r]);
 assert.deepEqual(selectRows([r],'etage','','Leased','',()=>true),[]);
});
test('Blank figures and zeroes remain distinct',()=>{assert.equal(knownSum([null]),null);assert.equal(knownSum([null,0]),0);assert.equal(quote('a"b'),'"a""b"')});

import {matchSummary,publishedAmount,recordStatus} from '../web/project.mjs';
test('A published asking price remains distinct from consideration as filed',()=>{
 const sale={id:'sale-12',price:'2900000',priceLabel:'Published asking price (CAD)'};
 assert.equal(matchSummary(sale),'Published asking price (CAD) · $2,900,000');
 assert.equal(publishedAmount({...sale,price:'On request'}),'On request');
 const nominal={id:'ns-abcd',year:'2019-2020',price:'1.00 (FUNDS DEEMED PAID)'};
 assert.equal(matchSummary(nominal),'Contract as filed · 2019-2020 · 1.00 (FUNDS DEEMED PAID)');
 const bank={id:'bank-1',kind:'Housing land bank',status:'Land bank · Review'};
 assert.equal(recordStatus(bank),'Housing land bank · Review');
 assert.equal(matchSummary(bank),bank.status);
});
