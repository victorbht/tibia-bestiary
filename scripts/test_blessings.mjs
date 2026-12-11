import {test} from 'node:test';
import assert from 'node:assert/strict';
import {blessingCosts} from '../frontend/src/blessings.ts';
test('blessing boundaries and high-level formulas',()=>{
 assert.equal(blessingCosts(30).common,2000);
 assert.equal(blessingCosts(31).common,2200);
 assert.equal(blessingCosts(120).common,20000);
 assert.equal(blessingCosts(121).common,20075);
 assert.equal(blessingCosts(200).total,198000);
 assert.equal(blessingCosts(500).total,370500);
 assert.equal(blessingCosts(270,5,2,true).pvp,50000);
 assert.equal(blessingCosts(150,5,2,true).pvp,26000);
});
test('Henricus surcharge only applies to missing common blessings',()=>{
 const ordinary=blessingCosts(200,3,2,true),henricus=blessingCosts(200,3,2,true,true);
 assert.equal(henricus.total-ordinary.total,26000*3*.1);
 assert.equal(blessingCosts(200,0,2,false,true).surcharge,0);
 assert.equal(blessingCosts(200,0,0,false).total,0);
});
test('invalid levels are not converted to free blessings',()=>{for(const n of [0,-1,1.5,NaN,3001])assert.equal(blessingCosts(n),null)});
