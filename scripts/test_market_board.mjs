import test from 'node:test';
import assert from 'node:assert/strict';
import {marketBoardRows,sortMarketRows} from '../frontend/src/marketBoardModel.ts';
const quote=(world,buy_offer,sell_offer,extra={})=>({world,buy_offer,sell_offer,observed_at:'2026-12-12T12:00:00Z',cleared:false,stale:false,...extra});
const assets=[{key:'gold token',name:'Gold Token',markets:[quote('Yubra',100,150),quote('Secura',200,250,{stale:true})]},{key:'silver token',name:'Silver Token',markets:[quote('Yubra',null,90),quote('Secura',null,null),quote('Antica',10,15,{cleared:true})]}];
test('market board preserves each world and excludes withdrawn or price-less observations',()=>{
 assert.equal(marketBoardRows(assets).length,3);
 assert.deepEqual(marketBoardRows(assets,'secura').map(r=>[r.name,r.quote.buy_offer,r.quote.sell_offer]),[['Gold Token',200,250]]);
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
