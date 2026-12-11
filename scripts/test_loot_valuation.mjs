import { test } from 'node:test';
import assert from 'node:assert/strict';
import { unitLootValue } from '../frontend/src/lootValuation.ts';
test('NPC and market references remain separate',()=>{
  const item={unit_npc_value:185,unit_market_value:2000};
  assert.equal(unitLootValue(item,'npc'),185);
  assert.equal(unitLootValue(item,'market'),2000);
  assert.equal(unitLootValue(item,'best'),2000);
  assert.equal(unitLootValue({unit_npc_value:185,unit_market_value:100},'best'),185);
});
test('market-only estimates never silently fall back to NPC prices',()=>{
  assert.equal(unitLootValue({unit_npc_value:185},'market'),null);
  assert.equal(unitLootValue({unit_market_value:2000},'npc'),null);
  assert.equal(unitLootValue({unit_market_value:2000},'best'),2000);
  assert.equal(unitLootValue({},'best'),null);
});
test('zero is a known price while invalid values are unknown',()=>{
  assert.equal(unitLootValue({unit_market_value:0},'market'),0);
  for(const price of [-1,Infinity,NaN])assert.equal(unitLootValue({unit_market_value:price},'market'),null);
});

import {highlightLootValues} from '../frontend/src/lootValuation.ts';
test('value highlights follow edited quantities and preserve task tags',()=>{
 const task={key:'weekly_task',label:'Task',detail:'',source_url:'https://example.test'};
 const initial=[{amount:1,unit_npc_value:10000,relevance:[task]},{amount:99,unit_npc_value:1000}];
 assert.equal(highlightLootValues(initial)[0].relevance.length,2);
 const edited=highlightLootValues(initial.map((r,i)=>({...r,amount:i?99:0})));
 assert.deepEqual(edited[0].relevance,[task]);
 assert.equal(highlightLootValues([{amount:50}])[0].is_relevant,false);
});
