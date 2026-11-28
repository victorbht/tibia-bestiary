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
