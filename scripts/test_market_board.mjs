import test from 'node:test';
import assert from 'node:assert/strict';
import {marketBoardRows,marketBoardWorlds,sortMarketRows} from '../frontend/src/marketBoardModel.ts';
const quote=(world,buy_offer,sell_offer,extra={})=>({world,buy_offer,sell_offer,observed_at:'2026-12-12T12:00:00Z',cleared:false,stale:false,...extra});
const assets=[{key:'gold token',name:'Gold Token',markets:[quote('Yubra',100,150),quote('Secura',200,250,{stale:true})]},{key:'silver token',name:'Silver Token',markets:[quote('Yubra',null,90),quote('Secura',null,null),quote('Antica',10,15,{cleared:true})]}];
test('market board preserves each world and excludes withdrawn or price-less observations',()=>{
 assert.equal(marketBoardRows(assets).length,3);
 assert.deepEqual(marketBoardRows(assets,'',false,{world:'Secura'}).map(r=>[r.name,r.quote.buy_offer,r.quote.sell_offer]),[['Gold Token',200,250]]);
 assert.equal(marketBoardRows(assets,'',true).length,2);
 assert.equal(marketBoardRows(assets,'Gold').length,2);
});
test('price order never treats unknown offers as zero and does not mutate source data',()=>{
 const rows=marketBoardRows(assets);
 assert.deepEqual(sortMarketRows(rows,'bid').map(r=>r.quote.buy_offer),[100,200,null]);
 assert.deepEqual(sortMarketRows(rows,'bid',true).map(r=>r.quote.buy_offer),[200,100,null]);
 assert.deepEqual(sortMarketRows(rows,'ask').map(r=>r.quote.sell_offer),[90,150,250]);
 assert.equal(rows[0].quote.buy_offer,100);
});

test('hidden world column is safe because the board filters to one explicit world',()=>{
 assert.deepEqual(marketBoardWorlds(assets),['Secura','Yubra']);
 const rows=marketBoardRows(assets,'',false,{world:'yUbRa'});
 assert.equal(rows.length,2);assert.ok(rows.every(r=>r.quote.world==='Yubra'));
 assert.equal(marketBoardRows(assets,'',false,{world:'Empty World'}).length,0);
});
test('variation filters use the chosen offer side and keep zero-base percentages unknown',()=>{
 const up={delta:10,percent:10},down={delta:-40,percent:-20},zeroBase={delta:100,percent:null};
 const sample=[{key:'a',name:'A',markets:[quote('Yubra',110,200,{buy_change:up,sell_change:down})]},{key:'b',name:'B',markets:[quote('Yubra',60,100,{buy_change:down,sell_change:up})]},{key:'c',name:'C',markets:[quote('Yubra',100,100,{buy_change:zeroBase,sell_change:null})]},{key:'d',name:'D',markets:[quote('Yubra',80,100,{buy_change:null,sell_change:null})]}];
 assert.deepEqual(marketBoardRows(sample,'',false,{direction:'down'}).map(r=>r.key),['b']);
 assert.deepEqual(marketBoardRows(sample,'',false,{direction:'down',side:'sell_change'}).map(r=>r.key),['a']);
 assert.deepEqual(marketBoardRows(sample,'',false,{minPercent:15}).map(r=>r.key),['b']);
 const rows=marketBoardRows(sample);
 assert.deepEqual(sortMarketRows(rows,'variation',true).slice(0,2).map(r=>r.key),['b','a']);
 assert.deepEqual(sortMarketRows(rows,'variation',true,'sell_change').slice(0,2).map(r=>r.key),['a','b']);
 assert.equal(sortMarketRows(rows,'variation',false).at(-1).quote.buy_change,null);
});
test('recent records filter observation date and latest sort uses timestamps, not formatted labels',()=>{
 const now=Date.parse('2026-12-13T12:00:00Z');
 const sample=[{key:'a',name:'A',markets:[quote('Yubra',1,2,{observed_at:'2026-12-13T11:30:00Z'})]},{key:'b',name:'B',markets:[quote('Yubra',1,2,{observed_at:'2026-12-12T13:00:00Z'})]}];
 assert.deepEqual(marketBoardRows(sample,'',false,{hours:1,now}).map(r=>r.key),['a']);
 assert.equal(marketBoardRows(sample,'',false,{hours:24,now}).length,2);
 assert.deepEqual(sortMarketRows(marketBoardRows(sample),'date',true).map(r=>r.key),['a','b']);
});

test('buying-low filters asks independently of bids and selling-high filters bids',()=>{
 const up={delta:20,percent:10},down={delta:-20,percent:-10};
 const sample=[{key:'buy-cheaper',name:'Comprar mais barato',markets:[quote('Deslumbra',220,180,{buy_change:up,sell_change:down})]},{key:'opposite',name:'Movimento contrário',markets:[quote('Deslumbra',180,220,{buy_change:down,sell_change:up})]}];
 assert.deepEqual(marketBoardRows(sample,'',false,{side:'sell_change',direction:'down'}).map(r=>r.key),['buy-cheaper']);
 assert.deepEqual(marketBoardRows(sample,'',false,{side:'buy_change',direction:'up'}).map(r=>r.key),['buy-cheaper']);
 assert.deepEqual(marketBoardRows(sample,'',false,{side:'sell_change',direction:'up'}).map(r=>r.key),['opposite']);
 assert.deepEqual(marketBoardRows(sample,'',false,{side:'buy_change',direction:'down'}).map(r=>r.key),['opposite']);
});
