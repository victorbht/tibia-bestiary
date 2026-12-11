import test from 'node:test';
import assert from 'node:assert/strict';
import {talismanPercent,talismanUpgrades} from '../frontend/src/talisman.mjs';
test('Talisman percentage maps exactly through every valid improvement and tier boundary',()=>{
 for(const key of ['damage','life','loot','bestiary'])for(let n=0;n<=(key==='bestiary'?95:355);n++)assert.equal(talismanUpgrades(key,talismanPercent(key,n)),n);
 assert.equal(talismanUpgrades('damage',10),15);assert.equal(talismanUpgrades('loot',20),55);assert.equal(talismanUpgrades('life',20.1),56);assert.equal(talismanUpgrades('bestiary',5),0);
 for(const p of ['',-1,2.6,50.1,'invalid',Infinity])assert.equal(talismanUpgrades('damage',p),null);
});
